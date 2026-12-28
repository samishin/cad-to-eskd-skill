"""Authored civilian fixture pin with indexing flats, retaining groove and transverse hole."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);h=r['head'];n=r['neck'];s=r['seat'];g=r['groove'];b=r['cross_hole']
    if mutation=='flats_width':h['flats_across']+=.4
    if mutation=='flats_rotate':h['rot']=5
    if mutation=='neck_diameter':n['diameter']+=.3
    if mutation=='shoulder_shift':n['shoulder_x']+=.5;s['start_x']+=.5
    if mutation=='groove_shift':g['start_x']+=.5;g['end_x']+=.5
    if mutation=='groove_diameter':g['diameter']+=.3
    if mutation=='hole_shift':b['center_x']-=.5
    if mutation=='hole_offset':b['center_z']+=.3
    if mutation=='hole_rotate':b['rot']=10
    if mutation=='tip_chamfer':s['tip_chamfer']+=.2
    X=cq.Vector(1,0,0)
    def cyl(rad,x0,x1):return cq.Solid.makeCylinder(rad,x1-x0,cq.Vector(x0,0,0),X)
    def cone(rad1,rad2,x0,x1):return cq.Solid.makeCone(rad1,rad2,x1-x0,cq.Vector(x0,0,0),X)
    head=cyl(h['diameter']/2,0,h['length'])
    w=h['flats_across']/2
    strip=cq.Solid.makeBox(h['length']+2,2*w,50,cq.Vector(-1,-w,-25))
    if h.get('rot'):strip=strip.rotate((0,0,0),(1,0,0),h['rot'])
    head=head.intersect(strip)
    rn=n['diameter']/2;rs=s['diameter']/2;rg=g['diameter']/2;ch=n['chamfer'];ct=s['tip_chamfer']
    a=head.fuse(cyl(rn,h['length'],n['shoulder_x']-ch)).fuse(cone(rn,rn-ch,n['shoulder_x']-ch,n['shoulder_x']))
    a=a.fuse(cyl(rs,s['start_x'],g['start_x'])).fuse(cyl(rg,g['start_x'],g['end_x'])).fuse(cyl(rs,g['end_x'],s['end_x']-ct)).fuse(cone(rs,rs-ct,s['end_x']-ct,s['end_x']))
    th=math.radians(b.get('rot',0));dr=cq.Vector(0,math.cos(th),math.sin(th));base=cq.Vector(b['center_x'],0,b['center_z'])-20*dr
    a=a.cut(cq.Solid.makeCylinder(b['diameter']/2,40,base,dr)).clean()
    assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0079.step')
