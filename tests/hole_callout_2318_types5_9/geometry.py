"""Educational smooth geometry, deliberately no helical thread."""
from pathlib import Path
import math,json,copy
import cadquery as cq
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    stock=R['stock_mm'];h=stock[2];s=cq.Solid.makeBox(*stock);holes=copy.deepcopy(R['holes'])
    if mutation=='move_axis':holes[1]['center_mm'][0]+=2
    if mutation=='swap_holes':holes[1]['center_mm'],holes[2]['center_mm']=holes[2]['center_mm'],holes[1]['center_mm']
    if mutation=='wrong_blind_cyl':holes[1]['l1_mm']+=1
    if mutation=='wrong_blind_tip':holes[1]['drill_included_angle_deg']=100
    if mutation=='wrong_chamfer':holes[1]['l4_mm']=1.5
    if mutation=='wrong_cs_angle':holes[3]['phi_deg']=100
    if mutation=='wrong_cs_d':holes[3]['d2_mm']+=1
    if mutation=='wrong_cb_depth':holes[4]['l3_mm']+=1
    if mutation=='wrong_compound_angle':holes[4]['phi_deg']=100
    if mutation=='wrong_minor':holes[0]['minor_model_mm']+=.5
    for q in holes:
        t=q['type'];x,y=q['center_mm'];r=q.get('minor_model_mm',q.get('d1_mm'))/2
        pos=cq.Vector(x,y,h);down=cq.Vector(0,0,-1)
        if t in (6,7):
            depth=q['l1_mm'];tip_h=r/math.tan(math.radians(q['drill_included_angle_deg']/2))
            s=s.cut(cq.Solid.makeCylinder(r,depth,pos,down)).cut(cq.Solid.makeCone(r,0,tip_h,cq.Vector(x,y,h-depth),down))
            if t==6:
                l=q['l4_mm'];big=r+l/math.tan(math.radians(q['alpha_deg']))
                s=s.cut(cq.Solid.makeCone(big,r,l,pos,down))
        else:
            s=s.cut(cq.Solid.makeCylinder(r,h,pos,down))
            if t in (8,9):
                big=q['d2_mm']/2;depth=(big-r)/math.tan(math.radians(q['phi_deg']/2));l=q.get('l3_mm',0)
                if l:s=s.cut(cq.Solid.makeCylinder(big,l,pos,down))
                s=s.cut(cq.Solid.makeCone(big,r,depth,cq.Vector(x,y,h-l),down))
    if mutation=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,24,cq.Vector(40,40,24),cq.Vector(0,0,-1)))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
if __name__=='__main__':make_model(ROOT/'educational.step')
