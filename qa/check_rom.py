"""Verify actual NitroFS length, path bounds, and SHA-256 against rendered data."""
from pathlib import Path
import hashlib,mmap,struct,sys
root=Path(sys.argv[1])
rompath=Path(sys.argv[2]) if len(sys.argv)>2 else root/'native'/(root.name+'.nds')
def sumfile(p):
    return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
with rompath.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as rom:
    assert len(rom)>=0x200
    assert rom[0x12] in (0,2,3)
    fntoff,fntsize,fatoff,fatsize=struct.unpack_from('<IIII',rom,0x40)
    assert fntoff+fntsize<=len(rom) and fatoff+fatsize<=len(rom) and fatsize%8==0
    fnt=rom[fntoff:fntoff+fntsize]
    fat=list(struct.iter_unpack('<II',rom[fatoff:fatoff+fatsize]))
    files={}; seen=set()
    def walk(did, prefix):
        assert did>=0xf000 and did not in seen
        seen.add(did); off,fid,_=struct.unpack_from('<IHH',fnt,(did-0xf000)*8)
        while True:
            c=fnt[off];off+=1
            if not c:break
            n=c&127;assert n
            name=fnt[off:off+n].decode('ascii');off+=n
            assert '/' not in name
            if c&128:
                child=struct.unpack_from('<H',fnt,off)[0];off+=2
                walk(child,prefix+name+'/')
            else:
                start,end=fat[fid];fid+=1
                assert 0<=start<=end<=len(rom)
                files[prefix+name]=(start,end)
    walk(0xf000,'')
    for name,(start,end) in sorted(files.items()):
        print(name,end-start)
    for name in ['index.bin','pages.bin','nav.bin','labels.bin','numbers.bin','atlas.bin']:
        assert name in files
        s,e=files[name]
        candidates=[root/'data'/name,root/'native'/'nitrofs'/name]
        src=next(p for p in candidates if p.exists())
        assert e-s==src.stat().st_size
        digest=hashlib.sha256(memoryview(rom)[s:e]).hexdigest()
        assert digest==sumfile(src),name
        print('PASS exact packaged',name,digest)
    print('PASS ROM unit code',hex(rom[0x12]))
    print('ROM',len(rom),'bytes',sumfile(rompath))
