"""Civil educational three-occurrence insert-holder assembly, nominal contact only."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=ROOT.parents[1]/'scripts';sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_HOLDER','P2_INSERT','P3_SCREW'];V=cq.Vector
def make_model(path,m=None):
    r=copy.deepcopy(R);h=r['holder'];i=r['insert'];s=r['screw'];p=h['blind_hole']
    if m=='holder_length':h['size'][0]+=.5
    if m=='pocket_floor':h['pocket_floor_z']+=.3
    if m=='blind_depth':p['depth']+=.5
    if m=='blind_diameter':p['diameter']+=.2
    if m=='blind_x':p['x']+=.5
    if m=='blind_y':p['y']+=.5
    outline=i['outline_xy']
    if m=='pocket_shape':outline=[(x+(0.5 if k==0 else 0),y) for k,(x,y) in enumerate(outline)]
    holder=cq.Solid.makeBox(*h['size'])
    pocket=cq.Workplane('XY').workplane(offset=h['pocket_floor_z']).polyline(outline).close().extrude(h['size'][2]-h['pocket_floor_z']+1).val()
    holder=holder.cut(pocket).cut(cq.Solid.makeCylinder(p['diameter']/2,p['depth']+1,V(p['x'],p['y'],h['pocket_floor_z']-p['depth']))).clean()
    outline=i['outline_xy']
    if m=='insert_corner':outline=[(x+(0.5 if k==2 else 0),y) for k,(x,y) in enumerate(outline)]
    if m=='insert_thickness':i['thickness']+=.3
    if m=='insert_bore':i['through_diameter']+=.2
    if m=='insert_cb':i['cb_diameter']+=.2
    if m=='insert_cb_depth':i['cb_depth']+=.3
    # Native local coordinates and explicit XCAF occurrence placement, not pretransformed geometry.
    base=(58,5,12);pts=[(x-base[0],y-base[1]) for x,y in outline]
    insert=cq.Workplane('XY').polyline(pts).close().extrude(i['thickness']).val()
    insert=insert.cut(cq.Solid.makeCylinder(i['through_diameter']/2,i['thickness']+2,V(11,5,-1)))
    insert=insert.cut(cq.Solid.makeCylinder(i['cb_diameter']/2,i['cb_depth']+1,V(11,5,i['thickness']-i['cb_depth']))).clean()
    if m=='screw_shank':s['shank_diameter']+=.2
    if m=='screw_head':s['head_diameter']+=.2
    if m=='screw_length':s['shank_length']+=.4
    if m=='screw_slot':s['slot_width']+=.4
    screw=cq.Solid.makeCylinder(s['shank_diameter']/2,s['shank_length']).fuse(cq.Solid.makeCylinder(s['head_diameter']/2,s['head_height'],V(0,0,s['shank_length'])))
    screw=screw.cut(cq.Solid.makeBox(12,s['slot_width'],s['slot_depth']+1,V(-6,-s['slot_width']/2,s['shank_length']+s['head_height']-s['slot_depth']))).clean()
    insloc=cq.Location(V(58+(.4 if m=='insert_x' else 0),5+(.4 if m=='insert_y' else 0),12+(.4 if m=='insert_gap' else 0)))
    if m=='insert_rotated':insloc=cq.Location(V(58,5,12),V(0,0,1),2)
    screwloc=cq.Location(V(69+(.3 if m=='screw_x' else 0),10+(.3 if m=='screw_y' else 0),6+(.4 if m=='screw_gap' else 0)))
    if m=='screw_rotated':screwloc=cq.Location(V(69,10,6),V(0,0,1),90)
    a=cq.Assembly(name='SPURV_0135')
    for j,(n,sh,loc) in enumerate(zip(NAMES,[holder,insert,screw],[cq.Location(),insloc,screwloc])):
        if m=='screw_missing' and j==2:continue
        if m=='names_swap' and j in (1,2):n=NAMES[3-j]
        if m=='wrong_definition' and j==2:sh=insert
        a.add(sh,name=n,loc=loc)
    if m=='extra_insert':a.add(insert,loc=cq.Location(V(58,25,12)),name='P2_INSERT_OTHER')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected tree';d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,obs,xdir,uncut=()):
    normal=tuple(obs if k==axis else 0 for k in range(3));remain=[];sec={}
    for n,sh in d.items():
        ss=sh.Solids()[0];b=ss.BoundingBox();lo=(b.xmin,b.ymin,b.zmin)[axis];hi=(b.xmax,b.ymax,b.zmax)[axis]
        if lo<coord<hi:
            if n in uncut:remain.append(ss);continue
            sec[n]=cut_projection(ss,axis,coord,obs,xdir)
            v=[-10,-10,-10];ext=[120,80,60]
            if obs==-1:v[axis]=coord;ext[axis]=120
            else:ext[axis]=coord-v[axis]
            rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
        elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound();aa,sa=full_cut(d,1,10,-1,(1,0,0),uncut=(NAMES[2],));bb,sb=full_cut(d,0,69,1,(0,1,0),uncut=(NAMES[2],))
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0135.step')
