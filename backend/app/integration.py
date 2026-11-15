"""Durable remote intent/observation separated from non-atomic network effects."""
from copy import deepcopy
from contextvars import ContextVar
import os
import time
from uuid import uuid4
from .durable import Store,DomainError,digest,encode,error
from .core.sandbox import now
from .adapters.registry import AdapterRegistry

_REMOTE_HEALTH=ContextVar('optimesh_remote_health',default=None)

class IntegratedStore(Store):
    def __init__(self,*args,**kwargs):
        self.registry=AdapterRegistry()
        super().__init__(*args,**kwargs)
    def _connection(self,db,wid):return self.registry.connection(db,wid)
    def _remote(self,wid):
        with self.tx() as db:return self._connection(db,wid)[0] is not None
    def collect(self,wid):
        with self.tx() as db:adapter=self.registry.resolve(self,db,wid)
        return {'resources':adapter.collect(),'collected_at':now()}
    def _resource(self,db,wid,rid):
        cfg,_=self._connection(db,wid)
        if cfg is None:return super()._resource(db,wid,rid)
        return self.registry.resolve(self,db,wid).read_resource(rid)
    def _load(self,db,pid,actor=None):
        p,c,d=super()._load(db,pid,actor)
        cfg,binding=self._connection(db,p['workspace_id'])
        if cfg is not None and d.get('connection_binding')!=binding:raise DomainError('connection_changed')
        return p,c,d
    def save_plan(self,wid,actor,prompt,items,pid):
        with self.tx(wid) as db:
            self._owner(db,wid,actor)
            for item in items:
                current=self._resource(db,wid,item['target_resource'])
                if current['value']!=item['before'] or (current.get('actionable') is False and current['value']!=current['desired']):raise DomainError('stale_planner_metadata')
        if not self._remote(wid):return super().save_plan(wid,actor,prompt,items,pid)
        with self.tx(wid) as db:
            self._owner(db,wid,actor);cfg,binding=self._connection(db,wid)
            db.execute('INSERT INTO execution_plans(id,workspace_id,user_prompt,plan_json,status,created_at) VALUES(?,?,?,?,?,?)',(pid,wid,prompt,encode(items),'PENDING',now()))
            data={'plan_hash':digest(items),'connection_binding':binding,'selected':[],'receipts':[],'rollback_results':[],'errors':[]}
            db.execute('INSERT INTO optimesh_control(plan_id,workspace_id,phase,data) VALUES(?,?,?,?)',(pid,wid,'NEW',encode(data)))
    def make_planner(self,wid):
        from .service import ReferencedPlanner
        from .planning import configured_planner
        with self.tx() as db:cfg,_=self._connection(db,wid)
        mode=os.environ.get('OPTIMESH_PLANNER_MODE') or (cfg['planner_mode'] if cfg else 'rule')
        return configured_planner(ReferencedPlanner(wid),mode,getattr(self,"planner_settings",None),getattr(self,"llm_client_factory",None))
    def claim(self,pid,actor,ids,operation):
        with self.tx() as db:
            p,c,d=self._load(db,pid,actor)
            cfg,_=self._connection(db,p['workspace_id'])
            if cfg is not None and not cfg['allow_writes']:raise DomainError('adapter_read_only')
            if cfg is not None and operation=='rollback' and any(self.rollback_eligible(r) and not r.get('write_ok') for r in d['receipts']):raise DomainError('remote_outcome_unknown')
            if cfg is not None and operation=='execute' and c['phase']=='NEW' and isinstance(ids,list):
                for item in p['plan_json']:
                    if item['id'] in ids:
                        current=self._resource(db,p['workspace_id'],item['target_resource'])
                        if current.get('actionable') is False and current['value']!=current['desired']:raise DomainError('stale_metadata')
        return super().claim(pid,actor,ids,operation)
    def _health_resources(self,db,wid):
        cfg,_=self._connection(db,wid)
        if not cfg:return super()._health_resources(db,wid)
        cached=_REMOTE_HEALTH.get()
        if cached is None or cached[0]!=wid:raise DomainError('adapter_health_unavailable',503)
        return deepcopy(cached[1])
    def _live_gate(self,pid,token,phase,wid):
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid);self._check_claim(c,token,phase)
    def apply(self,pid,token,item_id,operation):
        with self.tx() as db:p,c,d=self._load(db,pid);wid=p['workspace_id'];cfg,_=self._connection(db,wid)
        if cfg is None:return super().apply(pid,token,item_id,operation)
        key='receipts' if operation=='execute' else 'rollback_results'
        phase='EXECUTING' if operation=='execute' else 'ROLLING_BACK'
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid);self._check_claim(c,token,phase)
            if any(r['item_id']==item_id for r in d[key]):raise DomainError('item_already_attempted')
            if item_id not in d['selected']:raise DomainError('not_selected')
            original=next((r for r in d['receipts'] if r['item_id']==item_id),None)
            if operation=='rollback' and not original:raise DomainError('not_attempted')
            item=next(i for i in p['plan_json'] if i['id']==item_id)
            expected=p['rollback_snapshot'][item['target_resource']] if operation=='execute' else original.get('actual',item['after'])
            desired=item['after'] if operation=='execute' else p['rollback_snapshot'][item['target_resource']]
            actor=d['actor'] if operation=='execute' else d['rollback_actor']
            receipt={'item_id':item_id,'target_resource':item['target_resource'],'attempted':True,'write_ok':False,'verified':False,'audit_id':str(uuid4()),'actor':actor,'remote':True,'unknown':True}
            d[key].append(receipt)
            adapter=self.registry.resolve(self,db,wid)
            self._save(db,pid,d,lease_until=time.time()+self.lease_seconds)
        # Intent and execution snapshot have committed. Never hold a DB transaction
        # across a network mutation or describe the two as an atomic commit.
        sent=False;failure=None;actual=None
        def before_send():
            nonlocal sent
            self._live_gate(pid,token,phase,wid)
            sent=True
        adapter.http.before_mutation=before_send
        try:
            live=adapter.read_resource(item['target_resource'])['value']
            self._live_gate(pid,token,phase,wid)
            if live!=expected:raise DomainError('live_compare_failed')
            if operation=='execute':adapter.write(item['target_resource'],deepcopy(desired))
            else:adapter.restore(item['target_resource'],deepcopy(desired))
            receipt['write_ok']=True
        except DomainError as exc:failure=exc.code
        # Read-back is safe even after timeout; no retransmission of the mutation.
        try:actual=adapter.read_resource(item['target_resource'])['value']
        except DomainError:
            if failure is None:failure='adapter_verification_unavailable'
        receipt['unknown']=False
        if actual is not None:
            receipt['actual']=actual
            rejected=failure in ('adapter_permission_denied','adapter_rate_limited','adapter_read_only','adapter_operation_unsupported','live_compare_failed','claim_expired','claim_fenced')
            receipt['mutated']=sent and not rejected and actual!=expected
            if actual not in (expected,desired):
                receipt['mutated']=False
                receipt['unknown']=True
                failure='adapter_postimage_conflict'
        elif not sent:receipt['mutated']=False
        else:receipt['unknown']=True
        receipt['verified']=receipt['write_ok'] and actual==desired
        if not receipt['verified'] and failure is None:failure='adapter_verification_mismatch'
        if failure:
            receipt['error']=failure
            if sent and failure in ('adapter_timeout','adapter_transport_error','adapter_response_error'):receipt['unknown']=True
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid)
            # An expired/fenced request cannot commit observations under its old
            # claim. Its durable attempt remains for authorized recover/read-back.
            self._check_claim(c,token,phase)
            index=next(i for i,r in enumerate(d[key]) if r['item_id']==item_id)
            d[key][index]=receipt
            if failure:d['errors'].append(error(failure,item_id))
            self._save(db,pid,d,lease_until=time.time()+self.lease_seconds)
        return receipt

    def finish(self,pid,token,operation):
        with self.tx() as db:
            p,c,d=self._load(db,pid);wid=p['workspace_id'];cfg,_=self._connection(db,wid)
        if cfg is None:return super().finish(pid,token,operation)
        try:
            # Remote health reads are outside the DB audit/finish transaction.
            self._live_gate(pid,token,'EXECUTING' if operation=='execute' else 'ROLLING_BACK',wid)
            resources=self.collect(wid)['resources']
            cache_token=_REMOTE_HEALTH.set((wid,resources))
            try:return super().finish(pid,token,operation)
            finally:_REMOTE_HEALTH.reset(cache_token)
        except DomainError as exc:
            if exc.code not in ('claim_expired','claim_fenced','audit_insert_failed'):self.note_error(pid,exc.code)
            raise
