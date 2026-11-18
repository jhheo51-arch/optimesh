"use client";
import {Button} from '@/components/ui/button';
import {Checkbox} from '@/components/ui/checkbox';
import {Badge} from '@/components/ui/badge';
import {Card} from '@/components/ui/card';
import type {PlanData,ScanData,SessionView} from '@/lib/contracts';
import {canSelect,eligibleIds,riskFor,rollbackReviewAllowed} from '@/lib/review';
export function Json({value}:{value:unknown}){return <pre tabIndex={0}>{JSON.stringify(value,null,2)}</pre>;}
export const providerNames={github:'GitHub',supabase:'Supabase',notion:'Notion'};
type Props={plan:PlanData;simulation?:boolean;selected:string[];busy:boolean;blocked:boolean;role?:SessionView['role'];scan?:ScanData|null;dismissed?:boolean;onSelect:(id:string,checked:boolean)=>void;onAll:()=>void;onClear:()=>void;onApprove:()=>void;onRollback:()=>void;onReject?:()=>void};
export function ExecutionPlanCard({plan,simulation=false,selected,busy,blocked,role='ADMIN',scan=null,dismissed=false,onSelect,onAll,onClear,onApprove,onRollback,onReject}:Props){
 const pending=plan.status==='PENDING',eligible=eligibleIds(plan.plan,role,scan);
 const frozen=busy||!pending||blocked||dismissed;
 const validSelection=selected.length>0&&selected.every(id=>eligible.includes(id));
 const recovery=rollbackReviewAllowed(plan,role);
 const restored=plan.status==='ROLLED_BACK'&&plan.rollback_results.length>0&&plan.rollback_results.every(r=>r.verified&&r.write_ok&&!r.unknown&&!r.error);
 const verified=plan.status==='EXECUTED'&&plan.execution_results.length>0&&plan.execution_results.every(r=>r.verified&&r.write_ok&&!r.unknown&&!r.error);
 return <div className="plan-content" data-testid="execution-plan-card">
  {simulation&&<p className="review-dismissed">브라우저 모의 계획과 영수증입니다. 아래 검증과 감사는 실제 서버 또는 SaaS의 기록이 아닙니다.</p>}
  <div className="row"><Badge variant="outline">{plan.status}</Badge><span className="muted">{pending?'승인 전: 변경 없음':verified?'실행 검증 완료':restored?'복구 검증 완료':'실행 완료로 확인되지 않음'}</span></div>
  {recovery&&!verified&&<p className="warning">부분 실행: 전체 성공이 아닙니다. 확인된 변경에 한해 수동 복구를 검토할 수 있습니다. 실패·감사 이력은 보존됩니다.</p>}
  <p className="mono muted">계획 ID · {plan.plan_id}</p>
  {dismissed&&<p className="review-dismissed" role="status">{simulation?'모의 검토를 거절했습니다. 모의 계획은 PENDING 유지':'이 화면에서 검토 거절 — 서버 계획은 PENDING 유지'}<br/><small>{simulation?'새 계획을 생성해 다시 검토하세요.':'이 검토는 실행할 수 없습니다. 서버 상태·감사에는 변경이 없습니다. 다시 검토하려면 새 계획을 생성하세요.'}</small></p>}
  {blocked&&<p className="warning">결과 미확정 또는 충돌. 자동 재시도하지 않습니다. 계획 ID로 운영자 확인이 필요합니다. 현재 GET 상태 조회 API는 없습니다.</p>}
  {!plan.plan.length&&<p className="empty">변경할 항목이 없습니다. 자동 실행은 수행하지 않습니다.</p>}
  <div className="row selection-bar"><Button variant="outline" disabled={frozen||!eligible.length} onClick={onAll}>전체 선택 · 허용 항목 {eligible.length}개</Button><Button variant="ghost" disabled={busy||!selected.length} onClick={onClear}>선택 해제</Button><span aria-live="polite" data-testid="selection-count">{selected.length} / {plan.plan.length}개 선택</span></div>
  {plan.plan.map((item,index)=>{const risk=riskFor(item,scan),allowed=canSelect(item,role,scan);return <Card key={item.id} className="diff-card" data-testid={'diff-'+item.id}>
   <div className="row"><Checkbox id={'item-'+index} aria-label={item.id+' 선택'} checked={selected.includes(item.id)&&allowed&&!dismissed} disabled={frozen||!allowed} onCheckedChange={checked=>{if(!frozen&&allowed)onSelect(item.id,checked===true);}}/>
    <label htmlFor={'item-'+index}>{item.target_resource}</label><Badge variant="secondary">{providerNames[item.resource_ref.saas_type]||'알 수 없는 소스'}</Badge><Badge variant="outline" className={'risk-'+risk.level.toLowerCase()}>{risk.level}</Badge>
   </div>
   <small>{simulation?risk.reason.replace('서버','모의'):risk.reason}{!allowed?' · 현재 역할에서 선택 불가':''}</small>
   <div className="diff"><div className="before"><h4>Before <span>현재 값</span></h4><Json value={item.before}/></div><div className="after"><h4>After <span>제안 값</span></h4><Json value={item.after}/></div></div>
  </Card>;})}
  <div className="row execution-actions"><Button disabled={frozen||!validSelection} onClick={()=>{if(!frozen&&validSelection)onApprove();}}>Approve &amp; Execute ({selected.length})</Button>
   {pending&&<Button variant="outline" disabled={busy||dismissed||blocked} onClick={onReject}>Reject · 화면 내 검토 거절</Button>}
   <Button variant="outline" disabled={busy||blocked||dismissed||!recovery} onClick={()=>{if(!busy&&!blocked&&!dismissed&&recovery)onRollback();}}>1-Click Rollback · 롤백 검토</Button>
  </div>
  {!!plan.audit.length&&<a href="#audit" className="muted">감사 {plan.audit.length}건 · {[...new Set(plan.audit.map(a=>a.result_status))].join(' / ')} · 기록 보기</a>}
  {!!plan.errors.length&&<div role="alert" className="warning"><h4>서버 오류 이력 · {plan.errors.length}</h4>{plan.errors.map((e,i)=><p key={i}><strong>{e.code}</strong> · {e.message} {e.item_id}</p>)}</div>}
  {!!(plan.execution_results.length+plan.rollback_results.length)&&<div><h4>실행 / 복구 영수증</h4>{[...plan.execution_results,...plan.rollback_results].map((r,i)=><details key={i}><summary>{r.item_id} · {r.unknown?'UNKNOWN · 결과 미확정':r.verified?'검증됨':'검증 실패'} · attempted {String(r.attempted)}</summary><Json value={r}/></details>)}</div>}
 </div>;
}
export const PlanPanel=ExecutionPlanCard;
