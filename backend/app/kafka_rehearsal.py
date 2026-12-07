"""Local rehearsal of a proposed owner change. Apache endpoints are read-only."""
import html
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import httpx
from fastapi import HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .crm_live import public_kafka


def mount_kafka_rehearsal(app, directory, port):
    db = directory / 'kafka-rehearsals.sqlite'
    base = '/live/kafka/plans'
    owner = '모의 운영자 A'
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY, issue TEXT NOT NULL, title TEXT NOT NULL,
            quote TEXT NOT NULL, policy_version INTEGER NOT NULL, owner TEXT NOT NULL,
            created TEXT NOT NULL, approved TEXT, restored TEXT)""")
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS active_plan ON plans(issue) WHERE restored IS NULL')
        conn.execute("""CREATE TABLE IF NOT EXISTS approval_batches(
            id INTEGER PRIMARY KEY, first_plan INTEGER NOT NULL UNIQUE, second_plan INTEGER NOT NULL UNIQUE,
            CHECK(first_plan < second_plan))""")

    def guard(request, write=False):
        address = f'127.0.0.1:{port}'
        if (request.client.host != '127.0.0.1' or request.headers.get('host') != address or
                (write and request.headers.get('origin') != 'http://' + address)):
            raise HTTPException(403, 'OptiMesh 로컬 화면에서 실행하세요.')

    batch = '/live/kafka/batch'
    recovery = '/live/kafka/recovery'

    def batch_page(content, status=200):
        return HTMLResponse('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                            '<title>Kafka 변경안 묶음 승인</title><style>body{max-width:52rem;margin:2rem auto;padding:0 1rem;font:1rem/1.65 system-ui}label{display:block;margin:.8rem 0}button{padding:.6rem}a{color:#175641}</style>'
                            '<main><a href="/live/crm/?source=kafka">공개 업무 목록</a><h1>Kafka 변경안 묶음 승인</h1>'
                            '<p>승인은 OptiMesh 모의 담당자에만 반영됩니다.</p>'+content+'</main></html>',
                            status_code=status, headers={'Cache-Control':'no-store','Referrer-Policy':'same-origin'})

    def pair(conn, ids):
        if len(ids) != 2 or len(set(ids)) != 2:
            raise HTTPException(422, '서로 다른 변경안 두 건을 선택하세요.')
        return conn.execute('SELECT * FROM plans WHERE id IN (?,?) ORDER BY id', ids).fetchall()

    def review_pair(rows, ids, submit):
        entries = []
        ready = len(rows) == 2 and len({row['issue'] for row in rows}) == 2
        for row in rows:
            status = '복구 완료' if row['restored'] else '승인 완료' if row['approved'] else '승인 대기'
            ready = ready and status == '승인 대기'
            entries.append(f'<li><a href="{base}/{row["id"]}">{html.escape(row["issue"])} 변경안 {row["id"]}</a>'
                           f' / {html.escape(row["title"])} / {status}<br>제안: 미지정 → {html.escape(row["owner"])}</li>')
        items = '<ul>'+''.join(entries)+'</ul>'
        if not ready:
            return batch_page('<h2>묶음 승인 불가</h2><p>두 업무 모두 승인 대기여야 합니다. 이 요청으로 반영된 변경은 0건입니다.</p>'+items+
                              f'<a href="{batch}">다시 선택</a>',409)
        if submit:
            return None
        return batch_page('<h2>선택한 변경안 검토</h2>'+items+
                          f'<form method="post" action="{batch}/approve?id={ids[0]}&amp;id={ids[1]}"><button>두 건 함께 승인</button></form>')

    @app.get(batch, include_in_schema=False)
    def choose(request: Request, id: list[int] = Query(default=[])):
        guard(request)
        with closing(sqlite3.connect(db)) as conn:
            conn.row_factory = sqlite3.Row
            if id:
                return review_pair(pair(conn,id), id, False)
            rows = conn.execute('SELECT id,issue,title FROM plans WHERE approved IS NULL AND restored IS NULL ORDER BY id').fetchall()
        choices = ''.join(f'<label><input type="checkbox" name="id" value="{r["id"]}"> {html.escape(r["issue"])} / {html.escape(r["title"])}</label>' for r in rows)
        return batch_page('<p>공개 업무 목록에서 변경안을 만든 뒤 승인 대기 중인 두 건을 선택하세요.</p>'+
                          f'<form action="{batch}">{choices}<button>선택한 두 건 검토</button></form>'
                          f'<p><a href="{recovery}">복구할 업무 두 건 선택</a></p>')

    @app.post(batch+'/approve', include_in_schema=False)
    def approve_pair(request: Request, id: list[int] = Query(...)):
        guard(request, True)
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.row_factory = sqlite3.Row
            conn.execute('BEGIN IMMEDIATE')
            rows = pair(conn, id)
            conflict = review_pair(rows, id, True)
            if conflict is not None:
                return conflict
            conn.execute('UPDATE plans SET approved=? WHERE id IN (?,?)',
                         (datetime.now(timezone.utc).isoformat(timespec='milliseconds'), *id))
            batch_id = conn.execute('INSERT INTO approval_batches(first_plan,second_plan) VALUES(?,?)',
                                    sorted(id)).lastrowid
        return RedirectResponse(f'{batch}/{batch_id}',303)

    def batch_members(conn, batch_id):
        group = conn.execute('SELECT first_plan,second_plan FROM approval_batches WHERE id=?', (batch_id,)).fetchone()
        if group is None:
            raise HTTPException(404, '묶음 승인 기록이 없습니다.')
        return pair(conn, tuple(group))

    def render_approved(rows, action_url, conflict=False):
        items = []
        for row in rows:
            name = html.escape(row['owner'])
            current = '미지정' if row['restored'] else name
            items.append(f'<li><a href="{base}/{row["id"]}">{html.escape(row["issue"])} 변경안 {row["id"]}</a>'
                         f' / 현재 모의 담당자: {current}<br>승인 시각: {html.escape(row["approved"])}'
                         + (f'<br>복구 시각: {html.escape(row["restored"])}' if row['restored'] else '') + '</li>')
        restored = sum(row['restored'] is not None for row in rows)
        heading = ['두 건 승인 완료', '한 건 복구 완료', '두 건 복구 완료'][restored]
        action = ''
        if not restored:
            action = (f'<p>두 업무의 모의 담당자를 모두 미지정으로 되돌립니다.</p>'
                      f'<form method="post" action="{html.escape(action_url)}"><button>두 건 함께 복구</button></form>')
        if conflict:
            heading = '묶음 복구 불가'
            action = '<p>이미 복구된 변경안이 있습니다. 이번 요청으로 복구된 업무는 0건입니다.</p>'
        return batch_page(f'<h2>{heading}</h2><ul>{"".join(items)}</ul>{action}',409 if conflict else 200)

    @app.get(batch+'/{batch_id}', include_in_schema=False)
    def batch_details(batch_id: int, request: Request):
        guard(request)
        with closing(sqlite3.connect(db)) as conn:
            conn.row_factory = sqlite3.Row
            return render_approved(batch_members(conn, batch_id), f'{batch}/{batch_id}/restore')

    def recovery_rows(conn, ids):
        rows = pair(conn, ids)
        if len(rows) != 2 or len({r['issue'] for r in rows}) != 2 or any(not r['approved'] for r in rows):
            raise HTTPException(409, '승인된 서로 다른 업무 두 건이 필요합니다. 복구된 업무는 0건입니다.')
        return rows

    def recovery_url(ids):
        return f'{recovery}?id={ids[0]}&id={ids[1]}'

    @app.get(recovery, include_in_schema=False)
    def select_recovery(request: Request, id: list[int] = Query(default=[])):
        guard(request)
        with closing(sqlite3.connect(db)) as conn:
            conn.row_factory = sqlite3.Row
            if id:
                return render_approved(recovery_rows(conn,id), recovery_url(id))
            rows = conn.execute('SELECT id,issue,title FROM plans WHERE approved IS NOT NULL AND restored IS NULL ORDER BY id').fetchall()
        choices = ''.join(f'<label><input type="checkbox" name="id" value="{r["id"]}"> {html.escape(r["issue"])} / {html.escape(r["title"])}</label>' for r in rows)
        return batch_page(f'<h2>복구할 업무 두 건 선택</h2><form action="{recovery}">{choices}<button>복구 묶음 검토</button></form>')

    def restore_rows(conn, rows, action_url):
        if any(row['restored'] for row in rows):
            return render_approved(rows, action_url, conflict=True)
        conn.execute('UPDATE plans SET restored=? WHERE id IN (?,?)',
                     (datetime.now(timezone.utc).isoformat(timespec='milliseconds'), rows[0]['id'], rows[1]['id']))

    @app.post(recovery, include_in_schema=False)
    def recover_selected(request: Request, id: list[int] = Query(...)):
        guard(request, True)
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.row_factory = sqlite3.Row
            conn.execute('BEGIN IMMEDIATE')
            conflict = restore_rows(conn, recovery_rows(conn,id), recovery_url(id))
            if conflict is not None:
                return conflict
        return RedirectResponse(recovery_url(id),303)

    @app.post(batch+'/{batch_id}/restore', include_in_schema=False)
    def restore_batch(batch_id: int, request: Request):
        guard(request, True)
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.row_factory = sqlite3.Row
            conn.execute('BEGIN IMMEDIATE')
            rows = batch_members(conn, batch_id)
            conflict = restore_rows(conn, rows, f'{batch}/{batch_id}/restore')
            if conflict is not None:
                return conflict
        return RedirectResponse(f'{batch}/{batch_id}',303)

    @app.post(base, include_in_schema=False)
    def propose(key: str, request: Request):
        guard(request, True)
        if not re.fullmatch(r'KAFKA-[0-9]+', key):
            raise HTTPException(422, 'Kafka 업무 키를 확인하세요.')
        try:
            info, issues = public_kafka()
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise HTTPException(502, '공개 원문을 확인할 수 없어 변경안을 만들지 않았습니다.')
        issue = next((item for item in issues if item[0] == key), None)
        if issue is None:
            raise HTTPException(409, '현재 진행 중인 미배정 업무 목록에서 찾을 수 없습니다.')
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            row = conn.execute('SELECT id FROM plans WHERE issue=? AND restored IS NULL', (key,)).fetchone()
            if row:
                plan_id = row[0]
            else:
                plan_id = conn.execute('INSERT INTO plans(issue,title,quote,policy_version,owner,created) VALUES(?,?,?,?,?,?)',
                                       (key,issue[1],info['blocks'][0],info['version'],owner,
                                        datetime.now(timezone.utc).isoformat(timespec='milliseconds'))).lastrowid
        return RedirectResponse(f'{base}/{plan_id}',303)

    @app.post(base+'/{plan_id}/{action}', include_in_schema=False)
    def transition(plan_id: int, action: str, request: Request):
        guard(request, True)
        if action == 'approve':
            sql = 'UPDATE plans SET approved=? WHERE id=? AND approved IS NULL AND restored IS NULL'
        elif action == 'restore':
            sql = 'UPDATE plans SET restored=? WHERE id=? AND approved IS NOT NULL AND restored IS NULL'
        else:
            raise HTTPException(404)
        with closing(sqlite3.connect(db)) as conn, conn:
            if not conn.execute(sql,(datetime.now(timezone.utc).isoformat(timespec='milliseconds'),plan_id)).rowcount:
                raise HTTPException(409, '이 단계는 이미 처리됐거나 아직 실행할 수 없습니다. 변경안을 다시 여세요.')
        return RedirectResponse(f'{base}/{plan_id}',303)

    @app.get(base+'/{plan_id}', include_in_schema=False)
    def details(plan_id: int, request: Request):
        guard(request)
        with closing(sqlite3.connect(db)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute('SELECT * FROM plans WHERE id=?',(plan_id,)).fetchone()
            group = conn.execute('SELECT id FROM approval_batches WHERE first_plan=? OR second_plan=?',
                                 (plan_id,plan_id)).fetchone()
        if row is None:
            raise HTTPException(404)
        esc = html.escape
        key, name = esc(row['issue']), esc(row['owner'])
        current = name if row['approved'] and not row['restored'] else '미지정'
        events = [('변경안 작성',row['created'],f'제안: 미지정 → {name}')]
        if row['approved']:
            events.append(('승인 및 반영',row['approved'],f'미지정 → {name}'))
        if row['restored']:
            events.append(('복구 완료',row['restored'],f'{name} → 미지정'))
        timeline = ''.join(f'<li><strong>{label}</strong> / {change}<br><time>{esc(stamp)}</time></li>'
                           for label,stamp,change in events)
        control = ''
        if not row['restored']:
            action, label = ('restore','미지정으로 복구') if row['approved'] else ('approve','변경안 승인')
            control = f'<form method="post" action="{base}/{plan_id}/{action}"><button>{label}</button></form>'
        if group:
            control += f'<p><a href="{batch}/{group["id"]}">함께 승인한 묶음 보기</a></p>'
        return HTMLResponse(f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{key} 담당자 변경안 | OptiMesh</title><style>body{{max-width:50rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui;color:#17392d}}button{{padding:.6rem 1rem}}li{{margin:.8rem 0}}a{{color:#175641}}</style>
<main><a href="/live/crm/?source=kafka">공개 업무 목록</a> / <a href="{batch}">변경안 묶음 승인</a><h1>{key} 담당자 변경안</h1>
<p>이 변경안은 OptiMesh에만 저장됩니다. Apache Jira는 읽기 전용입니다.</p>
<h2><a href="https://issues.apache.org/jira/browse/{key}">{esc(row['title'])}</a></h2>
<p>변경안 작성 당시 Jira: In Progress / 미지정</p><blockquote>{esc(row['quote'])}</blockquote>
<a href="https://cwiki.apache.org/confluence/pages/viewpage.action?pageId=59689925">기여 지침 원문 (작성 당시 {row['policy_version']}판)</a>
<p>변경 전: 미지정 / 제안 담당자: {name}</p><p id="current">현재 모의 담당자: {current}</p>{control}
<h2>변경 이력</h2><ol>{timeline}</ol></main></html>''',headers={'Cache-Control':'no-store','Referrer-Policy':'same-origin'})
