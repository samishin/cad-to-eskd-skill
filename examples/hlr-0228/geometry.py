"""One educational civilian measuring spindle with two perpendicular communication ports."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts';sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def cyl(r,a,b,y=0,z=0):return cq.Solid.makeCylinder(r,b-a,V(a,y,z),V(1,0,0))
def rport(r,x,a,b,axis,z=0):
    return cq.Solid.makeCylinder(r,b-a,V(x,0,a) if axis=='Z' else V(x,a,z),V(0,0,1) if axis=='Z' else V(0,1,0))
def model(path,mutation=None):
    vals=[0,28+(mutation=='x28'),48+(mutation=='x48'),99+(mutation=='x99'),124+(mutation=='x124'),150+(mutation=='length')]
    radii=[18+.5*(mutation=='d36_left'),24+.5*(mutation=='d48'),20+.5*(mutation=='d40'),18+.5*(mutation=='d36_right'),14+.5*(mutation=='d28')]
    gs=64+(mutation=='groove_x');gw=6+(mutation=='groove_width');gr=17+.5*(mutation=='groove_d')
    pieces=[cyl(radii[i],vals[i],vals[i+1]) for i in [0,1,3,4]]
    pieces += [cyl(radii[2],vals[2],gs),cyl(gr,gs,gs+gw),cyl(radii[2],gs+gw,vals[3])]
    s=pieces[0]
    for q in pieces[1:]:s=s.fuse(q)
    s=s.cut(cyl(6+.5*(mutation=='bore_d'),-1,vals[-1]+1))
    s=s.cut(cyl(10+.5*(mutation=='left_bore_d'),-1,12+(mutation=='left_depth')))
    s=s.cut(cyl(8+.5*(mutation=='right_bore_d'),vals[-1]-12-(mutation=='right_depth'),vals[-1]+1))
    x=84+(mutation=='port1_x');zmin=7 if mutation=='port1_disconnected' else 0
    s=s.cut(rport(4+.5*(mutation=='port1_d'),x,zmin,26,'Z'))
    s=s.cut(rport(6+.5*(mutation=='port1_cb_d'),x,15+(mutation=='port1_floor'),26,'Z'))
    x=111+(mutation=='port2_x');z=3+(mutation=='port2_z');ymin=7 if mutation=='port2_disconnected' else 0
    s=s.cut(rport(3+.5*(mutation=='port2_d'),x,ymin,24,'Y',z))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,111,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0228.step')
