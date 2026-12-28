import math,json,hashlib
from pathlib import Path
D=Path(__file__).parent
p0=json.loads((D/'0370/requirements.json').read_text());p1=json.loads((D/'0371/requirements.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rect=lambda q,l,u:all(a<x<b for x,a,b in zip(q,l,u))
def inside(poly,q):return all((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])>0 for a,b in zip(poly,poly[1:]+poly[:1]))
poly=[(0,0),(60,0),(60,30),(45,42),(0,42)];tr=[(30,9),(49,9),(46,21),(32,21)]
area=lambda p:sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))/2
assert area(poly)==2430 and area(tr)==198
assert all(28<x<51 and 7<z<25 for x,z in tr)
assert 15+7<28 and 22+7<36 and 25<36
V0=2430*100-math.pi*49*100-198*100-(414-198)*8-11*6*70
Asections=[2430-math.pi*49-414,2430-math.pi*49-198-66,2430-math.pi*49-198]
def in0(q,mut=None):
 x,y,z=q
 if not (0<x<100 and inside(poly,(y,z))):return False
 if (y-15)**2+(z-22)**2<49:return False
 if inside(tr,(y,z)):return False
 if ((92<x<100) if mut=='mirror_relief' else (0<x<8)) and rect((y,z),(28,7),(51,25)):return False
 if rect(q,(18,24,36),(88,35,42)) if mut=='shift_C' else rect(q,(12,24,36),(82,35,42)):return False
 return True
w0=[]
def w(name,q,e):
 v=in0(q);assert v==e,(name,q,v,e);w0.append({'id':name,'xyz':q,'material':v})
for x in (.2,4,7.8,8.2,12.2,50,81.8,82.2,99.8):
 for deg in range(0,360,45):
  a=math.radians(deg)
  for r,e in ((6.8,False),(7.2,True)):w('A',(x,15+r*math.cos(a),22+r*math.sin(a)),e)
 for y,z in ((35,10),(40,15),(35,20),(46,12)):w('B',(x,y,z),False)
 for y,z in ((29,8),(50,20),(34,24),(49,23)):w('D_extra',(x,y,z),x>8)
 for y,z in ((25,37),(34,41),(30,39)):w('C',(x,y,z),not 12<x<82)
 for y,z in ((23,39),(36,39),(30,35)):w('Cwall',(x,y,z),True)
mut0={}
for name,v,q in [('relief_mirror','mirror_relief',(4,29,8)),('slot_shift','shift_C',(14,30,39))]:
 assert in0(q)!=in0(q,v);mut0[name]={'xyz':q,'same_nominal_volume':True,'nominal_material':in0(q),'mutation_material':in0(q,v)}

# 0371: exact polar sectors and clipped disk; projected overlap but disjoint z.
R=50;xflat=46;outer=math.pi*R*R-(R*R*math.acos(xflat/R)-xflat*math.sqrt(R*R-xflat*xflat))
S=lambda r1,r2,a1,a2:math.pi*(r2*r2-r1*r1)*(a2-a1)/360
P=S(20,32,20,100);Q=S(26,38,60,145);W=S(22,36,200,245);overlap=S(26,32,60,100)
V1=outer*16-math.pi*100*16-P*5-Q*7-W*16
assert 16-5-7==4 and 38<46 and 10<20
polar=lambda r,a,z:(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z)
def in1(q,mut=None):
 x,y,z=q;r=math.hypot(x,y);a=math.degrees(math.atan2(y,x))%360
 if not (0<z<16 and r<50 and x<46 and r>10):return False
 if 20<r<32 and 20<a<100 and 11<z<16:return False
 qrange=(110,195) if mut=='rotate_Q' else (60,145)
 if 26<r<38 and qrange[0]<a<qrange[1] and 0<z<7:return False
 if 22<r<36 and 200<a<245:return False
 return True
w1=[]
def u(name,p,e):
 v=in1(p);assert v==e,(name,p,v,e);w1.append({'id':name,'xyz':p,'material':v})
for r in (26.2,29,31.8):
 for a in (60.5,80,99.5):
  for z,e in ((.2,False),(6.8,False),(7.2,True),(9,True),(10.8,True),(11.2,False),(15.8,False)):u('PQ',polar(r,a,z),e)
for r in (20.2,24,31.8):
 for a in (20.5,40,59.5):
  for z,e in ((.2,True),(9,True),(11.2,False),(15.8,False)):u('Ponly',polar(r,a,z),e)
for r in (26.2,34,37.8):
 for a in (101,125,144.5):
  for z,e in ((.2,False),(6.8,False),(7.2,True),(15.8,True)):u('Qonly',polar(r,a,z),e)
for a in (200.5,222.5,244.5):
 for z in (.2,8,15.8):
  for r,e in ((21.8,True),(22.2,False),(35.8,False),(36.2,True)):u('W',polar(r,a,z),e)
for r in (23,35):
 for a in (199.5,245.5):u('W_side',polar(r,a,8),True)
for a in (0,90,180,270):
 for r,e in ((9.8,False),(10.2,True)):u('bore',polar(r,a,8),e)
for z in (.2,8,15.8):u('flat_inside',(45.9,0,z),True);u('flat_outside',(46.1,0,z),False)
q=polar(29,80,3);assert not in1(q) and in1(q,'rotate_Q');mut1={'rotate_Q_equal_volume':{'xyz':q,'same_nominal_volume':True,'nominal_material':False,'mutated_material':True}}
A1=[(100-20)*16-12*5-12*7,(100-20)*16-14*16-12*5]
assert A1==[1136,996]
print(json.dumps({'scope':'pure analytic authorial source; no CAD/PDF','0370':{'raw_sha256':h(D/'0370/requirements.json'),'predicted_nominal_volume_mm3':V0,'predicted_section_areas_mm2':Asections,'probes':w0,'analytic_equal_volume_witnesses':mut0,'predicted_void_components':3},'0371':{'raw_sha256':h(D/'0371/requirements.json'),'predicted_nominal_volume_mm3':V1,'predicted_projected_PQ_overlap_mm2':overlap,'predicted_section_areas_mm2':A1,'probes':w1,'analytic_equal_volume_witnesses':mut1,'predicted_void_components':4,'nominal_separating_z_web_mm':4},'counts_toward_target':False,'manufacturing_release_allowed':False},indent=2,ensure_ascii=False))
