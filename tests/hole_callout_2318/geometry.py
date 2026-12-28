"""Civilian educational plate; four distinct geometrical examples for simplified marking."""
from pathlib import Path
import math,json,copy
import cadquery as cq
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    stock=R['stock_mm'];h=stock[2];s=cq.Solid.makeBox(*stock);holes=copy.deepcopy(R['holes'])
    if mutation=='move_axis':holes[1]['center_mm'][0]+=2
    if mutation=='swap_holes':holes[0]['center_mm'],holes[1]['center_mm']=holes[1]['center_mm'],holes[0]['center_mm']
    if mutation=='wrong_cb_d':holes[2]['d2_mm']+=1
    if mutation=='wrong_cb_depth':holes[2]['l3_mm']+=1
    if mutation=='wrong_cs_angle':holes[3]['phi_deg']=100
    if mutation=='wrong_blind_cyl':holes[1]['l1_mm']+=1
    if mutation=='wrong_blind_tip':holes[1]['drill_included_angle_deg']=100
    for q in holes:
        x,y=q['center_mm'];r=q['d1_mm']/2;pos=cq.Vector(x,y,h);down=cq.Vector(0,0,-1);t=q['type']
        if t==2:
            depth=q['l1_mm']
            tip_h=r/math.tan(math.radians(q['drill_included_angle_deg']/2))
            s=s.cut(cq.Solid.makeCylinder(r,depth,pos,down)).cut(cq.Solid.makeCone(r,0,tip_h,cq.Vector(x,y,h-depth),down))
        else:
            s=s.cut(cq.Solid.makeCylinder(r,h,pos,down))
            if t==3:s=s.cut(cq.Solid.makeCylinder(q['d2_mm']/2,q['l3_mm'],pos,down))
            if t==4:
                big=q['d2_mm']/2;depth=(big-r)/math.tan(math.radians(q['phi_deg']/2))
                s=s.cut(cq.Solid.makeCone(big,r,depth,pos,down))
    if mutation=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,20,cq.Vector(60,40,20),cq.Vector(0,0,-1)))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
if __name__=='__main__':make_model(ROOT/'educational.step')
