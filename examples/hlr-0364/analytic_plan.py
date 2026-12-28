"""Pure Python independent nominal arithmetic and material/void probes.
No CAD import/export, no PDF, no manufacturing or acceptance claim.
"""
import math,json,hashlib,sys
from pathlib import Path
D=Path(__file__).parent
p4=json.loads((D/'0364/requirements.json').read_text());p5=json.loads((D/'0365/requirements.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
add=lambda a,b:tuple(x+y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));mul=lambda a,k:tuple(x*k for x in a);dot=lambda a,b:sum(x*y for x,y in zip(a,b));norm=lambda a:math.sqrt(dot(a,a))
poly=[tuple(x) for x in p4['geometry']['outline_xy']];edges=list(zip(poly,poly[1:]+poly[:1]))
def sdpoly(q):return min(((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0]))/math.dist(a,b) for a,b in edges)
Apoly=sum(a[0]*b[1]-a[1]*b[0] for a,b in edges)/2
assert Apoly==15212
P=[]
for ang in (0,120,240):P.append((36+16*math.cos(math.radians(ang)),45+16*math.sin(math.radians(ang)),3.5))
Q=[(x,y,4.5) for x,y in ((104,45),(132,45),(104,65),(132,65))];C=[(78,45,14)];holes=P+Q+C
min_edge=min(sdpoly((x,y))-r for x,y,r in holes);min_pair=min(math.dist(a[:2],b[:2])-a[2]-b[2] for i,a in enumerate(holes) for b in holes[i+1:]);assert min_edge>0 and min_pair>0
origin=(75,80,18);axis=(.5,0,-math.sqrt(3)/2);normal=(math.sqrt(3)/2,0,.5);side=(0,1,0);r=4.;L=9.
# Full oblique cylinder contained in plan, only clipped by the top-plane.
# Truncation by z=18 gives projected entry ellipse radius r/cos30 in X.
# Closed cylinder floor gives center x+L sin30 and smaller half-span r cos30.
# Entire clipped volume projection lies in this rectangular enclosure.
blindbox=[origin[0]-r/abs(axis[2]),origin[0]+L*axis[0]+r*normal[0],76.,84.]
assert all(sdpoly((x,y))>0 for x in blindbox[:2] for y in blindbox[2:])
for x,y,rad in holes:
    dx=max(blindbox[0]-x,0,x-blindbox[1]);dy=max(blindbox[2]-y,0,y-blindbox[3]);assert math.hypot(dx,dy)>rad
floor=add(origin,mul(axis,L));min_z=floor[2]-r*abs(normal[2]);assert min_z>0 and math.dist(floor,p4['geometry']['blind_B']['bottom_center_xyz'])<1e-12

def in4(q,*,variant=None):
    x,y,z=q
    if not (0<z<18 and sdpoly((x,y))>0):return False
    hh=holes
    if variant=='P_phase30':hh=[(36+16*math.cos(math.radians(t)),45+16*math.sin(math.radians(t)),3.5) for t in (30,150,270)]+Q+C
    elif variant=='Q_shift1':hh=P+[(x+1,y,r) for x,y,r in Q]+C
    if any((x-a)**2+(y-b)**2<rr*rr for a,b,rr in hh):return False
    d=axis if variant!='blind_reverse' else (-.5,0,-math.sqrt(3)/2)
    w=sub(q,origin);t=dot(w,d);rad=norm(sub(w,mul(d,t)))
    depth=L if variant!='blind_depth' else L+1
    return not (-6<t<depth and rad<r)
probes4=[]
def witness4(name,p,expected):
    actual=in4(p);assert actual==expected,(name,p,actual,expected);probes4.append({'id':name,'xyz':p,'material':actual})
for i,(x,y,rr) in enumerate(holes):
    for z in (.3,9,17.7):
        witness4(f'h{i}_axis_{z}',(x,y,z),False)
        for k in range(4):
            c=math.cos(k*math.pi/2);s=math.sin(k*math.pi/2)
            witness4(f'h{i}_inner_{z}_{k}',(x+(rr-.2)*c,y+(rr-.2)*s,z),False)
            witness4(f'h{i}_outer_{z}_{k}',(x+(rr+.2)*c,y+(rr+.2)*s,z),True)
