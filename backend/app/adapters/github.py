from datetime import datetime,timezone,timedelta
import re
from .base import OfficialHTTP,resource
from ..durable import DomainError

class GitHubAdapter:
    kind='github'
    def __init__(self,config,client_factory=None):
        self.config=config;self.allow_writes=config['allow_writes']
        self.root=f"/repos/{config['owner']}/{config['repo']}/pulls"
        self.http=OfficialHTTP('https://api.github.com',{'Authorization':'Bearer '+config['token'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2026-03-10'},client_factory)
    def _number(self,rid):
        if not isinstance(rid,str) or not re.fullmatch(r'github:pr:[1-9][0-9]{0,9}',rid):raise DomainError('adapter_target_invalid')
        return int(rid.rsplit(':',1)[-1])
    def _resource(self,row):
        if not isinstance(row,dict):raise DomainError('adapter_response_invalid',503)
        if type(row.get('number')) is not int or row['number']<1 or row.get('state') not in ('open','closed'):raise DomainError('adapter_response_invalid',503)
        if row.get('merged') or row.get('merged_at'):raise DomainError('github_merged_pr_unsupported')
        try:
            updated=datetime.fromisoformat(row['updated_at'].replace('Z','+00:00'))
            stale=updated<=datetime.now(timezone.utc)-timedelta(days=self.config['stale_days'])
        except (KeyError,ValueError,TypeError):raise DomainError('adapter_response_invalid',503) from None
        result=resource(self.kind,f"github:pr:{row['number']}",{'state':row['state']},{'state':'closed'},'Medium','GitHub stale PR')
        result['actionable']=row['state']=='open' and stale
        return result
    def collect(self):
        rows=[]
        for page in range(1,11):
            batch=self.http.request('GET',self.root,params={'state':'all','per_page':100,'page':page,'sort':'updated','direction':'asc'})
            if not isinstance(batch,list):raise DomainError('adapter_response_invalid',503)
            for row in batch:
                if not isinstance(row,dict):raise DomainError('adapter_response_invalid',503)
                if row.get('merged_at'):continue
                try:updated=datetime.fromisoformat(row['updated_at'].replace('Z','+00:00'))
                except (KeyError,ValueError,TypeError):raise DomainError('adapter_response_invalid',503) from None
                if updated>datetime.now(timezone.utc)-timedelta(days=self.config['stale_days']):continue
                rows.append(self._resource(row))
            if len(batch)<100:return rows
        raise DomainError('adapter_pagination_limit',503)
    def read_resource(self,rid):
        number=self._number(rid);r=self._resource(self.http.request('GET',self.root+'/'+str(number)))
        if r['id']!=rid:raise DomainError('adapter_target_mismatch')
        return r
    def write(self,rid,value):
        number=self._number(rid)
        if not self.allow_writes:raise DomainError('adapter_read_only')
        if type(value) is not dict or set(value)!={'state'} or value['state'] not in ('open','closed'):raise DomainError('adapter_operation_unsupported')
        self.http.request('PATCH',self.root+'/'+str(number),json=value,effect=True)
    def restore(self,rid,value):self.write(rid,value)
