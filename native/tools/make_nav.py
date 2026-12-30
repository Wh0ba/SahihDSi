#!/usr/bin/env python3
"""Generate compact offline navigation/label assets from renderer metadata.
Navigation labels can ellipsize. Never transforms scripture/hadith body.
"""
from pathlib import Path
import argparse, hashlib, json, struct, unicodedata
from fontTools.ttLib import TTFont
from PIL import ImageFont, ImageDraw, Image, features
ap=argparse.ArgumentParser();ap.add_argument("data",type=Path);ap.add_argument("output",type=Path);ap.add_argument("--app",required=True,choices=["HisnDSi","SahihDSi"]);a=ap.parse_args()
assert features.check_feature("raqm")
meta=json.loads((a.data/"metadata.json").read_text(encoding="utf-8"))
books=meta["books"];chapters=meta["chapters"];records=meta["records"]
assert [x["id"] for x in books]==list(range(1,len(books)+1))
assert [x["id"] for x in chapters]==list(range(1,len(chapters)+1))
assert [x["id"] for x in records]==list(range(1,len(records)+1))
assert books and chapters and records and len(books)<65536 and len(chapters)<65536
idx=(a.data/"index.bin").read_bytes()
magic,v,count=struct.unpack_from("<4sII",idx)
assert magic in (b"ARDI",b"ACDI") and v==1 and len(idx)==12+count*16
pages=list(struct.iter_unpack("<IIHHI",idx[12:]))
cursor=0
for r in records:
    start=r["first_page"];n=r["page_count"]
    assert start==cursor and n>0 and start+n<=count
    assert all(q[2:]==(r["book_id"],r["chapter_id"],r["id"]) for q in pages[start:start+n])
    cursor+=n
assert cursor==count
out=a.output;out.mkdir(parents=True,exist_ok=True)
labels=[]
def title(o):
    x=o.get("name","").strip()
    return x or "Untitled"
with (out/"nav.bin").open("wb") as f:
    f.write(struct.pack("<4sIIII",b"ARNV",1,len(books),len(chapters),len(records)))
    for b in books:
        ch=[x for x in chapters if x["book_id"]==b["id"]]
        assert ch and [x["id"] for x in ch]==list(range(ch[0]["id"],ch[0]["id"]+len(ch)))
        assert b["first_page"]==ch[0]["first_page"]
        f.write(struct.pack("<IIII",b["first_page"],ch[0]["id"],len(ch),len(labels)));labels.append(title(b))
    by_ch={}
    for r in records:by_ch.setdefault(r["chapter_id"],[]).append(r)
    for c in chapters:
        rr=by_ch[c["id"]]
        assert rr and all(r["book_id"]==c["book_id"] for r in rr)
        assert [r["id"] for r in rr]==list(range(rr[0]["id"],rr[0]["id"]+len(rr)))
        assert rr[0]["first_page"]==c["first_page"]
        f.write(struct.pack("<IIIII",c["first_page"],rr[0]["id"],len(rr),c["book_id"],len(labels)));labels.append(title(c))
    for r in records:f.write(struct.pack("<IIII",r["first_page"],r["page_count"],r["book_id"],r["chapter_id"]))
native=Path(__file__).resolve().parents[1]
def font_location(name,system):
    for path in (native/"fonts"/name,native.parent/"fonts"/name,Path(system)):
        if path.is_file():return str(path)
    raise FileNotFoundError(name)