for t in (3,6,8.5):
    center=add(origin,mul(axis,t));witness4(f'Baxis{t}',center,False)
    for k in range(8):
        a=k*math.pi/4;v=add(mul(normal,math.cos(a)),mul(side,math.sin(a)))
        witness4(f'Bwall_in_{t}_{k}',add(center,mul(v,r-.2)),False)
        witness4(f'Bwall_out_{t}_{k}',add(center,mul(v,r+.2)),True)
for radius in (0,2,3.8):
    for k in range(8):
        v=add(mul(normal,math.cos(k*math.pi/4)),mul(side,math.sin(k*math.pi/4)))
        for t,mat in ((L-.12,False),(L+.12,True)):witness4(f'Bfloor_{radius}_{k}_{t}',add(add(origin,mul(axis,t)),mul(v,radius)),mat)
for k in range(16):
    a=k*math.pi/8
    for rr,mat in ((r-.2,False),(r+.2,True)):
        q=(origin[0]+rr/abs(axis[2])*math.cos(a),origin[1]+rr*math.sin(a),17.99);witness4(f'Bmouth_{k}_{rr}',q,mat)
checks4={}
for name,variant,q in [('same_volume_P_phase','P_phase30',(52,45,9)),('same_volume_Q_shift','Q_shift1',(104-4.3,45,9)),('same_volume_blind_mirror','blind_reverse',add(origin,mul(axis,8))),('deeper_blind','blind_depth',add(origin,mul(axis,9.5)))]:
    a,b=in4(q),in4(q,variant=variant);assert a!=b,(name,q,a,b);checks4[name]={'xyz':q,'nominal_material':a,'mutation_material':b,'equal_volume_by_analytic_shape':not name.startswith('deeper')}
V4=Apoly*18-18*math.pi*sum(r0*r0 for x,y,r0 in holes)-math.pi*r*r*L
SsectionA=(160-7-28-2*9)*18;SsectionB=150*18-2*r*L
assert SsectionA==1926 and SsectionB==2628

# 0365 independent rectangular and capsule arithmetic, no mesh/CAD.
def rect(q,l,h):return all(a<x<b for x,a,b in zip(q,l,h))
def capsule(q,x0,x1,y0,r):
    x,y=q;u=min(x1,max(x0,x));return (x-u)**2+(y-y0)**2<r*r
H5=((12,12),(128,12),(12,58),(128,58))
def base(q):
    x,y,z=q
    return rect(q,(0,0,0),(140,70,8)) and not capsule((x,y),30,105,25,5) and not rect((x,y),(42,46),(120,52)) and not any((x-a)**2+(y-b)**2<9 for a,b in H5)
def bracket_local(q):
    x,y,z=q
    return rect(q,(-8,-10,0),(30,30,5)) or rect(q,(-8,25,5),(30,30,17)) or (-6<z<0 and capsule((x,y),0,18,0,4)) or rect(q,(12,22,-6),(22,26,0))
