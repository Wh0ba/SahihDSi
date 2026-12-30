#!/usr/bin/env python3
"""Independent source-span verifier. The reader text must equal its source after documented technical cleanup."""
import json, re, hashlib
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parents[1]/'data'
rows=json.loads((D/'corpus.json').read_text())
assert len(rows)==len({x['id'] for x in rows})
src={};occupied={}
def text_from_span(raw,record=None):
    # independent normalization, source numbering preserved separately
    pieces=[];number=None
    for i,l in enumerate(raw):
        if l=='#META#Header#End#':continue
        if i==0 and record and record['source_number']:
            match=re.match(r'^#\s+(\d+)\s+(.*)$',l)
            assert match and match.group(1)==record['source_number']
            l=match.group(2)
        else:
            l=re.sub(r'^###\s+\|+\s*|^#\s*\|\s*1\s*|^#\s*|^~~','',l)
        pieces.append(l)
    s=' '.join(pieces)
    for pat in [r'PageV\d+P\d+',r'(?<!\w)ms\d+(?!\w)',r'@QB@|@QE@',r'\\\s*1\s*\\']:
        s=re.sub(pat,' ',s)
    return ' '.join(s.split())
for row in rows:
    uri=row['source_uri']
    if uri not in src:src[uri]=(D/'source'/uri).read_text().splitlines();occupied[uri]=set()
    a,b=row['source_lines']
    assert a<=b
    for line in range(a,b+1):
        assert line not in occupied[uri], (uri,line)
        occupied[uri].add(line)
    actual=text_from_span(src[uri][a-1:b],row)
    assert row['text']==actual,(row['id'],'source text mismatch')
for uri,lines in src.items():
    boundary=lines.index('#META#Header#End#')+1
    for i,l in enumerate(lines[boundary:],boundary+1):
        if i not in occupied[uri]:
            assert not text_from_span([l]),(uri,i,'skipped displayable source line',l[:20])
print('PASS',len(rows),'unique reader records; each exact cleaned source span verified; no displayable source-body line omitted or duplicated')
print('Counts:',dict(Counter(row['kind'] for row in rows)))
print('SHA256',hashlib.sha256((D/'corpus.json').read_bytes()).hexdigest())
