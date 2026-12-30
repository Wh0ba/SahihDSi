"""Rehydrate exact archived input files, only from pinned published GitHub paths."""
import json, hashlib, pathlib, urllib.request, concurrent.futures
HERE=pathlib.Path(__file__).resolve().parent
BASE=HERE/'supplement-source'
manifest=json.loads((HERE/'supplement-manifest.json').read_text())
BASE.mkdir(exist_ok=True)
(BASE/'COMMIT').write_text(manifest['grade_commit']+'\n')
def fetch(row):
 p=BASE/row['path']
 assert p.resolve().is_relative_to(BASE.resolve())
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']:
  print('verified existing',row['path'],flush=True);return
 with urllib.request.urlopen(row['url'],timeout=90) as response: data=response.read()
 assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'],row['path']
 p.write_bytes(data);print('verified',row['path'],flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 list(pool.map(fetch,manifest['sources']))
