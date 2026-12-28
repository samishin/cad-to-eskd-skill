"""Independent updated titleblock/TT negatives; legacy PDF supplied read-only."""
from pathlib import Path
import tempfile,json,sys
import fitz
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'scripts'))
from pocket_sheet import draw,audit,U
from form1_layout import verify_form1
old=Path(sys.argv[1]);cur=root/'examples/pocket/drawing.pdf';g=json.loads((root/'examples/pocket/geometry.json').read_text());ev=json.loads((root/'examples/pocket/acceptance.json').read_text())

def check_stamp(p):
 return verify_form1(p,page_format='А3',designation='СПУРВ.0013',name='Плита с глухим карманом',scale='1:1',material=g['requirements']['material'],revision=None,blank_organization=True)
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td);regen=tmp/'regen.pdf';zones=draw(regen,g);assert regen.read_bytes()==cur.read_bytes() and audit(cur,g,zones)==ev
 with fitz.open(old) as a,fitz.open(cur) as b:
  # Preserve earlier non-stamp test except the five expressly changed image labels.
  # The independent current-vs-new proof verifies the exact four-letter/one-title boxes.
  from PIL import Image,ImageChops,ImageDraw
  from math import floor,ceil
  label_regions=((49,112,59,128),(213,112,223,128),(121,187,151,198),(309,75,351,89),(100,228,116,240))
  # Determine detail marker region from the documented pocket layout, not a broad mask.
  from pocket_sheet import layout
  (xl,yt,xr,yb,fy),_=layout(g)
  label_regions=label_regions[:-1]+((xl+13,fy+7,xl+25,fy+18),)
  for box in ((20,5,415,220),(20,220,229,270)):
   clip=fitz.Rect(*[v*U for v in box]);m=fitz.Matrix(2,2);x=a[0].get_pixmap(matrix=m,clip=clip,alpha=False);y=b[0].get_pixmap(matrix=m,clip=clip,alpha=False)
   assert (x.width,x.height)==(y.width,y.height)
   diff=ImageChops.difference(Image.frombytes("RGB",(x.width,x.height),x.samples),Image.frombytes("RGB",(y.width,y.height),y.samples))
   mask=Image.new("L",diff.size,255);dr=ImageDraw.Draw(mask)
   for a0,b0,a1,b1 in label_regions:
    dr.rectangle((floor(a0*U*2)-x.x-2,floor(b0*U*2)-x.y-2,ceil(a1*U*2)-x.x+2,ceil(b1*U*2)-x.y+2),fill=0)
   assert Image.composite(diff,Image.new("RGB",diff.size),mask).getbbox() is None,'unrelated drawing content changed'
  try:check_stamp(a[0])
  except ValueError as e:print('legacy_stamp:',e)
  else:raise AssertionError('legacy stamp accepted')
 negatives={}
 for name in ('forged_org','extra_separator','masked_designation','fake_mass','fake_revision','masked_TT'):
  p=tmp/(name+'.pdf')
  with fitz.open(cur) as d:
   pg=d[0]
   if name=='forged_org':pg.insert_text((385*U,284*U),'FALSE ORG',fontsize=8)
   elif name=='extra_separator':pg.draw_line((385*U,277*U),(385*U,292*U),width=.3*U)
   elif name=='fake_mass':pg.insert_text((386*U,267*U),'1.235',fontsize=8)
   elif name=='fake_revision':pg.insert_text((406*U,249*U),'99',fontsize=8)
   elif name=='masked_designation':
    m=pg.search_for('СПУРВ.0013');assert len(m)==1;pg.draw_rect(m[0],fill=(1,1,1),color=(1,1,1),overlay=True)
   else:
    m=pg.search_for('Учебный лист. Не для производства.');assert len(m)==1;pg.draw_rect(m[0],fill=(1,1,1),color=(1,1,1),overlay=True)
   d.save(p)
  expected={'forged_org':'графа 9','extra_separator':'FIELD9','masked_designation':'графа 2','fake_mass':'графа 5','fake_revision':'графа 35','masked_TT':'technical_note'}[name]
  try:audit(p,g,zones)
  except ValueError as e:assert expected in str(e),str(e);negatives[name]=str(e);print(name,e)
  else:raise AssertionError(name)
 print('PASS: unchanged non-stamp raster, 6 bad PDFs rejected, legacy stamp rejected')
