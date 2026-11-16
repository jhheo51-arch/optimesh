from abc import ABC,abstractmethod
import httpx
from ..durable import DomainError

class BaseSaaSAdapter(ABC):
    """Adapter metadata plus authorized durable lifecycle; no alternate write path."""
    kind: str
    allow_writes: bool

    @abstractmethod
    def fetch_metadata(self) -> list[dict]: ...
    @abstractmethod
    def run_diagnostics(self,metadata: list[dict] | None=None) -> list[dict]: ...
    @abstractmethod
    def execute_plan(self,plan_id: str,actor,approved_item_ids: list[str],actor_role: str) -> dict: ...
    @abstractmethod
    def create_snapshot(self,resource_ids: list[str],actor) -> dict: ...
    @abstractmethod
    def restore_snapshot(self,plan_id: str,actor,actor_role: str) -> dict: ...

class DurableLifecycleAdapter(BaseSaaSAdapter):
    """Five-name facade over existing adapters and the single durable Service path."""
    @abstractmethod
    def collect(self) -> list[dict]: ...
    @abstractmethod
    def read_resource(self,resource_id: str) -> dict: ...
    @abstractmethod
    def write(self,resource_id: str,value: dict) -> None: ...
    @abstractmethod
    def restore(self,resource_id: str,value: dict) -> None: ...

    def fetch_metadata(self):
        return self.collect()

    def run_diagnostics(self,metadata=None):
        from copy import deepcopy
        rows=self.fetch_metadata() if metadata is None else metadata
        return deepcopy([r for r in rows if r.get('diagnostic_only') or r['value']!=r['desired']])

    def _bound(self,actor,plan_id=None):
        binding=getattr(self,'_lifecycle_binding',None)
        if binding is None:raise DomainError('adapter_context_required')
        store,wid,expected_binding=binding
        if actor.role not in ('PM','DEV','ADMIN'):raise DomainError('role_not_authorized',403)
        store.authorize_workspace(wid,actor)
        with store.tx() as db:
            cfg,current_binding=store.registry.connection(db,wid)
            if current_binding!=expected_binding or (cfg['kind'] if cfg else 'mock')!=self.kind:raise DomainError('connection_changed')
        if plan_id and store.view(plan_id,actor)['workspace_id']!=wid:raise DomainError('adapter_workspace_mismatch')
        return store,wid

    def execute_plan(self,plan_id,actor,approved_item_ids,actor_role):
        from ..service import Service
        store,wid=self._bound(actor,plan_id)
        return Service(store).execute(plan_id,actor,approved_item_ids,actor_role)

    def create_snapshot(self,resource_ids,actor):
        """Authorized read-only preview; approved execution commits its own live snapshot."""
        from copy import deepcopy
        self._bound(actor)
        if not isinstance(resource_ids,list) or not resource_ids or any(type(i) is not str for i in resource_ids) or len(resource_ids)!=len(set(resource_ids)):raise DomainError('invalid_selected_ids')
        rows={r['id']:r for r in self.fetch_metadata()}
        if not set(resource_ids)<=rows.keys():raise DomainError('invalid_selected_ids')
        if any(rows[i].get('diagnostic_only') for i in resource_ids):raise DomainError('diagnostic_only_resource')
        return {i:deepcopy(self.read_resource(i)['value']) for i in resource_ids}

    def restore_snapshot(self,plan_id,actor,actor_role):
        from ..service import Service
        store,wid=self._bound(actor,plan_id)
        return Service(store).rollback(plan_id,actor,actor_role)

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
