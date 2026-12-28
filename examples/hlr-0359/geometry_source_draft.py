"""SOURCE-ONLY CADQuery/XCAF draft; no CAD executed. Two independent STEP files."""
from pathlib import Path
import json

def definitions(raw=None):
 import cadquery as cq
 R=raw or json.loads(Path(__file__).with_name('requirements.json').read_text());V=cq.Vector;B=R['plate'];K=R['keyhole'];N=R['edge_slot'];S=R['insert_seat'];I=R['insert'];C=S['center_xy']
 def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
 def cyl(r,x,y,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
 def rot(shape,deg):return shape.rotate(V(0,0,0),V(0,0,1),deg)
 plate=box(B['x_min'],B['y_min'],B['z_min'],B['x_max'],B['y_max'],B['z_max']);cx,cy=K['center_xy'];tx,ty=K['corridor_terminal_center_xy'];h=K['corridor_half_width'];lo,hi=K['z_range']
 # Real union of circle + narrower parallel corridor + end circle; sharp intersections retained.
 key=cyl(K['radius'],cx,cy,lo-.2,hi+.2).fuse(box(cx,cy-h,lo-.2,tx,cy+h,hi+.2)).fuse(cyl(K['terminal_radius'],tx,ty,lo-.2,hi+.2)).clean();plate=plate.cut(key)
 cx,cy=N['center_xy'];r=N['radius'];lo,hi=N['z_range'];notch=box(cx-r,N['mouth_y']-.5,lo-.2,cx+r,cy,hi+.2).fuse(cyl(r,cx,cy,lo-.2,hi+.2)).clean();plate=plate.cut(notch)
 upper=cyl(S['upper_radius'],0,0,S['floor_z'],S['top_z']+.2)
 for r in S['receivers']:
  b=box(r['x_min_local'],-r['half_width'],S['floor_z'],r['x_max_local'],r['half_width'],S['top_z']+.2);upper=upper.fuse(rot(b,r['radial_angle_deg']))
 upper=upper.translate(V(C[0],C[1],0));plate=plate.cut(upper).cut(cyl(S['lower_through_radius'],C[0],C[1],-.2,S['floor_z']+.2)).clean()
 t=I['single_integral_tongue'];insert=cyl(I['local_outer_radius'],0,0,0,I['thickness']).fuse(box(t['x_min_local'],-t['half_width'],0,t['x_max_local'],t['half_width'],I['thickness'])).cut(cyl(I['bore_radius'],*I['bore_center_local'],-.2,I['thickness']+.2)).clean()
 for a in (plate,insert):assert a.isValid() and len(a.Solids())==1 and a.Volume()>0,'valid part definition'
 return plate,insert

def make_state(path,state_id,raw=None):
 import cadquery as cq
 R=raw or json.loads(Path(__file__).with_name('requirements.json').read_text());V=cq.Vector;state=next(x for x in R['configurations'] if x['id']==state_id);a=cq.Assembly(name=state['root_occurrence_name']);plate,insert=definitions(R);C=R['insert_seat']['center_xy']
 a.add(plate,loc=cq.Location(V(0,0,0)),name='P1_PLATE');a.add(insert,loc=cq.Location(V(C[0],C[1],R['insert_seat']['floor_z']),V(0,0,1),state['angle_deg']),name='P2_ECC_INSERT')
 a.save(str(path),exportType='STEP',mode='default');return a
# Future independent read: use assembly_intake.read_inventory and verify exactly two
# leaf occurrence names, definition identity, matrix and material geometry per state.
# Do not assume the exporter preserved these until actual readback.
