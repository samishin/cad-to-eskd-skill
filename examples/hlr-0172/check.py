from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,G,U
from form1_layout import verify_form1
from pdf_view_arrows import view_arrow_at
from sheet_style import CAP,f as font
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
Q=.5*math.sqrt(3);P=(34.5,6-5*Q);N=(-.5,Q);V=(Q,.5);q0=P[0]*Q+P[1]*.5
def arm(s,y,off=0):return cq.Vector(P[0]+s*Q-off*.5,y,P[1]+s*.5+off*Q)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='c2da88afd357b07b1ac774b03ad00fc548ef5578aef8c75e2e8037929daa441d' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,35+48*Q,-12,12,0,6-4*Q+24)),'actual formed extents'
 bends=[];holes=[];armholes=[];plans=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();ax=c.Axis();p=ax.Location();n=ax.Direction();r=c.Radius()
   if abs(n.Y())>.999999:
    ua,ub,va,vb=BRepTools.UVBounds_s(f.wrapped);bends.append((r,p.X(),p.Z(),math.degrees(ub-ua),abs(vb-va),f.Area()))
   elif abs(n.Z())>.999999:holes.append((r,p.X(),p.Y(),f.Area()))
   else:
    assert eq((abs(n.X()),abs(n.Z())),(.5,Q)) and abs(n.Y())<1e-6 and n.X()*n.Z()<0,'normal arm hole axis'
    ss=(p.X()-P[0])*Q+(p.Z()-P[1])*.5;armholes.append((r,ss,p.Y(),f.Area()))
  else:
   assert f.geomType()=='PLANE',('unexpected face',f.geomType())
   plans.append(f)
 assert len(bends)==2 and all(any(eq(a,e) for a in bends) for e in [(4,32,6,30,24,16*math.pi),(6,32,6,30,24,24*math.pi)]),'bend actual radii/center/width/sweep'
 assert len(holes)==2 and all(any(eq(a,e) for a in holes) for e in [(2.5,10,-6,10*math.pi),(3.5,22,5,14*math.pi)]),'base hole addresses, diameters and wall extent'
 assert len(armholes)==1 and eq(armholes[0],(3,33,-2,12*math.pi)),'arm hole true-plane address, diameter and wall extent'
 assert len(plans)==10 ,'planar topology'
 def ins(p):return s.isInside(p,1e-7)
 for xx in (2,18,30):
  for yy in (-11.9,0,11.9):
   assert ins(cq.Vector(xx,yy,1)) and not ins(cq.Vector(xx,yy,-.05)) and not ins(cq.Vector(xx,yy,2.05)),'base gauge'
 for a in (5,10,20,25):
  a=math.radians(a)
  for yy in (-11.8,0,11.8):
   def radial(r):return cq.Vector(32+r*math.sin(a),yy,6-r*math.cos(a))
   assert ins(radial(5)) and not ins(radial(3.95)) and not ins(radial(6.05)),'bend physical gauge'
 for ss in (1,10,11.9,12.1,18,25,40,47.9):
  lo=-12+max(0,ss-12)*4/36;hi=12-max(0,ss-12)*8/36
  assert ins(arm(ss,lo+.04)) and ins(arm(ss,hi-.04)) and not ins(arm(ss,lo-.04)) and not ins(arm(ss,hi+.04)),'true asymmetrical taper boundaries'
  assert ins(arm(ss,0)) and not ins(arm(ss,0,1.05)) and not ins(arm(ss,0,-1.05)),'normal arm gauge'
 assert not ins(arm(33,-2)) and ins(arm(33,1.05)),'true hole'
 assert not ins(arm(48.05,-2)) and ins(arm(47.95,-2)),'true arm end'
 for x,y,r in ((10,-6,2.5),(22,5,3.5)):
  assert not ins(cq.Vector(x,y,1)) and ins(cq.Vector(x+r+.05,y,1))
 expected=2*(32*24+48*24-(4+8)*36/2)-2*math.pi*(2.5**2+3.5**2+3**2)+math.pi/12*(6**2-4**2)*24
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);vol=p.Mass()
 assert abs(vol-expected)<.001 and abs(s.Volume()-expected)<.001,('analytic volume',vol,expected)
 v=views(s);loops=closed_loops(v[2]['section']);assert len(loops)==2
 return s,{'faces':len(s.Faces()),'bends':bends,'base_holes':holes,'arm_holes':armholes,'volume_mm3':vol,'theoretical_mm3':expected,'section_loops':len(loops),'gauge_and_taper_stations':29},v
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0172',name='Пластина отогнутая',scale='2,5:1',material=None,revision='01')
  aview=arm(24,0,1);view_arrow=view_arrow_at(p,(51+2.5*aview.x,110-2.5*aview.z),(.5,Q))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x=None,y=None,h=None):
   v=[(b,z) for q,b,z in traces if q==t and (x is None or b[0]-.25<=x<=b[2]+.25) and (y is None or b[1]-.25<=y<=b[3]+.25)]
   assert len(v)==1,('addressed text',t,x,y,v)
   b,z=v[0]
   if h is not None:assert abs(z-h)<.02,('font height',t,z,h)
   assert any(k<140 for k in p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in b]),colorspace=fitz.csGRAY,alpha=False).samples)
   return z,b
  for t,x,y in [('32±0,2',91,124),('R4±0,1',107,83),('48±0,2',None,None),('30°±0,5°',149,142),('2±0,1',375,94),('24±0,2',30,224),('12±0,2',429,174),('12±0,2',555,230),('4±0,2',570,261),('Ra 3,2',552,20)]:mark(t,x,y,3.5)
  for t,x,y in [('А-А',430,27),('Б',455,148),('Б',173,52),('А',41,242),('А',248,242)]:
   h,b=mark(t,x,y,7);gs=[font['glyf'][font.getBestCmap()[ord(c)]] for c in t];actual=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/font['head'].unitsPerEm/CAP*h;assert 6.9<actual<7.1,('physical label glyph',t,actual)
  # Table values belong to their exact row and column.
  rows=[('Поз.','X / s ±0,1','Y ±0,1','Диаметр'),('1','10','6','⌀5±0,1'),('2','22','17','⌀7±0,1'),('3','33','10','⌀6±0,1')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):mark(t,[44,82,129.5,199.5][j],315+10*i,3.2)
  for t,x,y in [('1',102,244),('2',132,186),('3',525.5,207)]:mark(t,x,y,3.5)
  tt=[(304,'1. X от левого торца основания; s от касания гиба по плечу.'),(312,'2. Y от нижней прямой кромки, параллельно оси гиба.'),(320,'3. Координату s и диаметр отверстия 3 понимать по виду Б.'),(328,'4. Материал, термообработка, нагрузка и пружинение не назначены.'),(336,'5. Развёртка и технология не подтверждены. Учебный пример.'),(344,'6. Не для производства.')]
  tt_boxes=[]
  for y,t in tt:
   h,b=mark(t,410.2,y-1,3)
   assert abs(b[0]-410)<.08 and b[2]<588 and b[1]>=299 and b[3]<360,('TT physical within x404..589 above form1',b)
   tt_boxes.append(b)
  assert len(tt_boxes)==6 and all(tt_boxes[i][3]<tt_boxes[i+1][1] for i in range(5)),'TT lines separated'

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
  arrow((43,229),(0,-1));arrow((250,229),(0,-1))
  assert exact((43,229),(49,229),.65) and exact((250,229),(256,229),.65),'cut trace'
  for x,y,r,fn in [(10,-6,2.5,T),(22,5,3.5,T),(q0+33,-2,3,G)]:
   h=fn((x,y));tip=fn((x+r,y))
   b=(h[0]+15,h[1]+(7 if x==10 else -24)) if fn is T else (h[0]+18,h[1]-18)
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  # All sharp and silhouette HLR segments, including the actual section crossing.
  counts={}
  for name,g,fn in [('plan',geo[0],T),('front',geo[1],F),('section',geo[2]['full'],A),('aux',geo[3],G)]:
   n=0
   for line in g['sharp']+g['silhouette']:
    for a,b in zip(line,line[1:]):
     assert exact(fn(a),fn(b),.6),('missing projected contour',name,a,b);n+=1
   counts[name]=n
  for loop in closed_loops(geo[2]['section']):
   for a,b in zip(loop,loop[1:]):assert exact(A(a),A(b),.6),'section intersection boundary'
  # Physical hatch pixels in the horizontal base material, not solely unrendered clipped vectors.
  clip=fitz.Rect(345*U,106*U,410*U,109*U);pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=clip,colorspace=fitz.csGRAY,alpha=False)
  hatchink=sum(i<120 for i in pix.samples);assert hatchink>100,'visible hatch absent'
  # General sign has 60-degree legs, 1.5× base, specified value below shelf, no bracket.
  h=(540,26);a=(540-5.25/math.sqrt(3),26-5.25);b=(540+10.5/math.sqrt(3),15.5);c=(582,15.5)
  assert exact(a,h,.45) and exact(h,b,.45) and exact(b,c,.45),'general Ra physical symbol'
  assert not any(t in ('(',')') and box[0]>520 and box[1]<40 for t,box,z in traces),'no exception bracket'
  return {'form1':stamp,'view_segments':counts,'hatch_pixels':hatchink,'section_and_aux_label_height_mm':7,'general_ra':'3,2','addressed_table_cells':16,'technical_requirements_physical_boxes_mm':tt_boxes,'view_arrow_geometry':[view_arrow]}
