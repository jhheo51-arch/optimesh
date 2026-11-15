"""SQLite dev sandbox or genuine psycopg PostgreSQL repository. No auto remote DDL."""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4
from .core.sandbox import Sandbox, now
from .core.health import health_score

class DomainError(Exception):
    def __init__(self, code, status=409, message=None):
        self.code=code; self.status=status; self.message=message or code.replace('_',' ')
        super().__init__(self.message)

def encode(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def decode(value): return json.loads(value) if isinstance(value,str) else deepcopy(value)
def digest(value): return hashlib.sha256(encode(value).encode()).hexdigest()
def error(code,item_id=None): return {'code':code,'message':code.replace('_',' '),'item_id':item_id}

SQLITE_SCHEMA='''
CREATE TABLE IF NOT EXISTS workspaces(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,saas_type TEXT NOT NULL,encrypted_token TEXT,last_health_score INTEGER NOT NULL DEFAULT 55 CHECK(last_health_score BETWEEN 0 AND 100),updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS execution_plans(id TEXT PRIMARY KEY,workspace_id TEXT NOT NULL REFERENCES workspaces(id),user_prompt TEXT NOT NULL,plan_json TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED','EXECUTED','ROLLED_BACK')),rollback_snapshot TEXT,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES execution_plans(id),actor_id TEXT NOT NULL,actor_role TEXT NOT NULL CHECK(actor_role IN ('PM','DEV','ADMIN')),action_type TEXT NOT NULL,target_resource TEXT NOT NULL,executed_at TEXT NOT NULL,result_status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS optimesh_resources(workspace_id TEXT NOT NULL REFERENCES workspaces(id),id TEXT NOT NULL,metadata TEXT NOT NULL,PRIMARY KEY(workspace_id,id));
CREATE TABLE IF NOT EXISTS optimesh_control(plan_id TEXT PRIMARY KEY REFERENCES execution_plans(id),workspace_id TEXT NOT NULL REFERENCES workspaces(id),phase TEXT NOT NULL,lease_until DOUBLE PRECISION NOT NULL DEFAULT 0,token TEXT NOT NULL DEFAULT '',data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS optimesh_control_workspace ON optimesh_control(workspace_id);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_logs BEGIN SELECT RAISE(ABORT,'append only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_logs BEGIN SELECT RAISE(ABORT,'append only'); END;
'''

class DB:
    def __init__(self,conn,pg): self.conn=conn; self.pg=pg
    def execute(self,sql,args=()): return self.conn.execute(sql.replace('?','%s') if self.pg else sql,args)

class Store:
    def __init__(self,database,scopes=None,lease_seconds=60):
        self.database=database; self.pg=database.startswith(('postgresql://','postgres://'))
        self.fault=None; self.lease_seconds=lease_seconds
        from .auth import DEFAULT_SCOPES
        self.scopes=scopes or DEFAULT_SCOPES
        if not self.pg:
            Path(database).parent.mkdir(parents=True,exist_ok=True)
            conn=self.connect();conn.executescript(SQLITE_SCHEMA);conn.close()

    def connect(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            try:
                return psycopg.connect(self.database,sslmode='verify-full',
                    sslrootcert=os.environ.get('OPTIMESH_DB_SSLROOTCERT','system'),row_factory=dict_row,
                    options='-c search_path=public,pg_catalog',connect_timeout=5)
            except Exception:
                raise DomainError('database_unavailable',503) from None
        conn=sqlite3.connect(self.database,timeout=15,isolation_level=None)
        conn.row_factory=sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON');conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=FULL')
        return conn

    @contextmanager
    def tx(self,workspace=None):
        conn=self.connect(); db=DB(conn,self.pg)
        try:
            db.execute('BEGIN' if self.pg else 'BEGIN IMMEDIATE')
            if self.pg: db.execute('SET LOCAL ROLE service_role')
            if workspace and self.pg:
                db.execute('SELECT id FROM workspaces WHERE id=? FOR UPDATE',(workspace,)).fetchone()
            yield db
            conn.commit()
        except BaseException:
            conn.rollback();raise
        finally: conn.close()

    def create_workspace(self,user,wid):
        # Explicit provisioning only; Supabase auth.users must already exist.
        with self.tx() as db:
            db.execute('INSERT INTO workspaces(id,user_id,saas_type,last_health_score,updated_at) VALUES(?,?,?,?,?)',(wid,user,'mock',55,now()))
            for resource in Sandbox().resources.values():
                resource=deepcopy(resource)
                resource['saas_type']='github' if resource['id'].startswith('pr-') else 'supabase' if resource['id'].startswith('table-') else 'notion'
                db.execute('INSERT INTO optimesh_resources(workspace_id,id,metadata) VALUES(?,?,?)',(wid,resource['id'],encode(resource)))

    def _owner(self,db,wid,actor):
        row=db.execute('SELECT user_id FROM workspaces WHERE id=?',(wid,)).fetchone()
        if not row or str(row['user_id'])!=actor.id: raise DomainError('not_found',404)

    def authorize_workspace(self,wid,actor):
        with self.tx(wid) as db: self._owner(db,wid,actor)

    def _resource(self,db,wid,rid):
        row=db.execute('SELECT metadata FROM optimesh_resources WHERE workspace_id=? AND id=?',(wid,rid)).fetchone()
        if not row: raise DomainError('resource_missing')
        return decode(row['metadata'])

    def collect(self,wid):
        with self.tx() as db:
            resources=[decode(r['metadata']) for r in db.execute('SELECT metadata FROM optimesh_resources WHERE workspace_id=? ORDER BY id',(wid,)).fetchall()]
        return {'resources':resources,'collected_at':now()}

    def read(self,wid,rid):
        with self.tx() as db: return self._resource(db,wid,rid)['value']

    def external_edit(self,wid,rid,value):
        # Test/provisioning seam; not exposed in HTTP.
        with self.tx(wid) as db:
            resource=self._resource(db,wid,rid);resource['value']=deepcopy(value)
            db.execute('UPDATE optimesh_resources SET metadata=? WHERE workspace_id=? AND id=?',(encode(resource),wid,rid))

    def save_plan(self,wid,actor,prompt,items,pid):
        with self.tx(wid) as db:
            self._owner(db,wid,actor)
            db.execute('INSERT INTO execution_plans(id,workspace_id,user_prompt,plan_json,status,created_at) VALUES(?,?,?,?,?,?)',(pid,wid,prompt,encode(items),'PENDING',now()))
            data={'plan_hash':digest(items),'selected':[],'receipts':[],'rollback_results':[],'errors':[]}
            db.execute('INSERT INTO optimesh_control(plan_id,workspace_id,phase,data) VALUES(?,?,?,?)',(pid,wid,'NEW',encode(data)))

    def _load(self,db,pid,actor=None):
        p=db.execute('SELECT * FROM execution_plans WHERE id=?',(pid,)).fetchone()
        c=db.execute('SELECT * FROM optimesh_control WHERE plan_id=?',(pid,)).fetchone()
        if not p or not c: raise DomainError('not_found',404)
        p=dict(p);c=dict(c);p['id']=str(p['id']);p['workspace_id']=str(p['workspace_id'])
        if actor: self._owner(db,p['workspace_id'],actor)
        p['plan_json']=decode(p['plan_json']);p['rollback_snapshot']=decode(p['rollback_snapshot'])
        data=decode(c['data'])
        if digest(p['plan_json'])!=data['plan_hash']: raise DomainError('plan_integrity_failed')
        return p,c,data

    def _save(self,db,pid,data,**fields):
        allowed={'phase','token','lease_until'}
        if not set(fields)<=allowed: raise ValueError('invalid field')
        assignments=['data=?']+[k+'=?' for k in fields]
        db.execute('UPDATE optimesh_control SET '+','.join(assignments)+' WHERE plan_id=?',(encode(data),*fields.values(),pid))

    def _scope(self,db,p,actor,items):
        if actor.role not in self.scopes: raise DomainError('role_not_authorized',403)
        for item in items:
            resource=self._resource(db,p['workspace_id'],item['target_resource'])
            if resource['saas_type'] not in self.scopes[actor.role]: raise DomainError('scope_forbidden',403)
            if item.get('resource_ref')!={'workspace_id':p['workspace_id'],'saas_type':resource['saas_type'],'id':resource['id']}:
                raise DomainError('resource_reference_mismatch')

    def view(self,pid,actor=None):
        with self.tx() as db:
            p,c,d=self._load(db,pid,actor)
            rows=db.execute('SELECT * FROM audit_logs WHERE plan_id=? ORDER BY executed_at,id',(pid,)).fetchall()
            audit=[{k:str(v) for k,v in dict(r).items()} for r in rows]
            return {'plan_id':p['id'],'workspace_id':p['workspace_id'],'status':p['status'],'plan':p['plan_json'],
                'approved_item_ids':d['selected'],'execution_results':d['receipts'],
                'rollback_results':d['rollback_results'],'errors':d['errors'],'audit':audit}

    def note_error(self,pid,code):
        with self.tx() as db:
            p,c,d=self._load(db,pid)
            d['errors'].append(error(code))
            self._save(db,pid,d)

    def recover(self,pid,actor):
        """Fence expired claims; preserve observed receipts and audit without replaying writes."""
        with self.tx() as db:
            p,c,d=self._load(db,pid,actor)
            # Lock workspace first for all mutations on PostgreSQL as well as SQLite.
            wid=p['workspace_id']
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid,actor)
            if c['phase'] not in ('EXECUTING','ROLLING_BACK') or c['lease_until']>time.time(): return
            operation='rollback' if c['phase']=='ROLLING_BACK' else 'execute'
            receipts=d['rollback_results'] if operation=='rollback' else d['receipts']
            for r in receipts:
                # Keep existing observed post-image: never bless later edits as ours.
                if 'actual' not in r:
                    actual=self._resource(db,wid,r['target_resource'])['value']
                    item=next(i for i in p['plan_json'] if i['id']==r['item_id'])
                    expected=p['rollback_snapshot'].get(r['target_resource']) if p['rollback_snapshot'] else None
                    if actual in (item['after'],expected): r['actual']=actual
                r['unknown']=True
            d['errors'].append(error('unknown_crash_outcome'))
            self._save(db,pid,d,phase='UNKNOWN',token='',lease_until=0)
            db.execute('UPDATE execution_plans SET status=? WHERE id=?',('APPROVED',pid))
            db.execute('SAVEPOINT recovery_audit')
            try:
                self._audit(db,p,receipts,operation,unknown=True)
                db.execute('RELEASE SAVEPOINT recovery_audit')
            except DomainError:
                db.execute('ROLLBACK TO SAVEPOINT recovery_audit')
                db.execute('RELEASE SAVEPOINT recovery_audit')
                d['errors'].append(error('audit_insert_failed'))
                self._save(db,pid,d,phase='UNKNOWN',token='',lease_until=0)

    def claim(self,pid,actor,ids,operation):
        with self.tx() as db: p,_,_=self._load(db,pid,actor);wid=p['workspace_id']
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid,actor)
            by_id={i['id']:i for i in p['plan_json']}
            if operation=='execute':
                if (not isinstance(ids,list) or not ids or any(type(i) is not str for i in ids)
                    or len(ids)!=len(set(ids)) or not set(ids)<=by_id.keys()): raise DomainError('invalid_selected_ids')
                selected=[i for i in p['plan_json'] if i['id'] in ids]
                self._scope(db,p,actor,selected)
                if c['phase']!='NEW':
                    if set(ids)!=set(d['selected']): raise DomainError('selection_already_frozen')
                    if c['phase'] in ('EXECUTED','ERROR'): return None
                    raise DomainError('unknown_crash_outcome' if c['phase']=='UNKNOWN' else 'execution_in_progress')
                snapshot={i['target_resource']:self._resource(db,wid,i['target_resource'])['value'] for i in selected}
                if any(snapshot[i['target_resource']]!=i['before'] for i in selected): raise DomainError('stale_diff')
                if self.fault=='snapshot': raise DomainError('snapshot_commit_failed',503)
                d.update(selected=[i['id'] for i in selected],actor={'id':actor.id,'role':actor.role},snapshot_hash=digest(snapshot))
                db.execute('UPDATE execution_plans SET status=?,rollback_snapshot=? WHERE id=?',('APPROVED',encode(snapshot),pid))
                phase='EXECUTING'
            else:
                receipts=d['receipts']
                selected=[by_id[r['item_id']] for r in receipts if self.rollback_eligible(r)]
                self._scope(db,p,actor,selected)
                if c['phase']=='ROLLED_BACK': return None
                if c['phase'] not in ('EXECUTED','ERROR','UNKNOWN') or not selected: raise DomainError('rollback_unavailable')
                snapshot=p['rollback_snapshot']
                if not isinstance(snapshot,dict) or digest(snapshot)!=d.get('snapshot_hash') or any(i['target_resource'] not in snapshot for i in selected):
                    raise DomainError('snapshot_integrity_failed')
                # Never reapply a partially attempted rollback. Its receipts need reconciliation.
                if d['rollback_results']: raise DomainError('rollback_already_attempted')
                self._audit(db,p,receipts,'execute')
                for r in receipts:
                    if not self.rollback_eligible(r): continue
                    item=by_id[r['item_id']];live=self._resource(db,wid,item['target_resource'])['value']
                    expected=r.get('actual')
                    if expected is None:
                        if live not in (item['after'],snapshot[item['target_resource']]): raise DomainError('rollback_postimage_unknown')
                    elif live!=expected: raise DomainError('rollback_conflict')
                d['rollback_actor']={'id':actor.id,'role':actor.role}
                phase='ROLLING_BACK'
            token=str(uuid4())
            self._save(db,pid,d,phase=phase,token=token,lease_until=time.time()+self.lease_seconds)
        return token

    @staticmethod
    def _check_claim(control,token,phase):
        if control['phase']!=phase or control['token']!=token: raise DomainError('claim_fenced')
        if control['lease_until']<=time.time(): raise DomainError('claim_expired')

    def apply(self,pid,token,item_id,operation):
        with self.tx() as db: p,_,_=self._load(db,pid);wid=p['workspace_id']
        key='receipts' if operation=='execute' else 'rollback_results'
        phase='EXECUTING' if operation=='execute' else 'ROLLING_BACK'
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid)
            self._check_claim(c,token,phase)
            if any(r['item_id']==item_id for r in d[key]): raise DomainError('item_already_attempted')
            if item_id not in d['selected']: raise DomainError('not_selected')
            if operation=='rollback' and not any(r['item_id']==item_id for r in d['receipts']): raise DomainError('not_attempted')
            item=next(i for i in p['plan_json'] if i['id']==item_id)
            actor=d['actor'] if operation=='execute' else d['rollback_actor']
            r={'item_id':item_id,'target_resource':item['target_resource'],'attempted':True,'write_ok':False,'verified':False,'audit_id':str(uuid4()),'actor':actor}
            d[key].append(r);self._save(db,pid,d,lease_until=time.time()+self.lease_seconds)
        # Attempt marker + snapshot have committed before the first side effect.
        with self.tx(wid) as db:
            p,c,d=self._load(db,pid)
            self._check_claim(c,token,phase)
            r=next(r for r in d[key] if r['item_id']==item_id)
            resource=self._resource(db,wid,item['target_resource'])
            expected=p['rollback_snapshot'][item['target_resource']] if operation=='execute' else next(x for x in d['receipts'] if x['item_id']==item_id).get('actual',item['after'])
            desired=item['after'] if operation=='execute' else p['rollback_snapshot'][item['target_resource']]
            r['mutated']=False
            try:
                if resource['value']!=expected: raise DomainError('live_compare_failed')
                if self.fault=='write': raise DomainError('write_failed')
                if self.fault!='verification':
                    r['mutated']=resource['value']!=desired
                    resource['value']=deepcopy(desired)
                    db.execute('UPDATE optimesh_resources SET metadata=? WHERE workspace_id=? AND id=?',(encode(resource),wid,item['target_resource']))
                if self.fault=='timeout_after_write': raise DomainError('timeout_after_side_effect')
                r['write_ok']=True
            except DomainError as exc:
                r['error']=exc.code;d['errors'].append(error(exc.code,item_id))
            # Actual database read-back, including ambiguous timeout cases.
            r['actual']=self._resource(db,wid,item['target_resource'])['value']
            r['verified']=r['write_ok'] and r['actual']==desired
            if not r['verified'] and 'error' not in r:
                r['error']='verification_mismatch';d['errors'].append(error(r['error'],item_id))
            self._save(db,pid,d,lease_until=time.time()+self.lease_seconds)
        return r

    @staticmethod
    def rollback_eligible(receipt):
        return receipt.get('attempted') and receipt.get('mutated') is not False

    def _audit(self,db,p,receipts,operation,unknown=False):
        try:
            self._insert_audit(db,p,receipts,operation,unknown)
        except Exception:
            raise DomainError('audit_insert_failed',503) from None

    def _insert_audit(self,db,p,receipts,operation,unknown=False):
        if self.fault=='audit': raise DomainError('audit_insert_failed',503)
        for r in receipts:
            outcome='UNKNOWN' if unknown or r.get('unknown') or 'actual' not in r else 'SUCCESS' if r['verified'] else 'EXECUTION_FAILED' if not r['write_ok'] else 'VERIFICATION_FAILED'
            actor=r['actor']
            db.execute('INSERT INTO audit_logs(id,plan_id,actor_id,actor_role,action_type,target_resource,executed_at,result_status) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',
                (r['audit_id'],p['id'],actor['id'],actor['role'],'ROLLBACK' if operation=='rollback' else 'REMEDIATE',r['target_resource'],now(),outcome))

    def _health_resources(self,db,wid):
        return [decode(r['metadata']) for r in db.execute('SELECT metadata FROM optimesh_resources WHERE workspace_id=?',(wid,)).fetchall()]

    def finish(self,pid,token,operation):
        with self.tx() as db: p,_,_=self._load(db,pid);wid=p['workspace_id']
        try:
            with self.tx(wid) as db:
                p,c,d=self._load(db,pid)
                self._check_claim(c,token,'EXECUTING' if operation=='execute' else 'ROLLING_BACK')
                receipts=d['receipts'] if operation=='execute' else d['rollback_results']
                self._audit(db,p,receipts,operation)
                count=len(d['selected']) if operation=='execute' else sum(self.rollback_eligible(r) for r in d['receipts'])
                success=len(receipts)==count and bool(receipts) and all(r['verified'] for r in receipts)
                if not success and not d['errors']: d['errors'].append(error('execution_incomplete'))
                status=('EXECUTED' if operation=='execute' else 'ROLLED_BACK') if success else 'APPROVED'
                self._save(db,pid,d,phase=status if success else 'ERROR',token='',lease_until=0)
                db.execute('UPDATE execution_plans SET status=? WHERE id=?',(status,pid))
                resources=self._health_resources(db,wid)
                counts={s:sum(r['severity']==s and r['value']!=r['desired'] for r in resources) for s in ('Critical','Medium','Low')}
                score=health_score(counts['Critical'],counts['Medium'],counts['Low']).display
                db.execute('UPDATE workspaces SET last_health_score=?,updated_at=? WHERE id=?',(score,now(),wid))
        except DomainError as exc:
            if exc.code=='audit_insert_failed':
                with self.tx(wid) as db:
                    p,c,d=self._load(db,pid);d['errors'].append(error(exc.code))
                    self._save(db,pid,d,phase='ERROR',token='',lease_until=0)
                    db.execute('UPDATE execution_plans SET status=? WHERE id=?',('APPROVED',pid))
            raise
