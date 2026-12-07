"""Read-only Atlassian Cloud review, explicitly enabled on the local CLI server."""
import html
import json
import os
import re
from html.parser import HTMLParser
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse


def text_of(node):
    kind = node.get('type')
    if kind == 'text':
        return node['text']
    if kind == 'hardBreak':
        return '\n'
    if kind == 'mention':
        return node.get('attrs', {}).get('text', '')
    if kind == 'inlineCard':
        return node.get('attrs', {}).get('url', '')
    return ''.join(text_of(child) for child in node.get('content', []))


def paragraphs(node, policy=False):
    if node.get('type') in ('paragraph', 'heading'):
        if policy and (node.get('type') != 'paragraph' or
                       any(child.get('type') not in ('text', 'hardBreak') for child in node.get('content', []))):
            return
        text = text_of(node).strip()
        if text:
            yield text
    else:
        for child in node.get('content', []):
            yield from paragraphs(child, policy)


def read_sources(env, version=None, clause=None, transport=None):
    site = env.get('ATLASSIAN_SITE', '').rstrip('/')
    project = env.get('JIRA_PROJECT_KEY', '')
    page_id = env.get('CONFLUENCE_PAGE_ID', '')
    if not (re.fullmatch(r'https://[a-z0-9-]+\.atlassian\.net', site)
            and re.fullmatch(r'[A-Z][A-Z0-9_]*', project) and re.fullmatch(r'[0-9]+', page_id)
            and env.get('ATLASSIAN_EMAIL') and env.get('ATLASSIAN_API_TOKEN')):
        raise HTTPException(503, '연결 설정이 필요합니다. 서버에 사이트, 프로젝트 키, 정책 페이지 ID와 읽기 계정을 설정하세요.')
    cloud = env.get('ATLASSIAN_CLOUD_ID')
    if cloud and not re.fullmatch(r'[a-fA-F0-9-]{36}', cloud):
        raise HTTPException(503, 'Cloud ID 설정을 확인하세요.')
    jira = f'https://api.atlassian.com/ex/jira/{cloud}' if cloud else site
    wiki = f'https://api.atlassian.com/ex/confluence/{cloud}' if cloud else site

    with httpx.Client(auth=(env['ATLASSIAN_EMAIL'], env['ATLASSIAN_API_TOKEN']),
                      headers={'Accept':'application/json'}, timeout=15, transport=transport) as client:
        def get(url, **params):
            response = client.get(url, params=params)
            if response.status_code != 200:
                raise HTTPException(502, f'Atlassian 조회 실패 (HTTP {response.status_code}). 계정 권한과 대상 문서를 확인하세요.')
            return response.json()

        page = get(f'{wiki}/wiki/api/v2/pages/{page_id}', **{'body-format':'atlas_doc_format'})
        if str(page['id']) != page_id or page.get('status') != 'current':
            raise HTTPException(409, '현재 게시된 정책 페이지를 확인할 수 없습니다.')
        doc = json.loads(page['body']['atlas_doc_format']['value'])
        blocks = list(paragraphs(doc, policy=True))
        current = page['version']['number']
        info = {'title':page['title'], 'url':f'{site}/wiki/pages/viewpage.action?pageId={page_id}',
                'version':current, 'blocks':blocks, 'project':project}
        if clause is None:
            return info, None
        if version != current or not 0 <= clause < len(blocks):
            raise HTTPException(409, '정책이 바뀌었습니다. 최신 원문에서 적용할 문장을 다시 선택하세요.')
        metadata = get(f'{jira}/rest/api/3/project/{project}')
        if metadata['key'] != project:
            raise HTTPException(409, '프로젝트 키가 변경되었습니다. 연결 설정을 확인하세요.')
        params = {'jql':f'project = "{project}" AND statusCategory = "In Progress" AND assignee IS EMPTY ORDER BY key',
                  'fields':'summary,status,assignee,description,project', 'maxResults':100}
        found = {}
        tokens = set()
        while True:
            batch = get(f'{jira}/rest/api/3/search/jql', **params)
            if not isinstance(batch['issues'], list):
                raise ValueError('issues')
            for issue in batch['issues']:
                fields = issue['fields']
                if (fields['project']['key'] != project or fields['assignee'] is not None or
                        fields['status']['statusCategory']['key'] != 'indeterminate'):
                    continue
                key = issue['key']
                if not re.fullmatch(re.escape(project) + r'-[0-9]+', key):
                    raise ValueError('key')
                description = fields.get('description')
                found[key] = (key, fields['summary'], fields['status']['name'],
                              '\n'.join(paragraphs(description)) if description else '', f'{site}/browse/{key}')
            token = batch.get('nextPageToken')
            if not token:
                if batch.get('isLast') is False:
                    raise ValueError('incomplete page')
                break
            if token in tokens:
                raise ValueError('repeated page')
            tokens.add(token)
            params['nextPageToken'] = token
        return info, list(found.values())


class PolicyParagraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = None
        self.lines = []

    def handle_starttag(self, tag, attrs):
        if tag == 'p':
            self.parts = []
        elif tag == 'br' and self.parts is not None:
            self.parts.append(' ')

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'p' and self.parts is not None:
            self.lines.append(' '.join(''.join(self.parts).split()))
            self.parts = None


def public_kafka(transport=None):
    jira = 'https://issues.apache.org/jira'
    wiki = 'https://cwiki.apache.org/confluence'
    expected = 'To avoid conflicts, assign the JIRA ticket to yourself if you plan to work on it. Leave it unassigned otherwise.'
    with httpx.Client(timeout=20, transport=transport, headers={'Accept':'application/json'}) as client:
        page = client.get(wiki + '/rest/api/content/59689925',
                          params={'expand':'body.storage,version,space'}).raise_for_status().json()
        parser = PolicyParagraphs()
        parser.feed(page['body']['storage']['value'])
        parser.close()
        if (page['id'] != '59689925' or page['space']['key'] != 'KAFKA' or
                page['status'] != 'current' or expected not in parser.lines):
            raise HTTPException(409, '공개 정책 문서나 근거 문장이 변경되었습니다. 원문을 다시 검토하세요.')
        info = {'title':page['title'], 'url':wiki+'/pages/viewpage.action?pageId=59689925',
                'project':'Apache Kafka (KAFKA)', 'version':page['version']['number'], 'blocks':[expected]}
        params = {'jql':'project = KAFKA AND status = "In Progress" AND assignee IS EMPTY ORDER BY key DESC',
                  'fields':'summary,description,status,project,assignee', 'maxResults':100, 'startAt':0}
        found = {}
        while True:
            batch = client.get(jira+'/rest/api/2/search', params=params).raise_for_status().json()
            if batch['startAt'] != params['startAt'] or not isinstance(batch['issues'], list):
                raise ValueError('invalid result page')
            for issue in batch['issues']:
                key, fields = issue['key'], issue['fields']
                if (not re.fullmatch(r'KAFKA-[0-9]+', key) or key in found or fields['project']['key'] != 'KAFKA'
                        or fields['status']['name'] != 'In Progress' or fields['assignee'] is not None):
                    raise ValueError('inconsistent result')
                found[key] = (key, fields['summary'], fields['status']['name'], fields['description'] or '',
                              jira+'/browse/'+key)
            if len(found) == batch['total']:
                return info, list(found.values())
            if not batch['issues'] or len(found) > batch['total']:
                raise ValueError('incomplete results')
            params['startAt'] = len(found)


