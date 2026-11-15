"""Download official Ubuntu runtime packages and extract only into frontend/.cache.
No apt, sudo, system install, OS override, or global cache changes.
"""
from pathlib import Path
import urllib.request,lzma,hashlib,subprocess,json,sys
ROOT=Path(__file__).resolve().parents[1];CACHE=ROOT/'.cache/browser-runtime';CACHE.mkdir(parents=True,exist_ok=True)
BASE='https://archive.ubuntu.com/ubuntu/'
needed={'libnspr4','libnss3','libasound2t64','fonts-noto-cjk'};found={}
for component in ['main','universe']:
 url=BASE+'dists/resolute/'+component+'/binary-amd64/Packages.xz'
 print('Official package index: '+url,flush=True)
 data=lzma.decompress(urllib.request.urlopen(url,timeout=60).read()).decode()
 for paragraph in data.split('\n\n'):
  fields={}
  for line in paragraph.splitlines():
   if ': ' in line and not line.startswith(' '):k,v=line.split(': ',1);fields[k]=v
  if fields.get('Package') in needed:found[fields['Package']]=fields
 if needed<=found.keys():break
if not needed<=found.keys():raise RuntimeError('Required packages missing: '+str(needed-found.keys()))
records=[]
for name,fields in sorted(found.items()):
 filename=fields['Filename'];url=BASE+filename;blob=CACHE/Path(filename).name
 if not blob.exists() or hashlib.sha256(blob.read_bytes()).hexdigest()!=fields['SHA256']:
  print('Download '+name+' '+fields['Version'],flush=True);blob.write_bytes(urllib.request.urlopen(url,timeout=90).read())
 if hashlib.sha256(blob.read_bytes()).hexdigest()!=fields['SHA256']:raise RuntimeError('SHA256 mismatch')
 subprocess.run(['dpkg-deb','--extract',str(blob),str(CACHE/'root')],check=True)
 records.append({'package':name,'version':fields['Version'],'url':url,'sha256':fields['SHA256'],'extraction':'frontend/.cache/browser-runtime/root'})
(CACHE/'fonts-cache').mkdir(exist_ok=True)
(CACHE/'fonts.conf').write_text(f'''<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>{CACHE}/root/usr/share/fonts</dir><dir>/usr/share/fonts</dir><cachedir>{CACHE}/fonts-cache</cachedir></fontconfig>''')
(CACHE/'packages.json').write_text(json.dumps(records,indent=2))
print('Local browser runtime extracted; no system installation.',flush=True)
