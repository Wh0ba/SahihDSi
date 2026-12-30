#!/usr/bin/env python3
"""Shared exact-text Arabic reader page generator for HisnDSi/SahihDSi.

No generated religious content. Input is an audited source corpus JSON.
Native assets use 256x192, grayscale 4bpp, LZ10; index ARDI v1.
Every rendered token is verified from input; page starts retain global record ID.
"""
import argparse, ctypes, hashlib, json, pathlib, re, struct, subprocess, tempfile, time, unicodedata, os
from collections import Counter
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont, features, __version__ as pillow_version
from fontTools.ttLib import TTFont
import numpy as np

W,H,S=256,192,2
X0,X1,Y0,Y1=10,246,9,183
GAP=3*S
RAW=W*H//2
FONT_HASH='2444788b85996d795f0db7e14f3f6bfc3ea1c985e391267db0269b9e40f3447d'
BODY_SIZE=20
META_SIZE=16
COMPRESS=None
FONT_PATH=None
CMAP=None
FONTSET={}
MAX_BYTES=500*1024**2
FORMAT_FIELDS=('book','chapter','title','id','reference','kind','text')
opts={'language':'ar','anchor':'rs'}

def hashfile(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk)
    return h.hexdigest()

def decode_lz10(payload):
    assert payload[0]==0x10 and int.from_bytes(payload[1:4],'little')==RAW
    dst=bytearray();p=4
    while len(dst)<RAW:
        flags=payload[p];p+=1
        for bit in range(7,-1,-1):
            if len(dst)==RAW:break
            if flags&(1<<bit):
                a,b=payload[p:p+2];p+=2
                length=(a>>4)+3;dist=((a&15)<<8)+b+1
                assert 1<=dist<=len(dst) and len(dst)+length<=RAW
                chunk=dst[-dist:];dst.extend((chunk*((length+dist-1)//dist))[:length])
            else:dst.append(payload[p]);p+=1
    assert p<=len(payload) and len(payload)-p<4 and not any(payload[p:])
    return bytes(dst)

def normalize(value):
    # Metadata may be numbers. Exact source string retained after representation.
    if value is None:return ''
    if isinstance(value,(str,int)):return str(value)
    raise ValueError(f'expected metadata string/integer, got {type(value)}')

def words(text): return re.findall(r'\S+',text)
def bidi_dir(text):
    for c in text:
        d=unicodedata.bidirectional(c)
        if d in ('R','AL'):return 'rtl'
        if d=='L':return 'ltr'
    return 'rtl'

def init_worker(so,fontpath,body_size):
    global COMPRESS,FONT_PATH,CMAP,BODY_SIZE
    FONT_PATH=fontpath;BODY_SIZE=body_size
    CMAP=TTFont(fontpath).getBestCmap()
    COMPRESS=ctypes.CDLL(so).lz10
    COMPRESS.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
    COMPRESS.restype=ctypes.c_size_t

def font(size):
    if size not in FONTSET:
        FONTSET[size]=ImageFont.truetype(FONT_PATH,size*S,layout_engine=ImageFont.Layout.RAQM)
    return FONTSET[size]

@lru_cache(maxsize=120000)
def measure(t,size,d):
    return font(size).getlength(t,direction=d,language='ar')

@lru_cache(maxsize=30000)
def bbox(t,size,d):
    return font(size).getbbox(t,direction=d,**opts)

def make_lines(field,text,size):
    """Split only at whitespace token boundaries. Newline paragraph boundaries
    retained; separators rendered minimally, all non-whitespace tokens exact."""
    source_words=words(text); source_pos=0; lines=[]
    maxw=(X1-X0)*S
    for para in text.splitlines() or [text]:
        tokens=words(para)
        if not tokens:continue
        direction=bidi_dir(para)
        # Isolated punctuation stays with preceding token where practical.
        groups=[]
        for token in tokens:
            if groups and not any(unicodedata.category(c)[0] in ('L','N') for c in token):
                groups[-1].append(token)
            else:groups.append([token])
        pending=[]; pending_width=0.0
        def emit(pend):
            nonlocal source_pos
            if not pend:return
            t=' '.join(pend); fs=size
            b=bbox(t,fs,direction)
            # Long unbroken source tokens never split or truncate. Smaller type
            # only for this line. Fail explicitly if even 10 px cannot fit.
            while b[2]-b[0]>maxw and fs>10:
                fs-=1;b=bbox(t,fs,direction)
            if b[2]-b[0]>maxw:raise ValueError(f'oversized token {field} {t!r}')
            n=len(pend)
            assert pend==source_words[source_pos:source_pos+n]
            assert b[3]-b[1]<=(Y1-Y0)*S
            lines.append({'field':field,'start':source_pos,'end':source_pos+n,'text':t,'size':fs,'dir':direction,'bbox_font':list(b)})
            source_pos+=n
        for group in groups:
            gt=' '.join(group);gw=measure(gt,size,direction)
            if pending:
                estimate=pending_width+measure(' ',size,direction)+gw
                if estimate>maxw-4:
                    # Bidi shaping may shrink line enough, so check exact bbox.
                    test=' '.join(pending+group);b=bbox(test,size,direction)
                    if b[2]-b[0]>maxw:emit(pending);pending=[];pending_width=0.0
                if pending:
                    pending_width+=measure(' ',size,direction)+gw;pending.extend(group)
                else:pending=group[:];pending_width=gw
            else:pending=group[:];pending_width=gw
            # Validate exact width near each boundary. This avoids reducing
            # unrelated words to small type in an unexpectedly wide bidi line.
            if len(pending)>len(group) and pending_width>maxw+2:
                old=pending[:-len(group)];emit(old);pending=group[:];pending_width=gw
        emit(pending)
    assert source_pos==len(source_words)
    for ln in lines:
        assert ln['text']==' '.join(source_words[ln['start']:ln['end']])
    return lines

def render_record(item):
    rid,raw,fields=item
    lines=[]
    coverage={}
    for field in fields:
        text=raw[field]
        if text and words(text):
            missing={ord(c) for c in text if not c.isspace() and ord(c) not in CMAP}
            if missing:raise ValueError(f'Missing font codepoint(s) in record {rid} field {field}: {[hex(c) for c in sorted(missing)]}')
            section=make_lines(field,text,BODY_SIZE if field=='text' else META_SIZE)
            assert section
            # A little separation between heading metadata and body.
            section[-1]['section_end']=True;lines.extend(section)
            coverage[field]=len(words(text))
    assert lines and any(l['field']=='text' for l in lines)
    # Preserve section starts and all source tokens. A page can have a header
    # only for exceptionally long metadata, but does not become blank.
    pages=[];pag=[];used=0;prev=None
    for ln in lines:
        b=ln['bbox_font'];h=b[3]-b[1]
        gap=(GAP+(3*S if prev and prev.get('section_end') else 0)) if pag else 0
        if pag and used+gap+h>(Y1-Y0)*S:
            pages.append(pag);pag=[];used=0;gap=0
        ln['gap']=gap;used+=gap+h;pag.append(ln);prev=ln
    if pag:pages.append(pag)
    result=[]
    for ls in pages:
        im=Image.new('L',(W*S,H*S),0);d=ImageDraw.Draw(im)
        d.rectangle((4*S,4*S,(W-5)*S,(H-5)*S),outline=38,width=S)
        d.rectangle((6*S,6*S,(W-7)*S,(H-7)*S),outline=20,width=1)
        y=Y0*S
        for ln in ls:
            b=ln['bbox_font'];y+=ln['gap']
            x=X1*S-b[2] # consistent right alignment for Arabic and reference strings
            baseline=y-b[1]
            actual=(x+b[0],baseline+b[1],x+b[2],baseline+b[3])
            assert actual[0]>=X0*S and actual[2]<=X1*S and actual[1]>=Y0*S and actual[3]<=Y1*S,actual
            d.text((x,baseline),ln['text'],font=font(ln['size']),fill=255 if ln['field']=='text' else 205,direction=ln['dir'],**opts)
            assert im.crop(actual).getextrema()[1]>60
            ln['bbox_render_hi']=actual;y=actual[3]
        small=im.resize((W,H),Image.Resampling.LANCZOS)
        pix=(np.asarray(small,dtype=np.uint16)+8)//17
        packed=(pix[:,0::2]|(pix[:,1::2]<<4)).astype(np.uint8).tobytes()
        out=ctypes.create_string_buffer(30000)
        n=COMPRESS(packed,RAW,out,len(out));assert 4<n<=30000 and n%4==0
        comp=out.raw[:n]
        assert decode_lz10(comp)==packed
        result.append((comp,hashlib.sha256(packed).hexdigest(),ls))
    return rid,result,coverage

def preview_page(payload,path):
    packed=np.frombuffer(decode_lz10(payload),dtype=np.uint8).reshape(H,W//2)
    pix=np.empty((H,W),dtype=np.uint8);pix[:,0::2]=packed&15;pix[:,1::2]=packed>>4
    bg=np.array([250,243,221],dtype=np.int16);fg=np.array([21,38,34],dtype=np.int16)
    rgb=(bg+(fg-bg)*pix[:,:,None].astype(np.int16)//15).astype(np.uint8)
    Image.fromarray(rgb,'RGB').save(path)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('project',type=pathlib.Path)
    ap.add_argument('--corpus',type=pathlib.Path)
    ap.add_argument('--body-size',type=int,default=20,choices=(18,19,20,21,22))
    ap.add_argument('--workers',type=int,default=min(6,os.cpu_count() or 1))
    ap.add_argument('--reference-after-body',action='store_true',help='Place full source references after body, suitable for duaa books with long footnotes')
    ap.add_argument('--sample-per-book',type=int,default=0,help='Empirical storage sampling across each book; output sample-report.json only')
    a=ap.parse_args()
    data=a.project/'data';preview=a.project/'preview';data.mkdir(parents=True,exist_ok=True);preview.mkdir(parents=True,exist_ok=True)
    root=pathlib.Path(__file__).resolve().parents[1]
    fontpath=root/'fonts'/'Amiri-Regular.ttf';source=a.corpus or (data/'corpus.json')
    assert hashfile(fontpath)==FONT_HASH and features.check('raqm')
    corpus=json.loads(source.read_text('utf-8'))
    assert isinstance(corpus,list) and corpus
    assert len(corpus)<=0xffffffff
    books=[];chapters=[];records=[];items=[]
    # Track each metadata label, but render full book/chapter heading exactly
    # on the first record in its sequence. If a later record repeats the same
    # labels, keep them in record metadata without redundantly drawing them.
    last_book=None;last_chapter=None
    for i,obj in enumerate(corpus,1):
        assert isinstance(obj,dict)
        raw={f:normalize(obj.get(f,'')) for f in FORMAT_FIELDS}
        assert raw['book'] and raw['chapter'] and raw['id'] and words(raw['text']),f'empty required field {i}'
        fields=[]
        if raw['book']!=last_book:
            books.append({'id':len(books)+1,'name':raw['book'],'first_page':None})
            last_book=raw['book'];last_chapter=None;fields.append('book')
        b_id=books[-1]['id']
        if raw['chapter']!=last_chapter:
            chapters.append({'id':len(chapters)+1,'book_id':b_id,'name':raw['chapter'],'first_page':None})
            last_chapter=raw['chapter'];fields.append('chapter')
        c_id=chapters[-1]['id']
        # Full record title, ID and reference are shown explicitly in heading.
        # Exact identical values can share one rendered line; source metadata
        # remains present. No substring-based deduplication.
        for field in ('title','reference','id','kind'):
            if raw[field] and not (field=='kind' and raw[field]=='hadith') and raw[field] not in [raw[x] for x in fields]:
                fields.append(field)
        fields.append('text')
        if a.reference_after_body and 'reference' in fields:
            fields.remove('reference');fields.append('reference')
        rec={'id':i,'source_id':raw['id'],'book_id':b_id,'chapter_id':c_id,'title':raw['title'],'reference':raw['reference'],'kind':raw['kind'],'first_page':None,'page_count':None}
        records.append(rec)
        items.append((i,raw,fields))
    assert len(books)<=65535 and len(chapters)<=65535
    cm=TTFont(fontpath).getBestCmap()
    missing=Counter(ord(c) for _,raw,_ in items for value in raw.values() for c in value if not c.isspace() and ord(c) not in cm)
    if missing:raise ValueError(f'Font missing source codepoints: {[(hex(k),v) for k,v in missing.items()]}')
    print('Corpus',len(books),'books',len(chapters),'chapters',len(records),'records',sum(len(words(x[1]['text'])) for x in items),'body words',flush=True)
    t0=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='reader-render-') as td:
        so=pathlib.Path(td)/'lz10.so'
        subprocess.run(['cc','-O3','-std=c99','-shared','-fPIC',str(root/'tools'/'lz10.c'),'-o',str(so)],check=True)
        with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(str(so),str(fontpath),a.body_size)) as pool:
            if a.sample_per_book:
                stats=[];estimated_total=0
                for b in books:
                    rr=[i for i in items if records[i[0]-1]['book_id']==b['id']]
                    count=min(a.sample_per_book,len(rr))
                    ii=sorted(set(round(k*(len(rr)-1)/max(1,count-1)) for k in range(count)))
                    chosen=[rr[k] for k in ii]
                    sampled=[] 
                    for rid,pages,cov in pool.map(render_record,chosen,chunksize=2):
                        sampled.append((rid,len(pages),sum(len(p[0]) for p in pages),cov['text']))
                    sample_bytes=sum(x[2] for x in sampled)
                    estimate=int(sample_bytes/len(sampled)*len(rr));estimated_total+=estimate
                    stats.append({'book':b['name'],'records_total':len(rr),'sample_count':len(sampled),'sample_pages':sum(x[1] for x in sampled),'sample_bytes':sample_bytes,'sample_body_words':sum(x[3] for x in sampled),'estimate_bytes':estimate,'samples':sampled})
                report={'body_size':a.body_size,'books':stats,'estimate_bytes':estimated_total,'estimate_mib':estimated_total/1024**2,'estimated_plus_20_percent':estimated_total*1.2}
                (data/'sample-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
                print(json.dumps({k:v for k,v in report.items() if k!='books'},indent=2));return
            off=0;pg=0;bodywords=0;min_size=10**9;max_size=0;previews=0;fields_count=Counter()
            with (data/'pages.bin').open('wb') as fpages,(data/'index.bin').open('wb') as findex,(data/'line_manifest.jsonl').open('w',encoding='utf-8') as fmanifest:
                findex.write(struct.pack('<4sII',b'ARDI',1,0))
                for base in range(0,len(items),96):
                    batch=items[base:base+96]
                    for expected,(rid,pages,cov) in enumerate(pool.map(render_record,batch,chunksize=2),base+1):
                        assert rid==expected and 1<=rid<=len(records)
                        rec=records[rid-1];assert rec['first_page'] is None
                        rec['first_page']=pg;rec['page_count']=len(pages)
                        bk=books[rec['book_id']-1];ch=chapters[rec['chapter_id']-1]
                        if bk['first_page'] is None:bk['first_page']=pg
                        if ch['first_page'] is None:ch['first_page']=pg
                        for field,n in cov.items():fields_count[field]+=n
                        bodywords+=cov['text']
                        for p,(comp,h,ls) in enumerate(pages):
                            n=len(comp)
                            assert off+n<=MAX_BYTES,'ROM page storage exceeds 500MiB safety budget'
                            findex.write(struct.pack('<IIHHI',off,n,rec['book_id'],rec['chapter_id'],rid))
                            fpages.write(comp)
                            # Compact exact line source mapping for independent QA.
                            fmanifest.write(json.dumps({'page':pg,'record_id':rid,'book_id':rec['book_id'],'chapter_id':rec['chapter_id'],'offset':off,'size':n,'raw_sha256':h,'lines':ls},ensure_ascii=False,separators=(',',':'))+'\n')
                            if (rid<=3 and p<2) or (rid==len(items) and p==len(pages)-1) or (rid in (len(items)//3,len(items)*2//3) and p==0):
                                preview_page(comp,preview/f'page-{pg+1:06d}-record-{rid:05d}.png');previews+=1
                            off+=n;pg+=1;min_size=min(min_size,n);max_size=max(max_size,n)
                    if base%480==0:print('Rendered records',base+len(batch),'/',len(items),'pages',pg,'MiB',round(off/1024**2,1),'seconds',round(time.monotonic()-t0,1),flush=True)
                findex.seek(0);findex.write(struct.pack('<4sII',b'ARDI',1,pg))
    expected_body=sum(len(words(x[1]['text'])) for x in items)
    assert bodywords==expected_body
    metadata={'books':books,'chapters':chapters,'records':records}
    (data/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,separators=(',',':'))+'\n')
    summary={'pages':pg,'books':len(books),'chapters':len(chapters),'records':len(records),'source_body_tokens':bodywords,'rendered_field_tokens':dict(fields_count),'render_px':a.body_size,'metadata_px':META_SIZE,'reference_after_body':a.reference_after_body,'supersample':S,'size_bytes':off,'page_index_bytes':12+16*pg,'min_compressed_page':min_size,'max_compressed_page':max_size,'pages_sha256':hashfile(data/'pages.bin'),'index_sha256':hashfile(data/'index.bin'),'metadata_sha256':hashfile(data/'metadata.json'),'source_sha256':hashfile(source),'font_sha256':FONT_HASH,'raqm':features.version('raqm'),'pillow':pillow_version,'lz10_roundtrip':'ALL','source_token_mapping':'ALL','preview_count':previews}
    (data/'render-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
