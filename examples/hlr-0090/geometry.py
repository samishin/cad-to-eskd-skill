"""Actual civil cast bearing housing nominal geometry. No casting blank or process inferred."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def rot(x,y,a):
    a=math.radians(a);return (x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
def components(r):
    b,t=r['base'],r['boss'];h=b['height'];bb=cq.Solid.makeBox(b['length'],b['width'],h,cq.Vector(-b['length']/2,-b['width']/2,0))
    barrel=cq.Solid.makeCylinder(t['outer_diameter']/2,t['height']-h,cq.Vector(0,0,h))
    ribs=[]
    for a in r['ribs']:
        L,w,theta,alpha=[a[k] for k in ('toe_radius','width','azimuth','slope')]
        x0=29;top=h+(L-x0)*math.tan(math.radians(alpha))
        pts=[cq.Vector(x,-w/2,z) for x,z in [(x0,h),(L,h),(x0,top)]]
        wire=cq.Wire.makePolygon(pts+[pts[0]])
        v=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,w,0)).rotate((0,0,0),(0,0,1),theta)
        ribs.append(v)
    return bb,barrel,ribs
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,t,bo,p,m,rr=[r[k] for k in ('base','boss','bore','pocket','mounts','ribs')]
    if mutation=='rib2_angle':rr[1]['azimuth']+=2
    if mutation=='rib3_width':rr[2]['width']+=.4
    if mutation=='rib1_slope':rr[0]['slope']+=2
    if mutation=='rib2_toe':rr[1]['toe_radius']+=.5
    if mutation=='pocket_x':p['center'][0]+=.5
    if mutation=='pocket_y':p['center'][1]-=.5
    if mutation=='pocket_depth':p['depth']+=.4
    if mutation=='counterbore_depth':p['counterbore_depth']+=.4
    if mutation=='seat_depth':bo['seat_depth']-=.5
    if mutation=='seat_diameter':bo['seat_diameter']+=.4
    if mutation=='mount_shift':m['centers'][3][0]-=.5
    if mutation=='base_height':b['height']+=.2
    base,boss,ribs=components(r);s=base.fuse(boss,*ribs)
    h=t['height'];d=bo['seat_depth'];rad=bo['seat_diameter']/2;ch=bo['entry_chamfer']
    s=s.cut(cq.Solid.makeCylinder(bo['through_diameter']/2,h+2,cq.Vector(0,0,-1)))
    s=s.cut(cq.Solid.makeCylinder(rad,d+1,cq.Vector(0,0,h-d)))
    s=s.cut(cq.Solid.makeCone(rad,rad+ch,ch,cq.Vector(0,0,h-ch)))
    for x,y in m['centers']:s=s.cut(cq.Solid.makeCylinder(m['diameter']/2,b['height']+2,cq.Vector(x,y,-1)))
    x,y=p['center'];z=b['height']
    s=s.cut(cq.Solid.makeCylinder(p['diameter']/2,p['depth']+1,cq.Vector(x,y,z-p['depth'])))
    s=s.cut(cq.Solid.makeCylinder(p['counterbore_diameter']/2,p['counterbore_depth']+1,cq.Vector(x,y,z-p['counterbore_depth'])))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    # Front and plan plus real axial A-A, true radial removed B-B and offset C-C.
    return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),
      cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,18,1,(1,0,0)),cut_projection(s,1,24,-1,(1,0,0)))
def rib_exclusion():
    b,t,rr=components(R);exposed=rr[0].cut(b).cut(t).clean()
    return closed_loops(cut_projection(exposed,1,0,-1,(1,0,0))['section'])
if __name__=='__main__':make_model(ROOT/'SPURV-0090.step')
