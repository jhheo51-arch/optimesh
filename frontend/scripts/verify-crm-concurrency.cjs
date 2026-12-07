// Run with Node from frontend. Uses a fresh local demo DB and two installed browsers.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { mkdtempSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const backend = path.resolve(__dirname, '../../backend');
const folder = mkdtempSync(path.join(os.tmpdir(), 'optimesh-issue-'));
const port = 8179;
const origin = 'http://127.0.0.1:' + port;
const url = origin + '/demo/crm/';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const snapshot = async () => (await fetch(url+'api')).json();
const undo = (p, key) => p.getByRole('button', {name:key+' 미지정으로 되돌리기'});
const confirm = p => p.locator('#confirm').click();
async function review(p,key,owner) {
  await p.getByLabel(key+' 새 담당자').selectOption(owner);
  await p.getByLabel(key+' 승인 검토에 포함').check();
  await p.locator('#review').click();
}
async function delayPost(p,pattern,click) {
  let notify, release;
  const captured = new Promise(resolve => notify=resolve);
  const gate = new Promise(resolve => release=resolve);
  await p.route(pattern, async route => {notify();await gate;await route.continue();}, {times:1});
  await click();
  await captured;
  return async () => {
    const response=p.waitForResponse(r=>r.request().method()==='POST');
    release();
    return (await response).status();
  };
}
async function run() {
  const py=process.env.PYTHON || path.join(backend, '.venv', process.platform==='win32'?'Scripts/python.exe':'bin/python');
  const server=spawn(py,['-c', "from pathlib import Path; import sys, uvicorn; from fastapi import FastAPI; from app.crm_demo import mount_crm_demo; a=FastAPI(); mount_crm_demo(a,Path(sys.argv[1]),int(sys.argv[2])); uvicorn.run(a,host='127.0.0.1',port=int(sys.argv[2]),access_log=False)",folder,String(port)],{cwd:backend,windowsHide:true,stdio:'inherit'});
  const browsers=[];
  try {
    for(let i=0;i<100;i++){if(server.exitCode!==null)throw Error('시험 서버 시작 실패');try{await snapshot();break;}catch{await sleep(300);}}
    assert.equal((await snapshot()).revision,0);
    for(const channel of ['msedge','chrome']) {console.log('Starting',channel);browsers.push(await chromium.launch({channel,timeout:40000}));}
    const [a,b]=await Promise.all(browsers.map(async browser=>{const p=await browser.newPage();p.setDefaultTimeout(12000);p.on('pageerror',console.error);await p.goto(url,{waitUntil:'domcontentloaded'});return p;}));
    await Promise.all([review(a,'CRM-101','운영자 A'),review(b,'CRM-105','운영자 B')]);
    await confirm(a);
    await b.waitForFunction(()=>document.querySelector('#receipts button')!==null);
    assert.ok(await b.locator('#approval').evaluate(d=>d.open));
    const second=b.waitForResponse(r=>r.request().method()==='POST');
    await confirm(b);assert.equal((await second).status(),200);await undo(a,'CRM-105').waitFor();
    assert.equal((await snapshot()).records.length,2);
    console.log('PASS independent approvals with original dialog and selection');
    await undo(a,'CRM-101').click();
    await Promise.all([review(a,'CRM-101','운영자 B'),review(b,'CRM-101','운영자 A')]);
    const lateApprove=await delayPost(b,'**/api/approve',()=>confirm(b));
    await confirm(a);await undo(a,'CRM-101').waitFor();
    const won=await snapshot();assert.equal(await lateApprove(),409);assert.deepEqual(await snapshot(),won);
    await b.locator('#storage-status').filter({hasText:'현재 담당자: 운영자 B'}).waitFor();
    console.log('PASS stale approval, no extra history');
    const lateUndo=await delayPost(b,'**/api/*/restore',()=>undo(b,'CRM-101').click());
    await undo(a,'CRM-101').click();await review(a,'CRM-101','운영자 C');await confirm(a);await undo(a,'CRM-101').waitFor();
    const newest=await snapshot();assert.equal(await lateUndo(),409);assert.deepEqual(await snapshot(),newest);
    await b.locator('#storage-status').filter({hasText:'현재 담당자: 운영자 C'}).waitFor();
    for(const p of [a,b]) for(const [key,owner] of [['CRM-101','운영자 C'],['CRM-105','운영자 B']])
      assert.ok((await p.locator('#all li').filter({hasText:key}).textContent()).includes('담당자 '+owner));
    console.log('PASS stale restore, both screens agree');
    for(const key of ['CRM-105','CRM-101']){await undo(a,key).click();await undo(a,key).waitFor({state:'detached'});}
    const restored=await snapshot();
    const result=await fetch(url+'api/approve',{method:'POST',headers:{origin,'Content-Type':'application/json'},body:JSON.stringify({selected:[{key:'CRM-105',after:'운영자 A',issueRevision:restored.issueRevisions['CRM-105']},{key:'CRM-101',after:'운영자 A',issueRevision:0}]})});
    assert.equal(result.status,409);assert.deepEqual(await snapshot(),restored);
    console.log('PASS atomic batch rejection after restore');
    await review(a,'CRM-101','운영자 A');await confirm(a);await undo(a,'CRM-101').waitFor();
    // The same issue had an older restore button before its latest approval.
    const latestHistory = await a.locator('#receipts').innerText();
    await b.waitForFunction(history => document.getElementById('receipts').innerText === history, latestHistory);
    const independentRestore=await delayPost(b,'**/api/*/restore',()=>undo(b,'CRM-101').click());
    await review(a,'CRM-105','운영자 C');await confirm(a);await undo(a,'CRM-105').waitFor();
    assert.equal(await independentRestore(),200);
    await a.getByLabel('CRM-101 새 담당자').waitFor();
    await b.reload();await undo(b,'CRM-105').waitFor();
    assert.equal(await b.locator('#findings article').count(),1);
    assert.match(await b.locator('#findings h3').innerText(),/CRM-101/);
    assert.equal(await b.locator('#receipts li').count(),(await snapshot()).records.length);
    console.log('PASS independent restore across another approval and history after reload');
  } finally {await Promise.all(browsers.map(b=>b.close()));server.kill();}
}
run().catch(error=>{console.error(error);process.exitCode=1;});
