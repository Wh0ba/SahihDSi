#!/usr/bin/env python3
"""Merge independent ARDI reader datasets without re-rasterizing source pages.

Inputs remain untouched. Output root receives concatenated source corpus with
per-segment original source hashes and complete remapped native index + metadata
+ QA line manifest. Every input corpus token retains the same display mapping.
"""
import argparse,hashlib,json,pathlib,shutil,struct
from collections import Counter
CAP=500*1024**2

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for v in iter(lambda:f.read(1024*1024),b''):h.update(v)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=pathlib.Path)
    ap.add_argument('inputs',nargs='+',type=pathlib.Path)
    a=ap.parse_args();out=(a.output/'data').resolve()
    sources=[(x/'data').resolve() for x in a.inputs]
    assert out not in sources and len(sources)>=2 and len(set(sources))==len(sources)
    if sum((d/'pages.bin').stat().st_size for d in sources)>CAP:
        raise SystemExit('Merged page data exceeds 500MiB budget; keep separate native readers.')
    out.mkdir(parents=True,exist_ok=True)
    assert not any((out/x).exists() for x in ('pages.bin','index.bin','metadata.json','corpus.json')), 'output already contains reader assets'
    corpus=[];meta={'books':[],'chapters':[],'records':[]};segments=[]
    pb=0;np=0;body_count=0;minsize=10**9;maxsize=0;fields=Counter()
    with (out/'pages.bin').open('wb') as pages,(out/'index.bin').open('wb') as index,(out/'line_manifest.jsonl').open('w',encoding='utf-8') as manifest:
        index.write(struct.pack('<4sII',b'ARDI',1,0))
        for d in sources:
            c=json.loads((d/'corpus.json').read_text('utf-8'))
            m=json.loads((d/'metadata.json').read_text('utf-8'))
            report=json.loads((d/'render-summary.json').read_text('utf-8'))
            assert sha(d/'corpus.json')==report['source_sha256']
            assert sha(d/'pages.bin')==report['pages_sha256']
            assert sha(d/'index.bin')==report['index_sha256']
            assert sha(d/'metadata.json')==report['metadata_sha256']
            assert len(c)==len(m['records'])==report['records']
            idx=(d/'index.bin').read_bytes()
            magic,version,count=struct.unpack('<4sII',idx[:12])
            assert (magic,version,count)==(b'ARDI',1,report['pages'])
            assert len(idx)==12+count*16
            bookbase=len(meta['books']);chapterbase=len(meta['chapters']);recordbase=len(corpus)
            segments.append({'source_corpus_sha256':report['source_sha256'],'source_pages_sha256':report['pages_sha256'],'source_index_sha256':report['index_sha256'],'first_page':np,'page_count':count,'first_record_id':recordbase+1,'record_count':len(c),'first_book_id':bookbase+1,'book_count':len(m['books']),'first_chapter_id':chapterbase+1,'chapter_count':len(m['chapters']),'page_data_offset':pb,'page_data_size':report['size_bytes']})
            for b in m['books']:meta['books'].append({**b,'id':b['id']+bookbase,'first_page':b['first_page']+np})
            for ch in m['chapters']:meta['chapters'].append({**ch,'id':ch['id']+chapterbase,'book_id':ch['book_id']+bookbase,'first_page':ch['first_page']+np})
            for r in m['records']:meta['records'].append({**r,'id':r['id']+recordbase,'book_id':r['book_id']+bookbase,'chapter_id':r['chapter_id']+chapterbase,'first_page':r['first_page']+np})
            corpus.extend(c)
            assert len(meta['books'])<=65535 and len(meta['chapters'])<=65535
            off=0
            with (d/'line_manifest.jsonl').open('r',encoding='utf-8') as srcmanifest:
                for i,(offset,size,bid,cid,rid) in enumerate(struct.iter_unpack('<IIHHI',idx[12:])):
                    assert offset==off and offset%4==0 and size%4==0 and 4<size<=30000
                    rec=m['records'][rid-1];assert (bid,cid)==(rec['book_id'],rec['chapter_id'])
                    index.write(struct.pack('<IIHHI',offset+pb,size,bid+bookbase,cid+chapterbase,rid+recordbase))
                    v=json.loads(next(srcmanifest));assert (v['offset'],v['size'],v['page'],v['book_id'],v['chapter_id'],v['record_id'])==(off,size,i,bid,cid,rid)
                    v['page']+=np;v['offset']+=pb;v['book_id']+=bookbase;v['chapter_id']+=chapterbase;v['record_id']+=recordbase
                    manifest.write(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n')
                    off+=size
                assert not srcmanifest.readline() and off==(d/'pages.bin').stat().st_size
            with (d/'pages.bin').open('rb') as srcpages:shutil.copyfileobj(srcpages,pages,1024*1024)
            pb+=off;np+=count;body_count+=report['source_body_tokens'];minsize=min(minsize,report['min_compressed_page']);maxsize=max(maxsize,report['max_compressed_page']);fields.update(report['rendered_field_tokens'])
        index.seek(0);index.write(struct.pack('<4sII',b'ARDI',1,np))
    (out/'corpus.json').write_text(json.dumps(corpus,ensure_ascii=False,separators=(',',':'))+'\n')
    (out/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':'))+'\n')
    (out/'segments.json').write_text(json.dumps(segments,ensure_ascii=False,indent=2)+'\n')
    report={'pages':np,'books':len(meta['books']),'chapters':len(meta['chapters']),'records':len(meta['records']),'source_body_tokens':body_count,'rendered_field_tokens':dict(fields),'size_bytes':pb,'page_index_bytes':12+16*np,'min_compressed_page':minsize,'max_compressed_page':maxsize,'pages_sha256':sha(out/'pages.bin'),'index_sha256':sha(out/'index.bin'),'metadata_sha256':sha(out/'metadata.json'),'source_sha256':sha(out/'corpus.json'),'segments_sha256':sha(out/'segments.json'),'lz10_roundtrip':'Original rendered and verified payloads preserved; independent merged verification required','source_token_mapping':'ALL remapped exact','segments':segments}
    (out/'render-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='segments'},indent=2))
if __name__=='__main__':main()
