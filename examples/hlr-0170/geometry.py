"""Civil educational annular flange nut; genuine face torus and two unequal same-end external slots."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);f=k['flange'];c=k['crown'];t=k['thread'];g=k['face_groove'];a,b=k['slots'];L=k['length']
    if mutation=='length':L+=.3
    if mutation=='flange_d':f['diameter']+=.3
    if mutation=='flange_l':f['length']+=.3
    if mutation=='crown_d':c['diameter']+=.3
    if mutation=='bore':t['symbolic_minor_d']+=.3
    if mutation=='chamfer':t['entry_chamfer']+=.3
    if mutation=='torus_R':g['major_radius']+=.3
    if mutation=='torus_r':g['minor_radius']+=.3
    if mutation=='torus_x':g['center_x']+=.3
    for name,obj in [('a',a),('b',b)]:
        for field in ('axial_depth','radial_floor','width'):
            if mutation==name+'_'+field:obj[field]+=.3
    if mutation=='swap_slots':
        for q in ('axial_depth','radial_floor','width'):a[q],b[q]=b[q],a[q]
    axis=cq.Vector(1,0,0);r=t['symbolic_minor_d']/2;ch=t['entry_chamfer']
    s=cq.Solid.makeCylinder(f['diameter']/2,f['length'],cq.Vector(0,0,0),axis).fuse(cq.Solid.makeCylinder(c['diameter']/2,L-f['length'],cq.Vector(f['length'],0,0),axis)).clean()
    s=s.cut(cq.Solid.makeCylinder(r,L+2,cq.Vector(-1,0,0),axis))
    s=s.cut(cq.Solid.makeCone(r,r+ch,ch,cq.Vector(L-ch,0,0),axis))
    s=s.cut(cq.Solid.makeTorus(g['major_radius'],g['minor_radius'],cq.Vector(g['center_x'],0,0),axis))
    sl1=cq.Solid.makeBox(a['axial_depth']+1,36,a['width'],cq.Vector(L-a['axial_depth'],a['radial_floor'],-a['width']/2))
    sl2=cq.Solid.makeBox(b['axial_depth']+1,b['width'],36,cq.Vector(L-b['axial_depth'],-b['width']/2,-b['radial_floor']-36))
    if mutation=='reverse_a':sl1=sl1.mirror('XZ')
    if mutation=='reverse_b':sl2=sl2.mirror('XY')
    s=s.cut(sl1).cut(sl2).clean()
    if mutation=='shift':s=s.translate(cq.Vector(0,.3,0))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0)),cut_projection(s,0,25,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0170.step')
