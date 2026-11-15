"""Validate existing raw final evidence; does not rerun unchanged suites."""
import json
from pathlib import Path
import re
root=Path(__file__).resolve().parents[2]
evidence=root/'docs/stage-a/evidence'
checks={
 'regression':'final-a-regression.txt','stage-a':'final-a-stage-a.txt',
 'http':'final-a-http.txt','core-demo':'final-a-core-demo.txt',
 'sql-001':'final-a-sql-001.txt','sql-stage-a':'final-a-sql-stage-a.txt',
 'openapi':'final-a-openapi-fixed.txt','integrity':'final-a-integrity.txt',
}
results=[]
for suite,name in checks.items():
    body=(evidence/name).read_text()
    match=re.search(r'RETURN_CODE=(\d+)\s*$',body)
    assert match and int(match[1])==0,(suite,name)
    results.append({'suite':suite,'return_code':0,'evidence':name})
assert '43 passed' in (evidence/checks['regression']).read_text()
assert '55 passed' in (evidence/checks['stage-a']).read_text()
assert json.loads((evidence/'final-a-summary.json').read_text())[-1]['return_code']==1
schema=json.loads((root/'docs/stage-a/openapi.json').read_text())
assert len(schema['paths'])==4
receipt=schema['components']['schemas']['Receipt']['properties']
assert not {'audit_id','actor','token','lease_until'} & receipt.keys()
summary={'tests':{'step1':43,'stage_a':55,'total_separate_runs':98},'resolved_checks':results,
 'retained_failed_runner_summary':'final-a-summary.json',
 'openapi_fix':'final-a-openapi-fixed.txt',
 'live_supabase_tested':False,'remote_migrations_applied':False,'remote_exactly_once_claimed':False}
with (evidence/'final-resolution.json').open('x') as f: json.dump(summary,f,indent=2)
print('PASS evidence reconciliation: 43 + 55 tests; HTTP/demo/SQL14+8+wire/OpenAPI/integrity all resolved RC=0')
print('Original runner OpenAPI failure retained; helper-only correction verified separately; unchanged tests were not rerun')
