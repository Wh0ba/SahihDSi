#!/usr/bin/env python3
"""Reconstruct exact standalone SahihDSi compact ROM from the five verified GitHub parts."""
import argparse,gzip,hashlib,io,json,os
from pathlib import Path
p=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--output',type=Path,default=Path('SahihDSi.nds'))
args=ap.parse_args()
m=json.loads((p/'manifest.json').read_text())
expected_sha='932800e60360df30e7ebfc8cd542c215e83b026e06fe8c4e0389d4dee130655c'
if m['bytes']!=62144512 or m['sha256']!=expected_sha or len(m['parts'])!=5:raise ValueError('Unexpected release manifest')
if args.output.exists():raise FileExistsError(f'Will not overwrite {args.output}')
gz=io.BytesIO();com_hash=hashlib.sha256()
for i,part in enumerate(m['parts'],1):
 name=f'SahihDSi.nds.gz.part{i:02d}'
 if name!=part['name'] or not 0<part['bytes']<=7*1024**2:raise ValueError('Invalid part manifest')
 b=(p/name).read_bytes()
 if len(b)!=part['bytes'] or hashlib.sha256(b).hexdigest()!=part['sha256']:raise ValueError('Part hash/size mismatch: '+name)
 gz.write(b);com_hash.update(b);print('Verified',name,len(b))
if gz.tell()!=m['gzip_bytes'] or com_hash.hexdigest()!=m['gzip_sha256']:raise ValueError('Compressed checksum mismatch')
gz.seek(0);out_hash=hashlib.sha256();out_bytes=0
tmp=args.output.with_name(args.output.name+'.partial')
try:
 with gzip.GzipFile(fileobj=gz,mode='rb') as source,tmp.open('xb') as out:
  while True:
   chunk=source.read(1024*1024)
   if not chunk:break
   out_bytes+=len(chunk)
   if out_bytes>m['bytes']:raise ValueError('Unexpected decompressed size')
   out.write(chunk);out_hash.update(chunk)
 if out_bytes!=m['bytes'] or out_hash.hexdigest()!=m['sha256']:raise ValueError('Final ROM checksum mismatch')
 # Reserve final filename without overwrite, then atomically replace it with our verified temp.
 with args.output.open('xb'):pass
 try:os.replace(tmp,args.output)
 except Exception:
  args.output.unlink(missing_ok=True)
  raise
except Exception:
 tmp.unlink(missing_ok=True)
 raise
print('Verified standalone ROM:',args.output,out_bytes,out_hash.hexdigest())
