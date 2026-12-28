from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,G,mass_contract,U,TT
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
u=math.radians(12);co=math.cos(u);si=math.sin(u);ta=math.tan(u)
def cy(x):return -6+x*ta
def theoretical():return math.pi*(625*9+(576+600+625)/3+484*47+361*5+2*(484+440+400)/3-36*64/co)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='2b776e175f4378e9baf77bf10c2fb7149e14a2129f0ffe96f344a2f0a437a4ee' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,64,-25,25,-25,25)),'outer extents'
 cylinders=[];planes=[];cones=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   assert abs(v.X())>.1
   cylinders.append((r,abs(v.X()),v.Y()*math.copysign(1,v.X()),v.Z()*math.copysign(1,v.X()),p.Y()-p.X()*v.Y()/v.X(),p.Z()-p.X()*v.Z()/v.X(),*bounds,f.Area()))
  elif g=='PLANE':
   v=q.Axis().Direction();planes.append((*bounds,v.X(),v.Y(),v.Z(),f.Area()))
  elif g=='CONE':
   c=q.Cone();v=c.Axis().Direction();p=c.Axis().Location();cones.append((abs(math.degrees(c.SemiAngle())),abs(v.X()),v.Y(),v.Z(),p.Y(),p.Z(),b.xmin,b.xmax,f.Area()))
  else:raise AssertionError(('unexpected face',g))
 assert len(cylinders)==5
 for r,x0,x1 in [(25,1,10),(22,10,35),(19,35,40),(22,40,62)]:
  assert any(eq(c,(r,1,0,0,0,0,x0,x1,-r,r,-r,r,2*math.pi*r*(x1-x0)),1e-4) for c in cylinders),('cylinder address',r,x0,x1)
 assert any(eq(c,(6,co,si,0,-6,0,0,64,-6-6/co,cy(64)+6/co,-6,6,2*math.pi*6*64/co),1e-4) for c in cylinders),'true tilted cylindrical through bore'
 assert len(cones)==2
 for r0,r1,x0,x1 in [(24,25,0,1),(22,20,62,64)]:
  assert any(eq(c,(45,1,0,0,0,0,x0,x1,math.pi*(r0+r1)*math.sqrt(2)*(x1-x0)),1e-4) for c in cones),'true chamfer'
 for e in [(0,0,-24,24,-24,24,math.pi*(576-36/co)),(10,10,-25,25,-25,25,141*math.pi),(35,35,-22,22,-22,22,123*math.pi),(40,40,-22,22,-22,22,123*math.pi),(64,64,-20,20,-20,20,math.pi*(400-36/co))]:
  assert any(eq((*p[:6],p[-1]),e,1e-4) for p in planes),('addressed planar feature',e)
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for xx,r in [(5,25),(20,22),(37,19),(45,22),(61,22)]:
  for a in range(0,360,45):
   ca=math.cos(math.radians(a));sa=math.sin(math.radians(a));assert ins(xx,(r-.1)*ca,(r-.1)*sa) and not ins(xx,(r+.1)*ca,(r+.1)*sa),'coaxial outer cylinder'
 for xx in (0.01,2,15,28,37,48,63.99):
  for a in range(0,360,30):
   ca=math.cos(math.radians(a));sa=math.sin(math.radians(a))
   assert not ins(xx,cy(xx)+5.9/co*ca,5.9*sa) and ins(xx,cy(xx)+6.1/co*ca,6.1*sa),'actual ellipse bore stations'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(j['section'])) for j in (a,b)];assert loops==[2,2]
 for xx in (0,64):
  for yy in (cy(xx)-6/co,cy(xx)+6/co):
   assert any(any(eq(p,(xx,yy)) for p in lp) for lp in closed_loops(a['section'])),'section through inclined axis'
 return s,{'faces':len(s.Faces()),'cylinders':cylinders,'chamfers':cones,'planes':planes,'tilted_bore_axis_angle_deg':12,'entry_y':-6,'exit_y':cy(64),'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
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
  ms=[('64±0,2',109,23),('10±0,1',55,40),('⌀50±0,1',27,110),('⌀44±0,1',185,110),('1±0,1×45°',49.5,172),('2±0,1×45°',196.5,170),('Ra 3,2',148,171),('6±0,1',315,112.5),('⌀12±0,1',362,114),('12°±0,5°',556.5,91),('5±0,1',428.75,34),('35±0,1',378.75,180),('⌀38±0,1',462,41),('Ra 1,6',403,42),('О',257,239),('О',463,234),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',374,30),('Б-Б',264,185),('В',464,172),('А',35,97),('А',180,97),('Б',87,50),('Б',87,168),('В',211,234)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  for x,y in [(388,30),(473,173)]:mark('(2,5:1)',x,y,3.5)
  for y,t in TT:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];curves=[];axial=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q0.x,q0.y)) for o in dr['items'] if o[0]=='l' for q0 in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:curves.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    z=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(z)
    if .17<=wd<=.32:thin.append(z)
    if .195<=wd<=.205 and all(327<=v[0]<=500 and 80<=v[1]<=125 for v in z) and abs(z[1][1]-z[0][1])>.05:axial.append(z)
  assert len(axial)>5 and all(all(abs(y-A((0,-6))[1]+(x-335)*ta)<.06 for x,y in z) for z in axial),'actual inclined axis, no extra apparent axis'
  # Independent vector witness: derive the forbidden interval from each actual
  # painted character bbox, in the inclined-axis paper-coordinate frame.
  bore_center=A((12,cy(12)))
  def on_axis(q):return (q[0]-bore_center[0])*co-(q[1]-bore_center[1])*si
  glyphs=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])=='⌀12±0,1']
  assert len(glyphs)==1,'one bore diameter glyph trace'
  spans=[]
  for ch in glyphs[0]['chars']:
   x0,y0,x1,y1=[v/U for v in ch[3]]
   ts=[on_axis((x,y)) for x in (x0,x1) for y in (y0,y1)]
   spans.append((min(ts)-.15,max(ts)+.15))
  projected=[tuple(sorted(on_axis(v) for v in z)) for z in axial]
  assert all(hi<=glo or lo>=ghi for lo,hi in projected for glo,ghi in spans),'bore axis intersects dimension characters (ГОСТ 2.307-2011 5.31)'
  assert any(hi<0 and hi>=-9 for lo,hi in projected) and any(0<lo<=4 for lo,hi in projected),'axis interrupted too widely around dimension'
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q0,v)<.065 for v in vv) for q0 in exp) for vv in arrows),('arrow',t,d)
  for x in (35,180):arrow((x,110),(0,1))
  for y in (50,168):arrow((75,y),(-1,0))
  arrow((180,240),(-1,0))
  for x0,x1,y in [(45,173,25),(45,65,42),(422.5,435,36),(335,422.5,182)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  for x,y0,y1 in [(30,60,160),(188,66,154),(318,105,120)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  p0=A((12-6*si,cy(12)+6*co));p1=A((12+6*si,cy(12)-6*co));assert exact(p0,p1,thin);arrow(p0,(p0[0]-p1[0],p0[1]-p1[1]));arrow(p1,(p1[0]-p0[0],p1[1]-p0[1]))
  o=A((6/ta,0));r=135;pa=(o[0]+r,o[1]);pb=(o[0]+r*co,o[1]-r*si)
  arrow(pa,(0,1));arrow(pb,(-si,-co))
  assert any(math.dist(c[0],pa)<.07 and math.dist(c[-1],pb)<.07 or math.dist(c[0],pb)<.07 and math.dist(c[-1],pa)<.07 for c in curves),'physical angular arc and endpoints'
  leads=[(F((.5,-24.5)),(34,174)),(F((63,-21)),(178,172)),(F((50,-22)),(137,175)),(A((37.5,19)),(448,43)),(A((35,cy(35)+6/co)),(393,45))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  # A removed section must show only intersected contours, not rear edges.
  pp=B((0,0));qq=B((cy(15),0));rx=44;rrx=12/co;rry=12
  for a,b in thick:
   if all(abs(v[0]-pp[0])<rx+1 and abs(v[1]-pp[1])<rx+1 for v in (a,b)):
    for x,y in (a,b):
     assert abs(math.hypot(x-pp[0],y-pp[1])-rx)<.12 or abs(math.hypot((x-qq[0])/rrx,(y-qq[1])/rry)-1)<.015,'rear projected contour in removed section'
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(v['sharp']+v['silhouette'],fn) for v,fn in [(f,F),(t,T),(a['full'],A),(g,G)]]+[samples(v['section'],fn) for v,fn in [(a,A),(b,B)]]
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
  errs=[]
  for fn,xx,rad,sc in [(B,15,22,2),(G,64,20,2.5)]:
   for phi in range(0,360,10):
    c=math.cos(math.radians(phi));v=math.sin(math.radians(phi))
    for p0 in (fn((rad*c,rad*v)),fn((cy(xx)+6/co*c,6*v))):
     err=min(dist(p0,a,b) for a,b in candidate(p0));errs.append(err);assert err<.1 and ink(p0,2),'actual circular and elliptical stations'
  # Duplicate boundaries rejected independently from absence and raster.
  bsec=views(s)[3]
  for lp in closed_loops(bsec['section']):
   for aa,bb in zip(lp,lp[1:]):
    l,r=B(aa),B(bb)
    assert sum(math.dist(l,x)<.005 and math.dist(r,y)<.005 or math.dist(l,y)<.005 and math.dist(r,x)<.005 for x,y in thick)==1,'removed-section duplicate/missing boundary'
  for x,y in [(350,75),(390,65),(442,140),(460,145),(244,221),(285,260)]:
   pts=[(x+i*.25,y+j*.25) for i in range(10) for j in range(10)];assert sum(ink(v,0) for v in pts)/len(pts)>.025,('material hatch missing',x,y)
  for p0 in [A((5,cy(5)-3)),A((24,cy(24)+3)),A((52,cy(52)-3)),B((cy(15)+2,2))]:assert not any(ink((p0[0]+i*.25,p0[1]+j*.25),0) for i in range(-2,3) for j in range(-2,3)),'bore void hatched'
  crosses=[check_cross(p,pt) for pt in [B((0,0)),B((cy(15),0)),G((0,0)),G((cy(64),0))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(zz) for zz in allpts],'leader_addresses':len(leads),'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'circle_ellipse_stations':len(errs),'max_curve_paper_deviation_mm':max(errs),'removed_sections_only':True,'centre_crosses':4,'inclined_axis_clear_of_dimension':True,'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0190.step';pdf=ROOT/'SPURV-0190.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  qq=Path(td)
  for label in ('length','flange_diameter','flange_length','body_diameter','chamfer_left','chamfer_right','chamfer_swap','groove_x_start','groove_width','groove_diameter','groove_other_side','bore_diameter','bore_angle_deg','bore_entry_y','bore_entry_z','bore_reverse','bore_mirror','bore_entry_flip','bore_wrong_plane','bore_blind'):
   p=qq/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('wrong_B','length_dim','flange_length','flange_d','body_d','chamfer_left','chamfer_right','body_ra','reverse_A','entry','bore_d','angle','wrong_angle_arc','wrong_bore_axis','axis_over_dimension','groove_width','groove_x','groove_d','bore_ra','general_unscaled','bracket_oversized','omit_A_hatch','omit_B_hatch','B_full_view','scale3_A','scale_label','wrong_TT','wrong_ellipse_center'):
   p=qq/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_dimension',(549,88,564,94)),('fake_org',None),('fake_divider',None),('masked_bore_ellipse',(483,222,495,228))]:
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
