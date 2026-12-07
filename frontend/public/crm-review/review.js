'use strict';

// Synthetic Jira issue fields. An absent assignee field means it could not be read.
const policy = {
  project: 'CRM', category: 'indeterminate',
  source: 'CRM 운영 / 캠페인 운영 정책 / 제2조 담당자 지정 (가상 문서 v1)',
  sentence: 'CRM 프로젝트의 진행 중인 캠페인 업무에는 실행을 책임질 담당자 한 명을 지정한다.'
};
const issues = [
  {key:'CRM-101', title:'휴면 고객 재방문 이메일 발송 준비', category:'indeterminate', status:'진행 중', assignee:null},
  {key:'CRM-102', title:'첫 구매 고객 쿠폰 대상 검토', category:'indeterminate', status:'검토 중', assignee:'운영자 A'},
  {key:'CRM-103', title:'VIP 프리뷰 초대 문구 초안', category:'new', status:'시작 전', assignee:null},
  {key:'CRM-104', title:'웰컴 캠페인 결과 정리', category:'done', status:'완료', assignee:null},
  {key:'CRM-105', title:'재입고 알림 수신 대상 검수', category:'indeterminate', status:'검수 중', assignee:null},
  {key:'CRM-106', title:'시승 예약 리마인드 일정 확인', category:'indeterminate', status:'진행 중'}
];

function diagnose(issue, rule) {
  if (issue.key.split('-')[0] !== rule.project) return ['범위 밖', '지정된 프로젝트에 속하지 않습니다.'];
  if (!['new','indeterminate','done'].includes(issue.category)) return ['조회 필요', '상태 범주를 확인할 수 없습니다.'];
  if (issue.category !== rule.category) return ['적용 제외', '진행 중 상태 범주에 해당하지 않습니다.'];
  if (issue.assignee === null) return ['담당자 확인', '진행 중인 업무에 지정된 담당자가 없어 실행 책임자를 확인해야 합니다.'];
  if (typeof issue.assignee !== 'string' || !issue.assignee.trim()) return ['조회 필요', '담당자 필드를 읽을 수 없어 지정 여부를 판단할 수 없습니다.'];
  return ['충족', '진행 중인 업무에 담당자가 지정되어 있습니다.'];
}

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

const byId = id => document.getElementById(id);
byId('source').textContent = policy.source;
byId('clause').textContent = policy.sentence;
byId('scan').addEventListener('click', () => scan());
function scan(preserve = new Set()) {
  for (const key of drafts.keys()) if (!preserve.has(key)) drafts.delete(key);
  updateReview();
  const findings = byId('findings');
  const all = byId('all');
  const retained = new Map(Array.from(findings.querySelectorAll('article'), card => [card.dataset.key, card]));
  findings.replaceChildren();
  all.replaceChildren();
  let unknown = 0;
  for (const issue of issues) {
    const [verdict, reason] = diagnose(issue, policy);
    const owner = issue.assignee === null ? '미지정' : issue.assignee ?? '조회 불가';
    const evidence = '상태 ' + issue.status + ' / 담당자 ' + owner;
    all.append(element('li', issue.key + ' ' + issue.title + ' — ' + evidence + ' — ' + verdict + '. ' + reason));
    if (verdict === '조회 필요') unknown++;
    if (verdict !== '담당자 확인') continue;
    if (preserve.has(issue.key) && retained.has(issue.key)) {
      findings.append(retained.get(issue.key));
      continue;
    }
    const card = element('article', '');
    card.dataset.key = issue.key;
    const link = element('a', policy.source);
    link.href = '#policy';
    link.addEventListener('click', () => { byId('policy').open = true; });
    card.append(element('h3', issue.key + ' ' + issue.title), element('small', '가상 Jira 업무 / ' + evidence),
      element('p', reason), element('blockquote', policy.sentence), link);
    addProposal(card, issue);
    findings.append(card);
  }
  if (!findings.childElementCount) findings.append(element('p','담당자 누락이 확인된 업무가 없습니다.'));
  byId('status').textContent = '총 ' + issues.length + '건 점검 / 담당자 확인 ' + findings.querySelectorAll('article').length + '건 / 조회 필요 ' + unknown + '건';
  byId('results').hidden = false;
}

const owners = ['운영자 A', '운영자 B', '운영자 C'];
const drafts = new Map();

let pending = [];

