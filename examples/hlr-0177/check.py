from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,L,Rv,A,B,V,G,D,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def radial(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='f17c5711524597acd357bc70d4208fa0b435e8f800f1e99da495a9eecc767f6e' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,62,-32,32,0,32)),'actual half sleeve extents'
 main=[];holes=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();ax=c.Axis();p=ax.Location();n=ax.Direction();r=c.Radius();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped)
   assert abs(n.X())>.999999,'actual cylinder axis X'
   bb=f.BoundingBox()
   if r>15:main.append((r,p.Y(),p.Z(),math.degrees(u1-u0),bb.xmin,bb.xmax,f.Area()))
   else:holes.append((r,p.Y(),p.Z(),bb.xmin,bb.xmax,f.Area()))
  else:
   assert f.geomType()=='PLANE',('unexpected face',f.geomType())
   bb=f.BoundingBox();planes.append((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax,f.Area(),f.Center().toTuple()))
 assert len(main)==3 and all(any(eq(a,e,1e-4) for a in main) for e in [(32,0,0,180,0,62,32*math.pi*62),(20,0,0,180,0,62,20*(math.pi*62-math.radians(70)*13)),(22,0,0,70,22,35,22*math.radians(70)*13)]),'outer/bore/groove true cylinder envelopes'
 assert len(holes)==2 and all(any(eq(a,e) for a in holes) for e in [(2.5,24,10,0,8,2*math.pi*2.5*8),(3,-22,13,52,62,2*math.pi*3*10)]),'unequal end hole diameters/axes/depths'
 assert len(planes)==10
 for x,y,z,r in [(8,24,10,2.5),(52,-22,13,3)]:
  assert any(eq(p[:6],(x,x,y-r,y+r,z-r,z+r)) and abs(p[6]-math.pi*r*r)<1e-5 and eq(p[7],(x,y,z)) for p in planes),'independent true flat blind floor'
 for x in (22,35):
  assert any(eq(p[:2],(x,x)) and abs(p[6]-math.radians(70)/2*(22**2-20**2))<1e-5 for p in planes),'true annular sector groove end plane'
 for ang in (40,110):
  y,z=radial(21,ang)
  assert any(eq(p[:2],(22,35)) and abs(p[6]-26)<1e-5 and eq(p[7],(28.5,y,z)) for p in planes),'asymmetric groove radial side face'
 def ins(x,r,a):return s.isInside(cq.Vector(x,*radial(r,a)),1e-7)
 for x in (12,21.9,22.1,28,34.9,35.1,48):
  for a in (5,39.8,40.2,65,90,109.8,110.2,150,175):
   insidegroove=22<x<35 and 40<a<110
   assert not ins(x,19.95,a) and ins(x,31.95,a) and not ins(x,32.05,a),'half ring physical envelope'
   assert ins(x,21,a)!=insidegroove and ins(x,22.05,a),'true local groove extent and angular address'
 for x,y,z,end,dr in ((0,24,10,8,1),(62,-22,13,52,-1)):
  assert not s.isInside(cq.Vector(end-.1*dr,y,z),1e-7) and s.isInside(cq.Vector(end+.1*dr,y,z),1e-7),'blind floor penetration'
  assert s.isInside(cq.Vector((x+end)/2,y,z+(2.6 if dr==1 else 3.1)),1e-7)
 expected=math.pi/2*(32**2-20**2)*62-math.radians(70)/2*(22**2-20**2)*13-math.pi*(2.5**2*8+3**2*10)
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);vol=p.Mass()
 assert abs(vol-expected)<.001 and abs(s.Volume()-expected)<.001,('analytic volume',vol,expected)
 v=views(s);loops=[len(closed_loops(v[k]['section'])) for k in (3,4,5,6)];assert loops==[1,1,1,1]
 return s,{'faces':len(s.Faces()),'main_cylinders':main,'blind_holes':holes,'volume_mm3':vol,'theoretical_mm3':expected,'section_loops':loops,'radial_stations':63,'actual_blind_floor_count':2,'actual_groove_radial_sides':2},v
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0177',name='Полувкладыш',scale='2:1',material=None,revision='01')
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x=None,y=None,h=None):
   v=[(b,z) for q,b,z in traces if q==t and (x is None or b[0]-.25<=x<=b[2]+.25) and (y is None or b[1]-.25<=y<=b[3]+.25)]
   assert len(v)==1,('addressed text',t,x,y,v)
   b,z=v[0]
   if h is not None:assert abs(z-h)<.02,('font height',t,z,h)
   assert any(k<140 for k in p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in b]),colorspace=fitz.csGRAY,alpha=False).samples)
   return z,b
  for t,x,y in [('62±0,2',280,128),('R32±0,1',36,51),('R20±0,1',125.5,97),('22±0,1',240,240),('13±0,1',275,250),('R22±0,1',178,155),('40°±0,5°',136,224),('70°±0,5°',114,207),('8±0,1',53,290),('10±0,1',344,285),('Ra 3,2',552,20)]:mark(t,x,y,3.5)
  for t,x,y in [('А-А',107,150),('Б-Б',280,150),('В-В',107,270),('Г-Г',292,264),('Д',475,144),('Д',367,140),('А',286,40),('А',286,114),('Б',439,190),('Б',517,190),('В',439,214),('В',517,214),('Г',439,168),('Г',517,168)]:
   h,b=mark(t,x,y,7);gs=[font['glyf'][font.getBestCmap()[ord(c)]] for c in t];actual=max(v.yMax for v in gs)/font['head'].unitsPerEm/CAP*h;assert 6.85<actual<7.15,('physical label glyph',t,actual)
  rows=[('Поз.','Y±0,1','Z±0,1','Диаметр','Вход','Разрез'),('1','+24','10','⌀5±0,1','X=0','В-В'),('2','-22','13','⌀6±0,1','X=62','Г-Г')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):mark(t,[46.5,89,139.5,190.5,247,328.5][j],360+10*i,3.2)
  for t,x,y in [('1',448,65),('2',87,60)]:mark(t,x,y,3.5)
  assert any(t=='7. Учебная геометрия, не для производства.' for t,b,h in traces)
  assert any(t=='6. Материал, посадка, смазка и нагрузки не назначены.' for t,b,h in traces)
  lines=[];arrows=[];cubic=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='l':lines.append((tuple((v.x/U,v.y/U) for v in it[1:]),wd))
    if it[0]=='c':cubic.append(it)
  def exact(a,b,w):
   return any(abs(w-z)<.015 and ((math.dist(a,x)<.045 and math.dist(b,y)<.045) or (math.dist(a,y)<.045 and math.dist(b,x)<.045)) for (x,y),z in lines)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(v,z)<.06 for z in pts) for v in exp) for pts in arrows),('physical arrow',t,d)
  arrow((274,41),(-1,0));arrow((274,115),(-1,0))
  for yy in (0,24,-22):
   for x in (439,517):arrow((x,203+yy),(0,1))
  arrow((358,115),(0,-1))
  for fn,y,z,r0 in ((Rv,-24,10,2.5),(L,-22,13,3)):
   h=fn((y,z));tip=fn((y,z+r0));b=(h[0]+14,h[1]-21)
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  counts={}
  for name,k,fn in [('front',0,F),('right_end',1,L),('left_end',2,Rv),('A',3,A),('B',4,B),('V',5,V),('G',6,G),('D',7,D)]:
   gg=geo[k]['full'] if k in (3,4,5,6) else geo[k];n=0
   for line in gg['sharp']+gg['silhouette']:
    for a,b in zip(line,line[1:]):
     assert exact(fn(a),fn(b),.6),('missing projected contour',name,a,b);n+=1
   counts[name]=n
   if k in (3,4,5,6):
    for loop in closed_loops(geo[k]['section']):
     for a,b in zip(loop,loop[1:]):assert exact(fn(a),fn(b),.6),'section intersection boundary'
  # Compare emitted contour independently against analytic semicircles and sector arc.
  segs=np.array([p for p,z in lines if abs(z-.6)<.01]);aa=segs[:,0,:];bb=segs[:,1,:];vv=bb-aa;dd=np.sum(vv*vv,axis=1)
  def dist(q):
   t=np.clip(np.sum((q-aa)*vv,axis=1)/np.maximum(dd,1e-20),0,1);return float(np.min(np.linalg.norm(aa+t[:,None]*vv-q,axis=1)))
  arc_errors=[]
  for x,y,r,start,end in [(107,110,64,0,180),(107,110,40,0,180),(472,110,64,0,180),(472,110,40,0,180),(107,234,64,0,180),(107,234,44,40,110)]:
   e=max(dist(np.array([x+r*math.cos(math.radians(t)),y-r*math.sin(math.radians(t))])) for t in range(start,end+1,5));assert e<.003,('analytic arc vs actual paper contour',e);arc_errors.append(e)
  for r,start,end in ((23,0,40),(34,40,110)):
   for theta,sgn in ((start,1),(end,-1)):
    a=math.radians(theta);arrow((107+r*math.cos(a),234-r*math.sin(a)),(sgn*math.sin(a),sgn*math.cos(a)))
  # Physical hatch pixels in independent material and void windows on every actual section.
  hatches=[]
  for r in [(101,174,113,179),(223,175,245,183),(79,312,91,325),(255,309,273,319)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);hatches.append(sum(i<120 for i in pix.samples))
  assert min(hatches)>100,('actual hatch missing',hatches)
  for r in [(52,320,58,322),(339,314,349,315),(269,194,281,200)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);assert sum(i<120 for i in pix.samples)<5,('void hatch pollution',r)
  h=(540,26);a=(540-5.25/math.sqrt(3),26-5.25);b=(540+10.5/math.sqrt(3),15.5);c=(582,15.5)
  assert exact(a,h,.45) and exact(h,b,.45) and exact(b,c,.45),'general Ra physical symbol'
  assert not any(t in ('(',')') and box[0]>520 and box[1]<40 for t,box,z in traces),'no exception bracket'
  return {'form1':stamp,'view_segments':counts,'analytic_arc_max_errors_paper_mm':arc_errors,'hatch_pixels':hatches,'section_and_aux_label_height_mm':7,'general_ra':'3,2','addressed_table_cells':18}
