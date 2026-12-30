#!/usr/bin/env python3
"""Derive ordered reader records from pinned OpenITI classical Sahih editions."""
import json,re,hashlib,bisect,unicodedata
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
SOURCE=DATA/'source'
SPEC=[
 ('bukhari','صحيح البخاري','طبعة البغا','0256Bukhari.Sahih.JK000110-ara1.completed'),
 ('muslim','صحيح مسلم','ترقيم عبد الباقي','0261Muslim.Sahih.JK000109-ara1'),
]
TECH_PAGE=re.compile(r'PageV(\d+)P(\d+)')
TECH_MS=re.compile(r'(?<!\w)ms\d+(?!\w)')
# Discard only source-specific control tokens, not Arabic letters.
TECH_Q=re.compile(r'@(QB|QE)@')
# JK's recurring numeric separator, usually after the numbered report.
TECH_SEPARATOR=re.compile(r'\\\s*1\s*\\')
def arabic_chars(s):
    return ''.join(c for c in s if '\u0600'<=c<='\u06ff' or '\u0750'<=c<='\u077f' or '\u08a0'<=c<='\u08ff')
def clean(s):
    s=TECH_PAGE.sub(' ',s)
    s=TECH_MS.sub(' ',s)
    s=TECH_Q.sub(' ',s)
    s=TECH_SEPARATOR.sub(' ',s)
    return ' '.join(s.split())
