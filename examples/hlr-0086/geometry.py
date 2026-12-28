"""One solid custom split tab washer. No standardized locking/spring claim."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def rotate(p,theta):
    a=math.radians(theta);return p[0]*math.cos(a)-p[1]*math.sin(a),p[0]*math.sin(a)+p[1]*math.cos(a)
def radial_box(r0,r1,width,radius,angle,t):
    # At local zero angle, inner end is buried in ring. External two rounded
    # tip corners remain; no guessed generated radius at the ring junction.
    body=cq.Workplane('XY').rect(r1-r0,width).extrude(t).edges('|Z').fillet(radius).val()
    return body.translate(((r0+r1)/2,0,0)).rotate((0,0,0),(0,0,1),angle)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);ring=r['ring'];t=ring['thickness'];tg=r['inner_tongue'];tabs=r['tabs']
    if mutation=='outer_diameter':ring['outer_diameter']+=.3
    if mutation=='inner_diameter':ring['inner_diameter']+=.3
    if mutation=='slit_width':ring['slit_width']+=.2
    if mutation=='tongue_side':tg['angle_deg']=175
    if mutation=='tongue_tip':tg['face_distance_from_center']+=.3
    if mutation=='tongue_radius':tg['tip_radius']+=.2
    if mutation=='tab2_angle':tabs[1]['angle_deg']+=1
    if mutation=='tab3_width':tabs[2]['width']+=.4
    if mutation=='tab1_radius':tabs[0]['tip_radius']+=.3
    if mutation=='hole_radial':tabs[1]['hole']['center_radial_distance']+=.5
    if mutation=='thickness':t+=.2
    s=cq.Solid.makeCylinder(ring['outer_diameter']/2,t).cut(cq.Solid.makeCylinder(ring['inner_diameter']/2,t+2,cq.Vector(0,0,-1)))
    # Inner tongue extends inward from nominal bore, both free-end corners rounded.
    r0=tg['face_distance_from_center'];r1=20
    s=s.fuse(radial_box(r0,r1,tg['width'],tg['tip_radius'],tg['angle_deg'],t))
    for k in tabs:
        s=s.fuse(radial_box(24,k['face_distance_from_center'],k['width'],k['tip_radius'],k['angle_deg'],t))
    s=s.cut(cq.Solid.makeBox(40,ring['slit_width'],t+2,cq.Vector(0,-ring['slit_width']/2,-1)))
    for k in tabs:
        if 'hole' in k:
            h=k['hole'];x,y=rotate((h['center_radial_distance'],0),k['angle_deg'])
            s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,t+2,cq.Vector(x,y,-1)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def section_on_tab(s,angle=210):
    # Rotate actual STEP solid so the radial feature's true section is local Y=0.
    return cut_projection(s.rotate((0,0,0),(0,0,1),-angle),1,0,-1,(1,0,0))
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),section_on_tab(s)
if __name__=='__main__':
    s=make_model(ROOT/'SPURV-0086.step');print(s.Volume(),len(s.Faces()))
    for v in views(s)[2:]:print('material loops',len(closed_loops(v['section'])))
