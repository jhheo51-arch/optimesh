import json
import os
from pathlib import Path
import re
from uuid import UUID
from cryptography.fernet import Fernet,InvalidToken
from ..durable import DomainError,encode
from ..core.sandbox import now

IDENT=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,62}\Z')
SLUG=re.compile(r'[A-Za-z0-9_.-]{1,100}\Z')

def validate_connection(value):
    if not isinstance(value,dict):raise DomainError('connection_config_invalid',503)
    d=dict(value);kind=d.get('kind')
    fields={'github':{'owner','repo','stale_days'},'notion':{'data_source_id','property_id','owner_user_id'},'supabase':{'project_ref','schema','tables'}}
    common={'kind','token','planner_mode','allow_writes'}
    if type(kind) is not str or kind not in fields:raise DomainError('connection_config_invalid',503)
    optional={'branch_diagnostics'} if kind=='github' else set()
    if not common|fields[kind]<=set(d) or set(d)-(common|fields[kind]|optional):raise DomainError('connection_config_invalid',503)
    if 'branch_diagnostics' in d and type(d['branch_diagnostics']) is not bool:raise DomainError('connection_config_invalid',503)
    if not isinstance(d['token'],str) or not 1<=len(d['token'])<=8192 or any(c in d['token'] for c in '\r\n') or d['planner_mode'] not in ('rule','anthropic') or type(d['allow_writes']) is not bool:raise DomainError('connection_config_invalid',503)
    if kind=='github':
        if any(not isinstance(d[k],str) or not SLUG.fullmatch(d[k]) or d[k] in ('.','..') for k in ('owner','repo')) or type(d['stale_days']) is not int or not 1<=d['stale_days']<=3650:raise DomainError('connection_config_invalid',503)
    elif kind=='notion':
        try:
            d['data_source_id']=str(UUID(d['data_source_id']));d['owner_user_id']=str(UUID(d['owner_user_id']))
        except (ValueError,TypeError,AttributeError):raise DomainError('connection_config_invalid',503) from None
        if not isinstance(d['property_id'],str) or not re.fullmatch(r'[A-Za-z0-9_%:-]{1,200}',d['property_id']):raise DomainError('connection_config_invalid',503)
    else:
        if not isinstance(d['project_ref'],str) or not re.fullmatch(r'[a-z0-9]{20}',d['project_ref']):raise DomainError('connection_config_invalid',503)
        if not isinstance(d['schema'],str) or not IDENT.fullmatch(d['schema']) or d['schema'].startswith('pg_') or d['schema'] in ('information_schema','auth','storage','realtime','extensions','vault','supabase_functions','net'):raise DomainError('connection_config_invalid',503)
        if not isinstance(d['tables'],list) or not 1<=len(d['tables'])<=100 or any(not isinstance(t,str) or not IDENT.fullmatch(t) for t in d['tables']) or len(set(d['tables']))!=len(d['tables']):raise DomainError('connection_config_invalid',503)
    return d

class ConnectionVault:
    def __init__(self,key):
        try:self._fernet=Fernet(key)
        except Exception:raise DomainError('connection_key_invalid',503) from None
    @classmethod
    def from_env(cls):
        path=os.environ.get('OPTIMESH_CONNECTION_KEY_FILE')
        if not path:return None
        try:return cls(Path(path).read_bytes().strip())
        except OSError:raise DomainError('connection_key_unavailable',503) from None
    def encrypt(self,wid,owner,config):
        return self._fernet.encrypt(encode({'workspace_id':wid,'owner_id':owner,'config':validate_connection(config)}).encode()).decode()
    def decrypt(self,wid,owner,ciphertext):
        try:
            envelope=json.loads(self._fernet.decrypt(ciphertext.encode()))
            if envelope['workspace_id']!=wid or envelope['owner_id']!=owner:raise ValueError()
            return validate_connection(envelope['config'])
        except Exception:raise DomainError('connection_integrity_failed',503) from None

def provision_connection(store,vault,wid,owner,config):
    wid=str(UUID(wid));owner=str(UUID(owner));config=validate_connection(config)
    ciphertext=vault.encrypt(wid,owner,config)
    with store.tx(wid) as db:
        if db.execute('SELECT id FROM workspaces WHERE id=?',(wid,)).fetchone():raise DomainError('workspace_already_exists')
        db.execute('INSERT INTO workspaces(id,user_id,saas_type,encrypted_token,last_health_score,updated_at) VALUES(?,?,?,?,?,?)',(wid,owner,config['kind'],ciphertext,100,now()))
