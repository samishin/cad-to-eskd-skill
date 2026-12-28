"""Civil educational clipped-corner plate: nested sphere and step + independent conical countersinks."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);o=k['body'];g=k['seat'];hs=k['holes']
    for fld in ('length','width','height','corner_chamfer'):
        if mutation==fld:o[fld]+=.3
    for fld in ('step_d','step_depth','sphere_r','sphere_depth_from_step'):
        if mutation==fld:g[fld]+=.3
    if mutation=='seat_x':g['center_xy'][0]+=.3
    if mutation=='seat_y':g['center_xy'][1]+=.3
    for j,q in enumerate(hs,1):
        for fld in ('through_d','sink_d','included_angle'):
            if mutation==f'h{j}_{fld}':q[fld]+=.5
        if mutation==f'h{j}_x':q['center_xy'][0]+=.3
        if mutation==f'h{j}_y':q['center_xy'][1]+=.3
    if mutation=='swap_holes':
        for fld in ('through_d','sink_d','included_angle'):
            hs[0][fld],hs[2][fld]=hs[2][fld],hs[0][fld]
    x=o['length']/2;y=o['width']/2;h=o['height'];c=o['corner_chamfer']
    poly=[(-x,-y),(x,-y),(x,y-c),(x-c,y),(-x,y)]
    s=cq.Workplane('XY').polyline(poly).close().extrude(h).val()
    a,b=g['center_xy'];z=h-g['step_depth'];r=g['sphere_r'];d=g['sphere_depth_from_step']
    s=s.cut(cq.Solid.makeCylinder(g['step_d']/2,g['step_depth']+1,cq.Vector(a,b,z)))
    if mutation=='sphere_cone':tool=cq.Solid.makeCone(0,math.sqrt(2*r*d-d*d),d,cq.Vector(a,b,z-d))
    else:tool=cq.Solid.makeSphere(r,cq.Vector(a,b,z+r-d),angleDegrees1=-90,angleDegrees2=90)
    s=s.cut(tool)
    for q in hs:
        x,y=q['center_xy'];r=q['through_d']/2;rr=q['sink_d']/2;dep=(rr-r)/math.tan(math.radians(q['included_angle']/2))
        s=s.cut(cq.Solid.makeCylinder(r,h+2,cq.Vector(x,y,-1)))
        if mutation=='h3_cyl_sink' and q['id']=='К3':tool=cq.Solid.makeCylinder(rr,dep,cq.Vector(x,y,h-dep))
        else:tool=cq.Solid.makeCone(r,rr,dep,cq.Vector(x,y,h-dep))
        s=s.cut(tool)
    s=s.clean()
    if mutation=='shift':s=s.translate(cq.Vector(0,0,.2))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,-23,-1,(1,0,0)),cut_projection(s,1,17,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0176.step')
