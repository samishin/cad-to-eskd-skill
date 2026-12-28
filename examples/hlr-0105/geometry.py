"""Civilian angular bracket, two nonparallel integral bends, no fake unfolding."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def trig(a):return math.sin(math.radians(a)),math.cos(math.radians(a))
def radial(c,r,a):s,k=trig(a);return (c[0]+r*s,c[1]-r*k)
def tangent(c,a,L):s,k=trig(a);return (c[0]+L*k,c[1]+L*s)
def bend(plane,t,r,a,L,c,span):
 p=radial(c,r+t,a);q=radial(c,r,a);p2=tangent(p,a,L);q2=tangent(q,a,L)
 return cq.Workplane(plane).moveTo(*radial(c,r+t,0)).threePointArc(radial(c,r+t,a/2),p).lineTo(*p2).lineTo(*q2).lineTo(*q).threePointArc(radial(c,r,a/2),radial(c,r,0)).close().extrude(span).val()
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'width':('width_y',61),'length':('length_x',101),'thickness':('thickness',2.2),'left_radius':('left_bend.inner_radius',4),'left_length':('left_bend.flange_length',19),'left_start':('left_bend.y_start',6),'left_end':('left_bend.y_end',41),'left_hole_y':('left_bend.hole_y',24),'left_hole_s':('left_bend.hole_s',10),'left_hole_dia':('left_bend.hole_dia',7),'back_angle':('back_bend.sweep',50),'back_radius':('back_bend.inner_radius',5),'back_length':('back_bend.flange_length',23),'back_start':('back_bend.x_start',46),'back_end':('back_bend.x_end',93),'back_hole_x':('back_bend.hole_x',71),'back_hole_s':('back_bend.hole_s',13),'back_hole_dia':('back_bend.hole_dia',9),'base_hole_x':('base_hole.x',21),'base_hole_y':('base_hole.y',51),'base_hole_dia':('base_hole.dia',8),'notch_x':('open_slot.centre_x',87),'notch_y':('open_slot.centre_y',26),'notch_r':('open_slot.radius',6)}
 if mutation in m:
  k,v=m[mutation];keys=k.split('.');p=r
  for key in keys[:-1]:p=p[key]
  p[keys[-1]]=v
 L,W,t=(r[k] for k in ('length_x','width_y','thickness'));q=r['left_bend'];b=r['back_bend'];base=cq.Solid.makeBox(L,W,t)
 # Left bend local coordinates u=-X,z=Z; plane normal +Y; extrusion starts y_start.
 lp=cq.Plane(origin=cq.Vector(0,q['y_start'],0),xDir=cq.Vector(-1,0,0),normal=cq.Vector(0,1,0));lc=(0,q['inner_radius']+t);left=bend(lp,t,q['inner_radius'],q['sweep'],q['flange_length'],lc,q['y_end']-q['y_start'])
 # Back bend u=Y,z=Z, plane normal +X; integral at y=W, occupies a different tangent edge.
 bp=cq.Plane(origin=cq.Vector(b['x_start'],0,0),xDir=cq.Vector(0,1,0),normal=cq.Vector(1,0,0));bc=(W,b['inner_radius']+t);back=bend(bp,t,b['inner_radius'],b['sweep'],b['flange_length'],bc,b['x_end']-b['x_start'])
 s=base.fuse(left,back).clean();assert len(s.Solids())==1 and s.isValid()
 # Exact hole axes on each flange face, inward through the real sheet thickness.
 y=q['hole_y'];u,z=tangent(radial(lc,q['inner_radius'],q['sweep']),q['sweep'],q['hole_s']);d=q['hole_dia']/2;s=s.cut(cq.Solid.makeCylinder(d,t+2,cq.Vector(-u+1,y,z),cq.Vector(-1,0,0)))
 sin,cos=trig(b['sweep']);y,z=tangent(radial(bc,b['inner_radius'],b['sweep']),b['sweep'],b['hole_s']);n=cq.Vector(0,sin,-cos);v=cq.Vector(b['hole_x'],y,z)-n;s=s.cut(cq.Solid.makeCylinder(b['hole_dia']/2,t+2,v,n))
 h=r['base_hole'];s=s.cut(cq.Solid.makeCylinder(h['dia']/2,t+2,cq.Vector(h['x'],h['y'],-1)))
 h=r['open_slot'];x,y,rr=h['centre_x'],h['centre_y'],h['radius'];slot=cq.Solid.makeCylinder(rr,t+2,cq.Vector(x,y,-1)).fuse(cq.Solid.makeBox(L-x+1,2*rr,t+2,cq.Vector(x,y-rr,-1))).clean();s=s.cut(slot).clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):
 sin,cos=trig(45)
 # Main front looking from -Y: left tab axial bend, top plan; actual section y=23 through left flange and slot; x=70 through back hole.
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,23,-1,(1,0,0)),cut_projection(s,0,70,1,(0,1,0)),hlr(s,(0,sin,-cos),(-1,0,0)),hlr(s,(-1,0,0),(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0105.step')