def mount_live_review(app, port, env=os.environ, transport=None):
    escape = html.escape

    @app.get('/live/crm/', include_in_schema=False)
    def review(request: Request, version: int | None = None, clause: int | None = None, source: str = ''):
        if request.headers.get('host') != f'127.0.0.1:{port}' or request.client.host != '127.0.0.1':
            raise HTTPException(403, '로컬 서버에서 확인하세요.')
        code = 200
        try:
            public = source == 'kafka'
            if public:
                info, issues = public_kafka(transport)
                clause = 0
            else:
                info, issues = read_sources(env, version, clause, transport)
            link = f'<a href="{escape(info["url"])}">{escape(info["title"])}</a>'
            content = f'<p>Jira {escape(info["project"])} / Confluence {link} (버전 {info["version"]})</p>'
            if issues is None:
                content += '<h2>적용할 정책 원문</h2><p>이 프로젝트의 진행 중 업무에 담당자를 지정하도록 정한 문단을 선택하세요. 적용할 조항이 없으면 진단을 진행하지 마세요.</p>'
                for index, block in enumerate(info['blocks']):
                    query = urlencode({'version':info['version'], 'clause':index})
                    content += f'<article><blockquote>{escape(block)}</blockquote><a href="?{escape(query)}">이 문단을 근거로 조회</a></article>'
                if not info['blocks']:
                    content += '<p>읽을 수 있는 정책 문단이 없습니다.</p>'
            else:
                quote = escape(info['blocks'][clause])
                scope = ('공개 Jira에서 상태가 In Progress이고 담당자가 비어 있는 업무입니다. 기여 지침은 작업할 계획이 있을 때 자신을 담당자로 지정하도록 안내합니다. 실제 작업 여부는 확인이 필요합니다.'
                         if public else '이 계정으로 조회 가능한 업무 기준입니다.')
                action = '<a href="?source=kafka">공개 자료 다시 조회</a>' if public else '<a href="./">정책 문단 다시 선택</a>'
                content += f'<h2>담당자를 확인할 업무 {len(issues)}건</h2><p>{scope}</p><blockquote>{quote}</blockquote>{action}'
                if public:
                    content += ' / <a href="/live/kafka/batch">변경안 묶음 승인</a>'
                for key, title, status, description, url in issues:
                    content += (f'<article><h3><a href="{escape(url)}">{escape(key)} {escape(title)}</a></h3>'
                                f'<p>현재 상태 {escape(status)} / 담당자 미지정</p>'
                                f'<h4>Jira 설명 본문 텍스트</h4><p>{escape(description) or "표시할 설명 텍스트가 없습니다."}</p>'
                                f'<h4>확인이 필요한 근거</h4><blockquote>{quote}</blockquote>{link}')
                    if public:
                        content += (f'<form method="post" action="/live/kafka/plans?key={escape(key)}">'
                                    '<button>OptiMesh 모의 담당자 변경안 만들기</button></form>')
                    content += '</article>'
        except HTTPException as err:
            code, content = err.status_code, f'<p>{escape(err.detail)}</p><a href="./">다시 조회</a>'
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            code, content = 502, '<p>응답을 끝까지 확인할 수 없습니다. 연결과 원문 형식을 확인하세요.</p>'
        if source != 'kafka' or code != 200:
            content += '<p><a href="?source=kafka">인증 없이 Apache Kafka 공개 업무와 정책 조회</a></p>'
        return HTMLResponse('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>실제 CRM 운영 정책 진단</title><style>body{max-width:52rem;margin:auto;padding:2rem 1rem;font:1rem/1.65 system-ui;color:#17392d}article{border:1px solid #bbcfc6;padding:1rem;margin:1rem 0}blockquote,p{white-space:pre-wrap;overflow-wrap:anywhere}blockquote{border-left:3px solid #34745c;margin:1rem 0;padding-left:1rem}a{color:#175641}</style><main><h1>Jira 업무와 운영 정책 점검</h1>'
                            + content + '</main></html>', status_code=code, headers={'Cache-Control':'no-store','Referrer-Policy':'same-origin','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
