import math,hashlib,json
from pathlib import Path
import cadquery as cq
R=Path(__file__).parent; V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def cylinder(r,l,x):return cq.Solid.makeCylinder(r,l,V(x,0,0),V(1,0,0))
def cone(r1,r2,l,x):return cq.Solid.makeCone(r1,r2,l,V(x,0,0),V(1,0,0))
def box(l,r):return cq.Solid.makeBox(l,2*r,2*r,V(0,-r,-r))
def build(root=R):
 external=cone(8.5,10,1.5,0).fuse(cylinder(10,43.5,1.5)).fuse(cylinder(14,15,45)).clean()
 minor=13.835/2;tip=minor/math.tan(math.radians(59))
 blind=box(46,21).cut(cone(minor+1.5,minor,1.5,0).fuse(cylinder(minor,32.5,1.5)).fuse(cone(minor,0,tip,34))).clean()
 pipe=box(32,20).cut(cylinder(18.631/2,32,0)).clean()
 for n,s in [('external',external),('blind',blind),('pipe',pipe)]:
  assert s.isValid() and len(s.Solids())==1
  cq.exporters.export(s,str(root/(n+'.step')),exportType='STEP')
 req={'schema':'thread-symbol-proof-v1','revision':'01','authority':'authorial_civil_training_only','manufacturing_release_allowed':False,'edition':'ГОСТ 2.311-68 (Изм.1)','scale':1,'records':[
 {'id':'external','kind':'metric_external','designation':'M20×2-6g','pitch_mm':2,'major_mm':20,'graphic_minor_mm':17.546,'full_profile_length_mm':28,'runout_mm':3,'entry_x_mm':0,'chamfer_mm':1.5,'step_sha256':sha(root/'external.step'),'source':'ГОСТ 24705-2004 табл.1; ГОСТ 16093-2004 разд.5'},
 {'id':'blind','kind':'metric_internal_blind','designation':'M16-6H-LH','pitch_mm':2,'major_mm':16,'graphic_minor_mm':13.835,'full_profile_length_mm':22,'drill_cylindrical_end_x_mm':34,'tip_included_angle_deg':118,'entry_x_mm':0,'chamfer_mm':1.5,'step_sha256':sha(root/'blind.step'),'source':'ГОСТ 24705-2004 табл.1; ГОСТ 16093-2004 разд.5'},
 {'id':'pipe','kind':'pipe_cylindrical_internal','designation':'G1/2-A','pitch_mm':1.814,'major_mm':20.955,'graphic_minor_mm':18.631,'full_profile_length_mm':32,'entry_x_mm':0,'step_sha256':sha(root/'pipe.step'),'source':'ГОСТ 6357-81 табл.2, п.4.1'}]}
 (root/'requirements.json').write_text(json.dumps(req,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':build()
