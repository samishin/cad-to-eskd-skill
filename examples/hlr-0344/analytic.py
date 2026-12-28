"""Pure analytic oracle for two exact convex-hull slots and one edge-open notch."""
from pathlib import Path
import math,json
Q=json.loads(Path(__file__).with_name('requirements.json').read_text());S=Q['closed_contours'];N=Q['edge_open_contour'];P=Q['plate']
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def angle(n):return math.atan2(n[1],n[0])
def curve(s):
 c,d=map(tuple,(s['left_center_xy'],s['right_center_xy']));a,b=s['left_radius'],s['right_radius'];L=d[0]-c[0]
 assert L>abs(b-a) and c[1]==d[1]
 nx=(a-b)/L;ny=math.sqrt(1-nx*nx);u=(nx,ny);l=(nx,-ny);lu,ld,ru,rd=add(c,u,a),add(c,l,a),add(d,u,b),add(d,l,b);al,au=angle(l),angle(u)
 assert au>al and 0<au-al<2*math.pi
 return {'points':[ld,rd,ru,lu],'normal_upper':u,'normal_lower':l,'right_arc':(d,b,al,au),'left_arc':(c,a,au,al+2*math.pi),'right_sweep_deg':math.degrees(au-al),'left_sweep_deg':math.degrees(al+2*math.pi-au)}
def arc_area(c,r,a,b):return .5*(r*c[0]*(math.sin(b)-math.sin(a))+r*c[1]*(math.cos(a)-math.cos(b))+r*r*(b-a))
def area(s):
 q=curve(s);ld,rd,ru,lu=q['points'];return .5*(cross(ld,rd)+cross(ru,lu))+arc_area(*q['right_arc'])+arc_area(*q['left_arc'])
def inside_slot(p,s):
 # Convex hull of disks equals union of all disks linearly interpolating center and radius.
 c,d=s['left_center_xy'],s['right_center_xy'];r=s['left_radius'];dx=d[0]-c[0];dr=s['right_radius']-r;px,py=p[0]-c[0],p[1]-c[1];t=max(0,min(1,(px*dx+r*dr)/(dx*dx-dr*dr)));return (px-t*dx)**2+py*py<(r+t*dr)**2

def inside_open(p):
 x,y=p;cx,cy=N['center_xy'];r=N['radius'];return (abs(x-cx)<r and cy<=y<=N['mouth_y']) or (y<cy and (x-cx)**2+(y-cy)**2<r*r)
def material(p):
 x,y,z=p
 return P['x_min']<x<P['x_max'] and P['y_min']<y<P['y_max'] and P['z_min']<z<P['z_max'] and not any(inside_slot((x,y),s) for s in S) and not inside_open((x,y))
def interval_on_x(s,x):
 # Exact geometric vertical envelope at fixed X by optimization over linear-disk family.
 # f(t) = r(t)^2 - (x-c(t))^2 is concave (d^2>dr^2). Maximum over [0,1].
 c,d=s['left_center_xy'],s['right_center_xy'];r=s['left_radius'];dx=d[0]-c[0];dr=s['right_radius']-r;u=x-c[0];t=max(0,min(1,(r*dr+u*dx)/(dx*dx-dr*dr)));v=(r+t*dr)**2-(u-t*dx)**2
 return (c[1]-math.sqrt(v),c[1]+math.sqrt(v)) if v>0 else None
if __name__=='__main__':
 a,b=S;A=[area(s) for s in S];openarea=N['corridor_width']*(N['mouth_y']-N['center_xy'][1])+math.pi*N['radius']**2/2;v=(120*70-sum(A)-openarea)*10
 # Proof: every first-slot point y<=21; every second-slot point y>=22.9,
 # hence distance >=1.9. Equality at x70; both contain the corresponding boundary points.
 lo=interval_on_x(a,70);hi=interval_on_x(b,70);assert math.isclose(lo[1],21,abs_tol=1e-12) and math.isclose(hi[0],22.9,abs_tol=1e-12);web=hi[0]-lo[1]
 assert math.isclose(web,Q['nominal_web']['width_mm'],abs_tol=1e-12)
 # Other clearances: closed-slot bounding boxes and S3 separation by X/Y; excludes intentionally open mouth.
 gaps={'S1_left':17,'S1_bottom':19,'S1_right':41,'S1_top':49,'S2_left':33.7,'S2_bottom':22.9,'S2_right':48,'S2_top':43.1,'S3_right':14.4,'S3_left':102.4,'S3_bottom':49.4,'S3_to_S1_x_separation':102.4-79,'S3_to_S2_x_separation':102.4-72};assert min(gaps.values())>web
 probes=[]
 for z in (1,5,9):
  for x in (20,35,50,69,70,71,77):
   for s in S:
    yint=interval_on_x(s,x)
    if yint:
     for y,expected in [(sum(yint)/2,False),(yint[0]-.15,True),(yint[1]+.15,True)]:
      p=(x,y,z);assert material(p)==expected,(p,expected);probes.append([*p,expected])
  for x,y,e in [(70,21.15,True),(70,22.75,True),(70,21.95,True),(104,50,False),(104,49.2,True),(102.2,51,True),(105.8,51,True),(104,69.8,False),(104,68,False),(106,69.8,True)]:
   p=(x,y,z);assert material(p)==e;probes.append([*p,e])
 # Fixed section areas: x70 crosses two independent voids (S1 width2, S2width4); x104 open slot y=49.4→70.
 sec={'A_x70':{'material_intervals_y':[[0,19],[21,22.9],[26.9,70]],'area_mm2':(70-2-4)*10,'disjoint_material_regions':3},'B_x104':{'material_intervals_y':[[0,49.4]],'area_mm2':49.4*10,'disjoint_material_regions':1}}
 q={'scope':'pure analytic source planning, not BRep or PDF','closed_area_mm2':A,'open_notch_area_mm2':openarea,'volume_mm3':v,'closed_curve_data':[curve(s) for s in S],'minimum_nominal_web_mm':web,'minimum_web_witness_mm':[[70,21],[70,22.9]],'other_clearance_lower_bounds_mm':gaps,'sections':sec,'probe_count':len(probes),'probes':probes,'manufacturing_release_allowed':False}
 print(json.dumps(q,indent=2))
