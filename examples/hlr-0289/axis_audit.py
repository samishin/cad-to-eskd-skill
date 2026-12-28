"""Actual two added radial-cut axes; expected explicit dash placement and mask negative."""
from geometry import ROOT
from centerlines import center_segments
import fitz,math,tempfile,json,hashlib
from pathlib import Path
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];lines=[]
 for q in p.get_drawings():
  if abs((q.get('width') or 0)/U-.3)>.015:continue
  for i in q['items']:
   if i[0]=='l':lines.append(tuple((a.x/U,a.y/U) for a in i[1:]))
 n=0
 for x in (380,640):
  for a,b in center_segments((x,265),(x,398),anchors=[(x,270),(x,390)]):
   assert any(min(max(math.dist(a,c),math.dist(b,d)),max(math.dist(a,d),math.dist(b,c)))<.03 for c,d in lines),'actual axis stroke absent'
   cx,cy=[(i+j)/2 for i,j in zip(a,b)];box=fitz.Rect(*[v*U for v in (cx-.2,cy-.2,cx+.2,cy+.2)])
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=box,colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)<150,'masked axis stroke';n+=1
 return n
if __name__=='__main__':
 p=ROOT/'SPURV-0289.pdf';n=inspect(p)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'m.pdf'
  a,b=next((a,b) for a,b in center_segments((640,265),(640,398),anchors=[(640,270),(640,390)]) if 315<a[1]<345 and b[1]-a[1]>2)
  y=(a[1]+b[1])/2
  with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in (639.5,y-.5,640.5,y+.5)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(x)
  try:inspect(x)
  except AssertionError as e:r={'actual_centerline_stroke_witnesses':n,'negative_count':1,'negative_reason':str(e),'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  else:raise AssertionError('accepted masked centerline')
 (ROOT/'axis-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
