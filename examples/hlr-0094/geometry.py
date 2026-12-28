"""Civilian cable cover with two cylindrical bends and integral lug; exact nominal folded geometry."""
from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def trig(a):return math.sin(math.radians(a)),math.cos(math.radians(a))
def radial(c,r,a):s,k=trig(a);return (c[0]+r*s,c[1]+r*k)
def tstep(c,a,l):s,k=trig(a);return (c[0]+l*k,c[1]-l*s)
def bent_shape(r):
 sh=r['sheet'];t=sh['thickness'];cl=(0,sh['top_z']-r['left_bend']['inner_radius']-t);cr=(sh['flat_between_tangencies_y'],sh['top_z']-r['right_bend']['inner_radius']-t);rl=r['left_bend']['inner_radius'];rr=r['right_bend']['inner_radius'];a=r['right_bend']['sweep_deg'];l=r['left_bend']['straight_length'];d=r['right_bend']['straight_length']
 # exact circles and tangent straight segments, normal to X. No flat geometry or K-factor.
 o=radial(cr,rr+t,a);i=radial(cr,rr,a);oend=tstep(o,a,d);iend=tstep(i,a,d)
 li=radial(cl,rl,-90);lo=radial(cl,rl+t,-90)
 w=cq.Workplane('YZ').moveTo(0,sh['top_z']).lineTo(cr[0],sh['top_z']).threePointArc(radial(cr,rr+t,a/2),o).lineTo(*oend).lineTo(*iend).lineTo(*i).threePointArc(radial(cr,rr,a/2),radial(cr,rr,0)).lineTo(*radial(cl,rl,0)).threePointArc(radial(cl,rl,-45),li).lineTo(li[0],li[1]-l).lineTo(lo[0],lo[1]-l).lineTo(*lo).threePointArc(radial(cl,rl+t,-45),radial(cl,rl+t,0)).close()
 return w.extrude(sh['body_length_x']).val(),cl,cr

def slot(shape,center,normal,length,width,t):
 n=cq.Vector(*normal);p=cq.Vector(*center)-n
 tool=cq.Workplane(cq.Plane(origin=p,xDir=cq.Vector(1,0,0),normal=n)).slot2D(length,width).extrude(t+2).val()
 return shape.cut(tool)

def make_model(path,mutation=None):
 r=copy.deepcopy(R)
 if mutation=='thickness':r['sheet']['thickness']=2.2
 if mutation=='right_angle':r['right_bend']['sweep_deg']=65
 if mutation=='radius':r['right_bend']['inner_radius']=5
 if mutation=='left_length':r['left_bend']['straight_length']=17
 if mutation=='right_length':r['right_bend']['straight_length']=21
 if mutation=='base_slot_x':r['slots'][0]['center_x']=45
 if mutation=='base_slot_y':r['slots'][0]['center_y']=31
 if mutation=='left_slot_shift':r['slots'][1]['centers_x']=[31,91]
 if mutation=='left_slot_width':r['slots'][1]['width']=7
 if mutation=='right_slot_s':r['slots'][2]['center_from_tangency']=11
 if mutation=='right_slot_length':r['slots'][2]['length_x']=19
 if mutation=='lug_shift':r['lug']['y_center']=31
 if mutation=='lug_hole_shift':r['lug']['hole_center_x']=131
 if mutation=='lug_hole_dia':r['lug']['hole_dia']=7
 sh=r['sheet'];t=sh['thickness'];z=sh['top_z'];s,cl,cr=bent_shape(r);q=r['lug'];lr=q['width']/2;yc=q['y_center'];x=q['x_center'];a=q['x_start']
 lug=cq.Solid.makeBox(x-a,2*lr,t,cq.Vector(a,yc-lr,z-t)).fuse(cq.Solid.makeCylinder(q['tip_radius'],t,cq.Vector(x,yc,z-t))).clean();s=s.fuse(lug)
 p=r['slots'][0];s=slot(s,(p['center_x'],p['center_y'],z-t),(0,0,1),p['length_x'],p['width'],t)
 p=r['slots'][1];y=cl[0]-r['left_bend']['inner_radius']-t
 for x in p['centers_x']:s=slot(s,(x,y,z-p['center_below_top']),(0,1,0),p['length_x'],p['width'],t)
 p=r['slots'][2];ang=r['right_bend']['sweep_deg'];sin,cos=trig(ang);inner=radial(cr,r['right_bend']['inner_radius'],ang);y,z2=tstep(inner,ang,p['center_from_tangency']);s=slot(s,(p['center_x'],y,z2),(0,sin,cos),p['length_x'],p['width'],t)
 s=s.cut(cq.Solid.makeCylinder(q['hole_dia']/2,t+2,cq.Vector(q.get('hole_center_x',q['x_center']),q['y_center'],z-t-1))).clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s

def views(s):
 sin,cos=trig(60)
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,10,1,(0,1,0)),cut_projection(s,0,75,1,(0,1,0)),hlr(s,(0,sin,cos),(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0094.step')
