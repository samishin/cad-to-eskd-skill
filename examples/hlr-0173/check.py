"""Independent CAD/PDF audit of a fixed educational housing, never a release."""
from pathlib import Path
import math,re,hashlib,json,tempfile,io,itertools
from collections import Counter
import cadquery as cq,fitz
from fontTools.ttLib import TTFont
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,B,C,G,front,top,U,NAME,ROWS,NOTES
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,116,0,72,0,48)),'bounds'
 assert len(s.Faces())==33,'face count'
 q=math.pi;cy=[];cones=[];tor=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();area=f.Area()
  if g=='CYLINDER':
   c=a.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
   if abs(d.Z())>.999999:cy.append((2,c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,area))
   elif abs(d.X())>.999999:cy.append((0,c.Radius(),loc.Y(),loc.Z(),b.xmin,b.xmax,area))
   else:raise AssertionError('unsupported cylinder axis')
  elif g=='CONE':
   c=a.Cone();d=c.Axis().Direction();ap=c.Apex()
   if abs(d.Z())>.999999:cones.append((2,abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax,area))
   elif abs(d.X())>.999999:cones.append((0,abs(math.degrees(c.SemiAngle())),ap.Y(),ap.Z(),ap.X(),b.xmin,b.xmax,area))
   else:raise AssertionError('unsupported cone axis')
  elif g=='TORUS':
   c=a.Torus();d=c.Axis().Direction();loc=c.Axis().Location();tor.append((c.MajorRadius(),c.MinorRadius(),loc.X(),loc.Y(),loc.Z(),abs(d.Y()),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area))
  elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area))
  else:raise AssertionError('unsupported geometry: '+g)
 def cyl(axis,r,u,v,a,b):return (axis,r,u,v,a,b,2*q*r*(b-a))
 assert match(cy,[cyl(2,3.5,12,10,0,39.5),cyl(2,3.5,94,62,0,39.5),cyl(2,10,32,34,43,47.2),cyl(0,8,34,12,112,115.5),cyl(2,5,32,34,30,43),cyl(0,5,34,12,50,112)]),'cylinder geometry/addresses'
 def cone(axis,r,h,u,v,a):return (axis,45,u,v,a-r,a,a+h,q*(2*r+h)*h*math.sqrt(2))
 assert match(cones,[cone(2,3.5,.5,12,10,39.5),cone(2,3.5,.5,94,62,39.5),cone(2,10,.8,32,34,47.2),cone(0,8,.5,34,12,115.5)]),'chamfer geometry/addresses'
 assert match(tor,[(18,5,50,34,30,1,27,50,29,39,7,30,q*q*18*5)]),'quarter toroidal elbow, center/axis/radii/extent/area'
 P=[(0,0,0,72,0,40,72*40),(0,108,0,0,0,40,108*40-40*18),(0,108,0,72,40,40,108*72-42*36-40*20-2*q*4**2),
 (0,108,72,72,0,40,108*40),(0,108,0,72,0,0,108*72-2*q*3.5**2),(108,108,0,72,0,40,72*40-36*24-20*18+20),
 (68,108,0,20,22,22,40*20),(68,68,0,20,22,40,20*18),(68,108,20,20,22,40,40*18),
 (12,12,16,52,40,48,36*8),(12,54,52,52,40,48,42*8),(12,54,16,16,40,48,42*8),(54,54,16,52,40,48,36*8),
 (108,116,16,16,3,27,8*24),(108,116,16,52,3,3,8*36),(108,116,52,52,3,27,8*24),(108,116,16,52,27,27,8*36),
 (108,108,16,20,22,27,4*5),(12,54,16,52,48,48,42*36-q*10.8**2),(116,116,16,52,3,27,36*24-q*8.5**2),
 (22,42,24,44,43,43,q*(10**2-5**2)),(112,112,26,42,4,20,q*(8**2-5**2))]
 assert match(planes,P),'all plane bounds and analytical areas'
 def extra(r,h):return q*h*(r*r+r*(r+h)+(r+h)**2)/3-q*h*r*r
 v0=108*72*40+42*36*8+8*36*24-40*20*18
 vvoid=q*5**2*(48-30+18*q/2+116-50)+q*((10**2-5**2)*5+(8**2-5**2)*4)+extra(10,.8)+extra(8,.5)+2*(q*3.5**2*40+extra(3.5,.5))
 vv=v0-vvoid;assert abs(s.Volume()-vv)<1e-4,('independent volume',s.Volume(),vv)
 # Connected void is checked by continuous samples along torus and both tangents;
 # material outside the bend cannot be replaced by two intersecting blind drills.
 probe_count=0
 for a in range(185,270,5):
  th=math.radians(a);x,z=50+18*math.cos(th),30+18*math.sin(th)
  for delta in (-5.2,-4.8,0,4.8,5.2):
   for mode in ('radial','transverse'):
    p=cq.Vector(x+delta*math.cos(th),34,z+delta*math.sin(th)) if mode=='radial' else cq.Vector(x,34+delta,z)
    assert s.isInside(p,1e-6)==(abs(delta)>5),('bend material/void',a,delta,mode)
    probe_count+=1
 for z in range(31,43):assert not s.isInside(cq.Vector(32,34,z),1e-6)
 for x in range(51,112):assert not s.isInside(cq.Vector(x,34,12),1e-6)
 for p,mat in [((82,10,30),False),((82,10,21),True),((82,21,30),True),((67,10,30),True),((45,46,46),True),((114,46,25),True),((45,15,46),False),((114,15,25),False)]:
  assert s.isInside(cq.Vector(*p),1e-6)==mat,('pad/step probe',p)
 return s,{'bbox_mm':[0,116,0,72,0,48],'volume_mm3':s.Volume(),'analytic_volume_mm3':vv,'cylinders':cy,'cones':cones,'torus':tor,'planes':planes,'bend_material_void_probes':probe_count,'manufacturing_release_allowed':False}
