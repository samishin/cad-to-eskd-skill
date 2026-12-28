"""Civil educational formed thin cup, no drawing/forming process design."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t=r['thickness'];rw=r['outer_wall_diameter']/2;H=r['height_total'];ri=r['bottom_inner_radius'];rt=r['top_lower_radius'];f=r['flange'];slt=r['side_slot']
    if mutation=='thickness':t+=.2
    if mutation=='diameter':rw+=.3
    if mutation=='height':H+=.3
    if mutation=='bottom_radius':ri+=.3
    if mutation=='top_radius':rt+=.3
    if mutation=='flange_radius':f['outer_radius']+=.3
    if mutation=='chord_x':f['chord_x']+=.4
    if mutation=='notch_width':f['notch_width']+=.4
    if mutation=='notch_root':f['notch_root_y']+=.4
    if mutation=='slot_width':slt['width_y']+=.4
    if mutation=='slot_height':slt['height_z']+=.4
    if mutation=='slot_bottom':slt['bottom_z']+=.4
    if mutation=='bottom_thick':dz=.4
    else:dz=0
    # Meridional profile: outer and inner radii are concentric and separated by t.
    ro=ri+t;c0=(rw-ro,ro);c1=(rw+rt,H-t-rt);rf=f['outer_radius']
    # bottom thickness mutation actually raises only inner bottom, joins with changed inner fillet.
    inner_r=ri-dz;inner_wall=rw-t
    if mutation=='wall_thick':inner_wall=rw-t-.3
    inner_bottom_r=ri-dz
    # For one isolated wall thickness mutant, construct a separate inner meridian
    # with matching tangent endpoints, retaining valid BRep.
    if mutation=='wall_thick':
        inner_bottom_r=ri-.3;inner_wall=rw-t-.3
    # Mis-thick bottom is modeled by shifting inner arc center to keep the true wall radius.
    ci0=(inner_wall-inner_bottom_r,inner_bottom_r+t+dz)
    ci1=(c1[0],c1[1]);top_inner_r=ci1[0]-inner_wall
    edges=[];v=lambda p:cq.Vector(p[0],0,p[1])
    def p(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    def line(a,b):edges.append(cq.Edge.makeLine(v(a),v(b)))
    def arc(c,r,a,b):edges.append(cq.Edge.makeThreePointArc(v(p(c,r,a)),v(p(c,r,(a+b)/2)),v(p(c,r,b))))
    line((0,0),p(c0,ro,-90));arc(c0,ro,-90,0);line(p(c0,ro,0),p(c1,rt,180));arc(c1,rt,180,90)
    line(p(c1,rt,90),(rf,H-t));line((rf,H-t),(rf,ci1[1]+top_inner_r));line((rf,ci1[1]+top_inner_r),p(ci1,top_inner_r,90));arc(ci1,top_inner_r,90,180)
    line(p(ci1,top_inner_r,180),p(ci0,inner_bottom_r,0));arc(ci0,inner_bottom_r,0,-90);line(p(ci0,inner_bottom_r,-90),(0,t+dz));line((0,t+dz),(0,0))
    wire=cq.Wire.assembleEdges(edges);s=cq.Solid.revolve(wire,[],360,cq.Vector(),cq.Vector(0,0,1))
    # Nonaxisymmetric chord and local open notch modify only flange.
    s=s.cut(cq.Solid.makeBox(rf-f['chord_x']+3,2*rf+4,H+4,cq.Vector(f['chord_x'],-rf-2,-1)))
    nx=.5 if mutation=='notch_shift' else 0
    s=s.cut(cq.Solid.makeBox(f['notch_width'],rf-f['notch_root_y']+3,H+4,cq.Vector(nx-f['notch_width']/2,f['notch_root_y'],-1)))
    sy=.5 if mutation=='slot_shift' else 0
    slot=cq.Solid.makeBox(15,slt['width_y'],slt['height_z'],cq.Vector(25,sy-slt['width_y']/2,slt['bottom_z']))
    if mutation=='slot_side':slot=slot.rotate((0,0,0),(0,0,1),180)
    s=s.cut(slot).clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,15,1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0130.step')
