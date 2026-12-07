"""Shared synthetic CRM workspace for the explicitly enabled loopback demo."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class Assignment(BaseModel):
    key: Literal['CRM-101', 'CRM-105']
    after: Literal['운영자 A', '운영자 B', '운영자 C']
    issueRevision: int | None = Field(default=None, ge=0)


class Approval(BaseModel):
    revision: int | None = Field(default=None, ge=0)
    selected: list[Assignment] = Field(min_length=1, max_length=2)


class Restore(BaseModel):
    revision: int | None = Field(default=None, ge=0)
    issueRevision: int | None = Field(default=None, ge=0)


def mount_crm_demo(app: FastAPI, directory: Path, port: int):
    db = directory / 'crm-review.sqlite'
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS receipts(
            id INTEGER PRIMARY KEY, key TEXT NOT NULL, after TEXT NOT NULL,
            approvedAt TEXT NOT NULL, restoredAt TEXT)""")
        conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS assigned
            ON receipts(key) WHERE restoredAt IS NULL""")

    def snapshot(conn):
        conn.row_factory = sqlite3.Row
        rows = [dict(row) for row in conn.execute('SELECT * FROM receipts ORDER BY id')]
        versions = {'CRM-101': 0, 'CRM-105': 0}
        for row in rows:
            versions[row['key']] += 1 + int(row['restoredAt'] is not None)
        return {'revision': sum(versions.values()), 'issueRevisions': versions,
                'records': rows}

    def check_version(state, key, issue_revision, legacy_revision):
        if issue_revision is None and legacy_revision is None:
            raise HTTPException(422, '검토한 업무 버전이 필요합니다.')
        if issue_revision is None:
            matches = legacy_revision == state['revision']
        else:
            matches = issue_revision == state['issueRevisions'][key]
        if not matches:
            raise HTTPException(409, f'{key}의 상태를 다시 검토하세요.')

    def change(request, apply):
        if request.headers.get('origin') != f'http://127.0.0.1:{port}' or request.headers.get('host') != f'127.0.0.1:{port}':
            raise HTTPException(403, '로컬 진단 화면에서 실행하세요.')
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            try:
                apply(conn, datetime.now(timezone.utc).isoformat(), snapshot(conn))
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, '이미 승인한 업무가 포함되어 있습니다.') from exc
            return snapshot(conn)

    @app.get('/demo/crm/api', include_in_schema=False)
    def read():
        with closing(sqlite3.connect(db)) as conn:
            return JSONResponse(snapshot(conn), headers={'Cache-Control':'no-store'})

    @app.post('/demo/crm/api/approve', include_in_schema=False)
    def approve(body: Approval, request: Request):
        def insert(conn, now, state):
            for item in body.selected:
                check_version(state, item.key, item.issueRevision, body.revision)
            conn.executemany('INSERT INTO receipts(key,after,approvedAt) VALUES(?,?,?)',
                             [(item.key, item.after, now) for item in body.selected])
        return change(request, insert)

    @app.post('/demo/crm/api/{receipt_id}/restore', include_in_schema=False)
    def restore(receipt_id: int, body: Restore, request: Request):
        def update(conn, now, state):
            receipt = conn.execute('SELECT key FROM receipts WHERE id=?', (receipt_id,)).fetchone()
            if receipt is None:
                raise HTTPException(409, '복구할 승인 기록이 없습니다.')
            check_version(state, receipt['key'], body.issueRevision, body.revision)
            updated = conn.execute('UPDATE receipts SET restoredAt=? WHERE id=? AND restoredAt IS NULL',
                                   (now, receipt_id))
            if not updated.rowcount:
                raise HTTPException(409, '복구할 승인 기록이 없습니다.')
        return change(request, update)

    assets = Path(__file__).resolve().parents[2] / 'frontend/public/crm-review'
    app.mount('/demo/crm', StaticFiles(directory=assets, html=True), name='crm-demo')
