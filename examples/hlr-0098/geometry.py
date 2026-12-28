"""Civil educational straight rack: explicitly authored trapezoidal tooth, no gearing calculations."""
from pathlib import Path
import copy,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t=r['teeth'];b=r['base'];h=r['holes']
    if mutation=='pitch':t['pitch']=12.3
    if mutation=='tooth_offset':t['first_root_x']=18.7
    if mutation=='root_width':t['root_width']=7.7
    if mutation=='tip_width':t['tip_width']=4.4
    if mutation=='tooth_height':t['height']=4.7
    if mutation=='count':t['count']=6
    if mutation=='width':b['width']=22.4
    if mutation=='mount1_xy':h[0]['y']=8.6
    if mutation=='mount2_xy':h[1]['x']=110.5
    if mutation=='mount2_diameter':h[1]['diameter']=6.2
    if mutation=='cb_side':h[1]['cb_side']='top'
    if mutation=='cb_depth':h[0]['cb_depth']=3.5
    pts=[(0,0),(b['length'],0),(b['length'],b['height'])]
    # outline from right to left, teeth symmetric around their own midpoints.
    for i in reversed(range(t['count'])):
        x=t['first_root_x']+i*t['pitch'];w=t['root_width'];off=(w-t['tip_width'])/2;z=b['height']
        pts.extend([(x+w,z),(x+w-off,z+t['height']),(x+off,z+t['height']),(x,z)])
    pts.extend([(0,b['height']),(0,0)])
    points=[cq.Vector(x,0,z) for x,z in pts]
    wire=cq.Wire.makePolygon(points);s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,b['width'],0))
    for q in h:
        x,y=q['x'],q['y'];s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,b['height']+2,cq.Vector(x,y,-1)))
        if q['cb_side']=='top':s=s.cut(cq.Solid.makeCylinder(q['cb_diameter']/2,q['cb_depth']+1,cq.Vector(x,y,b['height']-q['cb_depth'])))
        else:s=s.cut(cq.Solid.makeCylinder(q['cb_diameter']/2,q['cb_depth']+1,cq.Vector(x,y,-1)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    # top, front, real longitudinal cuts through differently placed holes
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,8,-1,(1,0,0)),cut_projection(s,1,15,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0098.step')
