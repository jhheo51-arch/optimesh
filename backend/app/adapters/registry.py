from .config import ConnectionVault
from .github import GitHubAdapter
from .notion import NotionAdapter
from .supabase import SupabaseAdapter
from ..durable import Store,DomainError,digest

class MockAdapter:
    kind='mock';allow_writes=True
    def __init__(self,store,wid):self.store=store;self.wid=wid
    def collect(self):return Store.collect(self.store,self.wid)['resources']
    def read_resource(self,rid):
        with self.store.tx() as db:return Store._resource(self.store,db,self.wid,rid)
    def write(self,rid,value):raise DomainError('mock_requires_durable_apply')
    def restore(self,rid,value):self.write(rid,value)

class AdapterRegistry:
    def __init__(self,vault=None,client_factory=None):self.vault=vault;self.client_factory=client_factory
    def connection(self,db,wid):
        row=db.execute('SELECT user_id,saas_type,encrypted_token FROM workspaces WHERE id=?',(wid,)).fetchone()
        if not row:raise DomainError('not_found',404)
        if row['saas_type']=='mock':return None,None
        vault=self.vault or ConnectionVault.from_env()
        if not vault or not row['encrypted_token']:raise DomainError('connection_setup_required',503)
        cfg=vault.decrypt(wid,str(row['user_id']),row['encrypted_token'])
        if cfg['kind']!=row['saas_type']:raise DomainError('connection_integrity_failed',503)
        return cfg,digest(row['encrypted_token'])
    def resolve(self,store,db,wid):
        cfg,binding=self.connection(db,wid)
        if cfg is None:return MockAdapter(store,wid)
        types={'github':GitHubAdapter,'notion':NotionAdapter,'supabase':SupabaseAdapter}
        return types[cfg['kind']](cfg,self.client_factory)
