"""Stepped civil jig plate with a six-filleted L window and open side recess."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def extrude_xy(poly,rad):
    return cq.Workplane('XY',origin=(0,0,-1)).polyline(poly).close().extrude(23).edges('|Z').fillet(rad).val()
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b=r['base'];st=r['step'];w=r['window'];rc=r['right_recess'];h1,h2=r['holes']
    if mutation=='step_shift':st['end_x']+=.5
    if mutation=='window_shift':w['theoretical_vertices_xy']=[[x+.3,y] for x,y in w['theoretical_vertices_xy']]
    if mutation=='window_shift_y':w['theoretical_vertices_xy']=[[x,y+.3] for x,y in w['theoretical_vertices_xy']]
    if mutation=='window_leg':w['theoretical_vertices_xy'][3][0]+=.4;w['theoretical_vertices_xy'][4][0]+=.4
    if mutation=='window_radius':w['corner_radius']+=.2
    if mutation=='recess_shift':rc['y0']+=.4;rc['y1']+=.4
    if mutation=='recess_depth':rc['inner_wall_x']-=.5
    if mutation=='hole_shift':h2['xy'][0]+=.5
    if mutation=='counterbore_depth':h2['counterbore_depth']+=.3
    if mutation=='countersink_angle':h1['included_angle']=100
    s=cq.Solid.makeBox(b['length'],b['width'],b['thickness']).fuse(cq.Solid.makeBox(st['end_x'],b['width'],st['height_over_base'],cq.Vector(0,0,b['thickness'])))
    s=s.cut(extrude_xy(w['theoretical_vertices_xy'],w['corner_radius']))
    # Far end deliberately extends outside the solid: only the two inner radii survive.
    s=s.cut(extrude_xy([(rc['inner_wall_x'],rc['y0']),(b['length']+8,rc['y0']),(b['length']+8,rc['y1']),(rc['inner_wall_x'],rc['y1'])],rc['inside_corner_radius']))
    for h in (h1,h2):
        x,y=h['xy'];s=s.cut(cq.Solid.makeCylinder(h['through_diameter']/2,h['entry_z']+2,cq.Vector(x,y,-1)))
    x,y=h1['xy'];a=h1['through_diameter']/2;b=h1['countersink_diameter']/2;z=h1['entry_z'];dep=(b-a)/math.tan(math.radians(h1['included_angle']/2))
    s=s.cut(cq.Solid.makeCone(a,b,dep,cq.Vector(x,y,z-dep)))
    x,y=h2['xy'];z=h2['entry_z'];s=s.cut(cq.Solid.makeCylinder(h2['counterbore_diameter']/2,h2['counterbore_depth']+1,cq.Vector(x,y,z-h2['counterbore_depth'])))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,7,-1,(1,0,0)),cut_projection(s,1,21,-1,(1,0,0))
if __name__=='__main__':
    s=make_model(ROOT/'SPURV-0077.step');print(s.Volume(),len(s.Faces()))
    for v in views(s)[2:]:print('section loops',len(closed_loops(v['section'])))
