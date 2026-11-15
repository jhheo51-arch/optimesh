from typing import Protocol
import httpx
from ..durable import DomainError

class BaseSaaSAdapter(Protocol):
    kind: str
    allow_writes: bool
    def collect(self)->list[dict]:...
    def read_resource(self,resource_id:str)->dict:...
    def write(self,resource_id:str,value:dict)->None:...
    def restore(self,resource_id:str,value:dict)->None:...

class OfficialHTTP:
    def __init__(self,origin,headers,client_factory=None):
        self.origin=origin;self.headers=headers
        self.client_factory=client_factory or (lambda:httpx.Client(timeout=httpx.Timeout(8,connect=3),follow_redirects=False))
    def request(self,method,path,*,effect=False,**kwargs):
        if not path.startswith('/') or '://' in path or '?' in path or '#' in path:raise DomainError('adapter_path_invalid')
        if effect:
            gate=getattr(self,'before_mutation',None)
            if gate is None:raise DomainError('durable_execution_required')
            gate()
        try:
            with self.client_factory() as client:
                r=client.request(method,self.origin+path,headers=self.headers,timeout=8,follow_redirects=False,**kwargs)
        except httpx.TimeoutException:raise DomainError('adapter_timeout',503) from None
        except httpx.HTTPError:raise DomainError('adapter_transport_error',503) from None
        if r.status_code==429 or (r.status_code==403 and r.headers.get('x-ratelimit-remaining')=='0'):raise DomainError('adapter_rate_limited',503)
        if r.status_code in (401,403):raise DomainError('adapter_permission_denied',503)
        if not 200<=r.status_code<300:raise DomainError('adapter_response_error',503)
        if not r.content:return None
        if len(r.content)>4_000_000:raise DomainError('adapter_response_too_large',503)
        try:return r.json()
        except ValueError:raise DomainError('adapter_response_invalid',503) from None

def resource(kind,rid,value,desired,severity,label):
    return {'id':rid,'saas_type':kind,'kind':label,'severity':severity,'value':value,'desired':desired}
