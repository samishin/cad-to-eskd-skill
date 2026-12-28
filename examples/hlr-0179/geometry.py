"""Civilian educational noninvolute sector, actual circular crest/root and straight flank contours."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'spurv-wave-candidate-133'/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file() and (p/'roughness_symbol.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def pol(r,phi,z=0):
    t=math.radians(phi);return V(r*math.cos(t),r*math.sin(t),z)
def arc(r,a,b):return cq.Edge.makeThreePointArc(pol(r,a),pol(r,(a+b)/2),pol(r,b))
def line(a,b):return cq.Edge.makeLine(a,b)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t=r['teeth'];h=r['holes'];ra=r['inner_radius_mm'];rb=r['root_radius_mm'];rc=r['tip_radius_mm'];start=r['start_angle_deg'];end=r['end_angle_deg'];thick=r['height_mm'];cent=t['centers_deg'];w=t['root_half_angle_deg'];q=t['tip_half_angle_deg']
    if mutation=='inner_r':ra+=.4
    if mutation=='root_r':rb+=.4
    if mutation=='tip_r':rc+=.4
    if mutation=='start_angle':start-=.5
    if mutation=='end_angle':end+=.5
    if mutation=='thickness':thick+=.5
    if mutation=='root_half':w+=.4
    if mutation=='tip_half':q+=.4
    if mutation=='tooth_shift':cent[1]+=.5
    if mutation=='tooth_swap':cent[1]-=.5;cent[5]+=.5
    if mutation=='tooth_count':cent.pop(2)
    if mutation=='hole1_angle':h[0]['phi_deg']+=.5
    if mutation=='hole2_r':h[1]['polar_r_mm']+=.5
    if mutation=='hole1_dia':h[0]['diameter_mm']+=.4
    if mutation=='hole2_dia':h[1]['diameter_mm']+=.4
    if mutation=='cb_depth':h[1]['counterbore_depth_mm']+=.4
    if mutation=='cb_swap':h[0]['counterbore_diameter_mm']=h[1].pop('counterbore_diameter_mm');h[0]['counterbore_depth_mm']=h[1].pop('counterbore_depth_mm')
    edges=[line(pol(ra,start),pol(rb,start))];cur=start
    for p in cent:
        edges.extend([arc(rb,cur,p-w),line(pol(rb,p-w),pol(rc,p-q)),arc(rc,p-q,p+q),line(pol(rc,p+q),pol(rb,p+w))]);cur=p+w
    edges.extend([arc(rb,cur,end),line(pol(rb,end),pol(ra,end)),arc(ra,end,start)])
    w0=cq.Wire.assembleEdges(edges);s=cq.Solid.extrudeLinear(w0,[],V(0,0,thick))
    for k in h:
        p=pol(k['polar_r_mm'],k['phi_deg'],-1)
        s=s.cut(cq.Solid.makeCylinder(k['diameter_mm']/2,thick+2,p))
        if 'counterbore_depth_mm' in k:
            d=k['counterbore_depth_mm'];p=pol(k['polar_r_mm'],k['phi_deg'],thick-d)
            s=s.cut(cq.Solid.makeCylinder(k['counterbore_diameter_mm']/2,d+1,p))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    local=s.rotate(V(0,0,0),V(0,0,1),-30)
    return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(local,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0179.step')
