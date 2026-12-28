"""Selected physical PDF checks for independent vertically combined frames, GOST R 2.308-2023 §5.18 Fig22.
Fixed educational layout with explicit authority, no tolerance design or normative approval.
"""
from pathlib import Path
import hashlib,math,fitz
U=72/25.4

def need(x,msg):
 if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(path,m):
 need(isinstance(m,dict) and set(m)=={'pdf_sha256','source','top_surface','base_surface','flatness','parallelism','base_flatness','datum'} and m['source']=='own education fixture' and m['pdf_sha256']==sha(path),'authority or revision')
 need(m['top_surface']=='TOP1' and m['base_surface']=='BOTTOM' and m['datum']=='А','surface/datum authority')
 for k in ['flatness','parallelism','base_flatness']:need(isinstance(m[k],str) and m[k].startswith('0,') and m[k][2:].isdigit() and float(m[k].replace(',','.'))>0,'explicit nonzero value')
 with fitz.open(path) as d:
  need(len(d)==1 and not d[0].rotation,'page');p=d[0];need(abs(p.rect.width/U-297)<.04 and abs(p.rect.height/U-210)<.04,'format')
  # Physical independent cells; first row ends at x100, datum cell belongs ONLY to second row.
  expected=[((72,42),(100,42)),((72,42),(72,56)),((72,49),(110,49)),((72,56),(110,56)),((82,42),(82,56)),((100,42),(100,56)),((110,49),(110,56)),
       ((94,123),(102,123)),((94,123),(94,130)),((102,123),(102,130)),((94,130),(122,130)),((94,137),(122,137)),((94,130),(94,137)),((104,130),(104,137)),((122,130),(122,137))]
  # actual glyph independent shape vectors (no symbol font placeholders)
  glyphs=[((75,47),(79,47)),((79,47),(81,44)),((81,44),(77,44)),((77,44),(75,47)),((75,54.5),(78,50.5)),((78,54.5),(81,50.5)),((97,135),(101,135)),((101,135),(103,132)),((103,132),(99,132)),((99,132),(97,135))]
  # Non-shared top and bottom addresses and separate datum triangle; actual geometry and paper arrow.
  leaders=[((72,56),(72,69)),((94,118),(94,123))];contour=[((60,69),(136,69)),((136,69),(136,82)),((136,82),(157,82)),((157,82),(157,115)),((157,115),(60,115)),((60,115),(60,69))]
  lines=[];filled=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]=='l':a,b=[tuple(n/U for n in x) for x in it[1:]];lines.append((a,b,w,dr.get('type')));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];pts2=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U),(q.x0/U,q.y0/U)];lines.extend((a,b,w,dr.get('type')) for a,b in zip(pts2,pts2[1:]));pts.extend(pts2)
   if dr.get('type')=='f' and pts:filled.append(pts)
  near=lambda a,b:math.dist(a,b)<.025
  def same(a,b,c,e):return (near(a,c) and near(b,e)) or (near(a,e) and near(b,c))
  def present(a,b,w):return any(abs(q-w)<.004 and same(a,b,c,e) and t in ('s','fs') for c,e,q,t in lines)
  need(all(present(a,b,.25) for a,b in expected+glyphs+leaders),'physical frame/leader/symbol mismatch')
  need(all(present(a,b,.6) for a,b in contour),'physical surface contour mismatch')
  # Exact allowed stroke set inside frame boxes to reject extra cells with identical text.
  boxes=[(71.9,41.9,110.1,56.1),(93.9,122.9,122.1,137.1)]
  for a,b,w,t in lines:
   if t not in ('s','fs'):continue
   if any(x<=a[0]<=X and y<=a[1]<=Y and x<=b[0]<=X and y<=b[1]<=Y for x,y,X,Y in boxes):need(any(same(a,b,c,e) for c,e in expected+glyphs),'extra physical cell/symbol line')
  def tip(q,direction):
   need(any(any(near(x,q) for x in pts) and all((x[1]-q[1])*direction<=.025 for x in pts) and any((x[1]-q[1])*direction<-1 for x in pts) for pts in filled),'arrow/datum triangle address')
  tip((72,69),1);tip((94,118),1)
  # Match actual text cell, not merely string multiset. The datum label appears twice for different roles.
  words=[]
  for b in p.get_text('dict')['blocks']:
   for l in b.get('lines',[]):
    for s in l.get('spans',[]):words.append((s['text'],fitz.Rect(s['bbox']),s['origin']))
  def cell(box,text):
   q=fitz.Rect(*[v*U for v in box]);v=[(t,r,o) for t,r,o in words if q.contains(r)];need(len(v)==1 and v[0][0]==text,'wrong row/cell label');return v[0][1]
  t=[cell((82,42,100,49),m['flatness']),cell((82,49,100,56),m['parallelism']),cell((100,49,110,56),m['datum']),cell((94,123,102,130),m['datum']),cell((104,130,122,137),m['base_flatness'])]
  need(not any(fitz.Rect(100*U,42*U,110*U,49*U).intersects(r) for tx,r,o in words),'datum in flatness row')
  need(len(words)==5,'unexpected/duplicate label')
  # Actual raster along every vector, not confidence in extracted paths; text ink independently.
  dpi=600;pix=p.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv;scale=dpi/25.4
  def ink(q):
   x,y=[round(n*scale) for n in q];return any(buf[j*pix.stride+i]<155 for j in range(max(0,y-1),min(y+2,pix.height)) for i in range(max(0,x-1),min(x+2,pix.width)))
  n=0
  for a,b in expected+glyphs+leaders+contour:
   for i in range(1,10):need(ink(tuple(a[j]+(b[j]-a[j])*i/10 for j in range(2))),'masked cell/leader/symbol');n+=1
  # Fixed independent expected text-only render, actual ink per character footprint.
  # This is not arbitrary font decoding; the fixture fixes the font and paper positions.
  from io import BytesIO
  import numpy as np
  from reportlab.pdfgen import canvas
  from reportlab.pdfbase import pdfmetrics
  from reportlab.pdfbase.ttfonts import TTFont
  pdfmetrics.registerFont(TTFont('Witness','/usr/share/fonts/truetype/osifont/osifont-italic.ttf'))
  raw=BytesIO();w=canvas.Canvas(raw,pagesize=(297*U,210*U),invariant=True);w.setFont('Witness',4.4*U)
  for x,y,v in [(91,47.5,m['flatness']),(91,54.5,m['parallelism']),(105,54.5,m['datum']),(98,128.5,m['datum']),(113,135.5,m['base_flatness'])]:w.drawCentredString(x*U,(210-y)*U,v)
  w.showPage();w.save()
  with fitz.open(stream=raw.getvalue(),filetype='pdf') as mask:
   for r in t:
    a=p.get_pixmap(dpi=600,clip=r,colorspace=fitz.csGRAY,alpha=False);b=mask[0].get_pixmap(dpi=600,clip=r,colorspace=fitz.csGRAY,alpha=False);need(a.width==b.width and a.height==b.height,'mask witness crop');aa=np.frombuffer(a.samples,dtype=np.uint8);bb=np.frombuffer(b.samples,dtype=np.uint8);sel=bb<100;need(sel.sum()>30 and float((aa[sel]<155).mean())>.99,'masked text physical glyph')
  need(ink((72,67.8)) and ink((94,116.5)),'masked arrow/datum')
 return {'pdf_sha256':sha(path),'top_rows':[2,3],'base_datum_and_flatness_separate':True,'raster_samples':n,'five_cell_texts':True,'scope':'selected fixed physical fixture, no general GD&T recognition or manufacturing release','manufacturing_release_allowed':False}
