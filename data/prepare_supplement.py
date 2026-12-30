import json,collections, pathlib,re,unicodedata,hashlib,sys
BASE=pathlib.Path(__file__).parent/'supplement-source'
ALLOWED={'Sahih','Hasan Sahih'}
books={'abudawud':'سنن أبي داود','ibnmajah':'سنن ابن ماجه','tirmidhi':'جامع الترمذي','nasai':'سنن النسائي (المجتبى)'}
number_re=re.compile(r'^###\s+\|+\s+(\d+)(?:\s+ms\d+)?(?:\s*[-–ـ])?\s*$')
paragraph_number_re=re.compile(r'^(?:#|~~)\s*(\d+)\s*(?:[-–ـ]\s*| +)(.+)$')
page_re=re.compile(r'PageV\w{2,3}P\w{3,5}\b')
milestone_re=re.compile(r'\bms\d+\b')
tag_re=re.compile(r'@[A-Z]+@')
def clean(lines):
 text=' '.join(re.sub(r'^\s*(?:~+|#+)\s*','',l) for l in lines)
 text=page_re.sub('',text)
 text=milestone_re.sub('',text)
 text=tag_re.sub('',text)
 text=re.sub(r'\\\s*\d+\s*\\','',text)
 return ' '.join(text.split())
def norm(s,orthography=False):
 s=unicodedata.normalize('NFKC',s)
 if orthography:
  s=s.translate(str.maketrans('آأإٱى','ااااي'))
 out=[]
 for c in s:
  category=unicodedata.category(c)
  if category in ('Mn','Mc','Me','Cf') or c=='ـ': continue
  if 'ARABIC LETTER' in unicodedata.name(c,'') or category=='Nd': out.append(c)
  else: out.append(' ')
 return ' '.join(''.join(out).split())
def parse(path):
 body=path.read_text().split('#META#Header#End#',1)[1]
 entries=[]; current=None; chapter=''; title=''
 paragraph_style=any(v in path.name for v in ('JK000142','JK000141','JK000130','ShamAY'))
 for raw in body.splitlines():
  line=raw.strip()
  pn=paragraph_number_re.fullmatch(line) if paragraph_style else None
  if pn:
   if current is not None:
    current['text']=clean(current.pop('lines'));entries.append(current)
   current=dict(number=int(pn[1]),chapter=chapter,title=title,lines=[pn[2]])
   continue
  if line.startswith('###'):
   if current is not None:
    current['text']=clean(current.pop('lines'));entries.append(current);current=None
   m=number_re.fullmatch(line)
   if m:
    current=dict(number=int(m[1]),chapter=chapter,title=title,lines=[])
   else:
    h=re.sub(r'^###\s+[^ ]+\s*','',line)
    h=milestone_re.sub('',h)
    h=re.sub(r'^(?:AUTO|CHECK)\s*','',h)
    h=h.strip('() ')
    h=re.sub(r'^\d+\s*[-–ـ]?\s*','',h)
    if h.startswith(('كتاب','أبواب','افتتاح الكتاب')):
     chapter=h.strip();title=''
    elif h.startswith(('باب','الباب')):
     title=h.strip()
   continue
  if current is not None:
   current['lines'].append(raw)
 if current:
  current['text']=clean(current.pop('lines'))
  entries.append(current)
 return entries
