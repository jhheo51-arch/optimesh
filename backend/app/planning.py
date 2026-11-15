"""Explicit rule mode or opt-in Anthropic structured selector over minimal metadata."""
from copy import deepcopy
from dataclasses import dataclass,field
import json
import os
from pathlib import Path
import re
from typing import Literal
import httpx
from pydantic import BaseModel,ConfigDict,Field,StrictStr,ValidationError
from .durable import DomainError,encode

@dataclass(frozen=True)
class PlanningConfig:
    model:str
    key:str=field(repr=False)
    sharing_opt_in:bool=False
    base_url:str='https://api.anthropic.com'
    @classmethod
    def from_env(cls):
        # Consent is checked before reading an application key file.
        if os.environ.get('OPTIMESH_LLM_METADATA_OPT_IN')!='true':raise DomainError('llm_metadata_opt_in_required',503)
        if os.environ.get('OPTIMESH_LLM_PROVIDER')!='anthropic':raise DomainError('llm_provider_unsupported',503)
        model=os.environ.get('OPTIMESH_LLM_MODEL','');key_file=os.environ.get('OPTIMESH_LLM_KEY_FILE')
        if not model or not key_file:raise DomainError('llm_setup_required',503)
        try:key=Path(key_file).read_text().strip()
        except OSError:raise DomainError('llm_setup_required',503) from None
        return cls(model,key,True,os.environ.get('OPTIMESH_LLM_BASE_URL','https://api.anthropic.com'))
    def validate(self):
        if not self.sharing_opt_in:raise DomainError('llm_metadata_opt_in_required',503)
        if self.base_url!='https://api.anthropic.com' or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',self.model) or not self.key or any(c in self.key for c in '\r\n'):raise DomainError('llm_setup_required',503)

class Selection(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    issue_id:StrictStr
    action:Literal['REMEDIATE']
    after:dict
    depends_on:list[StrictStr]=Field(default_factory=list,max_length=100)
class Proposal(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    items:list[Selection]=Field(max_length=100)

def requested_ids(prompt,items):
    ids=[i['id'] for i in items]
    if prompt.strip().lower() in ('fix','fix all','fix all issues','fix sandbox','remediate sandbox issues','전체 문제 해결','전체 수정'):
        return ids
    prefix='fix ids:'
    if prompt.strip().lower().startswith(prefix):
        values=[v.strip() for v in prompt.strip()[len(prefix):].split(',')]
        if values and all(values) and len(values)==len(set(values)) and set(values)<=set(ids):return values
    raise DomainError('unsupported_planning_instruction')

def masked(value):
    # Canonical allowlisted metadata only. No free-form labels, record content,
    # target UUIDs/URLs, tokens or user instruction text are sent to the model.
    if set(value)=={'closed'} and type(value['closed']) is bool:return value
    if set(value)=={'state'} and value['state'] in ('open','closed'):return value
    if set(value)=={'rls'} and type(value['rls']) is bool:return value
    if set(value)=={'people'} and isinstance(value['people'],list):return {'people':['allowed-owner'] if value['people'] else []}
    if set(value)=={'owner'} and (value['owner'] is None or isinstance(value['owner'],str)):return {'owner':None if value['owner'] is None else 'allowed-owner'}
    raise DomainError('llm_metadata_unsupported')

class AnthropicHTTP:
    def __init__(self,config,client_factory=None):
        config.validate();self.config=config
        self.client_factory=client_factory or (lambda:httpx.Client(timeout=httpx.Timeout(20,connect=3),follow_redirects=False))
    def select(self,payload):
        body={'model':self.config.model,'max_tokens':2048,
            'system':'Select only the requested known metadata issue aliases. Preserve each canonical after value. No dependencies, SQL, paths, tools, targets or additional fields. Return exactly the forced select_metadata_plan tool.',
            'messages':[{'role':'user','content':encode(payload)}],
            'tools':[{'name':'select_metadata_plan','description':'Select and sequence independently reversible allowlisted metadata changes.','input_schema':Proposal.model_json_schema()}],
            'tool_choice':{'type':'tool','name':'select_metadata_plan'}}
        try:
            with self.client_factory() as client:
                r=client.post(self.config.base_url+'/v1/messages',json=body,headers={'x-api-key':self.config.key,'anthropic-version':'2023-06-01','Content-Type':'application/json'},timeout=20,follow_redirects=False)
        except httpx.TimeoutException:raise DomainError('llm_timeout',503) from None
        except httpx.HTTPError:raise DomainError('llm_transport_error',503) from None
        if r.status_code in (401,403):raise DomainError('llm_auth_unavailable',503)
        if r.status_code==429:raise DomainError('llm_rate_limited',503)
        if not 200<=r.status_code<300 or len(r.content)>200_000:raise DomainError('llm_response_invalid',503)
        try:
            data=r.json();content=data['content']
            if not isinstance(content,list) or len(content)!=1 or content[0]['type']!='tool_use' or content[0]['name']!='select_metadata_plan':raise ValueError()
            return Proposal.model_validate(content[0]['input'])
        except (ValueError,KeyError,TypeError,ValidationError):raise DomainError('llm_response_invalid',503) from None

class ConstrainedPlanner:
    def __init__(self,canonical,mode,config=None,client_factory=None):
        self.canonical=canonical;self.mode=mode;self.config=config;self.client_factory=client_factory
    def plan(self,context,prompt):
        canonical=self.canonical.plan(deepcopy(context),'diagnose')
        requested=requested_ids(prompt,canonical)
        if self.mode=='rule':return [deepcopy(i) for i in canonical if i['id'] in requested]
        if self.mode!='anthropic':raise DomainError('planner_mode_unsupported',503)
        config=self.config or PlanningConfig.from_env()
        aliases={f'issue_{n+1}':i for n,i in enumerate(canonical)}
        metadata=[]
        for alias,item in aliases.items():
            metadata.append({'issue_id':alias,'action':'REMEDIATE','before':masked(item['before']),'after':masked(item['after'])})
        allowed={alias for alias,i in aliases.items() if i['id'] in requested}
        proposal=AnthropicHTTP(config,self.client_factory).select({'intent':'remediate_requested_metadata','requested_issue_ids':sorted(allowed),'issues':metadata})
        seen=set();result=[]
        for selected in proposal.items:
            alias=selected.issue_id
            if alias not in allowed or alias in seen or selected.depends_on:raise DomainError('llm_selection_invalid')
            item=aliases[alias]
            if encode(selected.after)!=encode(masked(item['after'])):raise DomainError('llm_change_invalid')
            seen.add(alias);result.append(deepcopy(item))
        if seen!=allowed:raise DomainError('llm_scope_mismatch')
        return result

def configured_planner(canonical,mode,config=None,client_factory=None):
    if mode not in ('rule','anthropic'):raise DomainError('planner_mode_unsupported',503)
    return ConstrainedPlanner(canonical,mode,config,client_factory)
