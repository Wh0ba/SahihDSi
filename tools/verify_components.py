#!/usr/bin/env python3
"""Independent all-page ACMP verification against the audited original page hashes.
Uses separate strict C compositor, also independently decodes original LZ10
for byte-for-byte comparison on every page. No new religious source content.
"""
import argparse,ctypes as C,hashlib,json,pathlib,struct,subprocess,tempfile,time
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(1<<20),b''):h.update(c)
    return h.hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('compact',type=pathlib.Path);ap.add_argument('original',type=pathlib.Path);a=ap.parse_args()
    cd=a.compact/'data';od=a.original/'data';here=pathlib.Path(__file__).resolve().parent
    atlas=(cd/'atlas.bin').read_bytes();ii=(cd/'index.bin').read_bytes();oi=(od/'index.bin').read_bytes()
    assert struct.unpack('<4sII',ii[:12])==(b'ACDI',1,75621)
    assert struct.unpack('<4sII',oi[:12])==(b'ARDI',1,75621)
    assert len(ii)==len(oi)==12+16*75621
    summary=json.loads((od/'render-summary.json').read_text())
    assert sha(od/'pages.bin')==summary['pages_sha256'] and sha(od/'index.bin')==summary['index_sha256']
    with tempfile.TemporaryDirectory(prefix='verify-acmp-') as td:
        so=pathlib.Path(td)/'verify.so'
        subprocess.run(['cc','-O3','-shared','-fPIC','-std=c99',str(here/'verify_components.c'),str(here/'lz10_verify.c'),'-o',str(so)],check=True)
        d=C.CDLL(str(so));d.validate_atlas.argtypes=[C.c_char_p,C.c_size_t];d.validate_atlas.restype=C.c_int
        d.reconstruct.argtypes=[C.c_char_p,C.c_size_t,C.c_char_p,C.c_size_t,C.c_void_p,C.c_size_t];d.reconstruct.restype=C.c_int
        d.verify_decode.argtypes=[C.c_char_p,C.c_size_t,C.c_void_p,C.c_size_t];d.verify_decode.restype=C.c_int
        va=d.validate_atlas(atlas,len(atlas));assert va==1,va
        out=C.create_string_buffer(24576);orig=C.create_string_buffer(24576)
        off=oldoff=commands=0;lo=10**9;hi=0;t0=time.monotonic()
        with (cd/'pages.bin').open('rb') as cf,(od/'pages.bin').open('rb') as of,(od/'line_manifest.jsonl').open('r',encoding='utf-8') as mf:
            for pg,(rec,old) in enumerate(zip(struct.iter_unpack('<IIHHI',ii[12:]),struct.iter_unpack('<IIHHI',oi[12:]))):
                offset,n,b,ch,r=rec;oldo,oldn,oldb,oldch,oldr=old
                assert offset==off and oldo==oldoff and (b,ch,r)==(oldb,oldch,oldr)
                cp=cf.read(n);op=of.read(oldn);assert len(cp)==n and len(op)==oldn
                status=d.reconstruct(atlas,len(atlas),cp,n,out,len(out));assert status==1,(pg,status)
                assert d.verify_decode(op,oldn,orig,len(orig))==1
                assert out.raw==orig.raw,pg
                m=json.loads(next(mf));assert (m['page'],m['book_id'],m['chapter_id'],m['record_id'],m['offset'],m['size'])==(pg,b,ch,r,oldo,oldn)
                assert hashlib.sha256(out.raw).hexdigest()==m['raw_sha256'],pg
                cn=struct.unpack_from('<H',cp)[0];commands+=cn;lo=min(cn,lo);hi=max(cn,hi)
                off+=n;oldoff+=oldn
                if pg%10000==0:print('Exact verified pages',pg+1,'elapsed',round(time.monotonic()-t0,1),flush=True)
            assert not cf.read(1) and not of.read(1) and not mf.readline()
    report={'pages_exact':75621,'records_preserved':summary['records'],'source_body_tokens':summary['source_body_tokens'],'pixel_value_exact':f'PASS all {75621*24576:,} packed bitmap bytes via original LZ10 decode and SHA per page','index_record_mapping':'PASS','atlas_validation':'PASS','command_bounds':'PASS','nonzero_overlap':'PASS','component_count':struct.unpack_from('<I',atlas,8)[0],'placement_count':commands,'min_commands_per_page':lo,'max_commands_per_page':hi,'atlas_bytes':len(atlas),'page_command_bytes':off,'index_bytes':len(ii),'total_data_bytes':len(atlas)+off+len(ii),'atlas_sha256':sha(cd/'atlas.bin'),'pages_sha256':sha(cd/'pages.bin'),'index_sha256':sha(cd/'index.bin'),'original_pages_sha256':summary['pages_sha256'],'original_index_sha256':summary['index_sha256'],'decoder':'Independent C component blit + independent original LZ10'}
    (cd/'independent-component-qa.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