editions={
 'Shamela0001726':'المكتبة العصرية، تحقيق محمد محيي الدين عبد الحميد',
 'ShamAY0033960':'دار الكتاب العربي، بيروت',
 'JK000142':'دار الفكر، تحقيق محمد محيي الدين عبد الحميد',
 'Shamela0001198':'دار إحياء الكتب العربية، تحقيق محمد فؤاد عبد الباقي',
 'ShamAY0033959':'مكتبة أبي المعاطي، نص موافق لترقيم طبعة الرسالة',
 'JK000141':'دار الفكر، تحقيق محمد فؤاد عبد الباقي',
 'Shamela0001435':'المصطفى البابي الحلبي، تحقيق أحمد شاكر، 1975',
 'Shamela0007895':'دار الغرب الإسلامي، تحقيق بشار عواد معروف، 1996',
 'JK000140':'دار إحياء التراث العربي، تحقيق أحمد شاكر وآخرين',
 'Shamela0000829':'مكتب المطبوعات الإسلامية، تحقيق عبد الفتاح أبو غدة',
 'ShamAY0033998':'دار التأصيل، القاهرة، 2012',
 'JK000130':'مكتب المطبوعات الإسلامية، تحقيق عبد الفتاح أبو غدة، 1986',
}
prefixes={'abudawud':'0275AbuDawudSijistani','ibnmajah':'0273IbnMaja','tirmidhi':'0279Tirmidhi','nasai':'0303Nasai'}
result=[]; audits={}; optional_orth=0; sources_used=set(); rejected=collections.Counter()
for key,book in books.items():
 files=sorted((p for p in (BASE/'openiti').glob(f'{prefixes[key]}*') if not p.name.endswith(('.json','.yml'))), key=lambda p:(0 if 'Shamela' in p.name else 1 if 'ShamAY' in p.name else 2,p.name))
 data=[]
 for path in files:
  entries=parse(path)
  print(path.name,'entries',len(entries),flush=True)
  bynum=collections.defaultdict(list)
  for e in entries:
   e['norm']=norm(e['text']);e['orth']=norm(e['text'],True)
   bynum[e['number']].append(e)
  data.append((path,bynum))
 rows=json.load(open(BASE/'editions'/f'ara-{key}.json'))['hadiths']
 counts=collections.Counter(); source_counts=collections.Counter()
 for v in rows:
  gs=[g['grade'] for g in v.get('grades',[]) if g['name']=='Al-Albani']
  if len(gs)!=1 or gs[0] not in ALLOWED: continue
  counts['eligible']+=1
  n=v['arabicnumber']
  if not isinstance(n,int): counts['non_int']+=1; continue
  vn=norm(v['text']); vo=norm(v['text'],True)
  eq=[];orth=[]
  for path,bynum in data:
   es=[e for e in bynum[n] if e['norm']==vn and vn]
   os=[e for e in bynum[n] if e['orth']==vo and vo]
   if len(es)==1 and not re.search(r'[A-Za-z@#~\\\uFFFD]',es[0]['text']): eq.append((path,es[0]))
   if len(os)==1: orth.append((path,os[0]))
  if eq:
   path,e=eq[0]
   counts['exact']+=1; source_counts[path.name]+=1; sources_used.add(path.name)
   grade=gs[0]; grade_ar={'Sahih':'صحيح','Hasan Sahih':'حسن صحيح'}[grade]
   r=v['reference']; section=r['book']; section_label=f'الكتاب رقم {section}' if section else 'مقدمة الكتاب'
   shortid=f'{key}-{n:05d}'; ed=next(v for k,v in editions.items() if k in path.name); grade_ref=f'{book}، رقم المصدر {n}؛ حكم الألباني: {grade_ar} (بحسب Hadith API)؛ النص: {ed} (OpenITI).'
   # App schema. Same-number, full token sequence + exact grade label; do not rewrite source Arabic.
   result.append({'book':'مختارات من '+book,'chapter':section_label,'title':f'حديث رقم {n} — {grade_ar}','id':shortid,'text':e['text'],'reference':grade_ref,'grade':grade,'grader':'Al-Albani','source_ref':path.name,'source_edition':ed,'source_number':n,'grade_source_id':v['hadithnumber'],'grade_source_reference':r,'match':'same-number-full-Arabic-token-sequence','kind':'supplement'})
   counts['Sahih' if grade=='Sahih' else 'Hasan Sahih']+=1
  elif orth:
   counts['orth_rejected']+=1
  else: counts['unmatched']+=1
 audits[key]={**dict(counts),'source_counts':dict(source_counts)}
 print(key,counts,source_counts,flush=True)

assert len({r['id'] for r in result})==len(result)
assert all(r['text'] and r['reference'] and r['grader']=='Al-Albani' and r['grade'] in ALLOWED for r in result)
output=pathlib.Path(__file__).parent/'supplement.json'
output.write_text(json.dumps(result,ensure_ascii=False,indent=None),encoding='utf-8')
audit=pathlib.Path(__file__).parent/'supplement-audit.json'
file_sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
audit.write_text(json.dumps({'counts':audits,'total':len(result),'output_sha256':file_sha(output),'grade_repo_commit':(BASE/'COMMIT').read_text().strip(),'grade_repo_editions':{p.name:file_sha(p) for p in sorted((BASE/'editions').glob('ara-*.json'))},'text_sources':{p.name:file_sha(p) for p in sorted((BASE/'openiti').glob('*')) if p.name in sources_used}},ensure_ascii=False,indent=2),encoding='utf-8')
print('OUTPUT',len(result),output.stat().st_size,file_sha(output),flush=True)
