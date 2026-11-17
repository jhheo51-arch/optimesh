import type {PlanData,ScanData,SessionView} from './contracts';
type Item=PlanData['plan'][number];
export function sameValue(a:unknown,b:unknown):boolean {if(a===b)return true;if(!a||!b||typeof a!=='object'||typeof b!=='object')return false;const ak=Object.keys(a).sort(),bk=Object.keys(b).sort();return ak.length===bk.length&&ak.every((k,i)=>k===bk[i]&&sameValue((a as Record<string,unknown>)[k],(b as Record<string,unknown>)[k]));}
export function riskFor(item:Item,scan:ScanData|null):{level:'HIGH'|'MEDIUM'|'LOW';known:boolean;reason:string}{
 const unknown={level:'HIGH' as const,known:false,reason:'알 수 없는 변경 또는 일치하는 진단 근거 없음 · 선택 차단'};
 const ref=item.resource_ref;if(!ref||item.action_type!=='REMEDIATE'||scan&&scan.workspace_id!==ref.workspace_id)return unknown;
 const provider=ref.saas_type;
 const canonical=provider==='supabase'?sameValue(item.before,{rls:false})&&sameValue(item.after,{rls:true}):provider==='github'?sameValue(item.before,{closed:false})&&sameValue(item.after,{closed:true}):provider==='notion'?sameValue(item.before,{owner:null})&&typeof item.after?.owner==='string'&&!!item.after.owner.trim()&&Object.keys(item.after).length===1:false;
 if(!canonical)return unknown;
 if(provider==='supabase')return {level:'HIGH',known:true,reason:'RLS 설정 변경은 항상 HIGH'};
 const evidence=scan?.issues.find(i=>i.id===item.id&&i.target_resource===item.target_resource&&i.action_type===item.action_type&&sameValue(i.resource_ref,ref)&&sameValue(i.before,item.before)&&sameValue(i.after,item.after));
 if(!evidence)return unknown;
 return {level:evidence.severity==='Critical'?'HIGH':evidence.severity==='Medium'?'MEDIUM':'LOW',known:true,reason:'동일 자원·원본 Diff의 서버 진단 severity 기준'};
}
const scopes={PM:['notion'],DEV:['github','supabase'],ADMIN:['github','supabase','notion']};
export function canSelect(item:Item,role:SessionView['role'],scan:ScanData|null){const risk=riskFor(item,scan);return risk.known&&scopes[role]?.includes(item.resource_ref.saas_type)&&!(role==='PM'&&risk.level==='HIGH');}
export function eligibleIds(items:Item[],role:SessionView['role'],scan:ScanData|null){return items.filter(i=>canSelect(i,role,scan)).map(i=>i.id);}

