"""Educational measuring fixture spindle, polygon socket opening into a round passage."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['outside']; h=r['socket']; b=r['bore'];f=r['flat']
    if mutation=='diameter1':o['diameters'][0]=48.2
    if mutation=='diameter2':o['diameters'][1]=40.2
    if mutation=='diameter3':o['diameters'][2]=34.2
    if mutation=='shoulder1':o['stations'][1]=28.5
    if mutation=='shoulder2':o['stations'][2]=66.5
    if mutation=='socket_size':h['across_flats']=24.3
    if mutation=='socket_depth':h['depth']=22.5
    if mutation=='socket_phase':h['phase_deg']=15
    if mutation=='socket_center':cy=.3
    else:cy=0
    if mutation=='channel_size':b['channel_diameter']=12.3
    if mutation=='counterbore_size':b['counterbore_diameter']=20.3
    if mutation=='counterbore_depth':b['counterbore_depth']=30.5
    if mutation=='flat_start':f['start']=78.5
    if mutation=='flat_floor':f['floor_z']=14.5
    axis=cq.Vector(1,0,0)
    def cyl(d,a,z):return cq.Solid.makeCylinder(d/2,z-a,cq.Vector(a,0,0),axis)
    xs=o['stations'];s=cyl(o['diameters'][0],xs[0],xs[1])
    for i in [1,2]:s=s.fuse(cyl(o['diameters'][i],xs[i],xs[i+1]))
    a=h['across_flats']/math.sqrt(3);ph=math.radians(h['phase_deg'])
    pp=[(cy+a*math.cos(ph+i*math.pi/3),a*math.sin(ph+i*math.pi/3)) for i in range(6)]
    s=s.cut(cq.Workplane('YZ').polyline(pp).close().extrude(h['depth']).val())
    s=s.cut(cyl(b['channel_diameter'],h['depth']+(1 if mutation=='gap' else -.1),101))
    s=s.cut(cyl(b['counterbore_diameter'],100-b['counterbore_depth'],101))
    if mutation=='flat_side':box=cq.Solid.makeBox(30,50,10,cq.Vector(f['start'],-25,-f['floor_z']-10))
    else:box=cq.Solid.makeBox(30,50,10,cq.Vector(f['start'],-25,f['floor_z']))
    s=s.cut(box).clean()
    if mutation=='shift':s=s.translate(cq.Vector(0,0,.2))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,12,1,(0,1,0)),cut_projection(s,0,85,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0138.step')
