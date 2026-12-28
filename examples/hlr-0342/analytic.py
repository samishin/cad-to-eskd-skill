"""Pure analytic 0342 oracle, source-only, no CAD proof or production release."""
from pathlib import Path
import json,math
R=json.loads(Path(__file__).with_name('requirements.json').read_text());B=R['base'];W=R['windows'];M=R['mounting_holes'];RIB=R['ribs']
def thickness(r,x):return r['width_at_min']+(r['width_at_max']-r['width_at_min'])*(x-r['x_min'])/(r['x_max']-r['x_min'])
def rib_boundary(r,x):t=thickness(r,x)/2;return r['center_y']-t,r['center_y']+t
def inside(p):
 x,y,z=p
 if 0<z<8 and 0<x<130 and 0<y<80:
  a=W['round'];q=W['rectangle']
  if math.dist((x,y),a['center_xy'])<a['diameter']/2:return False
  if q['x_min']<x<q['x_max'] and q['y_min']<y<q['y_max']:return False
  if any(math.dist((x,y),c)<M['diameter']/2 for c in M['centers_xy']):return False
  return True
 for r in RIB:
  if r['x_min']<x<r['x_max'] and r['z_min']<z<r['z_max']:
   a,b=rib_boundary(r,x)
   if a<y<b:return True
 return False

def area_cut_x(x):
 # Plane normal X, actual true cut area separated into base material and ribs.
 h=8;q=W['rectangle'];a=W['round'];rd=a['diameter']/2;delta=abs(x-a['center_xy'][0]);void=2*math.sqrt(rd*rd-delta*delta) if delta<rd else 0
 if q['x_min']<x<q['x_max']:void+=q['y_max']-q['y_min']
 for xc,yc in M['centers_xy']:
  d=abs(x-xc);rad=M['diameter']/2
  if d<rad:void+=2*math.sqrt(rad*rad-d*d)
 ribs=[thickness(r,x)*(r['z_max']-r['z_min']) if r['x_min']<x<r['x_max'] else 0 for r in RIB]
 return {'base_mm2':h*(80-void),'rib_mm2':ribs,'total_mm2':h*(80-void)+sum(ribs)}
def volume():
 q=W['rectangle'];a=W['round'];base=130*80*8;roundv=math.pi*(a['diameter']/2)**2*8;rectv=(q['x_max']-q['x_min'])*(q['y_max']-q['y_min'])*8;holes=4*math.pi*(M['diameter']/2)**2*8
 ribs=[(r['x_max']-r['x_min'])*(r['width_at_min']+r['width_at_max'])/2*(r['z_max']-r['z_min']) for r in RIB]
 return {'net_base':base-roundv-rectv-holes,'ribs':ribs,'net_total':base-roundv-rectv-holes+sum(ribs)}
if __name__=='__main__':
 probes=[]
 for x in (37,94):
  for z in (1,4,7):
   for y,material in ((5,True),(40,False),(24,True),(60,True),(77,True)):
    assert inside((x,y,z))==material;probes.append([x,y,z,material])
 # Actual rib boundaries required at several stations; inspect inside/outside separately.
 for r in RIB:
  for t in (.1,.25,.5,.75,.9):
   x=r['x_min']+(r['x_max']-r['x_min'])*t;lo,hi=rib_boundary(r,x)
   for y,b in ((lo-.2,False),(lo+.2,True),(hi-.2,True),(hi+.2,False)):
    p=(x,y,r['z_min']+1);assert inside(p)==b;probes.append([*p,b])
 for x,y in M['centers_xy']:
  for z in (1,4,7):
   assert not inside((x,y,z));probes.append([x,y,z,False])
 # Two independent openings; rectangle corners must differ from same-envelope round approximation.
 for p,v in [((77,28,4),False),((111,52,4),False),((75,40,4),True),((112.5,40,4),True),((25.2,40,4),False),((25.2,51.8,4),True),((49.2,40,4),True),((50,40,4),True)]:assert inside(p)==v;probes.append([*p,v])
 report={'scope':'pure analytic draft only','volume_mm3':volume(),'transverse_sections':{f'x{n}':area_cut_x(n) for n in (37,94)},'longitudinal_sections':{r['id']:{'actual_base_area_mm2':130*8,'actual_rib_area_mm2':(r['x_max']-r['x_min'])*(r['z_max']-r['z_min']),'hatch_exclusion':'only actual rib area by GOST2.305-2008 §9.6; actual material persists'} for r in RIB},'rib_width_stations':{r['id']:[{'x':x,'width_y':thickness(r,x),'bounds_y':rib_boundary(r,x)} for x in [r['x_min'],37,94,r['x_max']]] for r in RIB},'probe_count':len(probes),'probes':probes,'manufacturing_release_allowed':False}
 print(json.dumps(report,indent=2))