export type Review={epoch:number;context:string;workspace:string;scan:ScanData|null;planEvidence:ScanData|null;approvalEvidence?:ScanData|null;plan:PlanData|null;selected:string[];dismissed:boolean;observed:Record<string,Observed>;audit:PlanData['audit']};
export type Observed={id:string;provider:string;value:Record<string,unknown>;source:string;at:string|null;outcome?:string};
export function initialReview(workspace='',epoch=0,context=''):Review{return {epoch,context,workspace,scan:null,planEvidence:null,plan:null,selected:[],dismissed:false,observed:{},audit:[]};}
type Action={type:'approval';epoch:number;planId:string;role:SessionView['role']}|{type:'context';epoch:number;workspace:string;context:string}|{type:'scan';epoch:number;value:ScanData}|{type:'plan'|'result';epoch:number;value:PlanData}|{type:'select';epoch:number;id:string;checked:boolean;role:SessionView['role']}|{type:'all';epoch:number;role:SessionView['role']}|{type:'clear'|'reject';epoch:number};
function matchingApprovalEvidence(plan:PlanData,scan:ScanData|null):ScanData|null {
 if(!scan||scan.workspace_id!==plan.workspace_id)return null;
 const issues=scan.issues.filter(issue=>plan.plan.some(item=>item.id===issue.id&&item.target_resource===issue.target_resource&&item.action_type===issue.action_type&&sameValue(item.resource_ref,issue.resource_ref)&&sameValue(item.before,issue.before)&&sameValue(item.after,issue.after)));
 return issues.length?structuredClone({...scan,issues}):null;
}
export function reviewReducer(state:Review,a:Action):Review{
 if(a.type==='context')return a.epoch>state.epoch?initialReview(a.workspace,a.epoch,a.context):state;
 if(a.epoch!==state.epoch)return state;
 if(a.type==='approval'){
  if(!state.plan||state.plan.plan_id!==a.planId||state.plan.status!=='PENDING'||state.dismissed||state.approvalEvidence!==undefined||!state.selected.length||!state.selected.every(id=>eligibleIds(state.plan!.plan,a.role,state.scan).includes(id)))return state;
  return {...state,approvalEvidence:matchingApprovalEvidence(state.plan,state.scan)};
 }
 if(a.type==='scan'){
  if(a.value.workspace_id!==state.workspace)return state;const observed={...state.observed};
  for(const i of a.value.issues)observed[i.id]={id:i.id,provider:i.resource_ref.saas_type,value:i.before,source:'scan · 관찰된 이슈',at:a.value.collected_at};
  return {...state,scan:a.value,observed};
 }
 if(a.type==='plan'||a.type==='result'){
  if(a.value.workspace_id!==state.workspace||a.type==='result'&&a.value.plan_id!==state.plan?.plan_id)return state;
  const audit=[...new Map([...state.audit,...a.value.audit].map(v=>[v.id,v])).values()].sort((x,y)=>x.executed_at.localeCompare(y.executed_at));
  const observed={...state.observed};
  if(a.type==='result')for(const [operation,kind,receipts] of [['execute','실행 검증',a.value.execution_results],['rollback','복구 검증',a.value.rollback_results]] as const){
   for(const r of receipts||[]){const item=a.value.plan.find(i=>i.id===r.item_id&&i.target_resource===r.target_resource);if(!item)continue;
    if(r.verified&&r.write_ok&&!r.unknown&&!r.error&&r.actual){
     const previous=operation==='execute'?state.plan?.execution_results:state.plan?.rollback_results;
     // A repeated historical receipt is not a new observation; never replay execution over restoration.
     if(previous?.some(prior=>sameValue(prior,r))||operation==='execute'&&state.plan?.rollback_results.some(prior=>prior.item_id===r.item_id&&prior.verified&&!prior.unknown))continue;
     const matching=a.value.audit.filter(v=>v.plan_id===a.value.plan_id&&v.target_resource===r.target_resource&&v.action_type===(operation==='rollback'?'ROLLBACK':item.action_type)&&v.result_status==='SUCCESS');
     observed[item.id]={id:item.id,provider:item.resource_ref.saas_type,value:r.actual,source:kind,at:matching.length===1?matching[0].executed_at:null};
    }else if(observed[item.id])observed[item.id]={...observed[item.id],outcome:r.unknown?'UNKNOWN':r.error||'검증 실패'};
   }
  }
  const firstApproval=a.type==='result'&&state.plan?.status==='PENDING'&&a.value.approved_item_ids.length>0;
  const evidence=firstApproval?(state.approvalEvidence!==undefined?state.approvalEvidence:matchingApprovalEvidence(state.plan!,state.scan)):state.planEvidence;
  return {...state,plan:a.value,planEvidence:a.type==='plan'?state.scan:evidence,approvalEvidence:a.type==='plan'?undefined:state.approvalEvidence,selected:[],dismissed:false,observed,audit};
 }
 if(a.type==='clear')return {...state,selected:[]};
 if(!state.plan||state.plan.status!=='PENDING'||state.dismissed)return state;
 if(a.type==='reject')return {...state,dismissed:true,selected:[]};
 if(a.type==='all')return {...state,selected:eligibleIds(state.plan.plan,a.role,state.scan)};
 if(a.type==='select'){
  const item=state.plan.plan.find(i=>i.id===a.id);if(!item||a.checked&&!canSelect(item,a.role,state.scan))return state;
  return {...state,selected:a.checked?[...new Set([...state.selected,a.id])]:state.selected.filter(id=>id!==a.id)};
 }
 return state;
}

// Review eligibility is separate from full-execution success. Only confirmed outcomes qualify.
export function rollbackReviewAllowed(plan:PlanData,role:SessionView['role']):boolean {
 if(!['EXECUTED','APPROVED'].includes(plan.status)||plan.rollback_results.length||plan.audit.some(a=>a.action_type==='ROLLBACK'||a.result_status==='UNKNOWN'))return false;
 if(plan.errors.some(e=>e.code!=='write_failed'))return false;
 const ids=plan.approved_item_ids,receipts=plan.execution_results;
 if(!ids.length||new Set(ids).size!==ids.length||receipts.length!==ids.length||new Set(receipts.map(r=>r.item_id)).size!==ids.length)return false;
 let written=0;
 for(const r of receipts){
  const item=plan.plan.find(i=>i.id===r.item_id&&i.target_resource===r.target_resource);
  if(!item||!ids.includes(r.item_id)||item.resource_ref.workspace_id!==plan.workspace_id||!r.attempted||r.unknown)return false;
  if(r.verified&&r.write_ok&&!r.error&&r.actual&&sameValue(r.actual,item.after)){
   if(!scopes[role]?.includes(item.resource_ref.saas_type))return false;written++;
  }else if(!(r.write_ok===false&&r.verified===false&&r.error==='write_failed'&&r.actual&&sameValue(r.actual,item.before)))return false;
 }
 return written>0;
}
