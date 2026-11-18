// Browser-only illustrative state. No fetch, credentials, storage or external writes.
import type {PlanData,SessionView} from './contracts';
type Provider='github'|'supabase'|'notion';
const same=(a:unknown,b:unknown)=>JSON.stringify(a)===JSON.stringify(b);
export class BrowserSandbox {
 readonly workspace=crypto.randomUUID();
 private session:SessionView|null={user:crypto.randomUUID(),role:'ADMIN',mode:'local',workspaces:[this.workspace],expires:Date.now()+3600000};
 private plans=new Map<string,PlanData>();
 private rows=[
  {id:'pr-1',provider:'github' as Provider,severity:'Medium' as const,kind:'GitHub stale PR',value:{closed:false} as Record<string,unknown>,desired:{closed:true} as Record<string,unknown>},
  {id:'pr-2',provider:'github' as Provider,severity:'Medium' as const,kind:'GitHub stale PR',value:{closed:false},desired:{closed:true}},
  {id:'table-1',provider:'supabase' as Provider,severity:'Critical' as const,kind:'Supabase table without RLS',value:{rls:false},desired:{rls:true}},
  {id:'table-2',provider:'supabase' as Provider,severity:'Critical' as const,kind:'Supabase table without RLS',value:{rls:false},desired:{rls:true}},
  {id:'page-1',provider:'notion' as Provider,severity:'Medium' as const,kind:'Notion page without owner',value:{owner:null},desired:{owner:'sandbox-owner'}},
 ];
 private fail(code:string):never{throw new Error('모의 데모: '+code);}
 private allowed(provider:Provider){return this.session?.role==='ADMIN'||this.session?.role==='PM'&&provider==='notion'||this.session?.role==='DEV'&&provider!=='notion';}
 async request(path:string,input?:unknown,method='POST'):Promise<any>{
  const b=(input||{}) as Record<string,any>;
  if(this.session&&this.session.expires<=Date.now())this.session=null;
  if(path==='/api/session'){
   if(method==='GET')return {configured:true,mode:'local',session:structuredClone(this.session),connections:[]};
   if(method==='DELETE'){this.session=null;return {ok:true};}
   if(method==='PATCH'&&!['PM','DEV','ADMIN'].includes(b.role))this.fail('역할을 확인하세요.');
   this.session={user:this.session?.user||crypto.randomUUID(),role:method==='PATCH'?b.role:'ADMIN',mode:'local',workspaces:[this.workspace],expires:Date.now()+3600000};return {session:structuredClone(this.session)};
  }
  if(!this.session)this.fail('Sandbox를 켜세요.');
  if(path==='/api/business/scan'||path==='/api/business/plan'){
   if(b.workspace_id!==this.workspace)this.fail('이 데모의 워크스페이스만 지원합니다.');
   const rows=this.rows.filter(r=>!same(r.value,r.desired));
   const items=rows.map(r=>({id:r.id,target_resource:r.id,action_type:'REMEDIATE',before:structuredClone(r.value),after:structuredClone(r.desired),resource_ref:{workspace_id:this.workspace,saas_type:r.provider,id:r.id}}));
   if(path.endsWith('/scan')){const score=100-rows.reduce((sum,r)=>sum+(r.severity==='Critical'?15:5),0);return {workspace_id:this.workspace,health_score:score,raw_health_score:score,collected_at:new Date().toISOString(),issues:items.map((item,i)=>({...item,severity:rows[i].severity,kind:rows[i].kind}))};}
   const prompt=String(b.user_prompt||'').trim();let selected=items;
   if(/^fix ids:/i.test(prompt)){const ids=prompt.replace(/^fix ids:/i,'').split(',').map(x=>x.trim());if(ids.some(id=>!items.some(i=>i.id===id)))this.fail('현재 이슈 ID를 확인하세요.');selected=items.filter(i=>ids.includes(i.id));}
   else if(!['전체 문제 해결','전체 수정','fix all','diagnose'].includes(prompt))this.fail('전체 문제 해결 또는 fix ids: 명령을 사용하세요.');
   const plan:PlanData={plan_id:crypto.randomUUID(),workspace_id:this.workspace,status:'PENDING',plan:selected,approved_item_ids:[],execution_results:[],rollback_results:[],errors:[],audit:[]};this.plans.set(plan.plan_id,plan);return structuredClone(plan);
  }
  const plan=this.plans.get(b.plan_id);if(!plan)this.fail('계획을 찾을 수 없습니다.');
  const rollback=path==='/api/business/rollback';if(!rollback&&path!=='/api/business/approve')this.fail('지원하지 않는 작업입니다.');
  if(rollback&&plan.status==='ROLLED_BACK')return structuredClone(plan);
  if(rollback&&plan.status!=='EXECUTED'||!rollback&&plan.status!=='PENDING')this.fail('이미 처리했거나 실행 전인 계획입니다.');
  const ids:string[]=rollback?plan.approved_item_ids:b.approved_item_ids;
  if(!Array.isArray(ids)||!ids.length||new Set(ids).size!==ids.length||ids.some(id=>!plan.plan.some(i=>i.id===id)))this.fail('승인할 항목을 선택하세요.');
  const selected=plan.plan.filter(item=>ids.includes(item.id));
  for(const item of selected){const row=this.rows.find(r=>r.id===item.id)!;if(!this.allowed(row.provider))this.fail('현재 역할의 승인 범위를 벗어났습니다.');if(!same(row.value,rollback?item.after:item.before))this.fail('현재 값과 계획이 충돌합니다.');}
  const receipts=selected.map(item=>{const row=this.rows.find(r=>r.id===item.id)!;row.value=structuredClone(rollback?item.before:item.after);plan.audit.push({id:crypto.randomUUID(),plan_id:plan.plan_id,actor_id:this.session!.user,actor_role:this.session!.role,action_type:rollback?'ROLLBACK':item.action_type,target_resource:item.target_resource,executed_at:new Date().toISOString(),result_status:'SUCCESS'});return {item_id:item.id,target_resource:item.target_resource,attempted:true,write_ok:true,verified:true,actual:structuredClone(row.value),unknown:false};});
  if(rollback){plan.rollback_results=receipts;plan.status='ROLLED_BACK';}else{plan.execution_results=receipts;plan.approved_item_ids=ids;plan.status='EXECUTED';}return structuredClone(plan);
 }
}
