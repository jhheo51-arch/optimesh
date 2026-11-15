from uuid import UUID
from .base import OfficialHTTP,resource
from ..durable import DomainError

class NotionAdapter:
    kind='notion'
    def __init__(self,config,client_factory=None):
        self.config=config;self.allow_writes=config['allow_writes']
        self.http=OfficialHTTP('https://api.notion.com',{'Authorization':'Bearer '+config['token'],'Notion-Version':'2026-03-11','Content-Type':'application/json'},client_factory)
    def _page(self,rid):
        try:
            if not rid.startswith('notion:page:'):raise ValueError()
            return str(UUID(rid[len('notion:page:'):]))
        except (ValueError,AttributeError):raise DomainError('adapter_target_invalid') from None
    def _verify_schema(self):
        data=self.http.request('GET','/v1/data_sources/'+self.config['data_source_id'])
        if not isinstance(data,dict) or not isinstance(data.get('properties'),dict) or any(not isinstance(v,dict) for v in data['properties'].values()):raise DomainError('adapter_response_invalid',503)
        if str(data.get('id'))!=self.config['data_source_id']:raise DomainError('notion_data_source_mismatch')
        matches=[v for v in data.get('properties',{}).values() if v.get('id')==self.config['property_id'] and v.get('type')=='people']
        if len(matches)!=1:raise DomainError('notion_property_mismatch')
    def _resource(self,row):
        if not isinstance(row,dict) or not isinstance(row.get('properties'),dict) or any(not isinstance(v,dict) for v in row['properties'].values()):raise DomainError('adapter_response_invalid',503)
        try:page=str(UUID(row['id']))
        except (KeyError,ValueError):raise DomainError('adapter_response_invalid',503) from None
        if row.get('parent',{}).get('data_source_id')!=self.config['data_source_id'] or row.get('archived') or row.get('in_trash'):raise DomainError('notion_page_scope_mismatch')
        values=[v for v in row.get('properties',{}).values() if v.get('id')==self.config['property_id'] and v.get('type')=='people']
        if len(values)!=1:raise DomainError('notion_property_mismatch')
        people=values[0].get('people')
        if not isinstance(people,list) or len(people)>=25:raise DomainError('notion_people_pagination_unsupported')
        try:ids=[str(UUID(v['id'])) for v in people]
        except (KeyError,ValueError,TypeError):raise DomainError('adapter_response_invalid',503) from None
        # Existing ownership is healthy and never proposed for reassignment.
        desired={'people':ids or [self.config['owner_user_id']]}
        return resource(self.kind,'notion:page:'+page,{'people':ids},desired,'Medium','Notion page without owner')
    def collect(self):
        self._verify_schema();results=[];cursor=None;seen=set()
        for _ in range(10):
            body={'page_size':100}
            if cursor:body['start_cursor']=cursor
            data=self.http.request('POST','/v1/data_sources/'+self.config['data_source_id']+'/query',params={'filter_properties':self.config['property_id']},json=body)
            if not isinstance(data,dict) or type(data.get('has_more')) is not bool:raise DomainError('adapter_response_invalid',503)
            batch=data.get('results')
            if not isinstance(batch,list):raise DomainError('adapter_response_invalid',503)
            results.extend(self._resource(row) for row in batch)
            if not data.get('has_more'):return results
            cursor=data.get('next_cursor')
            if not isinstance(cursor,str) or not cursor or cursor in seen:raise DomainError('adapter_pagination_invalid',503)
            seen.add(cursor)
        raise DomainError('adapter_pagination_limit',503)
    def read_resource(self,rid):
        self._verify_schema();page=self._page(rid)
        row=self._resource(self.http.request('GET','/v1/pages/'+page))
        if row['id']!=rid:raise DomainError('adapter_target_mismatch')
        return row
    def write(self,rid,value):
        if not self.allow_writes:raise DomainError('adapter_read_only')
        page=self._page(rid);self._verify_schema()
        if type(value) is not dict or set(value)!={'people'} or value['people'] not in ([],[self.config['owner_user_id']]):raise DomainError('adapter_operation_unsupported')
        if value['people']:
            user=self.http.request('GET','/v1/users/'+self.config['owner_user_id'])
            if user.get('id')!=self.config['owner_user_id'] or user.get('type')!='person':raise DomainError('notion_user_identity_invalid')
        self.http.request('PATCH','/v1/pages/'+page,json={'properties':{self.config['property_id']:{'people':[{'id':i} for i in value['people']]}}},effect=True)
    def restore(self,rid,value):self.write(rid,value)
