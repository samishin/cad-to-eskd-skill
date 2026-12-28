from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
 r=copy.deepcopy(R)
 if mutation=='ear_shift':r['ear_x_right']=[59,79]
 if mutation=='ear_width':r['ear_y']=[12,51]
 if mutation=='axis_shift':r['axis_yz']=[33,40]
 if mutation=='left_dia':r['left_bore']['diameter']=15
 if mutation=='bore_swap':r['left_bore']['diameter'],r['right_bore']['diameter']=20,16
 if mutation=='cb_depth':r['right_counterbore']['depth']=5
 if mutation=='chamfer':r['mouth_chamfer']=.8
 if mutation=='mount_shift':r['bolt_holes']['centers'][0]=[11,12]
 if mutation=='countersink':r['bolt_holes']['top_countersink_diameter']=13
 L,W,T=r['base']; yl,yh=r['ear_y'];H=r['ear_height']; sh=cq.Solid.makeBox(L,W,T)
 for a,b in (r['ear_x_left'],r['ear_x_right']): sh=sh.fuse(cq.Solid.makeBox(b-a,yh-yl,H-T,cq.Vector(a,yl,T)))
 yl,z=r['axis_yz'];a,b=r['ear_x_left'];c,d=r['ear_x_right'];k=r['mouth_chamfer'];l=r['left_bore']['diameter']/2;rr=r['right_bore']['diameter']/2;cb=r['right_counterbore']['diameter']/2;dep=r['right_counterbore']['depth'];di=cq.Vector(1,0,0)
 v=lambda x:cq.Vector(x,yl,z)
 for rad,start,end in [(l,a,b),(rr,c,d),(cb,d-dep,d)]:sh=sh.cut(cq.Solid.makeCylinder(rad,end-start+(.01 if end==d or end==b else 0),v(start),di))
 for rad,x,direction in [(l,a,1),(l,b,-1),(rr,c,1),(cb,d,-1)]:sh=sh.cut(cq.Solid.makeCone(rad+k,rad,k,v(x),cq.Vector(direction,0,0)))
 bh=r['bolt_holes'];rad=bh['diameter']/2;cr=bh['top_countersink_diameter']/2;h=cr-rad
 for x,y in bh['centers']:
  sh=sh.cut(cq.Solid.makeCylinder(rad,T+1,cq.Vector(x,y,-.5))).cut(cq.Solid.makeCone(rad,cr,h,cq.Vector(x,y,T-h)))
 sh=sh.clean();assert sh.isValid() and len(sh.Solids())==1
 cq.exporters.export(sh,str(path));return sh
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,32,-1,(1,0,0)),cut_projection(s,0,10,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0084.step')
