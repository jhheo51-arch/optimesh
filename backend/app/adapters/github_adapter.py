"""Single official REST implementation; raw mutation still needs durable fencing."""
from datetime import datetime,timezone,timedelta
from contextlib import contextmanager
import re
from urllib.parse import quote,urlsplit,parse_qsl
from .base import DurableLifecycleAdapter,OfficialHTTP,resource
from ..durable import DomainError

class GitHubAdapter(DurableLifecycleAdapter):
    kind='github'
    def __init__(self,config,client_factory=None,*,clock=None):
        self.config=config;self.allow_writes=config['allow_writes']
        self.repo_root=f"/repos/{config['owner']}/{config['repo']}"
        self.root=self.repo_root+'/pulls'
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.http=OfficialHTTP('https://api.github.com',{'Authorization':'Bearer '+config['token'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2026-03-10'},client_factory)
    def _now(self):
        value=self.clock()
        if not isinstance(value,datetime) or value.tzinfo is None or value.utcoffset() is None:raise DomainError('github_clock_invalid',503)
        return value.astimezone(timezone.utc)
    @staticmethod
    def _timestamp(value):
        if not isinstance(value,str):raise DomainError('adapter_response_invalid',503)
        try:
            parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
            if parsed.tzinfo is None or parsed.utcoffset() is None:raise ValueError()
            return parsed.astimezone(timezone.utc)
        except ValueError:raise DomainError('adapter_response_invalid',503) from None
    def _number(self,rid):
        if not isinstance(rid,str) or not re.fullmatch(r'github:pr:[1-9][0-9]{0,9}',rid):raise DomainError('adapter_target_invalid')
        return int(rid.rsplit(':',1)[-1])
    def _resource(self,row,*,at=None):
        if not isinstance(row,dict) or type(row.get('number')) is not int or row['number']<1 or row.get('state') not in ('open','closed'):raise DomainError('adapter_response_invalid',503)
        if 'merged' in row and type(row['merged']) is not bool:raise DomainError('adapter_response_invalid',503)
        if row.get('merged_at') is not None:self._timestamp(row['merged_at'])
        if 'base' in row:
            base=row['base']
            if not isinstance(base,dict) or not isinstance(base.get('repo'),dict) or type(base['repo'].get('full_name')) is not str:raise DomainError('adapter_response_invalid',503)
            if base['repo']['full_name'].lower()!=f"{self.config['owner']}/{self.config['repo']}".lower():raise DomainError('adapter_target_mismatch')
        if row.get('merged') or row.get('merged_at'):raise DomainError('github_merged_pr_unsupported')
        updated=self._timestamp(row.get('updated_at'))
        stale=updated<=(at or self._now())-timedelta(days=max(30,self.config['stale_days']))
        result=resource(self.kind,f"github:pr:{row['number']}",{'state':row['state']},{'state':'closed'},'Medium','GH-01 GitHub stale PR')
        result['rule_id']='GH-01';result['actionable']=row['state']=='open' and stale
        return result
    def collect(self):
        rows=[];at=self._now();seen=set()
        for row in self._pages(self.root,state='all',sort='updated',direction='asc'):
            if not isinstance(row,dict) or type(row.get('number')) is not int or row['number']<1 or row['number'] in seen:raise DomainError('adapter_response_invalid',503)
            seen.add(row['number'])
            if 'merged' in row and type(row['merged']) is not bool:raise DomainError('adapter_response_invalid',503)
            if row.get('merged_at') is not None:self._timestamp(row['merged_at'])
            if row.get('merged') or row.get('merged_at'):continue
            normalized=self._resource(row,at=at)
            if self._timestamp(row['updated_at'])<=at-timedelta(days=max(30,self.config['stale_days'])):rows.append(normalized)
        return rows+(self._branch_diagnostics() if self.config.get('branch_diagnostics') is True else [])
    def _page(self,path,params):
        links=[]
        # Keep OfficialHTTP's status/timeout/redaction policy; observe only this
        # list response without changing the shared transport or mutation gate.
        @contextmanager
        def observed_client():
            with self.http.client_factory() as client:
                def observe(response):links.extend(response.headers.get_list('link'))
                client.event_hooks['response'].append(observe)
                try:yield client
                finally:client.event_hooks['response'].remove(observe)
        http=OfficialHTTP(self.http.origin,self.http.headers,observed_client)
        batch=http.request('GET',path,params=params)
        return batch,links
    def _continuation(self,links,path,params,page):
        if not links:return None,None  # Legacy responses without Link.
        relations={}
        try:
            if sum(map(len,links))>16000:raise ValueError()
            for header in links:
                for part in header.split(','):
                    match=re.fullmatch(r'\s*<([^<>\s]+)>\s*;\s*rel\s*=\s*(?:"([a-z ]+)"|([a-z]+))\s*',part,re.I)
                    if not match:raise ValueError()
                    url=urlsplit(match[1])
                    if url.scheme!='https' or url.hostname!='api.github.com' or url.port not in (None,443) or url.username is not None or url.password is not None or url.path!=path or url.fragment:raise ValueError()
                    pairs=parse_qsl(url.query,keep_blank_values=True,strict_parsing=True)
                    query=dict(pairs)
                    if len(pairs)!=len(query):raise ValueError()
                    target=query.pop('page',None)
                    if not isinstance(target,str) or not re.fullmatch(r'[1-9][0-9]{0,5}',target):raise ValueError()
                    if query!={**params,'per_page':'100'}:raise ValueError()
                    target=int(target)
                    names=(match[2] or match[3]).lower().split()
                    if not names:raise ValueError()
                    for relation in names:
                        if relation not in ('next','prev','first','last') or relation in relations:raise ValueError()
                        if relation=='next' and target!=page+1:raise ValueError()
                        if relation=='prev' and target!=page-1:raise ValueError()
                        if relation=='first' and target!=1:raise ValueError()
                        if relation=='last' and target<page:raise ValueError()
                        relations[relation]=target
            if not relations:raise ValueError()
            last=relations.get('last')
            if last is not None and ((last>page and 'next' not in relations) or relations.get('next',page)>last):raise ValueError()
            return 'next' in relations,last
        except ValueError:raise DomainError('adapter_pagination_invalid',503) from None
    def _pages(self,path,**params):
        rows=[];known_last=None
        for page in range(1,11):
            batch,links=self._page(path,{**params,'per_page':100,'page':page})
            if not isinstance(batch,list) or len(batch)>100:raise DomainError('adapter_response_invalid',503)
            rows.extend(batch)
            more,last=self._continuation(links,path,params,page)
            if last is not None:
                if known_last is not None and last!=known_last:raise DomainError('adapter_pagination_invalid',503)
                known_last=last
            if known_last is not None:
                if page>known_last or (more is not None and more!=(page<known_last)):raise DomainError('adapter_pagination_invalid',503)
                more=page<known_last
            if more is None:more=len(batch)==100
            if not more:return rows
        raise DomainError('adapter_pagination_limit',503)
    @staticmethod
    def _branch_name(value):
        return isinstance(value,str) and 0<len(value)<=200 and not any(c in value for c in '\r\n\x00 ~^:?*[\\') and not any(p in value for p in ('..','@{','//')) and not value.startswith(('/','.')) and not value.endswith(('/','.','.lock'))
    @staticmethod
    def _sha(row):
        value=row.get('commit',{}).get('sha') if isinstance(row,dict) and isinstance(row.get('commit'),dict) else None
        return value if isinstance(value,str) and re.fullmatch('[0-9a-f]{40}',value) else None
    @staticmethod
    def _reachable(compare,base,head):
        status=compare.get('status')
        ahead=compare.get('ahead_by');behind=compare.get('behind_by')
        if type(ahead) is not int or type(behind) is not int or behind!=0:return False
        if not ((status=='ahead' and ahead>0 and base!=head) or (status=='identical' and ahead==0 and base==head)):return False
        return all(isinstance(compare.get(key),dict) and compare[key].get('sha')==base for key in ('base_commit','merge_base_commit'))
    def _branch_diagnostics(self):
        repo=self.http.request('GET',self.repo_root)
        target=f"{self.config['owner']}/{self.config['repo']}"
        if not isinstance(repo,dict) or not isinstance(repo.get('full_name'),str) or repo['full_name'].lower()!=target.lower() or not self._branch_name(repo.get('default_branch')):raise DomainError('adapter_response_invalid',503)
        default=repo['default_branch']
        branches=self._pages(self.repo_root+'/branches')
        if len(branches)>100:raise DomainError('github_branch_diagnostic_limit',503)
        names=[r.get('name') if isinstance(r,dict) else None for r in branches]
        if any(not self._branch_name(n) for n in names) or len(set(names))!=len(names) or default not in names:raise DomainError('adapter_response_invalid',503)
        default_row=self.http.request('GET',self.repo_root+'/branches/'+quote(default,safe=''))
        tip=self._sha(default_row)
        if not tip or default_row.get('name')!=default:raise DomainError('adapter_response_invalid',503)
        # Exhaust the entire open-PR listing before classifying any candidate.
        prs=self._pages(self.root,state='open');associated=set();pr_data_valid=True
        for pr in prs:
            if not isinstance(pr,dict) or pr.get('state')!='open':pr_data_valid=False;continue
            for side in ('head','base'):
                ref=pr.get(side)
                if not isinstance(ref,dict) or not self._branch_name(ref.get('ref')) or not isinstance(ref.get('repo'),dict) or not isinstance(ref['repo'].get('full_name'),str):pr_data_valid=False;continue
                if side=='base' and ref['repo']['full_name'].lower()!=target.lower():pr_data_valid=False
                if ref['repo']['full_name'].lower()==target.lower():associated.add(ref['ref'])
        rows=[]
        for branch in branches:
            name=branch['name'];sha=self._sha(branch);classification='unconfirmed';reason='protection_unknown'
            if name==default:classification,reason='excluded','default_branch'
            elif branch.get('protected') is True:classification,reason='excluded','protected_branch'
            elif type(branch.get('protected')) is not bool:pass
            elif not pr_data_valid:reason='pr_data_invalid'
            elif name in associated:classification,reason='excluded','associated_open_pr'
            elif not sha:reason='tip_invalid'
            else:
                try:
                    detail=self.http.request('GET',self.repo_root+'/branches/'+quote(name,safe=''))
                    if not isinstance(detail,dict) or detail.get('name')!=name or detail.get('protected') is not False or self._sha(detail)!=sha:reason='branch_changed_or_unprotected_unconfirmed'
                    else:
                        compare=self.http.request('GET',self.repo_root+'/compare/'+sha+'...'+tip)
                        if not isinstance(compare,dict):reason='ancestry_invalid'
                        elif compare.get('status') in ('behind','diverged'):classification,reason='excluded','not_merged_into_default'
                        elif self._reachable(compare,sha,tip):
                            # Point-in-time diagnostic only: reject a moving tip/default/protection.
                            again=self.http.request('GET',self.repo_root+'/branches/'+quote(name,safe=''))
                            current_default=self.http.request('GET',self.repo_root+'/branches/'+quote(default,safe=''))
                            current_repo=self.http.request('GET',self.repo_root)
                            if self._sha(again)==sha and again.get('protected') is False and again.get('name')==name and self._sha(current_default)==tip and current_default.get('name')==default and isinstance(current_repo,dict) and current_repo.get('default_branch')==default and current_repo.get('full_name')==repo['full_name']:
                                classification,reason='safe_candidate','tip_reachable_in_default'
                            else:reason='metadata_changed'
                        else:reason='ancestry_invalid'
                except DomainError as exc:reason=exc.code
            value={'rule':'GH-02','classification':classification,'reason':reason,'tip_sha':sha,'default_tip_sha':tip}
            row=resource(self.kind,'github:branch:'+quote(name,safe=''),value,dict(value),'Low','GH-02 orphan branch diagnostic')
            row.update(diagnostic_only=True,rule_id='GH-02');rows.append(row)
        return rows
    def read_resource(self,rid):
        number=self._number(rid);row=self.http.request('GET',self.root+'/'+str(number))
        if not isinstance(row,dict) or type(row.get('merged')) is not bool:raise DomainError('adapter_response_invalid',503)
        r=self._resource(row)
        if r['id']!=rid:raise DomainError('adapter_target_mismatch')
        return r
    def write(self,rid,value):
        number=self._number(rid)
        if not self.allow_writes:raise DomainError('adapter_read_only')
        if type(value) is not dict or set(value)!={'state'} or value['state'] not in ('open','closed'):raise DomainError('adapter_operation_unsupported')
        live=self.read_resource(rid)
        if value['state']=='closed' and not live['actionable']:raise DomainError('github_pr_not_stale')
        if value['state']=='open' and live['value']['state']!='closed':raise DomainError('live_compare_failed')
        self.http.request('PATCH',self.root+'/'+str(number),json=value,effect=True)
    def restore(self,rid,value):self.write(rid,value)
