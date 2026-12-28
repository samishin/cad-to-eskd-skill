"""Actual sheet fields 19–26, selected physical check only."""
import fitz, math, numpy as np
U=72/25.4
def check_aux(p,designation):
 h=p.rect.height/U
 rows=[(h-292,60,'Перв. примен.'),(h-232,60,'Справ. №'),(h-150,35,'Подп. и дата'),(h-115,25,'Инв. № дубл.'),(h-90,25,'Взам. инв. №'),(h-65,35,'Подп. и дата'),(h-30,25,'Инв. № подл.')]
 paths=p.get_drawings(extended=True);tr=p.get_texttrace()
 def text(t):return ''.join(chr(c[0]) for c in t['chars'])
 def close(a,b,t=.04):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
 def pix(b):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*b),colorspace=fitz.csGRAY)
  return int((np.frombuffer(z.samples,dtype=np.uint8)<150).sum())
 def cell(v):return [d for d in paths if d['type']=='s' and len(d['items'])==1 and d['items'][0][0]=='re' and close(tuple(q/U for q in d['rect']),v)]
 assert len([d for d in paths if d['type']=='s' and len(d['items'])==1 and d['items'][0][0]=='re' and abs(d['rect'].x0/U-8)<.06 and abs(d['rect'].x1/U-20)<.06])==7
 for y,dy,label in rows:
  assert len(cell((8,y,20,y+dy)))==1,'aux grid'
  ds=[d for d in paths if d['type']=='s' and len(d['items'])==1 and d['items'][0][0]=='l' and close(tuple(q/U for q in d['rect']),(13,y,13,y+dy))]
  assert len(ds)==1 and abs(ds[0]['width']/U-.30)<.01,'aux actual divider'
  hits=[t for t in tr if text(t)==label and t['dir']==(0.,-1.) and 8<t['bbox'][0]/U<t['bbox'][2]/U<13 and y<t['bbox'][1]/U<t['bbox'][3]/U<y+dy]
  assert len(hits)==1,'aux addressed text'
  assert all(pix(c[3])>3 for c in hits[0]['chars'] if not chr(c[0]).isspace()),'aux actual ink'
  for x0,y0,x1,y1 in [(8,y,20,y),(8,y+dy,20,y+dy),(8,y,8,y+dy),(13,y,13,y+dy),(20,y,20,y+dy)]:
   for q in (.2,.5,.8):
    x,yc=x0+(x1-x0)*q,y0+(y1-y0)*q
    assert pix(((x-.25)*U,(yc-.25)*U,(x+.25)*U,(yc+.25)*U))>0,'aux actual line ink'
 assert len(cell((20,5,90,19)))==1,'field26 rectangle'
 reg=fitz.Rect(20*U,5*U,90*U,19*U)
 upper=[t for t in tr if not (fitz.Rect(t['bbox'])&reg).is_empty]
 assert len(upper)==1 and text(upper[0])==designation and upper[0]['dir']==(-1.,0.) and reg.contains(fitz.Rect(upper[0]['bbox'])),'field26 actual identity/rotation'
 lower=[t for t in tr if text(t)==designation and t['dir']==(1.,0.) and t['bbox'][1]/U>h-60];assert len(lower)==1,'field2 identity'
 glyph=[pix(c[3]) for c in upper[0]['chars'] if not chr(c[0]).isspace()];assert min(glyph)>3,'field26 actual ink'
 inner=fitz.Rect(20.3*U,5.3*U,89.7*U,18.7*U)
 for d in paths:
  if d['type']=='clip':assert (fitz.Rect(d['scissor'])&inner).is_empty,'field26 clip collision'
  if d.get('type')!='s' or d.get('level',0)>0:continue
  if d['items'][0][0]=='re' and close(tuple(q/U for q in d['rect']),(20,5,90,19)):continue
  if (fitz.Rect(d['rect'])&inner).is_empty:continue
  for it in d['items']:
   if it[0]=='l':
    a,b=it[1:];assert not (inner.intersects(fitz.Rect(min(a.x,b.x)-.001,min(a.y,b.y)-.001,max(a.x,b.x)+.001,max(a.y,b.y)+.001))),'field26 stroke collision'
 return {'cells':7,'upper_mm':[h-292,h-172],'lower_mm':[h-150,h-5],'gap_mm':22,'field26_designation':designation,'rotation_deg':180,'glyph_dark_pixels':glyph}
