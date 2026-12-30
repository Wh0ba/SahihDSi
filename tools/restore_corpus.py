#!/usr/bin/env python3
"""Restore the exact checked main corpus from its gzip storage representation."""
from pathlib import Path
import gzip,hashlib
p=Path(__file__).resolve().parents[1]/'data'
target=p/'corpus.json'
wanted='f0b6b74ae38105751ce53414e9a70f8e53ca63439a7c82fce5915e415fe7af59'
if target.exists():
    if hashlib.sha256(target.read_bytes()).hexdigest()!=wanted:raise ValueError("Existing corpus.json differs; refusing overwrite")
else:
    raw=gzip.decompress((p/'corpus.json.gz').read_bytes())
    if len(raw)!=19_441_454 or hashlib.sha256(raw).hexdigest()!=wanted:raise ValueError("Corpus SHA/size mismatch")
    with target.open('xb') as f:f.write(raw)
print('Exact main corpus restored and verified.')
