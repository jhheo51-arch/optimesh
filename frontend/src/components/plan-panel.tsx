"use client";
import {Button} from '@/components/ui/button';import {Checkbox} from '@/components/ui/checkbox';import {Badge} from '@/components/ui/badge';import {Card} from '@/components/ui/card';import type {PlanData} from '@/lib/contracts';
export function Json({value}:{value:unknown}){return <pre tabIndex={0}>{JSON.stringify(value,null,2)}</pre>;}
type Props={plan:PlanData;selected:string[];busy:boolean;blocked:boolean;onSelect:(id:string,checked:boolean)=>void;onAll:()=>void;onClear:()=>void;onApprove:()=>void;onRollback:()=>void};
export function PlanPanel({plan,selected,busy,blocked,onSelect,onAll,onClear,onApprove,onRollback}:Props){const pending=plan.status==='PENDING';return <div className="plan-content">
 <div className="row"><Badge variant="outline">{plan.status}</Badge><span className="muted">{pending?'승인 전: 변경 없음':plan.status==='EXECUTED'?'실행 검증 완료':plan.status==='ROLLED_BACK'?'복구 검증 완료':'실행 완료로 확인되지 않음'}</span></div>
 <p className="mono muted">계획 ID · {plan.plan_id}</p>
 {blocked&&<p className="warning">결과 미확정 또는 충돌. 자동 재시도하지 않습니다. 계획 ID로 운영자 확인이 필요합니다. 현재 GET 상태 조회 API는 없습니다.</p>}
 {!plan.plan.length&&<p className="empty">변경할 항목이 없습니다. 자동 실행은 수행하지 않습니다.</p>}
 <div className="row"><Button variant="outline" disabled={busy||!pending||!plan.plan.length||blocked} onClick={onAll}>전체 선택</Button><Button variant="ghost" disabled={busy||!selected.length} onClick={onClear}>선택 해제</Button><span aria-live="polite" data-testid="selection-count">{selected.length} / {plan.plan.length}개 선택</span></div>
 {plan.plan.map((item,index)=><Card key={item.id} className="diff-card"><div className="row"><Checkbox id={'item-'+index} aria-label={item.id+' 선택'} checked={selected.includes(item.id)} disabled={busy||!pending||blocked} onCheckedChange={c=>onSelect(item.id,c===true)}/><label htmlFor={'item-'+index}>{item.target_resource}</label><Badge variant="secondary">{item.resource_ref.saas_type}</Badge><span className="mono muted">{item.action_type}</span></div><div className="diff"><div><h4>Before <span>현재 값</span></h4><Json value={item.before}/></div><div><h4>After <span>제안 값</span></h4><Json value={item.after}/></div></div></Card>)}
 <div className="row"><Button disabled={busy||!pending||!selected.length||blocked} onClick={onApprove}>선택 항목 승인</Button><Button variant="outline" disabled={busy||pending||plan.status==='ROLLED_BACK'||blocked} onClick={onRollback}>롤백 검토</Button></div>
 {!!plan.audit.length&&<a href="#audit" className="muted">감사 {plan.audit.length}건 · {[...new Set(plan.audit.map(a=>a.result_status))].join(" / ")} · 기록 보기</a>}
 {!!plan.errors.length&&<div role="alert" className="warning"><h4>서버 오류 이력 · {plan.errors.length}</h4>{plan.errors.map((e,i)=><p key={i}><strong>{e.code}</strong> · {e.message} {e.item_id}</p>)}</div>}
 {!!(plan.execution_results.length+plan.rollback_results.length)&&<div><h4>실행 / 복구 영수증</h4>{[...plan.execution_results,...plan.rollback_results].map((r,i)=><details key={i} open><summary>{r.item_id} · {r.unknown?'UNKNOWN · 결과 미확정':r.verified?'검증됨':'검증 실패'}</summary><Json value={r}/></details>)}</div>}
 </div>;}
