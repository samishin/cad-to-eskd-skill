"""Actual physical extension segments separate from dimension span and glyph checks."""
import fitz, json, hashlib, tempfile
from pathlib import Path
from check import Probe,need,U,ROOT
def check_extensions(path,rows):
 with fitz.open(str(path))as doc:
  z=Probe(doc[0]);points=0
  for a,b in rows:
   need(z.exact(a,b,.30),'actual exact dimension extension address')
   for k in (0.25,.5,.75):
    q=tuple(x+k*(y-x)for x,y in zip(a,b));need(z.black(q),'physical extension ink');points+=1
 return points
A=[((100,300),(100,382)),((300,300),(300,382)),((180,210),(53,210)),((180,350),(53,350)),((300,221),(327,221)),((300,245),(327,245))]
items={'SPURV-0392.pdf':A}
for i in(1,2):
 X,st=(100,40)if i==1 else(70,25);XX=80+2*X;en=st+20;dy,yy=(286,260)if i==1 else(110,85)
 rows=[((80,146),(80,124)),((XX,146),(XX,124)),((80,220),(53,220)),((80,260),(53,260)),((XX,146),(XX+17,146)),((XX,170),(XX+17,170)),((80,yy),(80,dy+2)),((80+2*st,yy),(80+2*st,dy+2)),((80+2*en,yy),(80+2*en,dy+2))]
 rows+= [((465,146),(443,146)),((465,158),(443,158))]if i==1 else[((435,158),(413,158)),((435,170),(413,170))]
 items[f'P{i}.pdf']=rows
def main():
 report={}
 for name,rows in items.items():
  p=ROOT/name;cnt=check_extensions(p,rows);report[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_extension_segments':len(rows),'actual_ink_samples':cnt}
 # A physical extension overpaint cannot be accepted by the independent extension gate.
 with tempfile.TemporaryDirectory()as d:
  p=Path(d)/'mask.pdf'
  with fitz.open(str(ROOT/'SPURV-0392.pdf'))as doc:
   roi=fitz.Rect(*(v*U for v in(99,335,101,340)));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked extension');doc.save(p)
  try:check_extensions(p,A)
  except AssertionError as e:report['masked_extension_negative']=str(e)
  else:raise AssertionError('FALSE PASS')
 (ROOT/'address-dimension-proof.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
 print(report)
if __name__=='__main__':main()
