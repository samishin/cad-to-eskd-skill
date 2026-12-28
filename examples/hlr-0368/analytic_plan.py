"""Independent pure nominal equations/probes; not actual CAD/PDF."""
import math,json,hashlib
from pathlib import Path
D=Path(__file__).parent
p8=json.loads((D/'0368/requirements.json').read_text());p9=json.loads((D/'0369/requirements.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rect=lambda q,l,h:all(a<x<b for x,a,b in zip(q,l,h))
H8=[(-56,0,2.5,6),(-46,10,2,6),(59,0,3,4)]
def in8(q,mut=None):
 x,y,z=q; outer,inner=(52,32),(40,20)
 arch=abs(y)<7 and z>10 and (x/outer[0])**2+((z-10)/outer[1])**2<1 and (x/inner[0])**2+((z-10)/inner[1])**2>1
 legs=abs(y)<7 and 0<z<10 and 40<abs(x)<52
 lp=rect(q,(-60,-14,0),(-36,14,6));rp=rect(q,(36,-10,0),(64,10,4))
 holes=H8 if mut!='mirror_L2_y' else [(-56,0,2.5,6),(-46,-10,2,6),(59,0,3,4)]
 return (arch or legs or lp or rp) and not any((x-a)**2+(y-b)**2<r*r and 0<z<h for a,b,r,h in holes)
# exact overlap with foot from 40..52, Y span14; cuts are outside projected arch
for x,y,r,h in H8:
 assert abs(x)-r>52 or abs(y)-r>7
V8=(432*math.pi+240)*14+24*28*6+28*20*4-12*14*6-12*14*4-math.pi*(2.5**2*6+2**2*6+3**2*4)
# At y0 both holes L1/R1 are true diametral section; L2 not intersected.
A8=432*math.pi+240+24*6+28*4-12*6-12*4-5*6-6*4
probes8=[]
def w8(name,q,expected):
 v=in8(q);assert v==expected,(name,q,v,expected);probes8.append({'id':name,'xyz':q,'material':v})
for deg in range(10,180,10):
 a=math.radians(deg);c,s=math.cos(a),math.sin(a)
 for y in (-6.5,0,6.5):
  for ax,az,m in [(52-.15,32-.15,True),(52+.15,32+.15,False),(40-.15,20-.15,False),(40+.15,20+.15,True)]:w8('ellipse',(ax*c,y,10+az*s),m)
for i,(x,y,r,h) in enumerate(H8):
 for z in (.3,h/2,h-.3):
  w8(f'h{i}_axis',(x,y,z),False)
  for deg in (0,90,180,270):
   a=math.radians(deg)
   w8(f'h{i}_in',(x+(r-.15)*math.cos(a),y+(r-.15)*math.sin(a),z),False);w8(f'h{i}_out',(x+(r+.15)*math.cos(a),y+(r+.15)*math.sin(a),z),True)
for x in (-46,46):
 for y in (-6,0,6):w8('leg',(x,y,8),True)
for x in (-30,0,30):w8('open_bottom',(x,0,5),False)
q=(-46,10,3);assert not in8(q) and in8(q,'mirror_L2_y')
# independent nominal material probe distinguishes equal volume mirror, no CAD.
mut8={'mirror_L2_y':{'xyz':q,'nominal_material':False,'mutated_material':True,'same_nominal_volume':True}}

# 0369 exact footprints and contacts in independently prescribed world transform.
def polyA(x,y):return 12<x<54 and 14<y<42 and x+y<90
def Dshape(x,y,cx,cy,r,left):return (x-cx)**2+(y-cy)**2<r*r and x>left
def Darea(r,a):return math.pi*r*r-(r*r*math.acos(a/r)-a*math.sqrt(r*r-a*a))
def base(q):
 x,y,z=q
 return rect(q,(0,0,0),(120,76,14)) and not (8<z<14 and polyA(x,y)) and not (9<z<14 and Dshape(x,y,86,38,18,76)) and not any((x-a)**2+(y-b)**2<9 for a,b in ((8,60),(112,62)))
def inN(x,y,xc,yc,r):return abs(x-xc)<r and 0<y<yc or (y>=yc and (x-xc)**2+(y-yc)**2<r*r)
def insertA(q,shift=(0,0,0)):
 x,y,z=(q[0]-14-shift[0],q[1]-16-shift[1],q[2]-8-shift[2]);return rect((x,y,z),(0,0,0),(36,22,12)) and not (7<z<12 and (inN(x,y,10,6,3) or inN(x,y,28,9,4)))
def insertB(q,mirror=False):
 x,y,z=q[0]-86,q[1]-38,q[2]-9
 if mirror:x=-x
 return 0<z<15 and Dshape(x,y,0,0,15,-9) and (x-3)**2+y*y>25
# A is strictly within polygon A (all corners), B within D pocket (radii/planes)
assert all(polyA(x,y) for x in (14,50) for y in (16,38));assert 15<18 and 77>76;assert 3+5<15 and 3-5>-9
Acontact=36*22;Bcontact=Darea(15,9)-math.pi*25
baseV=120*76*14-(42*28-18)*6-Darea(18,10)*5-2*math.pi*9*14
av=36*22*12-5*((6*6+.5*math.pi*9)+(8*9+.5*math.pi*16));bv=Bcontact*15
probes9=[]
def w9(name,q,want):
 v=(base(q),insertA(q),insertB(q));assert v==want,(name,q,v,want);probes9.append({'id':name,'xyz':q,'material_P1_P2_P3':v})
for x in (14.2,25,38,49.8):
 for y in (16.2,28,37.8):
  w9('A_floor_base',(x,y,7.99),(True,False,False));w9('A_floor_insert',(x,y,8.01),(False,True,False))
for x,yc,r in ((24,22,3),(42,25,4)):
 for z in (15.2,18,19.8):
  for deg in (0,30,60,90,120,150,180):
   a=math.radians(deg);w9('notch_in',(x+(r-.15)*math.cos(a),yc+(r-.15)*math.sin(a),z),(False,False,False));w9('notch_out',(x+(r+.15)*math.cos(a),yc+(r+.15)*math.sin(a),z),(False,True,False))
 for y in (16.2,yc-.2):w9('open_front',(x,y,18),(False,False,False));w9('notch_floor_below',(x,y,14.9),(False,True,False))
for z in (9.2,15,23.8):
 for deg in range(0,360,30):
  a=math.radians(deg);w9('B_bore_in',(89+4.8*math.cos(a),38+4.8*math.sin(a),z),(False,False,False));w9('B_bore_out',(89+5.2*math.cos(a),38+5.2*math.sin(a),z),(False,False,True))
for x,y in ((79,38),(86,48),(96,38),(86,28)):
 w9('B_contact_base',(x,y,8.99),(True,False,False));w9('B_contact_insert',(x,y,9.01),(False,False,True))
w9('bore_stops_on_base_floor',(89,38,8.99),(True,False,False));w9('bore_insert_void',(89,38,9.01),(False,False,False))
for x,y in ((13,15),(51,37),(77,38),(102,38)):
 # gaps in prescribed pockets, outside either insert
 w9('pocket_gap',(x,y,10),(False,False,False))
mut9={}
for name,q,func in [('shift_A_into_polygon_clip',(51.5,39.5,10),lambda p:insertA(p,(2,2,0))),('mirror_D_flat',(73,38,11),lambda p:insertB(p,True))]:
 assert base(q) and func(q) and not insertA(q) and not insertB(q),(name,q);mut9[name]={'collision_witness_xyz':q,'same_definition_volume':True}
output={'scope':'pure analytic source planning, no actual CAD/PDF or XCAF','0368':{'raw_sha256':sha(D/'0368/requirements.json'),'predicted_nominal_volume_mm3':V8,'predicted_section_A_area_mm2':A8,'probes':probes8,'analytic_mutations':mut8},'0369':{'raw_sha256':sha(D/'0369/requirements.json'),'predicted_volumes_mm3':[baseV,av,bv],'predicted_contact_areas_mm2':[Acontact,Bcontact],'predicted_volume_overlap_mm3':0,'nominal_containment_proof':'strict P2 corners inside convex polygon, D radial + flat bounds inside pocket; independent pockets and floors; no positive volume intersection','probes':probes9,'analytic_mutations':mut9},'manufacturing_release_allowed':False,'counts_toward_target':False}
print(json.dumps(output,indent=2,ensure_ascii=False))