def bracket(q,anchor):return bracket_local(sub(q,anchor))
A5=75*10+math.pi*25;B5=78*6;Aholes=4*math.pi*9;Vbase=(140*70-A5-B5-Aholes)*8
Vbr=38*40*5+38*5*12+(18*8+16*math.pi)*6+10*4*6
states={}
for code,x in [('A',40),('B',75)]:
    a=(x,25,8);state=p5['assembly_states'][code];assert state['occurrences'][1]['translation_xyz']==list(a)
    # Complete inclusion by exact footprint: capsule segment shorter and within
    # base centerline with smaller radius; rectangular tongue strict interior.
    assert 30<=x<x+18<=105 and 4<5 and 42<x+12<x+22<120 and 46<25+22<25+26<52
    assert 0<8-6<8
    # Foot occupies z>=8, base z<=8. Below contact both tongues are strictly
    # contained in independent voids, so no volumetric intersection.
    assert x-8>=30 and x+30<=105 and 15<20<30<55
    # No mounting bores intersect the foot; contact area is rectangular foot
    # minus exactly two slot intersections. Capsule region fully straight here.
    xmin,xmax=x-8,x+30;contact=38*40-38*10-(min(xmax,120)-max(xmin,42))*6
    assert contact==state['nominal_contact_area_mm2']
    out=[]
    def w(name,q,e1,e2):
        res=(base(q),bracket(q,a));assert res==(e1,e2),(code,name,q,res,e1,e2);out.append({'id':name,'xyz':q,'base_material':res[0],'bracket_material':res[1]})
    for z in (2.2,5,7.8):
        for xx in (x,x+9,x+18):
            for yy in (25-3.8,25,25+3.8):w('T1', (xx,yy,z),False,True)
            for yy in (25-4.5,25+4.5):w('S1_clear_void',(xx,yy,z),False,False)
            for yy in (25-5.3,25+5.3):w('S1_wall',(xx,yy,z),True,False)
        for xx in (x+12.2,x+17,x+21.8):
            for yy in (47.2,49,50.8):w('T2',(xx,yy,z),False,True)
            for yy in (46.4,51.6):w('S2_clear_void',(xx,yy,z),False,False)
            for yy in (45.7,52.3):w('S2_wall',(xx,yy,z),True,False)
    # Real material on opposite sides of same planar contact witness; no part
    # volume at the other side. Void locations over the slots checked above.
    for xx in (x,x+15,x+28):
        for yy in (16,33,40,53):
            w('base_below_contact',(xx,yy,7.99),True,False);w('bracket_above_contact',(xx,yy,8.01),False,True)
    for xx in (x,x+25):
        w('upright',(xx,52,15),False,True);w('outside_upright',(xx,48,15),False,False)
    states[code]={'anchor_xyz':a,'contact_area_mm2':contact,'volume_overlap_mm3':0,'nominal_global_bbox_xyz':[[0,0,0],[140,70,25]],'section_x_mm':x+18,'section_material_area_mm2':{'P1':(70-10-6)*8,'P2':40*5+5*12+8*6+4*6},'probes':out}
checks5={}
for name,anchor,q in [('out_of_slot_left',(24,25,8),(24,25,5)),('out_of_slot_right',(110,25,8),(114,25,5)),('side_wrong',(40,28,8),(49,31.5,5)),('vertical_wrong',(40,25,7),(45,33,7.5))]:
    assert base(q) and bracket(q,anchor),(name,q);checks5[name]={'anchor':anchor,'collision_witness_xyz':q}
# Distinct source states have same shape and volumes, but not same placement.
a,b=(40,25,8),(75,25,8);q=(49,25,5);assert bracket(q,a) and not bracket(q,b);checks5['state_address_swap']={'witness_xyz':q,'A_material':True,'B_material':False,'equal_definition_volume':True,'exact_occurrence_transforms_differ':True}
assert p5['BOM']['rows']==[{'position':1,'definition':'P1','quantity':1},{'position':2,'definition':'P2','quantity':1}]
report={'scope':'pure analytic source witness; no CAD/PDF, no actual XCAF or manufacturing release','0364':{'raw_sha256':sha(D/'0364/requirements.json'),'outline_area_mm2':Apoly,'through_holes_count':len(holes),'through_areas_mm2':math.pi*sum(z*z for x,y,z in holes),'inclined_void_volume_mm3':math.pi*r*r*L,'nominal_solid_volume_mm3':V4,'min_outline_clearance_to_through_holes_mm':min_edge,'min_through_hole_pair_clearance_mm':min_pair,'blind_projected_box_xy':blindbox,'blind_floor_center_xyz':floor,'min_nominal_z_wall_below_floor_mm':min_z,'mouth_ellipse_semiaxes_mm':[r/abs(axis[2]),r],'cut_areas_mm2':{'A-A':SsectionA,'B-B':SsectionB},'probes':probes4,'analytic_mutation_witnesses':checks4},'0365':{'raw_sha256':sha(D/'0365/requirements.json'),'part_volumes_mm3':{'P1':Vbase,'P2':Vbr},'assembly_total_volume_mm3':Vbase+Vbr,'states':states,'analytic_mutation_witnesses':checks5,'expected_occurrences_per_state':2,'expected_definitions_per_state':2,'expected_bom_qty_per_state':[1,1]},'counts_toward_target':False,'manufacturing_release_allowed':False}
print(json.dumps(report,ensure_ascii=False,indent=2))
