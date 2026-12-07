"""Only synthetic transport responses; no tenant credentials required."""
import json

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.crm_live import mount_live_review

SITE = 'https://test.atlassian.net'
ENV = dict(ATLASSIAN_SITE=SITE, JIRA_PROJECT_KEY='CRM', CONFLUENCE_PAGE_ID='42',
           ATLASSIAN_EMAIL='test@example.invalid', ATLASSIAN_API_TOKEN='fixture')
QUOTE = '진행 중인 캠페인에는 담당자를 지정한다.'


def doc(text):
    return {'type':'doc','content':[{'type':'paragraph','content':[{'type':'text','text':text}]}]}


def setup(*, failure=None):
    calls = []

    def handler(request):
        assert request.method == 'GET'
        calls.append(request.url.path)
        if request.url.path.endswith('/pages/42'):
            return httpx.Response(200,json={'id':'42','title':'운영 정책','status':'current','version':{'number':3},
                                          'body':{'atlas_doc_format':{'value':json.dumps(doc(QUOTE))}}})
        if request.url.path.endswith('/project/CRM'):
            return httpx.Response(200,json={'key':'CRM'})
        assert request.url.path.endswith('/search/jql')
        assert 'assignee IS EMPTY' in request.url.params['jql']
        if request.url.params.get('nextPageToken'):
            if failure:
                return httpx.Response(failure)
            return httpx.Response(200,json={'issues':[], 'isLast':True})
        fields = {'project':{'key':'CRM'}, 'assignee':None, 'summary':'제목 <script>', 'description':doc('원문 설명'),
                  'status':{'name':'검수 중','statusCategory':{'key':'indeterminate'}}}
        return httpx.Response(200,json={'issues':[{'key':'CRM-1','fields':fields},
                                                   {'key':'CRM-2','fields':{**fields,'assignee':{'id':'A'}}}],
                                      'nextPageToken':'next'})
    app = FastAPI()
    mount_live_review(app,8118,ENV,httpx.MockTransport(handler))
    return TestClient(app,base_url='http://127.0.0.1:8118',client=('127.0.0.1',1234)), calls


def test_policy_selection_and_original_evidence():
    client,calls=setup()
    assert QUOTE in client.get('/live/crm/').text
    assert len(calls)==1
    response=client.get('/live/crm/?version=3&clause=0')
    assert response.status_code==200
    for expected in [QUOTE,'1건','CRM-1','원문 설명','제목 &lt;script&gt;',SITE+'/browse/CRM-1','pageId=42']:
        assert expected in response.text
    assert 'CRM-2' not in response.text
    assert response.headers['cache-control']=='no-store'


def test_changed_policy_or_partial_search_never_returns_success():
    client,calls=setup(failure=403)
    assert client.get('/live/crm/?version=2&clause=0').status_code==409
    assert len(calls)==1
    response=client.get('/live/crm/?version=3&clause=0')
    assert response.status_code==502 and 'CRM-1' not in response.text