font_path=font_location("Amiri-Regular.ttf","/usr/share/fonts/truetype/amiri/Amiri-Regular.ttf")
latin=font_location("DejaVuSans.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
fonts={}
cmaps={True:TTFont(font_path).getBestCmap(),False:TTFont(latin).getBestCmap()}
def get_font(sz,rtl):
    key=(sz,rtl)
    if key not in fonts:fonts[key]=ImageFont.truetype(font_path if rtl else latin,sz)
    return fonts[key]
def draw_label(text):
    # Labels are metadata only, not the source text contents.
    text=" ".join(text.split())
    rtl=any(unicodedata.bidirectional(c) in ("AL","R") for c in text)
    direction="rtl" if rtl else "ltr"
    missing={c for c in text if not c.isspace() and unicodedata.category(c)!="Cf" and ord(c) not in cmaps[rtl]}
    if missing:raise ValueError("Uncovered navigation label glyphs: "+repr(sorted(missing)))
    lang="ar" if rtl else "en"
    im=Image.new("L",(200,28))
    lines=None
    def width(s,font):return font.getlength(s,direction=direction,language=lang)
    for size in (16,15,14,13,12):
        font=get_font(size,rtl)
        if width(text,font)<=198:
            lines=[text];break
        words=text.split();parts=[];line=""
        for word in words:
            t=(line+" "+word).strip()
            if line and width(t,font)>198:parts.append(line);line=word
            else:line=t
        if line:parts.append(line)
        if len(parts)<=2 and all(width(x,font)<=198 for x in parts):
            boxes=[font.getbbox(x,direction=direction,language=lang) for x in parts]
            if sum(b[3]-b[1] for b in boxes)+1<=28:
                lines=parts;break
    if lines is None:
        font=get_font(12,rtl);cut=text
        while cut and width(cut+"…",font)>198:
            cut=cut[:-1]
            while cut and unicodedata.combining(cut[-1]):cut=cut[:-1]
        lines=[cut+"…"]
    boxes=[font.getbbox(x,direction=direction,language=lang) for x in lines]
    total=sum(b[3]-b[1] for b in boxes)+max(0,len(boxes)-1)
    y=max(0,(28-total)//2);d=ImageDraw.Draw(im)
    for ln,b in zip(lines,boxes):
        w=b[2]-b[0];x=198-w if rtl else 2
        d.text((x-b[0],y-b[1]),ln,font=font,fill=255,direction=direction,language=lang)
        y+=b[3]-b[1]+1
    c=[(q+8)//17 for q in im.getdata()]
    return bytes(c[n]|(c[n+1]<<4) for n in range(0,len(c),2))
with (out/"labels.bin").open("wb") as f:
    for label in labels:f.write(draw_label(label))
# Numeric source-label lookup, scoped per book; preserve all duplicates in corpus
# and choose first occurrence for a direct jump. Long malformed labels excluded.
source_map={}
corpus_path=a.data/"corpus.json"
if corpus_path.exists():
    corpus=json.loads(corpus_path.read_text(encoding="utf-8"))
    assert len(corpus)==len(records)
    for raw,m in zip(corpus,records):
        assert str(raw["id"])==str(m["source_id"]),(raw["id"],m["source_id"])
        n=raw.get("source_number")
        if a.app=="HisnDSi" and n is None and isinstance(raw["id"],int):n=raw["id"]
        label=str(n)
        if not label.isascii() or not label.isdigit() or len(label)>6:continue
        value=int(label);bid=m["book_id"]
        # Bounds are edition labels, not a universal hadith numbering system.
        bound=267 if a.app=="HisnDSi" else 7124 if raw["book"]=="صحيح البخاري" else 3033 if raw["book"]=="صحيح مسلم" else 100000
        if 1<=value<=bound:source_map.setdefault((bid,value),m["id"])
with (out/"numbers.bin").open("wb") as f:
    f.write(struct.pack("<4sII",b"ARNO",1,len(source_map)))
    for (bid,n),ordinal in sorted(source_map.items()):f.write(struct.pack("<III",bid,n,ordinal))
tag=int.from_bytes(hashlib.sha256(idx+(out/"nav.bin").read_bytes()+(out/"numbers.bin").read_bytes()).digest()[:4],"little")
print(f"Source number lookup: {len(source_map)} exact integer labels; first occurrence per collection")
print(f"Nav PASS {len(books)} books, {len(chapters)} chapters, {len(records)} records, {count} pages, tag {tag:08x}")
source=Path(__file__).resolve().parents[1]/"source"/"app_generated.h"
source.write_text(f"#pragma once\n#define APP_TAG 0x{tag:08x}u\n#define APP_EXPECT_PAGES {count}u\n#define APP_EXPECT_RECORDS {len(records)}u\n",encoding="ascii")