def main(heavy=False):
 s,a,v=check_model(ROOT/'SPURV-0177.step');b=check_pdf(ROOT/'SPURV-0177.pdf',s,v)
 report={'status':'pass','step':sha(ROOT/'SPURV-0177.step'),'pdf':sha(ROOT/'SPURV-0177.pdf'),'requirements':sha(ROOT/'requirements.json'),'cad':a,'pdf_proof':b,'manufacturing_release_allowed':False,'complete_normative_review':False}
 if heavy:
  neg={}
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);repeat=td/'repeat.pdf';render(ROOT/'SPURV-0177.step',repeat);assert sha(repeat)==report['pdf'];report['repeat_pdf_exact']=True
   for k in ('length','outer','inner','gx','glen','gr','ga','gb','left_depth','right_depth','left_y','left_z','left_d','right_y','right_z','right_d','swap_holes','small_A','wrong_B','omit_hatch','rough_value','rough_scale'):
    q=td/(k+'.pdf');render(ROOT/'SPURV-0177.step',q,k)
    try:check_pdf(q,s,v)
    except AssertionError as e:neg['PDF:'+k]=str(e)
    else:raise AssertionError(('accepted wrong PDF',k))
   for k in ('length','outer_radius','inner_radius','groove_x0','groove_x1','groove_radius','groove_start_angle','groove_end_angle','left_hole_y','left_hole_z','left_hole_diameter','left_hole_depth','right_hole_y','right_hole_z','right_hole_diameter','right_hole_depth'):
    q=td/(k+'.step');model(q,k)
    try:check_model(q)
    except AssertionError as e:neg['STEP:'+k]=str(e)
    else:raise AssertionError(('accepted wrong STEP',k))
  report['negative_cases']=neg;assert len(neg)==38
 print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
if __name__=='__main__':main('--heavy' in sys.argv)
