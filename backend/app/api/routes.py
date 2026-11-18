"""Four contracted endpoints; OpenAPI models deliberately exclude control/secret fields."""
from typing import Annotated, Literal
from uuid import UUID
from fastapi import FastAPI, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from ..auth import Identity, Settings, Verifier
from ..durable import DomainError
from ..integration import IntegratedStore as Store
from ..service import Service
from ..cors import configure_cors

Role=Literal['PM','DEV','ADMIN']
Status=Literal['PENDING','APPROVED','REJECTED','EXECUTED','ROLLED_BACK']
class Model(BaseModel):
    model_config=ConfigDict(extra='forbid')
class ScanRequest(Model):
    workspace_id: UUID
class PlanRequest(ScanRequest):
    user_prompt: Annotated[str,Field(min_length=1,max_length=8000,pattern=r'\S')]
class ApproveRequest(Model):
    approved_item_ids: Annotated[list[StrictStr],Field(min_length=1,max_length=100)]
    actor_role: Role
class RollbackRequest(Model):
    actor_role: Role
class ResourceRef(Model):
    workspace_id: UUID
    saas_type: Literal['github','supabase','notion']
    id: str
class PlanItem(Model):
    id: str
    target_resource: str
    action_type: str
    before: dict
    after: dict
    resource_ref: ResourceRef
class Issue(PlanItem):
    kind: str
    severity: Literal['Critical','Medium','Low']
class ScanResponse(Model):
    workspace_id: UUID
    health_score: Annotated[int,Field(ge=0,le=100)]
    raw_health_score: int
    collected_at: str
    issues: list[Issue]
class OperationError(Model):
    code: str
    message: str
    item_id: str | None=None
class ErrorResponse(Model):
    error: OperationError
class Receipt(BaseModel):
    # Extra private fields (claim/audit IDs, actor internals) are filtered out.
    item_id: str
    target_resource: str
    attempted: bool
    write_ok: bool
    verified: bool
    actual: dict | None=None
    error: str | None=None
    unknown: bool=False
class Audit(Model):
    id: UUID
    plan_id: UUID
    actor_id: UUID
    actor_role: Role
    action_type: str
    target_resource: str
    executed_at: str
    result_status: str
class PlanResponse(Model):
    plan_id: UUID
    workspace_id: UUID
    status: Status
    plan: list[PlanItem]
    approved_item_ids: list[str]
    execution_results: list[Receipt]
    rollback_results: list[Receipt]
    errors: list[OperationError]
    audit: list[Audit]

RESPONSES={code:{'model':ErrorResponse} for code in (401,403,404,409,422,503)}
bearer=HTTPBearer(auto_error=False,description='Verified Supabase JWT in production; signed local JWT only in explicit loopback local mode.')

def create_app(settings:Settings|None=None):
    settings=settings or Settings.from_env()
    verifier=Verifier(settings)
    from . import Store as store_factory  # Preserve app.api.Store injection seam.
    store=store_factory(settings.database,settings.scopes,settings.lease_seconds)
    service=Service(store)
    app=FastAPI(title='OptiMesh Stage B backend',version='0.3.0',description='Durable metadata API. Default: Mock Sandbox with rules. External adapters require encrypted trusted server configuration; opt-in LLM selects constrained metadata only. Production identity requires verified server-managed role. No live account verification is claimed.')
    configure_cors(app)
    app.state.store=store;app.state.service=service

    @app.exception_handler(DomainError)
    async def domain_error(request,exc):
        return JSONResponse(status_code=exc.status,content={'error':{'code':exc.code,'message':exc.message,'item_id':None}})
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request,exc):
        # Never reflect body values, Authorization, or credential-bearing configuration.
        return JSONResponse(status_code=422,content={'error':{'code':'invalid_request','message':'Request does not match OpenAPI schema','item_id':None}})
    @app.exception_handler(Exception)
    async def unavailable(request,exc):
        return JSONResponse(status_code=503,content={'error':{'code':'service_unavailable','message':'Operation could not be completed; inspect durable state before retry','item_id':None}})

    def identity(request:Request,credentials:Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)]):
        if not credentials or credentials.scheme.lower()!='bearer': raise DomainError('authentication_required',401)
        try: actor=verifier.verify(credentials.credentials,request.client.host if request.client else '')
        except PermissionError: raise DomainError('local_loopback_required',403) from None
        except Exception: raise DomainError('invalid_identity',401) from None
        if actor.role is None: raise DomainError('role_not_authorized',403)
        return actor
    Actor=Annotated[Identity,Depends(identity)]

    @app.post('/api/v1/scan',response_model=ScanResponse,responses=RESPONSES)
    def scan(body:ScanRequest,actor:Actor):
        """Read-only diagnosis of an owned workspace; no resource/plan/audit mutation."""
        return service.scan(str(body.workspace_id),actor)
    @app.post('/api/v1/plan',response_model=PlanResponse,responses=RESPONSES)
    def plan(body:PlanRequest,actor:Actor):
        """Persist original Diff and stop PENDING before executor; no resource writes."""
        return service.plan(str(body.workspace_id),body.user_prompt,actor)
    @app.post('/api/v1/plan/{plan_id}/approve',response_model=PlanResponse,responses=RESPONSES)
    def approve(plan_id:UUID,body:ApproveRequest,actor:Actor):
        """Claim selected IDs, commit snapshot, execute/verify/audit. Body role must match verified identity."""
        return service.execute(str(plan_id),actor,body.approved_item_ids,body.actor_role)
    @app.post('/api/v1/plan/{plan_id}/rollback',response_model=PlanResponse,responses=RESPONSES)
    def rollback(plan_id:UUID,body:RollbackRequest,actor:Actor):
        """Restore only attempted selected items if live post-images still match; verify and audit."""
        return service.rollback(str(plan_id),actor,body.actor_role)
    return app
