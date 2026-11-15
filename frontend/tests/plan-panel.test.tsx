import React from 'react';import {test} from 'node:test';import assert from 'node:assert/strict';import {renderToStaticMarkup} from 'react-dom/server';import {PlanPanel} from '../src/components/plan-panel';
const plan:any={plan_id:'p',workspace_id:'w',status:'PENDING',plan:[{id:'i',target_resource:'github:branch',action_type:'REMEDIATE',before:{protected:false},after:{protected:true},resource_ref:{saas_type:'github'}}],approved_item_ids:[],execution_results:[],rollback_results:[],errors:[],audit:[]};
test('pending plan renders original before/after, unchecked selection and disabled empty approval',()=>{
 const html=renderToStaticMarkup(<PlanPanel plan={plan} selected={[]} busy={false} onSelect={()=>{}} onAll={()=>{}} onClear={()=>{}} onApprove={()=>{}} onRollback={()=>{}} blocked={false}/>);
 assert.match(html,/승인 전: 변경 없음/);assert.match(html,/Before/);assert.match(html,/After/);assert.match(html,/data-state="unchecked"/);assert.match(html,/disabled/);assert.ok(!html.includes('data-state="checked"'));
});
test('HTTP200 APPROVED plus errors stays explicit partial failure with receipts and audit',()=>{
 const html=renderToStaticMarkup(<PlanPanel plan={{...plan,status:'APPROVED',errors:[{code:'write_failed',message:'actual failure'}],execution_results:[{item_id:'i',unknown:true,verified:false}],audit:[{id:'a',result_status:'ERROR'}]}} selected={[]} busy={false} onSelect={()=>{}} onAll={()=>{}} onClear={()=>{}} onApprove={()=>{}} onRollback={()=>{}} blocked={false}/>);
 assert.match(html,/APPROVED/);assert.match(html,/write_failed/);assert.match(html,/actual failure/);assert.match(html,/UNKNOWN/);assert.match(html,/ERROR/);
});
