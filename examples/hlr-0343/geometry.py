"""Civil educational prismatic insert; connected upper grooves and distinct lower relief."""
from pathlib import Path
import math,json,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def box(bb):return cq.Solid.makeBox(*(hi-lo for lo,hi in bb),V(*(lo for lo,hi in bb)))
def model(path,m=None):
 g=copy.deepcopy(R['geometry']);n=g['groove_A']['narrow_xyz'];w=g['groove_A']['wide_xyz'];b=g['groove_B']['box_xyz'];u=g['underside_relief']['box_xyz']
 if m=='B_shift':b[0]=[86,102]
 if m=='A_wrong_side':w[1]=[10,34]
 if m=='A_shift':n[1]=[28,40];w[1]=[28,52]
 if m=='relief_wrong_side':u[1]=[0,26]
 if m=='A_step_shift':n[0][1]=55;w[0][0]=55
 if m=='A_narrow_width':n[1][1]=35
 if m=='A_wide_width':w[1][1]=47
 if m=='A_depth':n[2][0]=25;w[2][0]=25
 if m=='B_shallow':b[2][0]=24
 if m=='B_width':b[0][1]=93
 if m=='B_blind':b[1][1]=80
 if m=='A_closed_left':n[0][0]=2
 if m=='A_closed_right':w[0][1]=130
 if m=='relief_height':u[2][1]=7
 if m=='relief_station':u[1][0]=59
 if m=='relief_merge':u[2][1]=15
 s=box(g['outer_box_xyz']).cut(box(n)).cut(box(w)).cut(box(b)).cut(box(u)).clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,28,1,(0,1,0)),cut_projection(s,0,108,-1,(0,-1,0)),cut_projection(s,1,28,1,(-1,0,0)),cut_projection(s,0,84,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0343.step')
