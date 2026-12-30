# Shared DSi Islamic reader page generator
Input: per-app data/corpus.json, ordered array records:
`{book,chapter,title,id,text,reference,kind?}`. Values exact source
strings (ID may be integer). Nonempty book/chapter/id/text required.
Input text and metadata are not translated, normalized, diacritized or synthesized.
Display preserves source token ordering and whitespace word boundaries;
paragraph line breaks survive. Consecutive repeated chapter/book headings
are rendered only once per sequence in the first entry and preserved
in metadata. Full title/reference/ID appear at record start. Non-hadith
kind (e.g. preface, heading, context, variant) is rendered when supplied.
Exactly repeated values within one header can share a line. No part
of the Arabic reading body is deduplicated or omitted.

Build: Python 3.10+, Pillow RAQM, NumPy, fontTools, C compiler.
```
python tools/render_reader.py /tmp/HisnDSi --workers 6
python tools/render_reader.py /tmp/SahihDSi --workers 6
```
Body 20px Arabic, metadata 16px, supersampling 2x.
The Amiri-Regular font's Unicode cmap must cover all source codepoints.
Each record starts a separate page and exact body token mapping is checked.
All LZ10 payloads independently decompressed and checked against original
bitmap. Metadata and line manifests are included for QA, not needed in ROM.

Native files:
- pages.bin: concatenated, 4-byte-padded Nintendo LZ10 streams.
  Decompressed size fixed 24,576 bytes. 256×192, row-major 4bpp, even x
  lower nibble, odd x upper, 0 background, 15 full ink.
- index.bin: 12-byte <4sII header magic ARDI, v1, page count.
  16-byte <IIHHI per record offset in pages.bin, compressed size incl pad,
  global 1-based book_id, global 1-based chapter_id, global 1-based record_id.
- metadata.json: books {id,name,first_page}, chapters {id,book_id,name,first_page},
  records {id,source_id,book_id,chapter_id,title,reference,kind,first_page,page_count}.
  first_page is zero-based. Full source metadata remains available.
- line_manifest.jsonl: one line per screen page. Native file offset/size,
  raw bitmap SHA-256, lines with field,start,end, exact displayed text, type size,
  bidi direction and rendered high-res pixel bounds. start/end are zero-based
  half-open token indices into named exact source field. Each source body token
  has exactly one render mapping.

Amiri Regular v1.003, official revision 0584b05dc23b1d2777bdbea1aafb59b24ae15627:
https://github.com/aliftype/amiri/blob/0584b05dc23b1d2777bdbea1aafb59b24ae15627/fonts/Amiri-Regular.ttf
SHA-256 2444788b85996d795f0db7e14f3f6bfc3ea1c985e391267db0269b9e40f3447d.
SIL OFL 1.1, see fonts/OFL.txt. Font unchanged, pre-rendered bitmap output.

No claim of scholarly validation is implied: this is a technical layout and
source-integrity process, not a religious edition certification.

For Hisn, use the final reading-focused layout option so lengthy references follow
the actual invocation:
```
python tools/render_reader.py /tmp/HisnDSi --workers 5 --reference-after-body
python tools/verify_reader.py /tmp/HisnDSi --fast
```

For Sahih main + independently source-verified selections:
```
python tools/render_reader.py /tmp/SahihDSi --workers 6
mkdir -p /tmp/SahihSupplement/data
cp /tmp/SahihDSi/data/supplement.json /tmp/SahihSupplement/data/corpus.json
python tools/render_reader.py /tmp/SahihSupplement --workers 6
python tools/merge_reader.py /tmp/SahihDSiMerged /tmp/SahihDSi /tmp/SahihSupplement
python tools/verify_reader.py /tmp/SahihDSiMerged --fast
```
Merge does not modify or re-render source pages. It stream-concatenates native
payloads, remaps IDs/offsets and metadata/manifest page references, and rejects
page storage above 500 MiB. segments.json records separate source corpus/hash
and source page/index hashes plus exact contiguous record/page spans.
The verifier can run independent Python LZ10 decoding, or `--fast` uses a
separately implemented bounded C decoder (lz10_verify.c) and checks every raw
bitmap hash, source field token order, native index span and page bounds.
