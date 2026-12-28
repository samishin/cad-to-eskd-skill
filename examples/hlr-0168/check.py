from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,G,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
q=math.sqrt(.5)
C1=(28,5.5);P1=(28+4.25*q,5.5-4.25*q);P2=(P1[0]+34*q,P1[1]+34*q);C2=(P2[0]+6.25*q,P2[1]-6.25*q);P3=(C2[0],C2[1]+6.25)
def radial(c,r,a):a=math.radians(a);return c[0]+r*math.cos(a),c[1]+r*math.sin(a)
def web(s,off=0):return P1[0]+(s-off)*q,P1[1]+(s+off)*q
def uv(p):return q*(p[0]+p[1])
def theoretical():return (2.5*(28+34+22)+math.pi*(5.5**2-3**2)/8+math.pi*(7.5**2-5**2)/8)*100-2.5*(math.pi*(3**2+4**2+2.5**2)+11*5+12*8)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='519f4fa898e137ac46f5a7dd3d2a38c20ac6801c29fd565b47d376ded91daa26' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,P3[0]+22,0,P3[1]+1.25)),'formed profile extents'
 bends=[];flat=[];slots=[];planes=[]
 for f in s.Faces():
  g=f.geomType();q0=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q0.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   if abs(v.X())>.999999:
    ua,ub,va,vb=BRepTools.UVBounds_s(f.wrapped);bends.append((r,p.Y(),p.Z(),math.degrees(ub-ua),abs(vb-va),f.Area()))
   elif abs(v.Z())>.999999:
    flat.append((r,p.X(),p.Y(),b.zmin,b.zmax,f.Area()))
   else:
    assert eq((abs(v.Y()),abs(v.Z())),(q,q)) and abs(v.X())<1e-6 and abs(v.Y()+v.Z())<1e-6,'web slot axis normal to straight wall'
    ss=(p.Y()-P1[0]+p.Z()-P1[1])*q;slots.append((r,p.X(),ss,f.Area()))
  elif g=='PLANE':
   d=q0.Axis().Direction();a=q0.Location();planes.append((*bounds,d.X(),d.Y(),d.Z(),a.X(),a.Y(),a.Z(),f.Area()))
  else:raise AssertionError(('unexpected face',g))
 expected=[(3,*C1,45,100,3*math.pi*25),(5.5,*C1,45,100,5.5*math.pi*25),(5,*C2,45,100,5*math.pi*25),(7.5,*C2,45,100,7.5*math.pi*25)]
 assert len(bends)==4 and all(any(eq(a,e,1e-4) for a in bends) for e in expected),'actual concentric bend radii, centers, sweep and true cylindrical length'
 assert len(flat)==2 and all(any(eq(a,e) for a in flat) for e in [(3,18,13,0,2.5,15*math.pi),(4,76,P3[0]+11,P3[1]-1.25,P3[1]+1.25,20*math.pi)]),'normal pad holes, diameters/addresses'
 assert len(slots)==2 and all(any(eq(a,e) for a in slots) for e in [(2.5,46.5,24,6.25*math.pi),(2.5,57.5,24,6.25*math.pi)]),'true oblique slot cap addresses'
 top_web=[p for p in planes if abs(abs(p[7])-q)<1e-6 and abs(p[7]+p[8])<1e-6 and p[0]<1e-6 and abs(p[1]-100)<1e-6]
 assert len(top_web)==2 and all(abs(p[-1]-(3400-96-55-math.pi*6.25))<1e-4 for p in top_web),'sloped straight wall real two faces'
 for p in top_web:assert abs(abs(q*(p[11]-P1[1]-p[10]+P1[0]))-1.25)<1e-6,'constant actual oblique wall gauge'
 for e in [(0,100,0,28,2.5,2.5),(0,100,0,28,0,0),(0,100,P3[0],P3[0]+22,P3[1]-1.25,P3[1]-1.25),(0,100,P3[0],P3[0]+22,P3[1]+1.25,P3[1]+1.25)]:
  assert any(eq(a[:6],e) for a in planes),'horizontal pads real lengths'
 # Actual notch edges are two planes normal to the web longitudinal tangent and a transverse plane X=12.
 nplanes=[]
 for p in planes:
  if abs(p[0])<1e-7 and abs(p[1]-12)<1e-7 and abs(abs(p[7])-q)<1e-6 and abs(p[7]-p[8])<1e-6:
   ss=(p[10]-P1[0]+p[11]-P1[1])*q;nplanes.append((ss,p[-1]))
 assert len(nplanes)==2 and all(any(eq(a,e) for a in nplanes) for e in [(10,30),(18,30)]),'notch true side planes at s10 and18'
 assert any(eq(p[:2],(12,12)) and abs(p[-1]-20)<1e-6 for p in planes),'actual notch axial end face'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x in (20,40,90):
  for c,r,a0 in ((C1,3,-90),(C2,5,90)):
   for a in (a0+5,a0+15,a0+25,a0+35,a0+40):
    assert ins(x,*radial(c,r+1.25,a)) and not ins(x,*radial(c,r-.1,a)) and not ins(x,*radial(c,r+2.6,a)),'physical bend thickness'
  for ss in (3,12,25,31):
   assert ins(x,*web(ss)) and not ins(x,*web(ss,1.35)) and not ins(x,*web(ss,-1.35)),'normal web thickness'
  for yy in (5,25):assert ins(x,yy,1.25)
  for yy in (P3[0]+3,P3[0]+18):assert ins(x,yy,P3[1])
 assert not ins(52,*web(24)) and ins(52,*web(26.6)),'closed true slot'
 assert not ins(8,*web(14)) and ins(12.1,*web(14)) and ins(8,*web(18.1)),'open true notch'
 assert not ins(18,13,1.25) and not ins(76,P3[0]+11,P3[1]),'pad holes through'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.005,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(q0['section'])) for q0 in (a,b)];assert loops==[2,2]
 return s,{'faces':len(s.Faces()),'bends':bends,'normal_pad_holes':flat,'normal_web_slot_caps':slots,'open_notch_planes':nplanes,'bend_wall_stations':30,'web_wall_stations':12,'pad_stations':12,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q0,b,h in traces if q0==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('100±0,2',145,27),('28±0,2',383,156),('22±0,2',A((P3[0]+11,0))[0],66),('R3±0,1',(A(radial(C1,-8,-65))[0]+375)/2,A(radial(C1,-8,-65))[1]-3),('R5±0,1',(A(radial(C2,-9,110))[0]+522)/2,A(radial(C2,-9,110))[1]-3),('45°±0,5°',436,155),('45°±0,5°',451,75),('2,5±0,1',(B((P3[0]+13,0))[0]+545)/2,B((0,P3[1]+1.25))[1]-10),('Ra 3,2',120,298),('Ra 6,3',537,17),('3',351,334),('4',299,355)]
  for t,x,y in ms:mark(t,x,y,3.5)
  for x,y,l in ((18,13,'1'),(76,P3[0]+11,'2')):m=T((x,y));mark(l,m[0]+25,m[1]-19,3.5)
  aa,bb=B(web(0,1.25)),B(web(34,1.25));mid=((aa[0]+bb[0])/2-20.6*q,(aa[1]+bb[1])/2-20.6*q);mark('34±0,2',*mid,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  p0=A(web(20,1.25))
  for t,x,y in [('А-А',435,56),('Б-Б',435,181),('А',161,144),('А',161,323),('Б',73,144),('Б',73,323),('Г',p0[0]-16,p0[1]-18),('Г',317,299)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Поз.','X±0,1','u±0,1','Размер','Поверхность'),('1','18','13','⌀6±0,1','Низкая'),('2','76','11','⌀8±0,1','Высокая'),('3','52','24','16×5±0,1','Стенка'),('4','0*','14','12×8±0,2','Вырез с торца')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[42,83,129.5,176.5,229][i],352+10*j,3.2)
  for y,t in [(313,'1. X от левого торца; u низкой полки от свободного края.'),(321,'2. u высокой полки от гиба; u стенки от нижнего касания.'),(329,'3. Вырез 4 открыт с торца X=0; u его середины по стенке.'),(337,'4. Ra 3,2 на кромках отверстий и вырезов. Заусенцы удалить.'),(345,'5. Перепад верхних полок 27,12* мм. * Размер для справок.'),(353,'6. Развёртка не назначена. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];cubics=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q0.x,q0.y)) for o in dr['items'] if o[0]=='l' for q0 in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    z=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(z)
    if .17<=wd<=.32:thin.append(z)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q0,v)<.065 for v in vv) for q0 in exp) for vv in arrows),('arrow',t,d)
  for x in (149,61):
   for y in (144,323):arrow((x,y),(-1,0))
  arrow(A(web(20,1.25)),(q,q))
  for x0,x1,y in [(45,245,30),(355,411,159),(A((P3[0],0))[0],A((P3[0]+22,0))[0],69)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  a,b=B((P3[0]+13,P3[1]+1.25)),B((P3[0]+13,P3[1]-1.25));assert exact((a[0],a[1]-8),(b[0],b[1]+8),thin);arrow(a,(0,1));arrow(b,(0,-1))
  a0=(aa[0]-19*q,aa[1]-19*q);b0=(bb[0]-19*q,bb[1]-19*q);assert exact(a0,b0,thin);arrow(a0,(-q,q));arrow(b0,(q,-q))
  leads=[(T((21,13)),(108,302)),(G((60,uv(web(24)))),(342,337)),(G((12,uv(web(14)))),(291,358)),(A(radial(C1,3,-65)),A(radial(C1,-8,-65))),(A(radial(C2,5,110)),A(radial(C2,-9,110)))]
  for x,y,r in ((18,13,3),(76,P3[0]+11,4)):
   p0=T((x,y));leads.append((T((x+r,y)),(p0[0]+17,p0[1]-16)))
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  sweeps=[]
  for center,r,start,end in [(A(C1),20,-90,-45),(A(C2),20,90,135)]:
   x,y=center;aa0,bb0=map(math.radians,(start,end));point=lambda a:(x+r*math.cos(a),y-r*math.sin(a));arrow(point(aa0),(math.sin(aa0),math.cos(aa0)));arrow(point(bb0),(-math.sin(bb0),-math.cos(bb0)))
   segments=[c for c in cubics if all(abs(math.dist(c[k],center)-r)<.04 for k in (0,3))];assert segments
   cur=point(aa0);points=[cur]
   for _ in range(len(segments)):
    matches=[(i,c if math.dist(c[0],cur)<.06 else tuple(reversed(c))) for i,c in enumerate(segments) if min(math.dist(c[0],cur),math.dist(c[-1],cur))<.06];assert len(matches)==1
    i,c=matches[0];segments.pop(i)
    for k in range(1,11):
     t=k/10;v=1-t;pt=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1));assert abs(math.dist(pt,center)-r)<.025;points.append(pt)
    cur=c[-1]
    if math.dist(cur,point(bb0))<.06:break
   assert not segments and math.dist(cur,point(bb0))<.06
   angles=[(math.degrees(math.atan2(y-v[1],v[0]-x))-start)%360 for v in points];angles[0]=0
   assert abs(angles[-1]-(end-start))<.1 and all(b>=a-.1 for a,b in zip(angles,angles[1:]));sweeps.append(angles[-1])
  for x in [26,58,108,151,202,256]:assert exact((x,347),(x,397),thin),'table grid'
  for y in range(347,398,10):assert exact((26,y),(256,y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(v['sharp']+v['silhouette'],fn) for v,fn in [(f,F),(t,T),(a['full'],A),(b['full'],B),(g,G)]]+[samples(v['section'],fn) for v,fn in [(a,A),(b,B)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q0):
   i,j=[math.floor(k/5) for k in q0]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,zz in enumerate(allpts):assert zz and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in zz),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q0,rad=1):
   x,y=[round(v*U*2) for v in q0];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for zz in allpts:assert sum(map(ink,zz))/len(zz)>.97,'raster contour'
  # Physical bend radii, true slot and open notch boundaries in normal projection.
  errs=[]
  for fn in (A,B):
   for c,r,a0 in ((C1,3,-90),(C1,5.5,-90),(C2,5,90),(C2,7.5,90)):
    for angle in (a0+5,a0+15,a0+25,a0+35,a0+40):
     p0=fn(radial(c,r,angle));err=min(dist(p0,x,y) for x,y in candidate(p0));errs.append(err);assert err<.1 and ink(p0,2),'cylindrical radius raster'
  for xx,ss in [(0,10),(6,10),(12,10),(12,14),(12,18),(6,18),(0,18)]:
   p0=G((xx,uv(web(ss))));assert any(dist(p0,a,b)<.06 for a,b in candidate(p0)) and ink(p0,2),'true open notch edge'
  for x0,angles in ((46.5,range(90,271,30)),(57.5,range(-90,91,30))):
   for phi in angles:
    p0=G((x0+2.5*math.cos(math.radians(phi)),uv(web(24))+2.5*math.sin(math.radians(phi))))
    assert any(dist(p0,a,b)<.06 for a,b in candidate(p0)) and ink(p0,2),'true oblique slot cap'
  for fn in (A,B):
   for yy in (5,12,21):
    pts=[fn((yy+i*.2,z*.1+.7)) for i in range(-5,6) for z in range(10)];assert sum(ink(v,0) for v in pts)/len(pts)>.025,'low pad hatch missing'
   for yy in (P3[0]+6,P3[0]+16):
    pts=[fn((yy+i*.2,P3[1]+z*.12)) for i in range(-5,6) for z in range(-5,6)];assert sum(ink(v,0) for v in pts)/len(pts)>.025,'high pad hatch missing'
  for fn,ss in ((A,24),(B,14)):
   for ds in (-.7,0,.7):
    for off in (-.5,0,.5):assert not ink(fn(web(ss+ds,off)),0),'slot/notch void hatched'
  crosses=[check_cross(p,pt) for pt in [T((18,13)),T((76,P3[0]+11)),G((52,uv(web(24))))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(zz) for zz in allpts],'leader_addresses':len(leads),'sweep_arcs':sweeps,'table_cells':25,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':3,'bend_arc_station_count':len(errs),'max_paper_curve_deviation_mm':max(errs),'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0168.step';pdf=ROOT/'SPURV-0168.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  qq=Path(td)
  for label in ('length','thickness','low_pad','web','high_pad','r1','r2','a1','a2','low_hole_x','low_hole_u','low_hole_diameter','high_hole_x','high_hole_u','high_hole_diameter','web_slot_x','web_slot_s','web_slot_length','web_slot_width','web_notch_length','web_notch_s','web_notch_width','web_notch_start_x'):
   p=qq/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','length_dim','swap_flat','ra','reverse_cut','swap_web','low','high','r1','r2','a1','a2','web','thickness','general_unscaled','bracket_oversized','slot_size','notch_s','omit_hatch'):
   p=qq/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(155,380,199,386)),('fake_org',None),('fake_divider',None),('masked_slot',(314,337,330,346))]:
   p=qq/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=qq/'reg.step';pp=qq/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
