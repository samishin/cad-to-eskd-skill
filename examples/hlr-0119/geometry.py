"""Civil educational finished cover, no casting process or load design."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def rib(r):
    # Hidden start entirely inside central boss; the visible geometry is defined
    # by end station, width, end height and slope, intersecting the boss.
    ang=r['angle_deg'];w=r['width'];x0=12;x1=r['end_r'];z1=r['end_z'];slope=r['rise_run'][0]/r['rise_run'][1];z0=z1+(x1-x0)*slope
    wire=cq.Wire.makePolygon([cq.Vector(x,-w/2,z) for x,z in [(x0,12),(x1,12),(x1,z1),(x0,z0),(x0,12)]])
    return cq.Solid.extrudeLinear(wire,[],cq.Vector(0,w,0)).rotate((0,0,0),(0,0,1),ang)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['base'];b=r['boss'];h=r['bore'];l=r['lug'];rr=r['ribs'];holes=r['holes']
    if mutation=='base_diameter':o['diameter']+=.4
    if mutation=='base_height':o['height']+=.3
    if mutation=='boss_diameter':b['diameter']+=.3
    if mutation=='boss_height':b['height_total']+=.3
    if mutation=='bore_diameter':h['diameter']+=.3
    if mutation=='cb_depth':h['depth']+=.3
    if mutation=='cb_diameter':h['counterbore']+=.3
    if mutation=='lug_x':l['end_x']+=.5
    if mutation=='lug_z':l['center_z']+=.5
    if mutation=='lug_diameter':l['diameter']+=.3
    if mutation=='lug_depth':l['blind_depth']+=.5
    if mutation=='lug_hole_d':l['blind_diameter']+=.2
    if mutation=='rib1_angle':rr[0]['angle_deg']+=2
    if mutation=='rib2_angle':rr[1]['angle_deg']+=2
    if mutation=='rib1_width':rr[0]['width']+=.4
    if mutation=='rib2_width':rr[1]['width']+=.4
    if mutation=='rib1_end':rr[0]['end_r']+=.5
    if mutation=='rib2_end':rr[1]['end_r']+=.5
    if mutation=='rib1_slope':rr[0]['rise_run']=[3,8]
    if mutation=='rib2_height':rr[1]['end_z']+=.4
    if mutation=='hole1_x':holes[0]['x']+=.5
    if mutation=='hole2_y':holes[1]['y']+=.5
    if mutation=='hole2_d':holes[1]['diameter']+=.2
    s=cq.Solid.makeCylinder(o['diameter']/2,o['height'])
    boss=cq.Solid.makeCylinder(b['diameter']/2,b['height_total']-o['height'],cq.Vector(0,0,o['height']))
    lug=cq.Solid.makeCylinder(l['diameter']/2,l['end_x']-42,cq.Vector(42,0,l['center_z']),cq.Vector(1,0,0))
    s=s.fuse(boss,lug,*[rib(q) for q in rr])
    s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,b['height_total']+2,cq.Vector(0,0,-1))).cut(cq.Solid.makeCylinder(h['counterbore']/2,h['depth']+1,cq.Vector(0,0,-1)))
    s=s.cut(cq.Solid.makeCylinder(l['blind_diameter']/2,l['blind_depth']+1,cq.Vector(l['end_x']+1,0,l['center_z']),cq.Vector(-1,0,0)))
    for q in holes:s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,o['height']+2,cq.Vector(q['x'],q['y'],-1)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    v=[hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))]
    # Rotate actual solid into the declared local frames, then cut the actual BRep.
    sb=s.rotate((0,0,0),(0,0,1),-30)
    b=cut_projection(sb,1,0,-1,(1,0,0))
    sc=s.rotate((0,0,0),(0,0,1),-145)
    c=cut_projection(sc,0,32,1,(0,1,0))
    # True rib-only material outside base and boss, projected on B longitudinal plane.
    rp=rib(R['ribs'][0]).rotate((0,0,0),(0,0,1),-30)
    boss=cq.Solid.makeCylinder(19,28)
    rr=rp.cut(boss).clean();m=cut_projection(rr,1,0,-1,(1,0,0))
    b['rib_mask']=m['section']
    return v+[b,c]
if __name__=='__main__':make_model(ROOT/'SPURV-0119.step')
