"""Token-free SaaS sandbox; identity and durable approval remain mandatory."""
from .base import DurableLifecycleAdapter
from ..durable import Store,DomainError

class MockSandboxAdapter(DurableLifecycleAdapter):
    kind='mock'
    allow_writes=True
    def __init__(self,store,workspace_id):
        self.store=store;self.wid=workspace_id
        self._lifecycle_binding=(store,workspace_id,None)
    def collect(self):return Store.collect(self.store,self.wid)['resources']
    def read_resource(self,rid):
        with self.store.tx() as db:return Store._resource(self.store,db,self.wid,rid)
    def write(self,rid,value):raise DomainError('mock_requires_durable_apply')
    def restore(self,rid,value):self.write(rid,value)
