"""One offset dogleg lever for civil indicator stand, orthogonal stepped eyes."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def cyl(r,h,base,axis=(0,0,1)):return cq.Solid.makeCylinder(r,h,V(*base),V(*axis))
def cone(r1,r2,h,base,axis=(0,0,1)):return cq.Solid.makeCone(r1,r2,h,V(*base),V(*axis))
def model(path,mutation=None):
    r=18+(.5 if mutation=='low_radius' else 0);h=14+(mutation=='base_h')
    xy=[(0,-r),(24+(mutation=='p1_x'),-r),(44,-8+(mutation=='p2_y')),(66,-6+(mutation=='offset_y')),(94,-6+(mutation=='offset_y')),(94,18+(mutation=='offset_y')),(66,18+(mutation=='offset_y')),(44,12+(mutation=='p7_y')),(24+(mutation=='p8_x'),r),(0,r)]
    w=cq.Workplane('XY').moveTo(*xy[0])
    for q in xy[1:]:w=w.lineTo(*q)
    base=w.threePointArc((-r,0),xy[0]).close().extrude(h).val()
    z=28+(mutation=='high_center_z');ry=14+.5*(mutation=='high_radius');cx=80+(mutation=='high_center_x')
    sy=18+(mutation=='offset_y');width=24+(mutation=='high_width')
    w=cq.Workplane('XZ',origin=(0,sy,0)).moveTo(66,h).lineTo(94,h).lineTo(cx+ry,z).threePointArc((cx,z+ry),(cx-ry,z)).close()
    high=w.extrude(width).val();s=base.fuse(high).clean()
    lx=1 if mutation=='low_shift' else 0;ly=0;lr=8+.5*(mutation=='low_d');lcb=12+.5*(mutation=='low_cb_d');lch=1+.5*(mutation=='low_chamfer')
    ldepth=4+(mutation=='low_cb_depth')
    s=s.cut(cyl(lr,h+2,(lx,ly,-1))).cut(cyl(lcb,ldepth+1,(lx,ly,h-ldepth)))
    s=s.cut(cone(lr+lch,lr,lch,(lx,ly,0)))
    hr=8+.5*(mutation=='high_d');hcb=11+.5*(mutation=='high_cb_d');hc=1+.5*(mutation=='high_chamfer');hd=5+(mutation=='high_cb_depth')
    hy=sy-width;hx=cx+(mutation=='high_bore_shift');hz=z+(mutation=='high_bore_z')
    s=s.cut(cyl(hr,width+2,(hx,hy-1,hz),(0,1,0)))
    if mutation=='wrong_cb_end':s=s.cut(cyl(hcb,hd,(hx,hy,hz),(0,1,0)))
    else:s=s.cut(cyl(hcb,hd+1,(hx,sy-hd,hz),(0,1,0)))
    s=s.cut(cone(hr+hc,hr,hc,(hx,hy,hz),(0,1,0))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,80,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0220.step')
