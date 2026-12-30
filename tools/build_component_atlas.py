#!/usr/bin/env python3
"""Convert verified baseline Arabic page rasters to exact reusable ink-component atlas.
No visual or textual changes. Each page's original 4bpp pixels must reconstruct
byte-for-byte from its connected components. Output ACMP/ACDI for native C renderer.
"""
import argparse, hashlib, json, struct, pathlib, ctypes, subprocess, os, time, tempfile, concurrent.futures, shutil
RAW=24576
D=None; F=None; DECODE=None; EXTRACT=None; IDX=None
def hfile(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def init(inp,lib1,lib2):
    global D,F,DECODE,EXTRACT,IDX
    D=pathlib.Path(inp)
    IDX=list(struct.iter_unpack('<IIHHI',(D/'index.bin').read_bytes()[12:]))
    F=(D/'pages.bin').open('rb')
    DECODE=ctypes.CDLL(lib1).verify_decode
    DECODE.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];DECODE.restype=ctypes.c_int
    EXTRACT=ctypes.CDLL(lib2).component_extract
    EXTRACT.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];EXTRACT.restype=ctypes.c_size_t
def extract(i):
    off,n,*_=IDX[i];F.seek(off);blob=F.read(n)
    raw=ctypes.create_string_buffer(RAW);assert DECODE(blob,len(blob),raw,RAW)==1
    out=ctypes.create_string_buffer(512*1024);n=EXTRACT(raw,out,len(out));assert n>0,(i,'extract reconstruction failure')
    return i,out.raw[:n]
def main():
    a=argparse.ArgumentParser()
    a.add_argument('baseline',type=pathlib.Path)
    a.add_argument('project',type=pathlib.Path)
    a.add_argument('--workers',type=int,default=4)
    a=a.parse_args()
    src=a.baseline/'data';dst=a.project/'data';dst.mkdir(parents=True,exist_ok=True)
    idx=(src/'index.bin').read_bytes();magic,ver,count=struct.unpack_from('<4sII',idx)
    assert magic==b'ARDI' and ver==1 and len(idx)==12+count*16
    records=list(struct.iter_unpack('<IIHHI',idx[12:]))
    base_summary=json.loads((src/'render-summary.json').read_text())
    assert base_summary['pages']==count and base_summary['pages_sha256']==hfile(src/'pages.bin') and base_summary['index_sha256']==hfile(src/'index.bin')
    for fn in ('metadata.json','corpus.json'):
        shutil.copyfile(src/fn,dst/(fn+'.partial'))
    here=pathlib.Path(__file__).resolve().parent
    started=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='component-build-') as tmp:
        p=pathlib.Path(tmp);dso=p/'dec.so';cso=p/'cmp.so'
        subprocess.run(['cc','-O3','-std=c99','-shared','-fPIC',str(here/'lz10_verify.c'),'-o',str(dso)],check=True)
        subprocess.run(['cc','-O3','-std=c99','-shared','-fPIC',str(here/'component_extract.c'),'-o',str(cso)],check=True)
        table={}; glyphs=[]; commands=0; max_cmds=0; offset=0; dict_bytes=0
        with (dst/'pages.bin.partial').open('wb') as pg,(dst/'index.bin.partial').open('wb') as index, concurrent.futures.ProcessPoolExecutor(max_workers=a.workers,initializer=init,initargs=(str(src),str(dso),str(cso))) as pool:
            index.write(struct.pack('<4sII',b'ACDI',1,count))
            for start in range(0,count,512):
                for i,blob in pool.map(extract,range(start,min(start+512,count)),chunksize=16):
                    page=bytearray(4);cur=0;num=0
                    while cur<len(blob):
                        x,y,w,h,n=struct.unpack_from('<BBHHH',blob,cur);cur+=8
                        assert w and h and w+x<=256 and h+y<=192 and n==(w*h+1)//2
                        mask=blob[cur:cur+n];cur+=n;assert len(mask)==n
                        key=(w,h,mask)
                        gid=table.get(key)
                        if gid is None:
                            gid=len(glyphs);assert gid<0x1000000
                            table[key]=gid;glyphs.append(key);dict_bytes+=n+12
                        page.extend(gid.to_bytes(3,'little'));page.extend((x,y));num+=1
                    assert cur==len(blob) and 0<num<=4096
                    struct.pack_into('<HH',page,0,num,0)
                    pg.write(page)
                    _,_,bid,cid,rid=records[i]
                    index.write(struct.pack('<IIHHI',offset,len(page),bid,cid,rid))
                    offset+=len(page);commands+=num;max_cmds=max(max_cmds,num)
                    if (i+1)%5000==0 or i+1==count:
                        print(f'{i+1}/{count} pages, {len(glyphs)} unique components, atlas {dict_bytes/2**20:.2f} MiB, commands {offset/2**20:.2f} MiB, elapsed {time.monotonic()-started:.1f}s',flush=True)
        with (dst/'atlas.bin.partial').open('wb') as atlas:
            atlas.write(struct.pack('<4sII',b'ACMP',1,len(glyphs)))
            addr=12+12*len(glyphs)
            for w,h,mask in glyphs:
                atlas.write(struct.pack('<IIHH',addr,len(mask),w,h));addr+=len(mask)
            for _,_,mask in glyphs:atlas.write(mask)
        summary={**base_summary,'format':'ACMP v1 exact connected-component atlas','baseline_pages_sha256':base_summary['pages_sha256'],'baseline_index_sha256':base_summary['index_sha256'],'original_bitmap_fidelity':'each page byte-for-byte checked during component extraction; independent native decoder QA follows','atlas_components':len(glyphs),'commands_total':commands,'max_commands_per_page':max_cmds,'size_bytes':offset,'atlas_bytes':(dst/'atlas.bin.partial').stat().st_size,'pages_sha256':hfile(dst/'pages.bin.partial'),'index_sha256':hfile(dst/'index.bin.partial'),'atlas_sha256':hfile(dst/'atlas.bin.partial'),'metadata_sha256':hfile(dst/'metadata.json.partial'),'source_sha256':hfile(dst/'corpus.json.partial')}
        (dst/'render-summary.json.partial').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
        assert summary['size_bytes']+summary['atlas_bytes']<95*2**20,summary
        for fn in ('metadata.json','corpus.json','atlas.bin','index.bin','pages.bin','render-summary.json'):
            os.replace(dst/(fn+'.partial'),dst/fn)
        print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
