from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,G,A,B,C,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def volume(s):p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);return p.Mass(),er
def parabola(x):return x*x/100+x/5-15
STATIONS=[-45,-40,-30,-20,-10,0,10,20,30,32]
def rim(sg):
 lo,hi=-50.,-49.
 for i in range(70):
  x=(lo+hi)/2
  if x*x+(parabola(x)+3*sg)**2>2500:lo=x
  else:hi=x
 return (lo+hi)/2
def arcint(x):
 u=x/50+.2
 return 25*(u*math.sqrt(1+u*u)+math.asinh(u))
def floor_area():
 xu,xl=rim(1),rim(-1)
 I=lambda x:(x*math.sqrt(max(0,2500-x*x))+2500*math.asin(x/50))/2
 J=lambda x:x**3/300+x*x/10-12*x
 return 2*(I(xu)-I(-50))+(I(xl)+J(xl))-(I(xu)+J(xu))+6*(32-xl)
def theoretical():
 return math.pi*(2500*14-9**2*11-13**2*3-3**2*11-5**2*3-2.5**2*14-3.5**2*10-6**2*4-2.5**2*14)-5*floor_area()
def check_model(path):
 assert sha(ROOT/'requirements.json')=='6d94e8a70cd54e6bdc2a1e2f60b3ea233dc694dcb8d110629607a9166aba60a6' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 curves=[];rim_edges=[];station_checks=[]
 for e in s.Edges():
  g=e.geomType()
  if g=='BSPLINE':
   a,b=e.startPoint().toTuple(),e.endPoint().toTuple();q=e._geomAdaptor().BSpline();pts=[e.positionAt(i/80).toTuple() for i in range(81)]
   if abs(a[2]-b[2])<1e-5 and abs(a[0]-b[0])>70:
    z=a[2];sg=1 if a[1]-parabola(a[0])>0 else -1
    err=max(abs(y-parabola(x)-sg*3) for x,y,_ in pts)
    assert err<2e-6 and min(abs(z-j) for j in (9,14))<1e-5,'physical B-spline follows exact parabola'
    assert abs(min(a[0],b[0])-rim(sg))<2e-5 and abs(max(a[0],b[0])-32)<1e-5,'trimmed actual endpoints'
    for x in STATIONS:
     lo,hi=0.,1.;forward=a[0]<b[0]
     for i in range(45):
      mid=(lo+hi)/2;v=e.positionAt(mid)
      if (v.x<x)==forward:lo=mid
      else:hi=mid
     v=e.positionAt((lo+hi)/2);assert abs(v.x-x)<2e-5 and abs(v.y-parabola(x)-sg*3)<2e-6,'station mismatch'
     station_checks.append((z,sg,x,v.y,parabola(x)+sg*3))
    curves.append({'z':z,'side':sg,'degree':q.Degree(),'poles':q.NbPoles(),'rational':q.IsRational(),'max_deviation_mm':err,'rim_x':min(a[0],b[0]),'end_x':max(a[0],b[0])})
   elif abs(a[0]-b[0])<1e-5 and abs(a[1]-b[1])<1e-5:
    sg=1 if a[1]>0 else -1
    assert all(abs(x-rim(sg))<2e-5 and abs(x*x+y*y-2500)<1e-4 for x,y,z in pts) and eq(sorted([a[2],b[2]]),[9,14]),'open rim physical edge'
    rim_edges.append((sg,a,b))
   else:raise AssertionError(('unexpected spline edge',a,b))
 assert len(curves)==4 and len(rim_edges)==2 and len(station_checks)==40,'four actual curved boundaries and two open rim edges'
 assert all(not q['rational'] for q in curves) and len([q for q in curves if abs(q['z']-9)<1e-5 and q['degree']==2 and q['poles']==3])==2,'exact quadratic lower boundaries'
 cylinders=[];planes=[];extr=[]
 for f in s.Faces():
  g=f.geomType();b=f.BoundingBox();q=f._geomAdaptor();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();assert abs(a.Direction().Z())>.999999,'cylinder direction'
   cylinders.append((c.Radius(),a.Location().X(),a.Location().Y(),b.zmin,b.zmax,f.Area()))
  elif g=='PLANE':planes.append((*bb,f.Area()))
  elif g=='EXTRUSION':extr.append((*bb,f.Area()))
  else:raise AssertionError(('unexpected surface',g))
 xu,xl=rim(1),rim(-1);yu,yl=parabola(xu)+3,parabola(xl)-3
 opening=2*math.pi-(math.atan2(yu,xu)-math.atan2(yl,xl))
 exp=[(50,0,0,0,14,2*math.pi*50*14-50*opening*5)]
 for r,x,y,z0,z1 in [(2.5,-28,-28,0,14),(6,26,-29,0,4),(13,0,0,0,3),(3,-24,22,0,11),(2.5,30,26,0,14),(3.5,26,-29,4,14),(9,0,0,3,14),(5,-24,22,11,14)]:exp.append((r,x,y,z0,z1,2*math.pi*r*(z1-z0)))
 assert len(cylinders)==9 and all(any(eq(a,e,1e-4) for a in cylinders) for e in exp),'real hole/counterbore addresses or outer open arc'
 ex=[(xu,32,-13,4.64,9,14,(arcint(32)-arcint(xu))*5),(xl,32,-19,-1.36,9,14,(arcint(32)-arcint(xl))*5)]
 assert len(extr)==2 and all(any(eq(a,e,1e-4) for a in extr) for e in ex),'actual extruded parabolic walls'
 expectedplanes=[(-50,32,-19,4.64,9,9,floor_area()),(32,32,-1.36,4.64,9,14,30),(-13,13,-13,13,3,3,math.pi*(169-81)),(-29,-19,17,27,11,11,math.pi*(25-9)),(20,32,-35,-23,4,4,math.pi*(36-12.25))]
 for e in expectedplanes:assert any(eq(a,e,1e-4) for a in planes),('physical plane and area',e)
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x in STATIONS[:-1]:
  y=parabola(x)
  assert not ins(x,y,13) and ins(x,y,8.9),'groove floor'
  for sg in (-1,1):assert not ins(x,y+sg*2.9,13) and ins(x,y+sg*3.1,13),'groove sides'
 assert not ins(-49.99,parabola(-49.99),13) and ins(-49.99,parabola(-49.99),8.9),'open entry at perimeter'
 assert not ins(31.9,parabola(31.9),13) and ins(32.1,parabola(32.1),13),'actual end wall'
 for x,y in ((0,0),(-24,22),(30,26),(26,-29),(-28,-28)):
  assert all(not ins(x,y,z) for z in (.1,5,13.9)),'through hole blocked'
 v,err=volume(s);assert abs(v-theoretical())<1e-3 and abs(s.Volume()-theoretical())<1e-3,('independent volume',v,s.Volume(),theoretical())
 f,g,a,b,c=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b,c)];assert loops==[2,2,4] and [len(q['full']['sharp']) for q in (a,b,c)]==[22,27,47]
 return s,{'faces':len(s.Faces()),'curves':curves,'actual_station_values':station_checks,'rim_edges':rim_edges,'cylinder_addresses':cylinders,'extrusion_surfaces':extr,'groove_floor_area_mm2':floor_area(),'volume_mm3':v,'formula_mm3':theoretical(),'occt_error':err,'cadquery_default_volume_mm3':s.Volume(),'section_loops':loops,'full_HLR_edges':[22,27,47]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def fmt(x):return f'{x:.2f}'.rstrip('0').rstrip('.').replace('.',',')
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('⌀100±0,1',259,27),('⌀18',168,119),('32±0,1',177,223),('О',139,108),('X',157,107),('Y',151,103),('1',74,57),('2',228,49),('3',223.5,185),('4',66,186),('⌀26±0,1',508,58),('Yц = 0,01(X+10)×(X+10)-16',445,142),('14±0,1',31,255),('6±0,1',115,228),('Гл. 5±0,1',82,277),('Гл. 3±0,1',209,280),('Ra 3,2',486,277),('Гл. 3±0,1',77.5,289),('Гл. 4±0,1',207.5,323),('* Размеры для справок.',43,388),('Ra 6,3',537,17),('(1:1)',453,24),('(1:1)',153,292)]
  for t,x,y in ms:mark(t,x,y,3.5)
  mark('+0,018',166,111,2.5)
  # Actual outline heights, not PDF font em box or whole run with parentheses.
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А',157,11),('А',157,220),('Б',217,30),('Б',217,211),('В',57,48),('В',211,205),('Г',446,23),('Г',289,265),('А-А',145,235),('Б-Б',450,235),('В-В',140,291)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(q.yMax for q in gs)-min(q.yMin for q in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('X*','Yц*','Y-*','Y+*')]+[(fmt(x),fmt(parabola(x)),fmt(parabola(x)-3),fmt(parabola(x)+3)) for x in STATIONS]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[360,420,480,547.5][i],155.5+7*j,3.3)
  rows=[('Отв.','X','Y','d','D','Сторона','Разрез','Допуск d'),('1','-24','22','6','10','верх','В-В','±0,05'),('2','30','26','5','-','-','Б-Б','±0,05'),('3','26','-29','7','12','низ','В-В','±0,05'),('4','-28','-28','5','-','-','-','±0,05')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[40,75,113,151,189,228,265.5,300.5][i],340+9*j,3.3)
  for t,y in [('1. Парабола Yц по формуле; откл. Yц ±0,1 мм.',313),('2. Ширина паза 6 по Y, не по нормали; края Yц±3.',319),('3. Паз открыт слева до наружного контура.',325),('4. Координаты отверстий от О; X, Y, D: ±0,1 мм.',331),('5. Ra 1,6 — стенка центрального отверстия.',337),('6. Ra 3,2 — стенки и дно паза; неуказанные ±0,2 мм.',343),('7. Неуказанные углы ±1°. Посадки не подтверждены.',349),('8. Учебная геометрия. Не для производства.',355)]:mark(t,435,y,3.1)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  thick=[];thin=[];general=[];cent=[];arrows=[];paths=p.get_drawings()
  for z in paths:
   wd=(z.get('width') or 0)/U
   if z['type']=='f' and z.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in z['items'] if o[0]=='l' for q in o[1:]])
   for it in z['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
    if .195<=wd<=.205:cent.append(q)
    if .325<=wd<=.34:general.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  roughness=check_general_finish(path)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x,a,b in [(171,97,133),(34,241,269)]:assert exact((x,a),(x,b),thin);arrow((x,a),(0,-1));arrow((x,b),(0,1))
  assert exact((145,226),(209,226),thin);arrow((145,226),(-1,0));arrow((209,226),(1,0))
  assert exact((104,231),(126,231),thin);arrow((109,231),(1,0));arrow((121,231),(-1,0))
  for x,yt,yb in [(145,11,220),(205,30,211)]:
   for y in (yt,yb):arrow((x,y),(-1,0))
  ang=math.atan2(-51,50);ux,uy=math.cos(ang),math.sin(ang);off=-uy*(-24)+ux*22
  for sg in (-1,1):
   q=F((sg*55*ux-off*uy,sg*55*uy+off*ux));arrow(q,(-uy,-ux))
  arrow((280,258),(0,-1))
  t1=-24*ux+22*uy;t3=26*ux-29*uy
  leads=[(F((50/math.sqrt(2),50/math.sqrt(2))),(240,29)),(F((-24,22)),(82,59)),(F((30,26)),(219,51)),(F((26,-29)),(215,187)),(F((-28,-28)),(74,188)),(G((13/math.sqrt(2),13/math.sqrt(2))),(489,60)),
    (A((-15,9)),(98,280)),(A((11,3)),(190,282)),(B((0,9)),(475,281)),(C((t1+5,11)),(96,291)),(C((t3-6,4)),(189,325))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in [([330,390,450,510,585],[151+7*j for j in range(12)]),([24,56,94,132,170,208,248,283,318],[334+9*j for j in range(6)])]:
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin)
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  # Independent curved centreline law: extract actual thin polyline segments, compute gaps in physical arc length.
  cseg=[]
  for a,b in cent:
   p0,p1=[((x-145)/2,(115-y)/2) for x,y in (a,b)]
   if p0[0]<p1[0] and p0[0]>=-50.01 and p1[0]<=32.01 and p1[0]-p0[0]<.4 and all(abs(y-parabola(x))<.025 for x,y in (p0,p1)):cseg.append((p0[0],p1[0]))
  cseg.sort();assert len(cseg)>250,'curved centreline absent or thickness wrong'
  runs=[];start,last=cseg[0]
  for a,b in cseg[1:]:
   gap=2*(arcint(a)-arcint(last))
   if abs(gap)<.04:last=b
   else:assert abs(gap-1.5)<.065,('curved centreline gap',gap);runs.append((start,last));start,last=a,b
  runs.append((start,last));lens=[2*(arcint(b)-arcint(a)) for a,b in runs]
  assert any(abs(q-1.2)<.06 for q in lens) and any(q>6 for q in lens) and abs(runs[0][0]+50)<.02 and abs(runs[-1][1]-32)<.02,'curved centreline phase and endpoints'
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,g,a,b,c=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(g,G),(a['full'],A),(b['full'],B),(c['full'],C)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B),(c,C)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  # Independent profile station anchor on actual PDF and rim endpoints.
  for x in STATIONS:
   for sg in (-1,1):
    q=F((x,parabola(x)+sg*3));assert any(dist(q,a,b)<.08 for a,b in candidate(q)) and ink(q,2),('actual groove station raster/vector',x,sg)
  for sg in (-1,1):
   x=rim(sg);q=F((x,parabola(x)+sg*3));assert any(dist(q,a,b)<.08 for a,b in candidate(q)) and ink(q,2),'actual open rim endpoint'
  def frac(x,y):return sum(ink((x+i*.3,y+j*.3),0) for i in range(10) for j in range(10))/100
  for x,y in [(60,247),(190,249),(385,247),(493,248),(100,306),(185,306)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(140,247),(140,265),(112,245),(449,245),(500,246),(112,307),(182,305)]:assert frac(x,y)<.065,('void hatched',x,y)
  crosses=[check_cross(p,pt) for pt in [(145,115),(450,85)]+[fn((x,sg*y)) for x,y,*_ in R['nominal']['holes'] for fn,sg in ((F,1),(G,-1))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'linear_dims':4,'leader_addresses':len(leads),'station_raster_anchors':22,'curved_centerline_runs':len(runs),'curved_centerline_segments':len(cseg),'table_cells':84,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':10,'roughness_witness':roughness,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0148.step';pdf=ROOT/'SPURV-0148.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  labels=['outer','height','central','central_cb','central_dep','groove_a','groove_xc','groove_yc','groove_width','groove_end','groove_depth','closed_entry']
  labels += [f'h{i}_{j}' for i in (1,2,3,4) for j in ('x','y','r')]+[f'h{i}_{j}' for i in (1,3) for j in ('cb','depth','side')]
  for label in labels:
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['cadquery_default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('outer','bore','bore_dev','end','track_center','swap_holes','cb','law','station','small_label','height','width','depth','cb_depth','groove_ra','general_unscaled','bracket_oversized','h1_depth','h3_depth','hole_address','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  track_pt=F((-20,parabola(-20)+3))
  for label,box in [('masked_table',(477,181,483,186)),('fake_org',None),('fake_divider',None),('masked_track',(track_pt[0]-2,track_pt[1]-2,track_pt[0]+2,track_pt[1]+2))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
