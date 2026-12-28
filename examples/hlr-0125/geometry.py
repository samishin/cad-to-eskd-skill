"""Civil educational welded bracket, three genuinely separate STEP occurrences; no weld bead."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_BASE','P2_UPRIGHT','P3_RIB'];V=cq.Vector
def make_model(path,m=None):
    base=cq.Solid.makeBox(90+(.5 if m=='base_length' else 0),64,6+(.4 if m=='base_thickness' else 0))
    for i,(x,y) in enumerate(R['base']['holes']):
        if m=='base_hole_missing' and i==3:continue
        if m=='base_hole_shift' and i==0:x+=.4
        base=base.cut(cq.Solid.makeCylinder(4+(.2 if m=='base_hole_dia' and i==0 else 0),9,V(x,y,-1)))
    upright=cq.Solid.makeBox(60+(.4 if m=='upright_width' else 0),6+(.4 if m=='upright_thickness' else 0),44+(.4 if m=='upright_height' else 0),V(15,20+(.4 if m=='upright_y' else 0),6+(.4 if m=='upright_gap' else 0)))
    for i,(x,z) in enumerate(R['upright']['holes']):
        if m=='upright_hole_shift' and i==1:z+=.5
        if m=='upright_hole_missing' and i==1:continue
        upright=upright.cut(cq.Solid.makeCylinder(5+(.2 if m=='upright_hole_dia' and i==1 else 0),10,V(x,18,z),V(0,1,0)))
    rib=cq.Workplane('YZ').workplane(offset=44+(.4 if m=='rib_offset' else 0)).polyline([(26,6),(52+(.4 if m=='rib_foot' else 0),6),(26,36+(.4 if m=='rib_height' else 0))]).close().extrude(6+(.4 if m=='rib_thickness' else 0)).val()
    a=cq.Assembly(name='SPURV_0125')
    for n,sh in zip(NAMES,(base,upright,rib)):
        if m=='rib_missing' and n==NAMES[2]:continue
        nm=NAMES[2] if m=='names_swap' and n==NAMES[1] else NAMES[1] if m=='names_swap' and n==NAMES[2] else n
        a.add(sh.clean(),name=nm)
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected tree';d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,obs,xdir):
    normal=tuple(obs if k==axis else 0 for k in range(3));remain=[];sec={}
    for n,sh in d.items():
        ss=sh.Solids()[0];b=ss.BoundingBox();lo=(b.xmin,b.ymin,b.zmin)[axis];hi=(b.xmax,b.ymax,b.zmax)[axis]
        if lo<coord<hi:
            sec[n]=cut_projection(ss,axis,coord,obs,xdir)
            v=[-10,-10,-10];ext=[120,100,80]
            if obs==-1:v[axis]=coord;ext[axis]=120
            else:ext[axis]=coord-v[axis]
            rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
        elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound();aa,sa=full_cut(d,0,47,1,(0,1,0));bb,sb=full_cut(d,1,39,-1,(1,0,0))
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0125.step')
