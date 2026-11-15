from .base import OfficialHTTP,resource
from ..durable import DomainError

class SupabaseAdapter:
    kind='supabase'
    def __init__(self,config,client_factory=None):
        self.config=config;self.allow_writes=config['allow_writes']
        self.http=OfficialHTTP('https://api.supabase.com',{'Authorization':'Bearer '+config['token'],'Content-Type':'application/json'},client_factory)
        self.path='/v1/projects/'+config['project_ref']+'/database/query'
    def _query(self,sql,*,effect=False):return self.http.request('POST',self.path,json={'query':sql,'read_only':not effect},effect=effect)
    def _catalog(self,tables):
        # Identifiers already validated against strict ASCII regex by server provisioning.
        names=','.join("'"+t+"'" for t in tables)
        return "SELECT n.nspname AS table_schema, c.relname AS table_name, c.relrowsecurity AS rls FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='r' AND n.nspname='"+self.config['schema']+"' AND c.relname IN ("+names+") ORDER BY c.relname"
    def _table(self,rid):
        prefix='supabase:table:'+self.config['schema']+'.'
        if not isinstance(rid,str) or not rid.startswith(prefix) or rid[len(prefix):] not in self.config['tables']:raise DomainError('adapter_target_invalid')
        return rid[len(prefix):]
    def _normalize(self,rows,requested):
        if not isinstance(rows,list) or len(rows)!=len(requested):raise DomainError('supabase_catalog_incomplete',503)
        result=[];seen=set()
        for row in rows:
            if not isinstance(row,dict):raise DomainError('adapter_response_invalid',503)
            table=row.get('table_name')
            if row.get('table_schema')!=self.config['schema'] or table not in requested or table in seen or type(row.get('rls')) is not bool:raise DomainError('adapter_response_invalid',503)
            seen.add(table)
            result.append(resource(self.kind,'supabase:table:'+self.config['schema']+'.'+table,{'rls':row['rls']},{'rls':True},'Critical','Supabase table without RLS'))
        return result
    def collect(self):return self._normalize(self._query(self._catalog(self.config['tables'])),self.config['tables'])
    def read_resource(self,rid):
        table=self._table(rid);return self._normalize(self._query(self._catalog([table])),[table])[0]
    def write(self,rid,value):
        if not self.allow_writes:raise DomainError('adapter_read_only')
        table=self._table(rid)
        if type(value) is not dict or set(value)!={'rls'} or type(value['rls']) is not bool:raise DomainError('adapter_operation_unsupported')
        # No model-generated SQL, content query, grants, policies or FORCE RLS mutation.
        sql='ALTER TABLE "'+self.config['schema']+'"."'+table+'" '+('ENABLE' if value['rls'] else 'DISABLE')+' ROW LEVEL SECURITY'
        self._query(sql,effect=True)
    def restore(self,rid,value):self.write(rid,value)
