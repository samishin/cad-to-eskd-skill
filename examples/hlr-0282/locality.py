"""Reproducible physical localization: no PDF editing, compare rendered source output."""
import pathlib,fitz,numpy as np,hashlib,json,sys
U=72/25.4
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ttext(t):return ''.join(chr(c[0]) for c in t['chars'])
def close(a,b,t=.008):return abs(a-b)<t
def inspect(page,start):
 h=page.rect.height/U
 specs=[(start,60,'Перв. примен.'),(start+60,60,'Справ. №')]
 y=h-150
 for height,name in [(35,'Подп. и дата'),(25,'Инв. № дубл.'),(25,'Взам. инв. №'),(35,'Подп. и дата'),(25,'Инв. № подл.')]:
  specs.append((y,height,name));y+=height
 paths=page.get_drawings(extended=True);glyphs=page.get_texttrace()
 selected=[];selectedg=[];divwidths=[]
 for y,dy,label in specs:
  rects=[];divs=[];gs=[]
  for p in paths:
   if p.get('type')!='s' or len(p['items'])!=1:continue
   it=p['items'][0];r=p['rect']
   if it[0]=='re' and all(close(a/U,b) for a,b in zip(r,(8,y,20,y+dy))):rects.append(p)
   if it[0]=='l' and all(close(a/U,b) for a,b in zip(r,(13,y,13,y+dy))):divs.append(p)
  for t in glyphs:
   a,b,c,d=(v/U for v in t['bbox'])
   if 8<a<c<13 and y<b<d<y+dy and ttext(t)==label and t['dir']==(0.,-1.) and abs((b+d)/2-(2*y+dy)/2)<.15:gs.append(t)
  assert len(rects)==len(divs)==len(gs)==1,(y,dy,label,len(rects),len(divs),len(gs))
  selected.extend(rects+divs);selectedg+=gs
  divwidths.append(divs[0]['width']/U)
  assert any(abs(rects[0]['width']/U-v)<.015 for v in (.30,.35))
  assert any(abs(divwidths[-1]-v)<.015 for v in (.24,.30))
  for c in gs[0]['chars']:
   if chr(c[0]).isspace():continue
   pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY)
   assert sum(v<150 for v in pix.samples)>1
  for x0,y0,x1,y1 in [(8,y,20,y),(8,y+dy,20,y+dy),(8,y,8,y+dy),(13,y,13,y+dy),(20,y,20,y+dy)]:
   for q in (.2,.5,.8):
    x,yc=x0+(x1-x0)*q,y0+(y1-y0)*q
    pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x-.25,yc-.25,x+.25,yc+.25)]),colorspace=fitz.csGRAY)
    assert min(pix.samples)<150
 # Exactly these seven cells and divider strokes, not an extra legacy block.
 extra_rects=[p for p in paths if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='re' and abs(p['rect'].x0/U-8)<.06 and abs(p['rect'].x1/U-20)<.06 and p not in selected]
 extra_divs=[p for p in paths if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='l' and abs(p['rect'].x0/U-13)<.06 and abs(p['rect'].x1/U-13)<.06 and p not in selected]
 assert not extra_rects and not extra_divs,('extra auxiliary cells/dividers',len(extra_rects),len(extra_divs))
 return paths,glyphs,selected,selectedg,divwidths
