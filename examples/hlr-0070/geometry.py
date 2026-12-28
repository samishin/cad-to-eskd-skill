"""Actual asymmetric sheet bracket with opposing 90 and 60 degree bends and two obround slots."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def rightp(r,ang,center=60,cz=6):
    a=math.radians(ang);return (center+r*math.sin(a),cz-r*math.cos(a))
def leftp(r,ang,cz=4):
    a=math.radians(ang);return (-r*math.sin(a),cz-r*math.cos(a))
def add(p,v,l):return tuple(p0+l*v0 for p0,v0 in zip(p,v))
def make_model(path,mutation=None):
    r=copy.deepcopy(R)
    if mutation=='right_angle':r['right']['bend_angle']=61
    if mutation=='right_radius':r['right']['inner_radius']=6.4
    if mutation=='left_hole_shift':r['left']['holes']['axis_y'][0]+=.4
    if mutation=='slot_shift':r['right']['slot']['s_from_tangent']+=.5
    if mutation=='base_shift':r['base_slot']['x']+=.5
    if mutation=='slot_width':r['base_slot']['width']+=.3
    if mutation=='length':r['length']+=.5
    p=r['left'];q=r['right'];t=r['sheet_thickness'];w=r['base_tangent_span'];rl=p['inner_radius'];rr=q['inner_radius'];ar=q['bend_angle'];a=math.radians(ar);u=(math.cos(a),math.sin(a));norm=(math.sin(a),-math.cos(a))
    L=lambda rad,ang:leftp(rad,ang,rl)
    V=lambda rad,ang:rightp(rad,ang,w,rr)
    ri=V(rr,ar);ro=V(rr+t,ar)
    pwi=(cq.Workplane('XZ').moveTo(-rl,rl+p['flange_tangent_length']).lineTo(*L(rl,90)).threePointArc(L(rl,45),L(rl,0))
         .lineTo(*V(rr,0)).threePointArc(V(rr,ar/2),ri).lineTo(*add(ri,u,q['flange_tangent_length']))
         .lineTo(*add(ro,u,q['flange_tangent_length'])).lineTo(*ro).threePointArc(V(rr+t,ar/2),V(rr+t,0))
         .lineTo(*L(rl+t,0)).threePointArc(L(rl+t,45),L(rl+t,90)).lineTo(-rl-t,rl+p['flange_tangent_length']).close())
    s=pwi.extrude(r['length']/2,both=True).val()
    # Full cylinder normal to the 90° left flange.
    for y in p['holes']['axis_y']:
        s=s.cut(cq.Solid.makeCylinder(p['holes']['diameter']/2,t+2,cq.Vector(-rl-t-1,y,p['holes']['axis_z']),cq.Vector(1,0,0)))
    # Base racetrack through base sheet, orientation along global Y.
    b=r['base_slot'];tool=(cq.Workplane('XY',origin=(b['x'],b['y_center'],-t-1)).slot2D(b['length'],b['width'],90).extrude(t+2).val())
    s=s.cut(tool)
    # Right slot in the true inclined local plane. x axis along global Y.
    sl=q['slot'];center=add(ri,u,sl['s_from_tangent']);axis=cq.Vector(norm[0],0,norm[1])
    origin=cq.Vector(center[0]-norm[0],sl['y_center'],center[1]-norm[1])
    plane=cq.Plane(origin=origin,xDir=(0,1,0),normal=axis)
    tool=cq.Workplane(plane).slot2D(sl['length'],sl['width'],0).extrude(t+2).val()
    s=s.cut(tool).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    a=math.radians(60)
    return (hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),
       hlr(s,(math.sin(a),0,-math.cos(a)),(math.cos(a),0,math.sin(a))),
       cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,12,-1,(1,0,0)))
if __name__=='__main__':
    s=make_model(ROOT/'SPURV-0070.step');print(s.Volume(),len(s.Faces()))
    for v in views(s):
        for k in ('full','section'):
            if k in v: print(k, len(v[k] if k=='section' else v[k]['sharp']))
