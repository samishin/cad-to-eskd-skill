"""Pure analytically independent geometry/placement and contact proof (not CAD)."""
from pathlib import Path
import math,json,csv
Q=json.loads(Path(__file__).with_name('requirements.json').read_text());B=Q['plate'];K=Q['keyhole'];N=Q['edge_slot'];S=Q['insert_seat'];I=Q['insert'];C=S['center_xy']
def integral_circle_chord(R,h):return h*math.sqrt(R*R-h*h)+R*R*math.asin(h/R)
def rect_outside_circle(R,half_width,x_end):return 2*half_width*x_end-integral_circle_chord(R,half_width)
def keyhole_area():
 r=K['radius'];h=K['corridor_half_width'];d=K['corridor_terminal_center_xy'][0]-K['center_xy'][0];return math.pi*r*r+rect_outside_circle(r,h,d)+math.pi*K['terminal_radius']**2/2
def upper_pocket_area():return math.pi*S['upper_radius']**2+sum(rect_outside_circle(S['upper_radius'],x['half_width'],x['x_max_local']) for x in S['receivers'])
def outline_insert_area():return math.pi*I['local_outer_radius']**2+rect_outside_circle(I['local_outer_radius'],I['single_integral_tongue']['half_width'],I['single_integral_tongue']['x_max_local'])
def rotate(p,deg):c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg));return (c*p[0]-s*p[1],s*p[0]+c*p[1])
def toworld(p,ang):x,y=rotate(p,ang);return x+C[0],y+C[1]
def tolocal(p,ang):return rotate((p[0]-C[0],p[1]-C[1]),-ang)
def keyhole_void(p):
 x,y=p;cx,cy=K['center_xy'];tx,ty=K['corridor_terminal_center_xy'];h=K['corridor_half_width'];return math.dist(p,(cx,cy))<K['radius'] or (cx<x<tx and abs(y-cy)<h) or (x>=tx and math.dist(p,(tx,ty))<K['terminal_radius'])
def edge_void(p):
 x,y=p;cx,cy=N['center_xy'];r=N['radius'];return (0<=y<=cy and abs(x-cx)<r) or (y>cy and math.dist(p,(cx,cy))<r)
def pocket_void(p):
 if math.dist(p,C)<S['upper_radius']:return True
 for r in S['receivers']:
  x,y=tolocal(p,r['radial_angle_deg'])
  if r['x_min_local']<x<r['x_max_local'] and abs(y)<r['half_width']:return True
 return False

def base_material(p):
 x,y,z=p
 if not (0<x<120 and 0<y<75 and 0<z<8):return False
 if keyhole_void((x,y)) or edge_void((x,y)):return False
 if z<2:return math.dist((x,y),C)>S['lower_through_radius']
 return not pocket_void((x,y))
def insert_material(p,ang):
 x,y,z=p
 if not 2<z<8:return False
 a,b=tolocal((x,y),ang);t=I['single_integral_tongue'];inside=math.hypot(a,b)<I['local_outer_radius'] or (t['x_min_local']<a<t['x_max_local'] and abs(b)<t['half_width'])
 return inside and math.dist((a,b),I['bore_center_local'])>I['bore_radius']
def volumes():
 ka=keyhole_area();ea=2*N['radius']*N['center_xy'][1]+math.pi*N['radius']**2/2;pa=upper_pocket_area();through=math.pi*S['lower_through_radius']**2;outer=outline_insert_area();return {'base_mm3':120*75*8-(ka+ea)*8-pa*6-through*2,'insert_mm3':(outer-math.pi*I['bore_radius']**2)*6,'keyhole_area_mm2':ka,'edge_slot_area_mm2':ea,'upper_pocket_area_mm2':pa,'lower_through_area_mm2':through,'insert_outline_area_mm2':outer,'nominal_contact_area_mm2':outer-through}
if __name__=='__main__':
 V=volumes();assert math.hypot(*I['bore_center_local'])+I['bore_radius']<S['lower_through_radius']<I['local_outer_radius']<S['upper_radius'];assert I['single_integral_tongue']['x_max_local']<S['receivers'][0]['x_max_local'] and I['single_integral_tongue']['half_width']<S['receivers'][0]['half_width']
 states=[]
 for st in Q['configurations']:
  ang=st['angle_deg'];h=tuple(st['expected_eccentric_bore_world_xy']);actual=toworld(I['bore_center_local'],ang);assert math.dist(h,actual)<1e-10
  # Analytically every disk point lies inside larger upper pocket; tongue is subset of receiver rectangle at authorized angles.
  tests=[]
  for z in (2.5,5,7.5):
   for local,mi in [((0,5),True),((0,-7),True),((9.5,0),True),((11.8,0),True),((12.2,0),False),((10.1,2),False),((2.5,-1),False),((5.6,-1),True),((-9.8,0),True),((0,10.5),False)]:
    p=(*toworld(local,ang),z);assert insert_material(p,ang)==mi,(st['id'],p,mi);tests.append({'point':p,'insert':mi,'base':base_material(p)});assert not (insert_material(p,ang) and base_material(p))
  for z in (.5,1.5,3,7):
   for x,y,e in [(28,35,False),(41,35,False),(46,35,False),(48.2,35,True),(37,38.2,True),(85,1,False),(85,19.5,False),(85,20.2,True),(10,10,True)]:
    p=(x,y,z);assert base_material(p)==e;tests.append({'point':p,'base':e})
  # Separate material contacts above/below z=2 and central through opening.
  for local in [(7,0),(11.5,0),(0,7)]:
   p=toworld(local,ang);assert base_material((*p,1.9)) and insert_material((*p,2.1),ang) and not base_material((*p,2.1));tests.append({'point_xy':p,'base_below':True,'insert_above':True})
  states.append({'id':st['id'],'expected_bore_center_xy':actual,'target_receiver':st['target_receiver'],'contacts':[{'pair':['P1_PLATE','P2_ECC_INSERT'],'plane_z':2,'area_mm2':V['nominal_contact_area_mm2'],'analytic_no_volume_intersection':True}],'probe_count':len(tests),'probes':tests,'expected_occurrence_matrices':st['locations']})
 # Wrong positions have actual analytical overlap at a deliberately chosen tongue point.
 neg=[]
 for deg in (45,180,270):
  p=(*toworld((11.8,0),deg),5);assert base_material(p) and insert_material(p,deg);neg.append({'angle':deg,'positive_intersection_probe':p})
 print(json.dumps({'scope':'pure analytic proof of declared nominal states only; no CAD/STEP/BOM or motion assertion','volume_mm3':V,'states':states,'total_probes':sum(x['probe_count'] for x in states),'wrong_position_overlap_probes':neg,'manufacturing_release_allowed':False},indent=2))