function addProposal(card, issue) {
  const label = element('label', issue.key + ' 새 담당자 ');
  const select = element('select', '');
  select.add(new Option('선택하세요', ''));
  for (const owner of owners) select.add(new Option(owner, owner));
  label.append(select);
  const choice = element('input', '');
  choice.type = 'checkbox';
  choice.disabled = true;
  const checkLabel = element('label', '');
  checkLabel.append(choice, ' ' + issue.key + ' 승인 검토에 포함');
  const preview = element('p', '변경 전: 미지정');
  select.onchange = () => {
    drafts.delete(issue.key);
    choice.checked = false;
    choice.disabled = !select.value;
    preview.textContent = '변경 전: 미지정' + (select.value ? ' / 변경 후: ' + select.value : '');
    updateReview();
  };
  choice.onchange = () => {
    if (choice.checked) drafts.set(issue.key, {key:issue.key, before:issue.assignee, after:select.value});
    else drafts.delete(issue.key);
    updateReview();
  };
  const controls = element('div', '');
  controls.append(label, preview, checkLabel);
  card.append(controls);
}

function updateReview() {
  byId('review').disabled = drafts.size === 0;
  byId('review').textContent = '선택한 ' + drafts.size + '건 검토';
}

byId('review').onclick = () => {
  pending = Array.from(drafts.values(), change => ({...change, issueRevision:issueRevisions[change.key]}));
  byId('changes').replaceChildren(...pending.map(change =>
    element('li', change.key + ' / 미지정 → ' + change.after)
  ));
  byId('approval').showModal();
};

byId('cancel').onclick = () => byId('approval').close();
const databaseName = 'optimesh-crm-review-v1';
const originalOwners = new Map(issues.map(issue => [issue.key, issue.assignee]));
let database;
let busy = false;

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(databaseName, 1);
    request.onupgradeneeded = () => request.result.createObjectStore('receipts', {keyPath:'id', autoIncrement:true});
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

// One transaction reads the latest receipts and writes every approved selection together.
function readOrChange(edit) {
  return new Promise((resolve, reject) => {
    const tx = database.transaction('receipts', edit ? 'readwrite' : 'readonly');
    const store = tx.objectStore('receipts');
    const request = store.getAll();
    let result;
    let error;
    request.onsuccess = () => {
      try {
        if (edit) edit(store, request.result);
        const finalRead = store.getAll();
        finalRead.onsuccess = () => { result = finalRead.result; };
      } catch (cause) {
        error = cause;
        tx.abort();
      }
    };
    tx.oncomplete = () => resolve(result);
    tx.onabort = () => reject(error || tx.error);
  });
}

function displayRecords(records, preserve) {
  for (const issue of issues) issue.assignee = originalOwners.get(issue.key);
  for (const record of records) {
    if (!record.restoredAt) issues.find(issue => issue.key === record.key).assignee = record.after;
  }
  scan(preserve);
  const list = byId('receipts');
  list.replaceChildren();
  byId('history').hidden = !records.length;
  for (const record of records.slice().reverse()) {
    const row = element('li', record.key + ' / 미지정 → ' + record.after + ' / 승인 및 반영 ' + localTime(record.approvedAt));
    if (record.restoredAt) {
      row.append(' / 복구 확인: 미지정 (' + localTime(record.restoredAt) + ')');
    } else {
      const undo = element('button', record.key + ' 미지정으로 되돌리기');
      const reviewedRevision = issueRevisions[record.key];
      undo.onclick = shared ? () => sharedChange(record.id + '/restore', {issueRevision:reviewedRevision}, [record.key]) : () => commit((store, latest) => {
        const current = latest.find(item => item.id === record.id);
        if (!current || current.restoredAt) throw new Error('이미 복구된 변경입니다.');
        store.put({...current, restoredAt:new Date().toISOString()});
      });
      row.append(' ', undo);
    }
    list.append(row);
  }
}

function localTime(value) {
  return new Date(value).toLocaleString('ko-KR');
}

async function commit(edit) {
  if (busy || !database) return;
  busy = true;
  try {
    displayRecords(await readOrChange(edit));
    byId('storage-status').textContent = '브라우저에 저장했습니다.';
    byId('history-title').focus();
  } catch (error) {
    byId('storage-status').textContent = '변경을 저장하지 못했습니다. ' + (error?.message || '브라우저 저장 공간을 확인하세요.');
    try { displayRecords(await readOrChange()); } catch { byId('scan').disabled = true; }
  } finally {
    busy = false;
  }
}

