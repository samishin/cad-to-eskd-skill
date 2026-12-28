import json,math,hashlib
from pathlib import Path
D=Path(__file__).parent
p2=json.loads((D/'0372/requirements.json').read_text());p3=json.loads((D/'0373/requirements.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rect=lambda q,l,u:all(a<x<b for x,a,b in zip(q,l,u))
poly=lambda q,P:all((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])>0 for a,b in zip(P,P[1:]+P[:1]))
A=[(12,8),(60,8),(60,42),(42,42)];B=[(35,8),(78,8),(78,35),(63,35)];H=[(25,80,4),(104,16,5)]
area=lambda P:sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(P,P[1:]+P[:1]))/2
assert area(A)==1122 and area(B)==783
# Whole circular bore contained strictly in rib A polygon by signed edge distance.
c=(51,26);assert all(((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/math.dist(a,b)>7 for a,b in zip(A,A[1:]+A[:1]))
V2=120*90*8-8*math.pi*(16+25)+6*(1122-49*math.pi)+8*(783-42)
sections2=[960+1122-49*math.pi,720+741,720+6*(34-14),960+8*(28-8)]
def in2(q,mut=None):
 x,y,z=q
 base=rect(q,(0,0,0),(120,90,8)) and not any((x-a)**2+(y-b)**2<r*r for a,b,r in H)
 aa=20<y<26 and poly((x,z),A) and (x-51)**2+(z-(24 if mut=='hole_shift' else 26))**2>49
 bb=83<x<91 and poly((y,z),B) and not rect((y,z),(65,28),(71,35))
 return base or aa or bb
w2=[]
def w(name,q,e):
 v=in2(q);assert v==e,(name,q,v,e);w2.append({'id':name,'xyz':q,'material':v})
for y in (20.2,23,25.8):
 for r,e in ((6.8,False),(7.2,True)):
  for deg in range(0,360,15):
   a=math.radians(deg);w('A_opening',(51+r*math.cos(a),y,26+r*math.sin(a)),e)
for z in (8.2,15,27.8,28.2,34.8):
 for x in (83.2,87,90.8):
  for y in (64.8,65.2,68,70.8,71.2):w('B_open',(x,y,z),not(z>28 and 65<y<71))
for i,(x,y,r) in enumerate(H):
 for z in (.2,4,7.8):
  for deg in (0,90,180,270):
   a=math.radians(deg)
   for rad,e in ((r-.2,False),(r+.2,True)):w(f'base_h{i}',(x+rad*math.cos(a),y+rad*math.sin(a),z),e)
q=(51,23,32.8);assert not in2(q) and in2(q,'hole_shift');mut2={'same_volume_shifted_A_hole':{'xyz':q,'nominal_material':False,'mutated_material':True,'same_nominal_volume':True}}

# Three static plates: exact nominal volumes and horizontal contact areas.
midA=100*50-62*16-32*math.pi;Vbase=120*70*6-math.pi*81*6-math.pi*36*3;Vmid=midA*5;Vtop=(110*60-math.pi*60-math.pi*16)*4
cap=81*math.acos(8/9)-8*math.sqrt(81-64);contact1=midA-2*cap-math.pi*36;contact2=midA-math.pi*16
assert contact1>0 and contact2>0

def base(q):
 x,y,z=q;return rect(q,(0,0,0),(120,70,6)) and (x-60)**2+(y-35)**2>81 and not (3<z<6 and (x-90)**2+(y-35)**2<36)
def slot(x,y,mirror=False):
 if mirror:x=120-x
 return (10<x<72 and 27<y<43) or (x>=72 and (x-72)**2+(y-35)**2<64)
def middle(q,mirror=False):
 x,y,z=q;return rect(q,(10,10,6),(110,60,11)) and not slot(x,y,mirror)
def top(q,shift=0):
 x,y,z=q;return rect(q,(5,5,11),(115,65,15)) and ((x-60-shift)/10)**2+((y-35)/6)**2>1 and (x-92)**2+(y-35)**2>16
w3=[]
def u(name,q,e):
 v=(base(q),middle(q),top(q));assert v==e,(name,q,v,e);w3.append({'id':name,'xyz':q,'material_P1_P2_P3':v})
for z in (.2,2.8,3.2,5.8):
 for deg in range(0,360,30):
  a=math.radians(deg)
  for r,e in ((8.8,False),(9.2,True)):u('base_round',(60+r*math.cos(a),35+r*math.sin(a),z),(e,False,False))
  for r in (5.8,6.2):u('base_blind',(90+r*math.cos(a),35+r*math.sin(a),z),(not(z>3 and r<6),False,False))
for z in (6.2,8.5,10.8):
 for x in (10.2,35,60,71.8):
  for y,e in ((26.8,True),(27.2,False),(35,False),(42.8,False),(43.2,True)):u('middle_slot',(x,y,z),(False,e,False))
 for deg in (-60,-30,0,30,60):
  a=math.radians(deg)
  for r,e in ((7.8,False),(8.2,True)):u('slot_arc',(72+r*math.cos(a),35+r*math.sin(a),z),(False,e,False))
for z in (11.2,13,14.8):
 for deg in range(0,360,30):
  a=math.radians(deg)
  for A,B,e in ((9.8,5.8,False),(10.2,6.2,True)):u('top_ellipse',(60+A*math.cos(a),35+B*math.sin(a),z),(False,False,e))
  for r,e in ((3.8,False),(4.2,True)):u('top_round',(92+r*math.cos(a),35+r*math.sin(a),z),(False,False,e))
# Actual connectivity witnesses along central axis; capped blind and separate top bore both obstructed by middle solid.
for z in (.2,5.8,6.2,10.8,11.2,14.8):u('central_connection',(60,35,z),(False,False,False))
for q,e in [((90,35,5.9),(False,False,False)),((90,35,6.1),(False,True,False)),((92,35,10.9),(False,True,False)),((92,35,11.1),(False,False,False)),((80.2,35,8),(False,True,False)),((10.2,35,8),(False,False,False))]:u('connectivity',q,e)
for x,y in ((15,15),(35,55),(85,15),(105,55)):
 for z,e in ((5.99,(True,False,False)),(6.01,(False,True,False)),(10.99,(False,True,False)),(11.01,(False,False,True))):u('nominal_contacts',(x,y,z),e)
q=(20,35,8);assert not middle(q) and middle(q,True);q1=(69.8,35,13);assert not top(q1) and top(q1,-2);mut3={'mirror_middle_slot_equal_volume':{'xyz':q,'same_nominal_volume':True,'nominal_material':False,'mutation_material':True},'shift_top_ellipse_equal_volume':{'xyz':q1,'same_nominal_volume':True,'nominal_material':False,'mutation_material':True}}
sections3={'A-A':[576,150,328],'B-B':[312,170,192],'C-C':[420-3*2*math.sqrt(36-4),250,208]}
print(json.dumps({'scope':'pure analytic authorial source no CAD/PDF','0372':{'raw_sha256':h(D/'0372/requirements.json'),'predicted_nominal_volume_mm3':V2,'predicted_true_material_section_areas_mm2':sections2,'probes':w2,'analytic_equal_volume_witnesses':mut2},'0373':{'raw_sha256':h(D/'0373/requirements.json'),'predicted_definition_volumes_mm3':[Vbase,Vmid,Vtop],'predicted_contact_areas_mm2':[contact1,contact2],'predicted_zero_volume_overlap':True,'predicted_material_section_areas_by_definition_mm2':sections3,'probes':w3,'analytic_equal_volume_witnesses':mut3},'manufacturing_release_allowed':False,'counts_toward_target':False},indent=2,ensure_ascii=False))
