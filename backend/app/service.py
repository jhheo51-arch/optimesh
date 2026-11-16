from copy import deepcopy
from .core.graph import build_graph
from .core.sandbox import RulePlanner
from .core.health import health_score
from .durable import DomainError

class ReferencedPlanner:
    def __init__(self,wid): self.wid=wid
    def plan(self,context,prompt):
        executable={**context,'resources':[r for r in context['resources'] if not r.get('diagnostic_only')]}
        items=RulePlanner().plan(executable,prompt)
        resources={r['id']:r for r in context['resources']}
        for item in items:
            r=resources[item['target_resource']]
            item['resource_ref']={'workspace_id':self.wid,'saas_type':r['saas_type'],'id':r['id']}
        return items

class FrozenPlanner:
    def __init__(self,items): self.items=deepcopy(items)
    def plan(self,context,prompt): return deepcopy(self.items)

class DurableAdapter:
    def __init__(self,store,pid=None,token=None): self.store=store;self.pid=pid;self.token=token
    def collect(self,wid): return self.store.collect(wid)
    def read(self,wid,target): return self.store.read(wid,target)
    def write(self,wid,target,value):
        view=self.store.view(self.pid)
        item=next(i for i in view['plan'] if i['target_resource']==target)
        if item['after']!=value: raise DomainError('plan_integrity_failed')
        try:
            result=self.store.apply(self.pid,self.token,item['id'],'execute')
        except Exception:
            self.store.note_error(self.pid,'execution_storage_error')
            raise DomainError('execution_storage_error') from None
        if not result['verified']: raise DomainError(result.get('error','verification_failed'))
    def append_audit(self,entries):
        # DB receipts, not graph-provided state, are authoritative.
        self.store.finish(self.pid,self.token,'execute')

class Service:
    def __init__(self,store): self.store=store
    def scan(self,wid,actor):
        self.store.authorize_workspace(wid,actor)
        context=self.store.collect(wid)
        issues=ReferencedPlanner(wid).plan(context,'diagnose')
        # GH-02 observations use the existing Issue shape but never a remediation.
        issues.extend({'id':r['id'],'target_resource':r['id'],'action_type':'DIAGNOSTIC_ONLY',
            'before':deepcopy(r['value']),'after':deepcopy(r['value']),
            'resource_ref':{'workspace_id':wid,'saas_type':r['saas_type'],'id':r['id']}}
            for r in context['resources'] if r.get('diagnostic_only'))
        counts={s:sum(r['severity']==s and r['value']!=r['desired'] for r in context['resources']) for s in ('Critical','Medium','Low')}
        score=health_score(counts['Critical'],counts['Medium'],counts['Low'])
        by_id={r['id']:r for r in context['resources']}
        return {'workspace_id':wid,'health_score':score.display,'raw_health_score':score.raw,
            'collected_at':context['collected_at'],'issues':[{**i,'kind':by_id[i['id']]['kind'],'severity':by_id[i['id']]['severity']} for i in issues]}
    def plan(self,wid,prompt,actor):
        self.store.authorize_workspace(wid,actor)
        graph=build_graph(DurableAdapter(self.store),self.store.make_planner(wid) if hasattr(self.store,"make_planner") else ReferencedPlanner(wid))
        from uuid import uuid4
        config={'configurable':{'thread_id':str(uuid4())}}
        p=graph.invoke({'workspace_id':wid,'user_prompt':prompt},config)
        if p['status']!='PENDING' or graph.get_state(config).next!=('executor',): raise DomainError('graph_breakpoint_failed',503)
        self.store.save_plan(wid,actor,prompt,p['plan'],p['plan_id'])
        return self.store.view(p['plan_id'],actor)
    def execute(self,pid,actor,ids,body_role):
        view=self.store.view(pid,actor)
        if actor.role is None or body_role!=actor.role: raise DomainError('role_mismatch',403)
        self.store.recover(pid,actor)
        try: token=self.store.claim(pid,actor,ids,'execute')
        except DomainError as exc:
            if exc.code=='snapshot_commit_failed': self.store.note_error(pid,exc.code)
            raise
        if token is None: return self.store.view(pid,actor)
        # Every reconstruction uses the exact saved plan and stable plan UUID/thread ID.
        graph=build_graph(DurableAdapter(self.store,pid,token),FrozenPlanner(view['plan']),persisted_plan_id=pid)
        config={'configurable':{'thread_id':pid}}
        graph.invoke({'workspace_id':view['workspace_id'],'user_prompt':'Resume stored approved plan'},config)
        graph.update_state(config,{'status':'APPROVED','approved_item_ids':ids,'actor':{'id':actor.id,'role':actor.role}})
        graph.invoke(None,config)
        return self.store.view(pid,actor)
    def rollback(self,pid,actor,body_role):
        self.store.view(pid,actor)
        if actor.role is None or body_role!=actor.role: raise DomainError('role_mismatch',403)
        self.store.recover(pid,actor)
        token=self.store.claim(pid,actor,None,'rollback')
        if token is None: return self.store.view(pid,actor)
        for r in self.store.view(pid,actor)['execution_results']:
            if not self.store.rollback_eligible(r): continue
            self.store.apply(pid,token,r['item_id'],'rollback')
        self.store.finish(pid,token,'rollback')
        return self.store.view(pid,actor)
