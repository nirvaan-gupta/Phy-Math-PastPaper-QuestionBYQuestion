import sys,csv,json,re,hashlib,collections
from pathlib import Path
sys.path.insert(0,'/tmp/maths-pdf-tools')
import pymupdf as fitz
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'maths-practice'
rows=list(csv.DictReader((ROOT/'index.csv').open()))
assert len(rows)==281
lookup={r['question']:r for r in rows}
assert len(lookup)==len(rows)
records={k:dict(id=f'q{i+1:03}',title=k,topic=r['subtopic'],course=r['course'],marks=int(r['marks']),calculator=r['calculator'],also=re.findall(r'\d+\.\d+',r['also tagged']),question=[],answer=[],source=r['pdf']) for i,(k,r) in enumerate(lookup.items())}
counts=collections.Counter(); allpages=[]; topics={}
# Include cross-topic questions present in PDFs but absent from the supplied index.
for path in sorted((ROOT/'PDFs').glob('*.pdf')):
 code=path.stem.split(' ',1)[0]
 for page in fitz.open(path):
  label=page.get_text().strip()
  if label.startswith('MARKSCHEME'): continue
  match=re.search(r'(?:May|Nov) \d{4} · (?:TZ\d · )?Paper \d · Question \d+ · \d+ marks',label)
  assert match,label
  key=match.group()
  if key not in records:
   main=re.search(r'main topic ([\d.]+)',label)
   records[key]=dict(id=f'q{len(records)+1:03}',title=key,topic=code,course='Mathematics HL (old course)' if 'old course' in label else 'AA HL',marks=int(re.search(r'(\d+) marks',key).group(1)),calculator='no' if 'Paper 1' in key else 'yes',also=[],question=[],answer=[],source=str(path.relative_to(ROOT)),originalTopic=main.group(1) if main else code,extra=True)
  r=records[key]
  if code!=r['topic'] and code not in r['also']:r['also'].append(code)
for path in sorted((ROOT/'PDFs').glob('*.pdf')):
 code,name=path.stem.split(' ',1);topics[code]=name
 doc=fitz.open(path)
 for n,page in enumerate(doc):
  label=page.get_text().strip()
  match=re.search(r'(?:May|Nov) \d{4} · (?:TZ\d · )?Paper \d · Question \d+ · \d+ marks',label)
  assert match,(path,n,label)
  key=match.group();assert key in records,(path,n,key)
  kind='answer' if label.startswith('MARKSCHEME') else 'question'
  counts[kind]+=1
  imgs=page.get_images(full=True);assert len(imgs)==1,(path,n)
  img=doc.extract_image(imgs[0][0]);digest=hashlib.sha256(img['image']).hexdigest()
  allpages.append(dict(pdf=path.name,page=n+1,id=records[key]['id'],kind=kind,sha256=digest))
  if records[key]['topic']!=code:continue
  filename=f"assets/{records[key]['id']}-{kind}-{len(records[key][kind])+1}.{img['ext']}"
  (OUT/filename).write_bytes(img['image'])
  records[key][kind].append(dict(src=filename,width=img['width'],height=img['height'],page=n+1,sha256=digest))
for r in records.values():
 assert r['question'] and r['answer'],r
for p in allpages:
 r=next(r for r in records.values() if r['id']==p['id'])
 assert p['sha256'] in [x['sha256'] for x in r[p['kind']]],p
bank=dict(topics=[dict(id=k,name=v) for k,v in sorted(topics.items(),key=lambda x:tuple(map(int,x[0].split('.'))))],questions=list(records.values()))
(OUT/'bank.js').write_text('window.BANK = '+json.dumps(bank,ensure_ascii=False)+';\n')
report=dict(index_questions=len(rows),total_questions=len(records),additional_questions=len(records)-len(rows),topics=len(topics),pdf_pages_checked=len(allpages),source_page_types=dict(counts),unique_question_pages=sum(len(r['question']) for r in records.values()),unique_answer_pages=sum(len(r['answer']) for r in records.values()),missing_questions=0,missing_answers=0,unmapped_pages=0,duplicate_page_images_verified=True)
(OUT/'audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
