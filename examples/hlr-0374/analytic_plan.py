"""Independent source arithmetic only, no BRep or PDF."""
from pathlib import Path
import math,json,hashlib
import numpy as np
ROOT=Path(__file__).parent
P=[(70,12),(94,12),(70,30)]
Q=[(45,8),(65,8),(62,20),(48,20)]
def roof(x,y):return 24+.2*x+.1*y if y<=2*x/3 else 24-.1*x+.55*y
def inside(poly,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0 for a,b in zip(poly,poly[1:]+poly[:1]))
def material(x,y,z,mut=None):
 if not(0<x<120 and 0<y<80 and 0<z<roof(x,y)):return False
 p=P if mut!='A_translate_x'else[(x+1,y)for x,y in P]
 if inside(p,(x,y)):return False
 if (0<x<22 if mut!='B_translate_side'else 98<x<120)and inside(Q,(y,z)):return False
 cx,cy=(35,55)if mut!='C_equal_volume_shift'else(40.5,56)
 # delta(roof centre)= -0.1*5.5+0.55*1=0, equal volume
 if (x-cx)**2+(y-cy)**2<64 and z>35:return False
 return True
def area(p):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(p,p[1:]+p[:1]))/2
outer=4800*(24+48+56)/3+4800*(24+56+68)/3
A=area(P)*roof(sum(p[0]for p in P)/3,sum(p[1]for p in P)/3)
B=area(Q)*22;C=math.pi*64*(roof(35,55)-35)
V=outer-A-B-C
def integrate_x(y):
 x=1.5*y;return x*(roof(0,y)+roof(x,y))/2+(120-x)*(roof(x,y)+roof(120,y))/2
def integrate_y(x):
 y=2*x/3;return y*(roof(x,0)+roof(x,y))/2+(80-y)*(roof(x,y)+roof(x,80))/2
sections=[integrate_x(18)-16*roof(78,18),integrate_x(55)-22*12-16*(roof(35,55)-35),integrate_y(35)-16*(roof(35,55)-35)]
# Direct analytic probes of boundaries, no CAD.
w=[]
def emit(id,p,want):
 got=material(*p);assert got==want,(id,p,want,got);w.append({'id':id,'xyz':[float(v)for v in p],'material':bool(want)})
for x,y in((10,5),(100,15),(35,18),(110,70),(20,50),(70,65),(90,72),(55,68)):
 for d in(-.1,.1):emit('roof',(x,y,roof(x,y)+d),d<0)
for x in(12,40,60,90,110):
 for yy in(-.2,.2):
  y=2*x/3+yy
  for d in(-.1,.1):emit('crease',(x,y,roof(x,y)+d),d<0)
for a,b in zip(P,P[1:]+P[:1]):
 c=(np.array(a)+b)/2;v=np.array(b)-a;n=np.array([-v[1],v[0]])/np.linalg.norm(v)
 for off in(-.1,.1):
  xy=c+off*n
  for z in(.2,12,30,roof(*xy)-.2):emit('A_wall',(*xy,z),off<0)
for a,b in zip(Q,Q[1:]+Q[:1]):
 c=(np.array(a)+b)/2;v=np.array(b)-a;n=np.array([-v[1],v[0]])/np.linalg.norm(v)
 for off in(-.1,.1):
  yz=c+off*n
  for x in(.2,11,21.8):emit('B_wall',(x,*yz),off<0)
for y,z in((50,10),(55,15),(60,18)):
 for x in(21.9,22.1):emit('B_end',(x,y,z),x>22)
for a in range(0,360,15):
 t=math.radians(a)
 for r in(7.85,8.15):
  x=35+r*math.cos(t);y=55+r*math.sin(t)
  for z in(34.85,35.15,40,roof(x,y)-.15):emit('C_wall_floor',(x,y,z),z<35 or r>8)
for x,y in((35,55),(36,55),(32,50),(38,58)):
 for z in(34.9,35.1):emit('C_floor',(x,y,z),z<35)
# Equal volume C translation along a level line of R2, independent B shift mirrored axial end.
mut={}
for mode,p in [('B_translate_side',(4,55,14)),('C_equal_volume_shift',(29,55,40))]:
 a,b=material(*p),material(*p,mut=mode);assert a!=b;mut[mode]={'xyz':p,'same_nominal_volume':True,'nominal_material':a,'mutated_material':b}
# B mirrored will intersect A at x98..120? A max94, so disjoint. C shifted x40.5,y56 same roof, disjoint.
out={'scope':'pure analytic source planning, no actual CAD/PDF or count','designation':'СПУРВ.0374','raw_sha256':hashlib.sha256((ROOT/'requirements.json').read_bytes()).hexdigest(),'analytic_outer_volume_mm3':outer,'A_volume_mm3':A,'B_volume_mm3':B,'C_volume_mm3':C,'predicted_net_volume_mm3':V,'predicted_section_areas_mm2':sections,'predicted_void_components':3,'probes':w,'analytic_equal_volume_witnesses':mut,'manufacturing_release_allowed':False,'counts_toward_target':False}
(ROOT/'analytic-source-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(V,sections,len(w),mut)
