"""Civil fixture adjustment screw. Cylindrical nominal thread (no helix)."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t,g,h,j,p=[r[k] for k in ('thread','groove','hex','journal','pin_end')]
    if mutation=='thread_major':t['major']+=.3
    if mutation=='thread_extent':t['nominal_extent']+=.4
    if mutation=='thread_chamfer':t['entry_chamfer']+=.3
    if mutation=='groove_diameter':g['diameter']+=.3
    if mutation=='groove_width':g['width']+=.3
    if mutation=='groove_radius':g['root_radius']+=.1
    if mutation=='hex_flats':h['across_flats']+=.3
    if mutation=='hex_length':h['length']+=.4
    if mutation=='hex_phase':h['phase']+=15
    if mutation=='journal_diameter':j['diameter']+=.3
    if mutation=='journal_length':j['length']+=.4
    if mutation=='pin_end_diameter':p['diameter']+=.4
    if mutation=='total_length':p['total_length']+=.4
    if mutation=='pin_chamfer':p['chamfer']+=.3
    if mutation=='pin_hole_diameter':p['hole_diameter']+=.3
    if mutation=='pin_hole_position':p['hole_offset_from_end']+=.4
    z0=t['nominal_extent'];z1=z0+g['width'];z2=z1+h['length'];z3=z2+j['length'];L=p['total_length'];r0=t['major']/2;rg=g['diameter']/2;rj=j['diameter']/2;rp=p['diameter']/2;c0=t['entry_chamfer'];c1=p['chamfer']
    a=cq.Solid.makeCone(r0-c0,r0,c0).fuse(cq.Solid.makeCylinder(r0,z0-c0,cq.Vector(0,0,c0)))
    a=a.fuse(cq.Solid.makeCylinder(rg,z1-z0,cq.Vector(0,0,z0)))
    rv=h['across_flats']/math.sqrt(3);pts=[(rv*math.cos(math.radians(h['phase']+60*k)),rv*math.sin(math.radians(h['phase']+60*k))) for k in range(6)]
    hx=cq.Workplane('XY').polyline(pts).close().extrude(h['length']).val().translate(cq.Vector(0,0,z1))
    a=a.fuse(hx,cq.Solid.makeCylinder(rj,z3-z2,cq.Vector(0,0,z2)),cq.Solid.makeCylinder(rp,L-z3-c1,cq.Vector(0,0,z3)),cq.Solid.makeCone(rp,rp-c1,c1,cq.Vector(0,0,L-c1))).clean().Solids()[0]
    edges=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-rg)<1e-5 and (abs(e.Center().z-z0)<1e-5 or abs(e.Center().z-z1)<1e-5)]
    assert len(edges)==2
    a=a.fillet(g['root_radius'],edges).clean()
    z=L-p['hole_offset_from_end'];rr=p['hole_diameter']/2
    v=cq.Vector(0,1,0) if mutation!='pin_hole_axis' else cq.Vector(1,0,0)
    base=cq.Vector(0,-20,z) if mutation!='pin_hole_axis' else cq.Vector(-20,0,z)
    if mutation=='pin_hole_offset':base=cq.Vector(.4,-20,z)
    if mutation=='pin_hole_blind':a=a.cut(cq.Solid.makeCylinder(rr,25,base,v))
    else:a=a.cut(cq.Solid.makeCylinder(rr,40,base,v))
    a=a.clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,-1),(1,0,0));a=cut_projection(s,2,77,1,(1,0,0))
    return f,t,a
if __name__=='__main__':make_model(ROOT/'SPURV-0103.step')
