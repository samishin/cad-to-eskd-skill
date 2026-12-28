"""Civil educational stepped spindle for an inspection/assembly bench."""
from pathlib import Path
import copy,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['outside'];b=r['bore'];c=r['channel'];k=r['slot']
    if mutation=='seat_diameter':o['diameters'][2]=34.2
    if mutation=='shoulder1':o['stations'][1]=23.5
    if mutation=='shoulder2':o['stations'][2]=65.5
    if mutation=='cone_entry':b['cone_entry_diameter']=30.3
    if mutation=='cone_end':b['cone_end_diameter']=20.2
    if mutation=='cone_depth':b['cone_length']=29
    if mutation=='bore_step':b['step_x']=53
    if mutation=='bore_diameter':b['end_diameter']=14.2
    if mutation=='channel_x':c['x']=43.5
    if mutation=='channel_diameter':c['diameter']=5.2
    if mutation=='slot_x':k['x_start']+=.5;k['x_end']+=.5
    if mutation=='slot_width':k['width']=6.4
    if mutation=='slot_floor':k['floor_z']=14.2
    axis=cq.Vector(1,0,0)
    def cyl(d,a,z):return cq.Solid.makeCylinder(d/2,z-a,cq.Vector(a,0,0),axis)
    xs=o['stations'];s=cyl(o['diameters'][0],xs[0],xs[1])
    for i in [1,2]:s=s.fuse(cyl(o['diameters'][i],xs[i],xs[i+1]))
    s=s.cut(cq.Solid.makeCone(b['cone_entry_diameter']/2,b['cone_end_diameter']/2,b['cone_length'],cq.Vector(),axis))
    s=s.cut(cyl(b['cone_end_diameter'],b['cone_length'],b['step_x'])).cut(cyl(b['end_diameter'],b['step_x'],101))
    s=s.cut(cq.Solid.makeCylinder(c['diameter']/2,25,cq.Vector(c['x'],0,0),cq.Vector(0,0,-1 if mutation=='channel_side' else 1)))
    slot=cq.Workplane('XY').workplane(offset=k['floor_z']).center((k['x_start']+k['x_end'])/2,0).slot2D(k['x_end']-k['x_start'],k['width']).extrude(12).val()
    s=s.cut(slot).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,82,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0101.step')