byId('confirm').onclick = () => {
  if (!byId('approval').open) return;
  byId('approval').close();
  const selected = pending;
  pending = [];
  if (shared) {
    sharedChange('approve', {selected:selected.map(({key, after, issueRevision}) => ({key, after, issueRevision}))}, selected.map(item => item.key));
    return;
  }
  commit((store, latest) => {
    for (const change of selected) {
      const issue = issues.find(item => item.key === change.key);
      if (!issue || diagnose(issue, policy)[0] !== '담당자 확인' || !owners.includes(change.after) ||
          latest.some(item => item.key === change.key && !item.restoredAt)) {
        throw new Error('업무 상태가 달라졌습니다. 최신 결과에서 다시 검토하세요.');
      }
      store.add({key:change.key, after:change.after, approvedAt:new Date().toISOString(), restoredAt:null});
    }
  });
};

async function initialize() {
  try {
    database = await openDatabase();
    const records = await readOrChange();
    if (records.length) displayRecords(records);
    byId('scan').disabled = false;
  } catch {
    byId('storage-status').textContent = '저장 기록을 열 수 없습니다. 브라우저의 사이트 데이터 권한을 확인하고 다시 여세요.';
  }
}
const shared = location.pathname.startsWith('/demo/crm/');
let revision = -1;
let issueRevisions = {};

function showSnapshot(snapshot) {
  if (snapshot.revision <= revision) return;
  const preserve = new Set(Object.keys(snapshot.issueRevisions).filter(key =>
    snapshot.issueRevisions[key] === issueRevisions[key]));
  const reviewing = Array.from(drafts.keys()).filter(key => !preserve.has(key));
  revision = snapshot.revision;
  issueRevisions = snapshot.issueRevisions;
  if (byId('approval').open && reviewing.length) byId('approval').close();
  displayRecords(snapshot.records, preserve);
  if (reviewing.length && !busy) {
    byId('storage-status').textContent = '공유 기록이 갱신되어 이전 선택을 해제했습니다. ' + ownerSummary(reviewing) + ' 다시 검토하세요.';
  }
}

function ownerSummary(keys) {
  return keys.map(key => key + ' 현재 담당자: ' + (issues.find(issue => issue.key === key).assignee ?? '미지정')).join(', ') + '.';
}

async function loadShared() {
  const response = await fetch('./api', {cache:'no-store'});
  if (!response.ok) throw new Error('서버의 공유 기록을 읽지 못했습니다.');
  showSnapshot(await response.json());
}

async function sharedChange(path, body, keys) {
  if (busy) return;
  busy = true;
  try {
    const response = await fetch('./api/' + path, {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
    });
    const data = await response.json();
    if (response.status === 409) {
      byId('storage-status').textContent = '변경 충돌로 요청이 반영되지 않았습니다. 최신 상태를 확인하고 있습니다.';
      try {
        await loadShared();
        byId('storage-status').textContent = '변경 충돌로 요청이 반영되지 않았습니다. ' + ownerSummary(keys) + ' 최신 상태에서 다시 검토하세요.';
      } catch {
        byId('storage-status').textContent = '변경 충돌로 요청이 반영되지 않았습니다. 서버 연결 후 최신 담당자를 확인하세요.';
      }
      return;
    }
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '입력값을 확인하세요.');
    showSnapshot(data);
    byId('storage-status').textContent = '서버에 저장했습니다.';
    byId('history-title').focus();
  } catch (error) {
    byId('storage-status').textContent = '반영 결과 확인 필요: ' + error.message;
    try { await loadShared(); } catch { /* The next poll retries. */ }
  } finally { busy = false; }
}

async function monitorServer() {
  try {
    await loadShared();
    byId('scan').disabled = false;
    if (byId('storage-status').dataset.offline) {
      byId('storage-status').textContent = '서버 연결이 복구되었습니다.';
      delete byId('storage-status').dataset.offline;
    }
  } catch {
    byId('storage-status').textContent = '서버 연결이 끊겼습니다. 최신 결과를 확인할 수 없습니다.';
    byId('storage-status').dataset.offline = 'true';
    byId('scan').disabled = true;
  } finally {
    setTimeout(monitorServer, 1500);
  }
}

if (shared) {
  byId('mode').textContent = '이 화면은 OptiMesh 서버의 가상 업무 공간을 공유합니다. 승인과 복구는 접속한 다른 브라우저에도 자동 반영됩니다.';
  const liveLink = element('a', '실제 Jira와 Confluence 읽기 전용 진단');
  liveLink.href = 'http://127.0.0.1:8118/live/crm/';
  byId('mode').append(' ', liveLink);
  monitorServer();
} else {
  initialize();
}
