"""One-axis shoulder screw with true blind hexagon, tapered mouth and nominal thread envelope."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def hex_points(x,af,yc=0,zc=0,angle=0):
    rad=af/math.sqrt(3)
    return [cq.Vector(x,yc+rad*math.cos(math.radians(angle+60*k)),zc+rad*math.sin(math.radians(angle+60*k))) for k in range(6)]
def hex_wire(x,af,yc=0,zc=0,angle=0):
    return cq.Wire.makePolygon(hex_points(x,af,yc,zc,angle),close=True)
def hex_frustum(length,af,yc,zc):
    a=hex_points(0,af+2*length,yc,zc);b=hex_points(length,af,yc,zc)
    face=lambda pts:cq.Face.makeFromWires(cq.Wire.makePolygon(pts,close=True))
    sides=[face([a[k],a[(k+1)%6],b[(k+1)%6],b[k]]) for k in range(6)]
    shell=cq.Shell.makeShell([face(a[::-1]),face(b)]+sides)
    solid=cq.Solid.makeSolid(shell)
    assert solid.isValid() and solid.Volume()>0
    return solid
def make_model(path,mutation=None):
    r=copy.deepcopy(R);h=r['head'];sock=r['socket'];s=r['shoulder'];g=r['groove'];t=r['thread']
    if mutation=='socket_depth':sock['depth']+=.5
    if mutation=='socket_af':sock['across_flats']+=.4
    if mutation=='socket_offset':sock['yc']=.3
    if mutation=='socket_bevel':sock['mouth_chamfer']+=.2
    if mutation=='shoulder_dia':s['diameter']+=.2
    if mutation=='groove_dia':g['diameter']+=.2
    if mutation=='thread_major':t['major_diameter']+=.3
    if mutation=='thread_extent':t['full_extent']+=.5
    if mutation=='end_chamfer':t['end_chamfer']+=.2
    dx=cq.Vector(1,0,0);H=h['length'];L=H+s['length'];T=L+g['width'];E=T+t['full_extent'];F=t['end_chamfer'];k=h['outer_chamfer']
    V=lambda x:cq.Vector(x,0,0)
    solid=cq.Solid.makeCone(h['diameter']/2-k,h['diameter']/2,k,V(0),dx)
    solid=solid.fuse(cq.Solid.makeCylinder(h['diameter']/2,H-k,V(k),dx))
    solid=solid.fuse(cq.Solid.makeCylinder(s['diameter']/2,s['length'],V(H),dx))
    solid=solid.fuse(cq.Solid.makeCylinder(g['diameter']/2,g['width'],V(L),dx))
    solid=solid.fuse(cq.Solid.makeCylinder(t['major_diameter']/2,t['full_extent'],V(T),dx))
    solid=solid.fuse(cq.Solid.makeCone(t['major_diameter']/2,t['major_diameter']/2-F,F,V(E),dx))
    af=sock['across_flats'];depth=sock['depth'];mouth=sock['mouth_chamfer'];yc=sock.get('yc',0);zc=0
    bore=cq.Solid.extrudeLinear(hex_wire(-1,af,yc,zc),[],cq.Vector(depth+1,0,0))
    cone=hex_frustum(mouth,af,yc,zc)
    solid=solid.cut(bore.fuse(cone)).clean()
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0082.step')
