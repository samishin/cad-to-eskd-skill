"""Non-normative screening of vector diagonal strokes nested inside PDF clipping groups.
Counts construction strokes even when clipped away. Candidates do not prove hatching,
absence does not prove a clean drawing. Use role-addressed PDF tests for acceptance.
"""
import argparse,json,collections,hashlib
from pathlib import Path
import fitz
U=72/25.4
def inspect(pdf):
 result=[]
 with fitz.open(str(pdf)) as doc:
  for i,pg in enumerate(doc):
   paths=pg.get_drawings(extended=True);groups=[]
   for n,x in enumerate(paths):
    if x['type']!='clip':continue
    widths=collections.Counter()
    for y in paths[n+1:]:
     if y['level']<=x['level']:break
     if y['type']=='s' and len(y['items'])==1 and y['items'][0][0]=='l':
      a,b=y['items'][0][1:];dx,dy=b.x-a.x,b.y-a.y
      if abs(dx)>U and abs(abs(dx)-abs(dy))<.2:
       widths[round((y.get('width') or 0)/U,3)]+=1
    if widths:groups.append({'clip_mm':[round(v/U,3) for v in x['scissor']],'candidate_widths_mm':dict(sorted(widths.items()))})
   result.append({'page':i,'candidate_groups':groups})
 return {'pdf_sha256':hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),'pages':result}
def corpus(root):
 rows=json.loads((root/'examples/corpus-v1.json').read_text())['sheets'];out=[]
 for r in rows:
  p=(root/r['pdf']).resolve();assert p.is_relative_to(root.resolve())
  a=inspect(p);assert a['pdf_sha256']==r['pdf_sha256'],r['id']
  out.append({'id':r['id'],'profile':r['profile'],**a})
 return {'screened_sheets':len(out),'candidate_sheets':sum(any(p['candidate_groups'] for p in r['pages']) for r in out),
 'classification':'screening_only_not_hatch_or_norm_certification','sheets':out}
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('path',type=Path);cli.add_argument('--corpus',action='store_true');a=cli.parse_args()
 print(json.dumps(corpus(a.path) if a.corpus else inspect(a.path),ensure_ascii=False,indent=2))
