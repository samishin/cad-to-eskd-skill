"""Civil educational stepped support mandrel, no load or process design."""
from pathlib import Path
import copy,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['stations'];d=r['diameters'];a=r['flat1'];b=r['flat2'];p=r['pocket'];h=r['hole']
    if mutation=='fit1_diameter':d[0]=40.2
    if mutation=='fit2_diameter':d[2]=34.2
    if mutation=='shoulder1':o[1]=31.7
    if mutation=='shoulder2':o[2]=62.5
    if mutation=='flat1_offset':a['start']+=.5;a['end']+=.5
    if mutation=='flat1_floor':a['floor_z']=16.3
    if mutation=='flat2_offset':b['start']+=.5;b['end']+=.5
    if mutation=='flat2_floor':b['floor_y']=-12.7;h['entry_y']=-12.7
    if mutation=='pocket_offset':p['start']+=.5;p['end']+=.5
    if mutation=='pocket_floor':p['floor_y']=-19.3
    if mutation=='pocket_width':p['width_z']=10.4
    if mutation=='hole_x':h['x']=87
    if mutation=='hole_z':h['z']=3
    if mutation=='hole_diameter':h['diameter']=6.2
    if mutation=='hole_depth':h['floor_y']=-4.5
    axis=cq.Vector(1,0,0)
    def cyl(i):return cq.Solid.makeCylinder(d[i]/2,o[i+1]-o[i],cq.Vector(o[i],0,0),axis)
    s=cyl(0).fuse(cyl(1),cyl(2))
    if mutation=='flat1_angle':s=s.cut(cq.Solid.makeBox(a['end']-a['start'],15,60,cq.Vector(a['start'],a['floor_z'],-30)))
    else:s=s.cut(cq.Solid.makeBox(a['end']-a['start'],60,15,cq.Vector(a['start'],-30,a['floor_z'])))
    s=s.cut(cq.Solid.makeBox(b['end']-b['start'],b['floor_y']+30,60,cq.Vector(b['start'],-30,-30)))
    s=s.cut(cq.Solid.makeBox(p['end']-p['start'],p['floor_y']+30,p['width_z'],cq.Vector(p['start'],-30,-p['width_z']/2)))
    s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,h['floor_y']+30,cq.Vector(h['x'],-30,h['z']),cq.Vector(0,1,0))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,16,-1,(0,-1,0)),cut_projection(s,0,86,1,(0,1,0)),cut_projection(s,2,4,1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0104.step')
