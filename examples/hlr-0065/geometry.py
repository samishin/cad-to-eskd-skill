"""Locating fixture with rear upright, counterbored seat and a blind side thread."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);L,W,H=r['base'];b=r['boss'];s=r['seat'];m=r['mounts'];t=r['blind_thread']
    if mutation=='boss_shift':b['y']=[3,21]
    if mutation=='boss_height':b['z'][1]=39.5
    if mutation=='seat_shift':s['center'][0]+=.4
    if mutation=='counterbore_reverse':s['reverse']=True
    if mutation=='mount_shift':m['centers'][1][0]-=.5
    if mutation=='blind_depth':t['cylindrical_depth']+=.5
    if mutation=='blind_axis':t['center_xz'][1]+=.4
    a=cq.Solid.makeBox(L,W,H).fuse(cq.Solid.makeBox(b['x'][1]-b['x'][0],b['y'][1]-b['y'][0],b['z'][1]-b['z'][0],cq.Vector(b['x'][0],b['y'][0],b['z'][0])))
    x,y=s['center'];d=s['diameter']/2;rp=s['counterbore']/2;k=s['chamfer']
    a=a.cut(cq.Solid.makeCylinder(d,H+2,cq.Vector(x,y,-1)))
    a=a.cut(cq.Solid.makeCylinder(rp,s['counterbore_depth']+1,cq.Vector(x,y,-1 if s.get('reverse') else H-s['counterbore_depth'])))
    if not s.get('reverse'):a=a.cut(cq.Solid.makeCone(d+k,d,k,cq.Vector(x,y,0)))
    else:a=a.cut(cq.Solid.makeCone(d,d+k,k,cq.Vector(x,y,H-k)))
    for x,y in m['centers']:a=a.cut(cq.Solid.makeCylinder(m['diameter']/2,H+2,cq.Vector(x,y,-1)))
    x,z=t['center_xz'];rr=t['pilot_diameter']/2;depth=t['cylindrical_depth'];cone=rr/math.tan(math.radians(t['drill_angle_deg']/2))
    a=a.cut(cq.Solid.makeCylinder(rr,depth+1,cq.Vector(x,-1,z),cq.Vector(0,1,0)))
    a=a.cut(cq.Solid.makeCone(rr,0,cone,cq.Vector(x,depth,z),cq.Vector(0,1,0)))
    a=a.clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path))
    return a
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,30,1,(-1,0,0)),cut_projection(s,0,20,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0065.step')