REQHASH='46b60051c0022a47ee6bef4659e9d7675495940230617263c6fd7e3621385f64'
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def glyph_witness(page,pix,rect,text=None):
 # Actual embedded glyph outlines prevent a nearby shelf or grid from making
 # a fully white-masked text bbox look nonblank. Horizontal text only here.
 chosen=[];buf=pix.samples_mv;scale=2
 fontref=[f for f in page.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
 font=TTFont(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
 for tr in page.get_texttrace():
  st=''.join(chr(c[0]) for c in tr['chars']);x0,y0,x1,y1=[v/U for v in tr['bbox']];cx=(x0+x1)/2;cy=(y0+y1)/2
  if rect[0]<cx<rect[2] and rect[1]<cy<rect[3] and (text is None or st==text):
   assert tr['dir']==(1.,0.)
   for c in tr['chars']:
    if chr(c[0]).strip():
     gl=font['glyf'][order[c[1]]];k=tr['size']/upm;ox,oy=c[2]
     aa,bb,dd,ee=(ox+gl.xMin*k,oy-gl.yMax*k,ox+gl.xMax*k,oy-gl.yMin*k)
     l,t,r,b=[round(v*scale) for v in (aa,bb,dd,ee)]
     assert l<r and t<b,('empty glyph',st,chr(c[0]))
     dark=sum(sum(v<145 for v in buf[j*pix.stride+l:j*pix.stride+r]) for j in range(t,b))
     assert dark/max(1,(r-l)*(b-t))>.015,('masked glyph',st,chr(c[0]))
   chosen.append(tr)
 return chosen
def check_pdf(path,s,g):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А1',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01')
  assert textclip(p,(786,574,834,588))=='' and textclip(p,(802,554,818,567))=='','unconfirmed org or mass'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А–А','Б–Б','В–В','108±0,2','40±0,2','72±0,2','42±0,1','68±0,2','22±0,2','20±0,2','⌀20±0,05','⌀16±0,05','⌀10±0,1','R18±0,1','2отв.⌀7±0,1','0,8±0,1×45°±1°','0,5±0,1×45°±1°','Учебныйлист.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);all_lines=lines(p);arrows=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x in (59,313):arrow_at((x,342),(0,-1));assert exact((x-2.5,342),(x+2.5,342),lines(p,.79,.81))
  for x in (134,250):
   for y in (251,423):arrow_at((x,y),(-1,0));assert exact((x,y-2.5),(x,y+2.5),lines(p,.79,.81))
  arrow_at((309,126),(-1,0))
  dims=[((70,206),(286,206)),((38,100),(38,180)),((51,84),(51,100)),((70,49),(94,49)),((94,63),(178,63)),
  ((35,266),(35,410)),((50,306),(50,378)),((50,378),(50,410)),((70,435),(206,435)),((315,370),(315,410)),
  ((194,136),(194,180)),((360,205),(392,205)),((392,205),(464,205)),((516,126),(516,174)),((594,47),(634,47)),((796,140),(796,172))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);dr=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-dr[0],-dr[1]));arrow_at(r,dr)
  for l,r,y in ((286,302,206),(774,782,207)):
   assert exact((l-5,y),(r+5,y),thin)
   arrow_at((l,y),(1,0));arrow_at((r,y),(-1,0))
  assert exact((787,207),(816,207),thin),'short 4mm text dimension-line continuation'
  for x in (774,782):assert exact((x,140),(x,209),thin),'short dimension extension line'
  for x,y0,y1 in ((675,84,94),(516,174,180)):
   arrow_at((x,y0),(0,1));arrow_at((x,y1),(0,-1))
  assert textclip(p,(594,39,634,46))=='⌀20±0,05','top seat callout address'
  assert textclip(p,(590,188,628,194))=='R18±0,1','bend radius callout address'
  assert textclip(p,(730,342,790,349))=='⌀10±0,1','channel diameter callout'
  # Actual vector quarter-arc centerline in paper units, not contour/hatch.
  arcs=[];cx,cy=650,120
  for dr in p.get_drawings():
   if abs((dr.get('width') or 0)/U-.22)>.005:continue
   for it in dr['items']:
    if it[0]!='c':continue
    ends=[(it[j].x/U,it[j].y/U) for j in (1,4)]
    if all(cx-40<=x<=cx+.02 and cy-.02<=y<=cy+40 for x,y in ends):
     rr=[math.hypot(x-cx,y-cy) for x,y in ends]
     if all(abs(r-36)<.06 for r in rr):arcs.append(ends)
  assert len(arcs)>=5,('axis arc radius/quarter segments',len(arcs))
  tip=A((50-18/math.sqrt(2),30-18/math.sqrt(2)));assert exact(A((50,30)),tip,thin);arrow_at(tip,(-1,1))
  # Addressed leaders and rough signs must originate from actual geometry.
  roughs=[(front((47,48)),(205,78),'1,6'),(A((42,45)),(648,56),'0,8'),(A((114,20)),(738,98),'1,6'),(A((77,7)),(714,226),'3,2'),(G((45,25)),(481,111),'1,6')]
  for tip,bend,val in roughs:
   assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   x,y=bend;assert exact((x-2.5,y-4),bend,thin) and exact(bend,(x+4.5,y-7.8),thin) and exact((x+4.5,y-7.8),(x+24,y-7.8),thin)
   assert textclip(p,(x+3,y-9,x+25,y-1))=='Ra'+val,('rough value',val)
  for tip,k in (((765,29),1.5),((821,27),1)):
   x,y=tip;ll=lines(p,.22*k-.004,.22*k+.004);a0=(x-2.5*k,y-4*k);c0=(x+4.5*k,y-7.8*k)
   assert exact(a0,tip,ll) and exact(tip,c0,ll),'general rough scale'
   if k==1.5:assert exact(c0,(x+24*k,y-7.8*k),ll) and textclip(p,(x+3,y-12,x+37,y-1))=='Ra6,3'
  assert textclip(p,(803,18,815,27))=='(' and textclip(p,(828,18,836,27))==')','general rough brackets'
  # Datum A: validate actual supporting contour, physical triangle base and stem to frame.
  datum_support=((94, 84),(178, 84))
  assert exact(*datum_support,thick),'datum A actual supporting plane contour'
  datum_vertices=((127.9792740578363, 84), (132.0207259421637, 84), (130, 80.5))
  datum_witnesses=[]
  for vv in arrows:
   pts=[]
   for q in vv:
    if not any(math.dist(q,v)<.01 for v in pts):pts.append(q)
   if len(pts)==3 and all(any(math.dist(q,v)<.065 for v in pts) for q in datum_vertices):datum_witnesses.append(pts)
  assert len(datum_witnesses)==1,'datum A base on plane and apex outward'
  assert exact((130, 80.5),(130, 76),thin),'datum A apex-stem-frame connection'
  datum_frame=(126.5, 69, 133.5, 76)
  assert any(dr['type']=='s' and any(it[0]=='re' and max(abs(v/U-w) for v,w in zip(it[1],datum_frame))<.06 for it in dr['items']) for dr in p.get_drawings()),'datum A actual frame'
  assert textclip(p,datum_frame)=='А','datum A label/frame address'
  # Mandatory App. A: h=3.5 mm actual glyph, triangle equilateral and 2h frame.
  font_a=TTFont(io.BytesIO(d.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]))
  glyph_order_a=font_a.getGlyphOrder()
  def physical_h_at(label,box):
   found=[]
   for z in p.get_texttrace():
    t0=''.join(chr(c[0]) for c in z['chars']);rx,ry,rz,rw=(v/U for v in z['bbox'])
    if t0==label and box[0]<(rx+rz)/2<box[2] and box[1]<(ry+rw)/2<box[3]:
     heights=[(font_a['glyf'][glyph_order_a[c[1]]].yMax-font_a['glyf'][glyph_order_a[c[1]]].yMin)*z['size']/U/font_a['head'].unitsPerEm for c in z['chars'] if chr(c[0]).isalpha() or chr(c[0]).isdigit()]
     found.append(heights)
   assert len(found)==1 and found[0] and all(abs(v-3.5)<.055 for v in found[0]),('GDT/datum physical glyph h',label,found)
  physical_h_at('А',datum_frame)
  physical_h_at('0,1',(802, 101, 817, 108))
  physical_h_at('А',(817, 101, 824, 108))
  for a,b in [((795.7, 106.25),(801.3, 106.25)),((798.5, 102.75),(798.5, 106.25))]:
   assert exact(a,b,thin),'perpendicularity physical symbol 1.6h by h'
  # Raster witness interior of triangle, separated from plane and connecting line.
  datum_pix=p.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(*[v*U for v in (128,80.7,132,84.2)]),colorspace=fitz.csGRAY,alpha=False)
  for q in [(129.4, 82.9),(130.6, 82.9)]:
   ix,iy=(round(v*U*6)-o for v,o in zip(q,(datum_pix.x,datum_pix.y)))
   assert datum_pix.samples_mv[iy*datum_pix.stride+ix]<80,'datum A triangle ink masked'
  # Datum triangle and perpendicularity cell, directed to the second actual planar seat.
  assert textclip(p,(126,69,134,76))=='А'
  for a0,b0 in (((795,101),(824,101)),((802,101),(802,108)),((817,101),(817,108)),((795.7,106.25),(801.3,106.25)),((798.5,102.75),(798.5,106.25))):
   assert exact(a0,b0,all_lines) or (a0==(795,101) and any(dr['rect'].x0/U<795.1 and dr['rect'].x1/U>823.9 for dr in p.get_drawings())),'GDT vector'
  assert textclip(p,(802,101,817,108))=='0,1' and textclip(p,(817,101,824,108))=='А'
  assert exact((789,110),A((116,24)),thin);arrow_at(A((116,24)),(-7,22))
  # Exact coordinate-table cells and all physical text witnesses.
  cols=(45,75,120,165,210,310)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  for k,row in enumerate((('P1','32±0,1','34±0,1','—','Верхний вход'),('P2','—','см. P1','12±0,1','Боковой вход'),('М1','12±0,1','10±0,1','—','Крепёжное отв.'),('М2','94±0,1','62±0,1','—','Крепёжное отв.'))):
   for i,txt in enumerate(row):
    rect=(cols[i]+.3,462+12*k,cols[i+1]-.3,474+12*k)
    assert textclip(p,rect)==re.sub(r'\s+','',txt),('table address',k,i)
    assert len(glyph_witness(p,pix,rect,txt))==1,('table raster text',k,i)
  for rect,txt in (((82,41,98,48),'12±0,1'),((110,55,162,62),'42±0,1'),((120,198,236,205),'108±0,2'),((286,198,302,205),'8±0,1'),((70,427,206,434),'68±0,2'),((594,39,634,46),'⌀20±0,05'),((675,70,717,76),'5±0,1'),((570,187,635,194),'R18±0,1'),((730,342,790,349),'⌀10±0,1'),((516,181,542,188),'3±0,1'),((792,198,813,206),'4±0,1')):
   assert len(glyph_witness(p,pix,rect,txt))==1,('dimension raster',txt,rect)
  for i,t0 in enumerate(NOTES):
   y=448+9*i;sp=glyph_witness(p,pix,(589,y-6,836,y+.6));assert len(sp)==1 and ''.join(chr(c[0]) for c in sp[0]['chars']).strip()==t0.strip(),('note address',i)
  crosses=[check_cross(p,top(xy)) for xy in ((12,10),(94,62),(32,34))]+[check_cross(p,G((34,12))),check_cross(p,C((34,12)))]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  ff,tt,gg,aa,bb,cc=views(s)
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for u,v in zip(row,row[1:]):
     u,v=fn(u),fn(v);n=max(1,int(math.dist(u,v)/.8));out += [(u[0]+(v[0]-u[0])*(k+.39)/n,u[1]+(v[1]-u[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,gg,aa['full'],bb['full'],cc['full']),[front,top,G,A,B,C])]
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR',i)
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  for rect in ((565,120,10,10),(700,115,8,9),(385,340,10,8),(580,385,10,8)):assert rectfrac(*rect)>.025,('material hatch missing',rect)
  for rect in ((687,158,8,4),(431,345,5,6),(641,388,3,3)):assert rectfrac(*rect)<.025,('void hatched',rect)
  fontref=[f for f in p.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
  font=TTFont(io.BytesIO(d.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
  heights=[]
  for x,y,t0 in ((59,362,'А'),(313,362,'А'),(148,254,'Б'),(148,426,'Б'),(264,254,'В'),(264,426,'В'),(432,64,'Г'),(326,118,'Г'),(666,31,'А–А'),(432,291,'Б–Б'),(642,291,'В–В')):
   sp=glyph_witness(p,pix,(x-12,y-10,x+12,y+3),t0);assert len(sp)==1,('section label',t0,x,y)
   if t0=='А':assert abs(sp[0]['chars'][0][2][1]/U-y)<.065,'section А actual label baseline clear from arrow'
   for ch in sp[0]['chars']:
    if chr(ch[0]) not in 'АБВГ':continue
    gl=font['glyf'][order[ch[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-7)<.1;heights.append(round(h,3))
  dims_h={}
  for tr in p.get_texttrace():
   st=''.join(chr(c[0]) for c in tr['chars'])
   if st not in ('108±0,2','40±0,2','72±0,2','42±0,1','68±0,2','22±0,2','20±0,2','⌀20±0,05','⌀16±0,05','⌀10±0,1','R18±0,1'):continue
   hh=[]
   for ch in tr['chars']:
    if chr(ch[0]).isdigit():
     gl=font['glyf'][order[ch[1]]];hh.append((gl.yMax-gl.yMin)*tr['size']/upm/U)
   assert hh and all(abs(v-3.5)<.1 for v in hh),('dim physical height',st,hh)
   dims_h[st]=[round(v,3) for v in hh]
  assert len(dims_h)==11
  return {'HLR_samples':[len(q) for q in allpts],'dimension_lines':20,'physical_label_heights_mm':heights,'dimension_glyph_mm':dims_h,'roughness_local':5,'roughness_general_scale':1.5,'torus_axis_curve_segments':len(arcs),'coordinate_table_cells':20,'actual_sections':3,'center_crosses':5,'manufacturing_release_allowed':False}
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:250])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0173.step';pdf=ROOT/'SPURV-0173.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];same_volume={};same_words=[]
 def tokens(p):
  with fitz.open(str(p)) as d:return Counter(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('top_pad_shift','side_pad_shift','step_x','step_y','channel_shift','bend_radius','channel_diameter','straight_instead_elbow','top_seat_diameter','top_seat_depth','side_seat_diameter','side_seat_depth','top_chamfer','side_chamfer','mount_missing','mount_shift','mount_diameter','mount_chamfer_missing','shift'):
   print('STEP',label,flush=True);p=t/(label+'.step');make_model(p,label)
   if label in ('top_pad_shift','channel_shift','mount_shift','shift'):
    delta=cq.importers.importStep(str(p)).val().Volume()-s.Volume();assert abs(delta)<1e-4; same_volume[label]=delta
   neg.append(reject(lambda:check_model(p),label))
  for label in ('wrong_hatch','wrong_section_ref','small_label','reverse_cut','wrong_length','wrong_seat','wrong_axis_arc','wrong_radius','wrong_ra','small_general','wrong_gdt','wrong_address','datum_tip','datum_displaced','datum_stem_gap','datum_label','datum_old_scale','datum_old_frame','gdt_old_symbol','gdt_old_font','old_section_A_label','old_short_dim_text'):
   print('PDF',label,flush=True);p=t/(label+'.pdf');render(step,p,label)
   if label in ('wrong_seat','datum_tip','datum_displaced','datum_stem_gap','old_section_A_label','old_short_dim_text'):assert tokens(p)==tokens(pdf);same_words.append(label)
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  for rect,label in (((146,198,200,205),'dimension masked'),((75,499,119,509),'coordinate cell masked'),((660,22,675,31),'section label masked'),((548,100,580,180),'contour masked')):
   p=t/(label+'.pdf')
   with fitz.open(str(pdf)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  p=t/'replay.pdf';render(step,p);assert sha(p)==sha(pdf),'PDF byte repeat'
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'same_volume_negative_delta_mm3':same_volume,'same_text_multiset_rejected':same_words,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
