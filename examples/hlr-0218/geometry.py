"""Stepped civil inspection rail; independent perpendicular V/U cuts."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(r,h,base,axis=(0,0,1)):return cq.Solid.makeCylinder(r,h,V(*base),V(*axis))
def model(path,mutation=None):
    L=120+(mutation=='length');W=72+(mutation=='width');H=32+(mutation=='high');low=24+(mutation=='low');st=32+(mutation=='step')
    s=box(0,L,0,W,0,low).fuse(box(0,L,0,st,low,H)).clean()
    vc=16+(mutation=='v_center');dep=10+(mutation=='v_depth');angle=90+2*(mutation=='v_angle');w=dep*math.tan(math.radians(angle/2))
    # polygon in YZ, extruded along X through both ends; exact oblique planes.
    p=cq.Workplane('YZ',origin=(-1,0,0)).polyline([(vc-w,H),(vc,H-dep),(vc+w,H),(vc+w,H+2),(vc-w,H+2)]).close().extrude(L+2).val()
    s=s.cut(p)
    uc=82+(mutation=='u_center');rr=7+(.5 if mutation=='u_radius' else 0);uz=1 if mutation=='u_shift_z' else 0
    s=s.cut(cyl(rr,W+2,(uc,-1,uz),(0,1,0)))
    kc=54+(mutation=='key_y');kx=90+(mutation=='key_x');kr=5+(.5 if mutation=='key_width' else 0);kz=low-5-(mutation=='key_depth')
    p=box(kx,L+1,kc-kr,kc+kr,kz,low+1)
    if mutation!='key_square':p=p.fuse(cyl(kr,low+1-kz,(kx,kc,kz))).clean()
    else:p=p.fuse(box(kx-kr,kx,kc-kr,kc+kr,kz,low+1))
    s=s.cut(p)
    by=54+(mutation=='bore_y');bz=12+(mutation=='bore_z');br=6+(.5 if mutation=='bore_d' else 0);bl=28+(mutation=='bore_depth');aa=118+2*(mutation=='tip_angle')
    p=cyl(br,bl+1,(-1,by,bz),(1,0,0))
    if mutation!='flat_tip':p=p.fuse(cq.Solid.makeCone(br,0,br/math.tan(math.radians(aa/2)),V(bl,by,bz),V(1,0,0)))
    s=s.cut(p).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,54,-1,(1,0,0)),cut_projection(s,0,82,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0218.step')
