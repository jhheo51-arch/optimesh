"""Emit adapter-generated SQL for isolated PGlite; HTTP is an explicit double."""
import json
import httpx
from app.adapters.config import validate_connection
from app.adapters.supabase import SupabaseAdapter
cfg=validate_connection({'kind':'supabase','token':'transport-double-placeholder','project_ref':'a'*20,'schema':'TenantSchema','tables':['Orders'],'planner_mode':'rule','allow_writes':True})
queries=[]
def capture(req):
    queries.append(json.loads(req.content))
    return httpx.Response(201,json=[])
adapter=SupabaseAdapter(cfg,lambda:httpx.Client(transport=httpx.MockTransport(capture)))
adapter.http.before_mutation=lambda:None  # Test gate only, never production.
read=adapter._catalog(['Orders'])
adapter.write('supabase:table:TenantSchema.Orders',{'rls':True})
adapter.restore('supabase:table:TenantSchema.Orders',{'rls':False})
print(json.dumps({'read':read,'effects':queries}))