def main(heavy=False):
 s,a,v=check_model(ROOT/'SPURV-0172.step');b=check_pdf(ROOT/'SPURV-0172.pdf',s,v)
 report={'status':'pass','step':sha(ROOT/'SPURV-0172.step'),'pdf':sha(ROOT/'SPURV-0172.pdf'),'requirements':sha(ROOT/'requirements.json'),'cad':a,'pdf_proof':b,'manufacturing_release_allowed':False,'complete_normative_review':False}
 if heavy:
  neg={}
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);repeat=td/'repeat.pdf';render(ROOT/'SPURV-0172.step',repeat);assert sha(repeat)==report['pdf'];report['repeat_pdf_exact']=True
   for k in ('base','radius','arm','angle','thickness','width','taper','tip_width','tip_offset','hole1','hole2','hole3','hole_s','hole_y','swap_base','arm_tag','small_A','wrong_B','omit_hatch','rough_value','rough_scale','tt_old','old_aux_arrow','wrong_aux_direction'):
    q=td/(k+'.pdf');render(ROOT/'SPURV-0172.step',q,k)
    try:check_pdf(q,s,v)
    except AssertionError as e:neg['PDF:'+k]=str(e)
    else:raise AssertionError(('accepted wrong PDF',k))
   for k in ('base_length','width','thickness','inner_radius','bend_angle','arm_length','arm_taper_start','tip_ymin','tip_ymax','base_hole1_x','base_hole1_y','base_hole1_diameter','base_hole2_x','base_hole2_y','base_hole2_diameter','arm_hole_s','arm_hole_y','arm_hole_diameter'):
    q=td/(k+'.step');model(q,k)
    try:check_model(q)
    except AssertionError as e:neg['STEP:'+k]=str(e)
    else:raise AssertionError(('accepted wrong STEP',k))
  report['negative_cases']=neg;assert len(neg)==42
 print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
if __name__=='__main__':main('--heavy' in sys.argv)
