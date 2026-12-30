#!/usr/bin/env python3
"""Independent native-index, compressed-page and exact source-body coverage checks."""
import argparse,hashlib,json,pathlib,re,struct,ctypes,subprocess,tempfile
from collections import Counter

PAGE_BYTES=24576
def decompress_lz10(buf):
    assert len(buf)%4==0 and buf[0]==16 and int.from_bytes(buf[1:4],'little')==PAGE_BYTES
    out=bytearray();pos=4
    while len(out)<PAGE_BYTES:
        flags=buf[pos];pos+=1
        for mask in (128,64,32,16,8,4,2,1):
            if len(out)==PAGE_BYTES:break
            if flags&mask:
                hi,lo=buf[pos],buf[pos+1];pos+=2
                length=(hi>>4)+3;distance=((hi&15)<<8)+lo+1
                assert 1<=distance<=len(out) and len(out)+length<=PAGE_BYTES
                seq=out[-distance:]
                q,r=divmod(length,distance)
                out.extend(seq*q+seq[:r])
            else:
                out.append(buf[pos]);pos+=1
    assert pos<=len(buf) and len(buf)-pos<=3 and buf[pos:]==b'\0'*(len(buf)-pos)
    return bytes(out)

def as_str(v):
    if v is None:return ''
    return str(v)
def tokens(v):return re.findall(r'\S+',as_str(v))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=pathlib.Path);ap.add_argument('--fast',action='store_true',help='Independent bounded C LZ10 decoder (faster on large corpora)');a=ap.parse_args()
    decoder=decompress_lz10
    tmp=None
    if a.fast:
        tmp=tempfile.TemporaryDirectory(prefix='reader-verify-')
        so=pathlib.Path(tmp.name)/'lz10_verify.so'
        subprocess.run(['cc','-O3','-std=c99','-shared','-fPIC',str(pathlib.Path(__file__).with_name('lz10_verify.c')),'-o',str(so)],check=True)
        fn=ctypes.CDLL(str(so)).verify_decode
        fn.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];fn.restype=ctypes.c_int
        def decoder(buf):
            dest=ctypes.create_string_buffer(PAGE_BYTES)
            assert fn(buf,len(buf),dest,PAGE_BYTES)==1
            return dest.raw
    d=a.project/'data'
    corpus=json.loads((d/'corpus.json').read_text('utf-8'))
    meta=json.loads((d/'metadata.json').read_text('utf-8'))
    s=json.loads((d/'render-summary.json').read_text('utf-8'))
    idx=(d/'index.bin').read_bytes()
    magic,version,count=struct.unpack('<4sII',idx[:12])
    assert (magic,version,count)==(b'ARDI',1,s['pages'])
    assert len(idx)==12+16*count
    records=meta['records'];books=meta['books'];chapters=meta['chapters']
    assert len(records)==len(corpus)==s['records']
    assert [x['id'] for x in records]==list(range(1,len(records)+1))
    assert [x['id'] for x in books]==list(range(1,len(books)+1))
    assert [x['id'] for x in chapters]==list(range(1,len(chapters)+1))
    for r,c in zip(records,corpus):
        assert r['source_id']==as_str(c['id']) and r['title']==as_str(c.get('title')) and r['reference']==as_str(c.get('reference'))
        assert books[r['book_id']-1]['name']==as_str(c['book'])
        assert chapters[r['chapter_id']-1]['name']==as_str(c['chapter'])
        assert chapters[r['chapter_id']-1]['book_id']==r['book_id']
    off=0;rid_previous=0;body_count=0;source_pos=Counter(); pagecounts=Counter(); smallest=100;largest=0
    with (d/'pages.bin').open('rb') as pages,(d/'line_manifest.jsonl').open('r',encoding='utf-8') as manifest:
        for pg,(offset,sz,bid,cid,rid) in enumerate(struct.iter_unpack('<IIHHI',idx[12:])):
            assert offset==off and offset%4==0 and 4<sz<=30000 and sz%4==0
            assert rid_previous<=rid<=rid_previous+1
            if rid!=rid_previous:
                assert records[rid-1]['first_page']==pg;rid_previous=rid
                source_fields={k:tokens(v) for k,v in corpus[rid-1].items() if k in ('book','chapter','title','id','reference','kind','text')}
            rec=records[rid-1];assert (bid,cid)==(rec['book_id'],rec['chapter_id'])
            raw=decoder(pages.read(sz)); assert len(raw)==PAGE_BYTES and raw!=bytes(PAGE_BYTES)
            m=json.loads(next(manifest));assert (m['page'],m['record_id'],m['book_id'],m['chapter_id'],m['offset'],m['size'])==(pg,rid,bid,cid,off,sz)
            assert hashlib.sha256(raw).hexdigest()==m['raw_sha256']
            assert m['lines']
            prev_y=0
            for ln in m['lines']:
                field=ln['field'];key=(rid,field);v=source_fields.get(field,[])
                assert ln['start']==source_pos[key] and ln['start']<ln['end']<=len(v)
                assert ln['text']==' '.join(v[ln['start']:ln['end']])
                source_pos[key]=ln['end']
                if field=='text':body_count+=ln['end']-ln['start'];smallest=min(smallest,ln['size']);largest=max(largest,ln['size'])
                x1,y1,x2,y2=ln['bbox_render_hi']
                assert 20<=x1<x2<=492 and 18<=y1<y2<=366
                assert y1>=prev_y;prev_y=y2
            pagecounts[rid]+=1;off+=sz
        assert not pages.read(1) and not manifest.readline()
    assert off==(d/'pages.bin').stat().st_size
    for rid,rec in enumerate(corpus,1):
        assert source_pos[rid,'text']==len(tokens(rec['text']))
        assert pagecounts[rid]==records[rid-1]['page_count']
        rendered_fields=('book','chapter','title','reference','id','kind','text')
        rendered_values={as_str(rec.get(f)) for f in rendered_fields if (rid,f) in source_pos}
        for field in rendered_fields:
            if (rid,field) in source_pos:assert source_pos[rid,field]==len(tokens(rec.get(field)))
        # Required full metadata is either explicitly displayed or exactly
        # identical to another displayed field. No substring deduplication.
        for field in ('title','reference','id','kind'):
            value=as_str(rec.get(field))
            if value and not (field=='kind' and value=='hadith'):
                assert value in rendered_values,(rid,field,value)
        if rid==1 or rec['book']!=corpus[rid-2]['book']:
            assert as_str(rec['book']) in rendered_values
        if rid==1 or rec['book']!=corpus[rid-2]['book'] or rec['chapter']!=corpus[rid-2]['chapter']:
            assert as_str(rec['chapter']) in rendered_values
    assert body_count==s['source_body_tokens']
    out={'verified_pages':count,'verified_records':len(records),'verified_body_tokens':body_count,'body_size_min':smallest,'body_size_max':largest,'offsets':'PASS','record_spans':'PASS','glyph_bounds':'PASS','all_raw_bitmap_hashes':'PASS','source_token_order':'PASS','decoder':'Independent C' if a.fast else 'Independent Python'}
    (d/'independent-render-qa.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
    if tmp:tmp.cleanup()
if __name__=='__main__':main()
