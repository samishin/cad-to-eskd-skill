#!/usr/bin/env python3
"""Read-only bounded screen of existing training specification PDF format cells.
Not a production completeness or ESKD conformity certificate."""
import argparse, csv, hashlib, json, re
from collections import Counter
from pathlib import Path
import fitz
U=72/25.4
FORMATS={'А0','А1','А2','А3','А4','А5','A0','A1','A2','A3','A4','A5'}
PART=re.compile(r'СПУРВ\.\d{4}\.\d+')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def words_mm(page):
 return [(tuple(v/U for v in w[:4]),w[4]) for w in page.get_text('words')]
def audit(root):
 path=root/'verification/spec-form2-current.json'; source=json.loads(path.read_text()); registry=root/'examples/corpus-v1.json';ids={a['id'] for a in json.loads(registry.read_text())['sheets']}
 result=[];errors=[];csv_sheets=0;counts=Counter()
 for entry in source['sheets']:
  p=root/entry['spec_path'];actual=digest(p)
  if actual!=entry['spec_sha256']:raise ValueError('spec hash mismatch: '+str(p))
  csvpath=p.with_suffix('.csv'); items=[]
  with fitz.open(p) as doc:
   if len(doc)!=1:raise ValueError('unexpected PDF page count')
   page=doc[0];w=words_mm(page)
   if csvpath.exists():
    csv_sheets+=1
    for row in csv.DictReader(csvpath.open(encoding='utf-8-sig'),delimiter=';'):
     if row['Раздел']=='Детали':items.append((row['Поз.'],row['Обозначение'],row['Наименование']))
   else:
    # Two older one-page PDF-only specs: strictly within explicitly observed Детали section.
    sections=[(b,t) for b,t in w if 105<b[0]<145 and 20<b[1]<225 and t=='Детали']
    if len(sections)>1:raise ValueError('ambiguous detail section')
    if sections:
     start=sections[0][0][3]
     end=min([b[1] for b,t in w if 90<b[0]<145 and b[1]>start and t in ('Материалы','Стандартные','Прочие','Комплекты','Сборочные')]+[245])
     for b,t in w:
      if 39<b[0]<115 and start<b[1]<end and PART.fullmatch(t):
       mid=(b[1]+b[3])/2; positions=[a for c,a in w if 32<c[0]<40 and abs((c[1]+c[3])/2-mid)<2.7]
       if len(positions)!=1:raise ValueError('ambiguous legacy position '+t)
       items.append((positions[0],t,None))
   rows=[];seen=set()
   for pos,designation,name in items:
    if designation in seen or not designation:raise ValueError('duplicate/empty detail designation')
    seen.add(designation)
    hits=[b for b,t in w if t==designation and 39<b[0]<115 and 20<b[1]<240]
    if len(hits)!=1:
     errors.append({'spec':entry['spec_path'],'designation':designation,'issue':'ambiguous or missing designation'});continue
    box=hits[0];ym=(box[1]+box[3])/2; row=[(b,t) for b,t in w if abs((b[1]+b[3])/2-ym)<2.6]
    actual_pos=[t for b,t in row if 32<b[0]<40]
    if actual_pos!=[pos]:errors.append({'spec':entry['spec_path'],'designation':designation,'issue':'position mismatch','actual':actual_pos,'expected':pos});continue
    fmt=' '.join(t for b,t in row if 20.05<=b[0]<25.95)
    notes=' '.join(t for b,t in row if b[0]>=181.0)
    # Actual ink in interior of format cell, avoiding 8mm row boundaries and vertical grid.
    clip=fitz.Rect(*[q*U for q in (20.6,ym-2.2,25.4,ym+2.2)])
    pix=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=clip,colorspace=fitz.csGRAY,alpha=False)
    ink=sum(v<150 for v in pix.samples); classification=('blank_screen' if not fmt and not ink else 'unread_ink' if not fmt else 'explicit_no_drawing' if fmt=='БЧ' else 'format_text' if fmt in FORMATS else 'other_format_text')
    counts[classification]+=1
    rows.append({'position':pos,'designation':designation,'name_csv':name,'format_text':fmt,'format_interior_ink_pixels':ink,'notes_observed':notes,'status':classification,'exact_designation_in_training_registry':designation in ids,'zone_mm':[20.6,ym-2.2,25.4,ym+2.2]})
   result.append({'id':entry['id'],'spec_path':entry['spec_path'],'pdf_sha256':actual,'csv_sha256':digest(csvpath) if csvpath.exists() else None,'detail_rows':rows})
 return {'schema':1,'scope':'selected format-cell PDF screen only; missing registry link not proof of no drawing, and blank not authority to mark БЧ; no production release','registry_sha256':digest(registry),'spec_report_sha256':digest(path),'spec_pages':len(result),'csv_sheets':csv_sheets,'detail_rows_extracted':sum(len(q['detail_rows']) for q in result),'classifications':dict(counts),'registry_designation_matches':sum(r['exact_designation_in_training_registry'] for q in result for r in q['detail_rows']),'errors':errors,'manufacturing_release_allowed':False,'specifications':result}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();print(json.dumps(audit(a.root),ensure_ascii=False,indent=2,allow_nan=False))
