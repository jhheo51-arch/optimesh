"""Component-scoped changed source hashes; no git mutation or secret discovery."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
root=Path(__file__).resolve().parents[2]
name=sys.argv[1] if len(sys.argv)>1 else 'manifest'
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',name):raise SystemExit('Invalid manifest label')
out=root/'docs/step2/evidence'/f'{name}.json'
if out.exists():raise SystemExit('Refusing to overwrite a manifest')
def git(*args):return subprocess.run(['git',*args],cwd=root,check=True,capture_output=True).stdout
head=git('rev-parse','HEAD').decode().strip()
expected='7f0532d046056c8ef6a8a25ba582c9acf34c6132'
if head!=expected:raise SystemExit('Baseline HEAD changed; parent must reconcile first')
required={'s28-focused.txt':['52 passed','RETURN_CODE=0'],
          's28-regression.txt':['275 passed','RETURN_CODE=0'],
          's24-final-sql14.txt':['14 checks','RETURN_CODE=0'],
          's24-final-http.txt':['HTTP E2E PASS','RETURN_CODE=0'],
          's30-boundary-check.txt':['PROTECTED_FILES=818','PROTECTED_MISMATCHES=[]','TRACKED_IMMUTABLE_DIFF=[]','RETURN_CODE=0']}
for label,markers in required.items():
    raw=(out.parent/label).read_text()
    if any(marker not in raw for marker in markers):raise SystemExit('Required execution evidence missing or inconsistent')
paths=set(git('diff','--name-only','HEAD','--','backend','docs/step2').decode().splitlines())
paths.update(git('ls-files','--others','--exclude-standard','--','backend','docs/step2').decode().splitlines())
# Parent-supplied untracked briefs are inputs, not producer changes.
inputs={'docs/step2/IMPLEMENTATION_BRIEF.md','docs/step2/QA_BRIEF.md'}
paths.difference_update(inputs)
entries=[]
for path in sorted(paths):
    p=root/path
    if p.is_file():entries.append({'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    else:entries.append({'path':path,'deleted':True,'previous_sha256':hashlib.sha256(git('show','HEAD:'+path)).hexdigest()})
evidence=[]
for p in sorted(out.parent.iterdir()):
    if p.is_file():evidence.append({'path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
body={'scope':'Step 2 backend producer; no whole-product acceptance','baseline_head':head,'changed_files':entries,
      'parent_input_files':[{'path':p,'sha256':hashlib.sha256((root/p).read_bytes()).hexdigest()} for p in sorted(inputs) if (root/p).is_file()],
      'evidence_files_before_manifest':evidence,'self_hash_excluded':True,
      'final_results':{'focused_pytest':{'passed':52,'warnings':13,'return_code':0,'label':'s28-focused'},
                       'existing_pytest':{'passed':275,'warnings':13,'return_code':0,'label':'s28-regression'},
                       'sql14':{'checks':14,'return_code':0,'label':'s24-final-sql14'},
                       'http':{'return_code':0,'label':'s24-final-http'},
                       'integrity':{'protected_files':818,'mismatches':0,'return_code':0,'label':'s30-boundary-check'}}}
with out.open('x') as f:json.dump(body,f,indent=2);f.write('\n')
print('MANIFEST='+str(out.relative_to(root)))
print('CHANGED_FILES='+str(len(entries)))
print('EVIDENCE_FILES='+str(len(evidence)))
print('MANIFEST_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())