def normalize_heading(s): return clean(s)
def read_source(tag,book,edition,filename):
    raw=(SOURCE/filename).read_bytes()
    text=raw.decode('utf-8-sig')
    offset=text.index('#META#Header#End#')+len('#META#Header#End#')
    body=text[offset:]
    n0=text[:offset].count('\n')+1
    lines=body.splitlines()
    marker_positions=[]; marker_values=[]
    for l,line in enumerate(lines):
        for pm in TECH_PAGE.finditer(line):
            v,p=map(int,pm.groups())
            if v>0 or p>0: marker_positions.append(l);marker_values.append((v,p))
    groups=[]; cur=None
    for li,line in enumerate(lines):
        if tag=='bukhari': h=re.match(r'^###\s+(\|+)\s*(.*)$',line); desc=h.group(2) if h else ''
        else: h=re.match(r'^#\s*\|\s*1\s*(.*)$',line); desc=h.group(1) if h else ''
        num=re.match(r'^#\s+(\d+)\s+(.*)$',line)
        if h:
            if cur:groups.append(cur)
            level=len(h.group(1)) if tag=='bukhari' else (1 if re.match(r'^\(\s*(?:\d+\s+)?كتاب\s+',desc) else 2)
            cur={'type':'heading','num':'','level':level,'start':li,'end':li,'parts':[desc]}
        elif num:
            if cur: groups.append(cur)
            cur={'type':'numbered','num':num.group(1),'level':0,'start':li,'end':li,'parts':[num.group(2)]}
        else:
            # Any nonnumbered paragraphs after a numbered report remain contiguous
            # in that source record (may contain contextual author observations).
            # A separate unnumbered context follows a heading, rather than treating
            # an annotated chapter title as prophetic speech.
            if line.startswith('#'):
                value=re.sub(r'^#\s*','',line)
                if cur and cur['type']=='heading':
                    groups.append(cur);cur=None
            elif line.startswith('~~'):
                value=line[2:]
            else:
                value=line
                assert not line.strip() or line.strip().startswith('PageV'),(filename,li,line[:80])
            if cur is None:
                cur={'type':'context','num':'','level':0,'start':li,'end':li,'parts':[]}
            cur['parts'].append(value)
            cur['end']=li
    if cur: groups.append(cur)
    # Source coverage: every Arabic character of the entire source body must
    # remain somewhere in exactly one ordered emitted record.
    raw_arabic=arabic_chars(body)
    output_arabic=[]
    chapter='مقدمة الكتاب'; title=chapter
    preface=True
    numbered=Counter(); ids=set(); kinds=Counter(); records=[]; headingcount=0
    for g in groups:
        cleantext=clean(' '.join(g['parts']))
        if not cleantext:
            assert not arabic_chars(' '.join(g['parts']))
            continue
        num=g['num']; count=0
        if g['type']=='heading':
            if g['level']==1:
                chapter=cleantext
                title=cleantext
                preface=False
            else:
                title=cleantext
            kind='heading'
        elif num:
            numbered[num]+=1;count=numbered[num]
            kind='preface' if preface else ('hadith' if count==1 else 'variant')
        else:kind='preface' if preface else 'context'
        # Source page tags denote page endings. The earliest page ending at or
        # after the segment start is the approximate printed first page.
        a=bisect.bisect_left(marker_positions,g['start'])
        b=bisect.bisect_left(marker_positions,g['end'])
        if a<len(marker_values): startpage=marker_values[a]
        else:startpage=marker_values[-1]
        if b<len(marker_values): endpage=marker_values[b]
        else:endpage=marker_values[-1]
        page='ج '+str(startpage[0])+' ص '+str(startpage[1])
        if startpage!=endpage:page+=' إلى ج '+str(endpage[0])+' ص '+str(endpage[1])
        rid=f'{tag}-{len(records)+1:05d}'
        ref=edition+'، '
        if num:ref+='رقم المصدر '+num+(f'، ورود {count}' if count>1 else '')+'، '
        ref+=page
        if kind=='preface':ref+='، مقدمة'
        if kind=='heading':ref+='، عنوان'
        if kind=='context':ref+='، سياق'
        record={'book':book,'chapter':chapter,'title':title,'id':rid,'text':cleantext,'reference':ref,
                'kind':kind,'source_number':num or None,'source_occurrence':count or None,
                'source_uri':filename,'source_lines':[n0+g['start'],n0+g['end']],
                'printed_pages':[list(startpage),list(endpage)]}
        assert rid not in ids;ids.add(rid);kinds[kind]+=1
        output_arabic.append(arabic_chars(cleantext));records.append(record)
    assert ''.join(output_arabic)==raw_arabic, f'Arabic character coverage mismatch {filename}: {len("".join(output_arabic))} / {len(raw_arabic)}'
    # No accidental tokens, HTML tags, or synthetic scripture.
    assert all(not re.search(r'PageV\d+P\d+|(?<!\w)ms\d+|@(QB|QE)@',r['text']) for r in records)
    report={'source_uri':filename,'source_sha256':hashlib.sha256(raw).hexdigest(),'source_bytes':len(raw),
      'records':len(records),'numbered_source_records':sum(numbered.values()),'distinct_raw_numbers':len(numbered),
      'repeated_number_occurrences':sum(v-1 for v in numbered.values()),'counts_by_kind':dict(kinds),
      'chapter_count':len({x['chapter'] for x in records}),'arabic_codepoints_preserved':len(raw_arabic),
      'labels_complete_in_expected_ranges': None,'outlier_labels':sorted(n for n in numbered if int(n)>10000),
      'max_record_chars':max(len(x['text']) for x in records),'numbered_duplicates':{n:v for n,v in numbered.items() if v>1}}
    max_expected=7124 if tag=='bukhari' else 3033
    report['missing_expected_numeric_labels']=sorted(set(range(1,max_expected+1))-{int(n) for n in numbered})
    report['labels_complete_in_expected_ranges']=not report['missing_expected_numeric_labels']
    return records,report

allrecords=[]; reports=[]
for spec in SPEC:
    c,r=read_source(*spec);allrecords+=c;reports.append(r)
out=DATA/'corpus.json'
out.write_text(json.dumps(allrecords,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
summary={'source_commit':(SOURCE/'COMMIT.txt').read_text().strip(),'records':len(allrecords),'corpus_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'corpus_bytes':out.stat().st_size,'sources':reports}
(DATA/'verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({**summary,'sources':[{k:v for k,v in r.items() if k!='numbered_duplicates'} for r in reports]},ensure_ascii=False,indent=2))
