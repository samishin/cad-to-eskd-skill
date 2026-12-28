"""Rear geometry physical witnesses: independently reject section-only replacement."""
from pathlib import Path
import math,json,tempfile
import fitz,numpy as np
from geometry import ROOT,sha,closed_loops
from drawing import actual,render,A,C,U
from check import Poly,STEP,PDF
def rear_audit(pdf,gs):
 result=[]
 with fitz.open(str(pdf)) as doc:
  page=doc[0];lines=[]
  for dr in page.get_drawings():
   if abs((dr.get('width') or 0)/U-.6)>.004:continue
   for it in dr['items']:
    if it[0]=='l':lines.append(tuple(tuple(z/U for z in v) for v in it[1:]))
  for name,g,fn in [('А–А',gs[2],A),('Б–Б',gs[3],C)]:
   border=[Poly([fn(q) for q in l]) for l in closed_loops(g['section'])]
   witnesses={}
   for l in g['full']['sharp']+g['full']['silhouette']:
    for a,b in zip(l,l[1:]):
     a,b=fn(a),fn(b);m=((a[0]+b[0])/2,(a[1]+b[1])/2)
     if math.dist(a,b)<1e-8 or min(p.distance(*m) for p in border)<.6:continue
     witnesses[(round(m[0],3),round(m[1],3))]=(a,b,m)
   assert len(witnesses)>10
   for a,b,m in witnesses.values():
    assert any((math.dist(a,x)<.035 and math.dist(b,y)<.035) or (math.dist(a,y)<.035 and math.dist(b,x)<.035) for x,y in lines),('rear segment missing',name,m)
    x,y=m;r=.08
    pp=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(*[z*U for z in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY)
    assert min(pp.samples)<150,('rear line masked',name,m)
   result.append({'cut':name,'unique_midpoint_witnesses_beyond_section_0_6_mm':len(witnesses),'sample_mm':list(witnesses)[:5]})
 return result
if __name__=='__main__':
 gs=actual(str(STEP.resolve()),sha(STEP));pos=rear_audit(PDF,gs);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for mut in ['A_section_only','B_section_only']:
   q=Path(d)/'mut.pdf';render(STEP,q,mut)
   try:rear_audit(q,gs)
   except AssertionError as e:neg.append({'mutation':mut,'rejected':True,'reason':str(e)})
   else:raise AssertionError(('accepted section-only',mut))
 p={'pdf_sha256':sha(PDF),'step_sha256':sha(STEP),'physical_rear_witnesses':pos,'negative_controls':neg,'scope':'Midpoints >0.6mm from actual section loops. Distinct from generic sampled-edge set difference.'}
 (ROOT/'rear-audit.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n');print(p)
