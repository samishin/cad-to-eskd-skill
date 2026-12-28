from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 muts={'square':('square',13),'square_len':('square_length',17),'journal':('journal_radius',8.5),'journal_end':('journal_end',33),'collar':('collar_radius',15),'collar_end':('collar_end',39),'relief':('relief_radius',9),'relief_end':('relief_end',47),'relief_root_R':('relief_root_R',2.2),'relief_slope_R':('relief_slope_R',1.2),'thread1_d':('thread1_outer_radius',12.5),'thread1_end':('thread1_end',95),'thread2_d':('thread2_outer_radius',9.5),'thread2_end':('thread2_end',141),'tip_r':('tip_radius',6.5),'tip_start':('tip_start',146),'total':('total',151)}
 if mutation in muts:k,v=muts[mutation];n[k]=v
 a,b,c,d,e,f,g,h=[n[k] for k in ('square_length','journal_end','collar_end','relief_end','thread1_end','thread2_end','tip_start','total')]
 sq=cq.Workplane('XY').rect(n['square'],n['square']).extrude(a).val()
 s=sq
 # Independent groove shape: quarter-circle at shoulder, tangent R1 to 45° flank.
 rr=n['relief_radius'];R0=n['relief_root_R'];R1=n['relief_slope_R'];rt=n['thread1_outer_radius']
 start=d+rt-rr;tx=d-R1*math.tan(math.pi/8);ex=tx+R1/math.sqrt(2);ey=rr+R1*(1-1/math.sqrt(2))
 groove=(cq.Workplane('XZ').moveTo(0,c).lineTo(rr+R0,c)
   .threePointArc((rr+R0*(1-1/math.sqrt(2)),c+R0*(1-1/math.sqrt(2))),(rr,c+R0))
   .lineTo(rr,tx).threePointArc((rr+R1*(1-math.cos(math.pi/8)),tx+R1*math.sin(math.pi/8)),(ey,ex))
   .lineTo(rt,start).lineTo(0,start).close().revolve(360,(0,0),(0,1)).val())
 s=s.fuse(groove)
 for r,z0,z1 in [(n['journal_radius'],a,b),(n['collar_radius'],b,c),(rt,start,e),(n['thread2_outer_radius'],e,f),(n['tip_radius'],g,h)]:s=s.fuse(cq.Solid.makeCylinder(r,z1-z0,cq.Vector(0,0,z0)))
 s=s.fuse(cq.Solid.makeCone(n['thread2_outer_radius'],n['tip_radius'],g-f,cq.Vector(0,0,f))).clean()
 if mutation=='square_rotated':
  tool=cq.Workplane('XY').rect(n['square'],n['square']).extrude(a).val();s=s.cut(tool).fuse(tool.rotate((0,0,0),(0,0,1),10)).clean()
 assert s.isValid() and len(s.Solids())==1;cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(0,0,1)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,2,8,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0132.step')
