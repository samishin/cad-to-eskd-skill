from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':81,'left_d':35,'track_d':45,'groove_d':39,'right_d':31,'chamfer':1.2,'octagon_af':49,'octagon_phase_deg':27.5,'axial_bore':13,'left_cb_d':19,'left_cb_depth':7}.items():
  if mutation==k:n[k]=v
 for i in range(5):
  if mutation==f'station{i+1}':n['stations'][i]+=.8
 q=n['blind_hole']
 for k,v in {'x':18.8,'z':6,'diameter':6,'depth':9,'inclination':25}.items():
  if mutation=='hole_'+k:q[k]=v
 a,b,c,d,e=n['stations'];L=n['length'];r1=n['left_d']/2;r2=n['track_d']/2;r3=n['groove_d']/2;r4=n['right_d']/2;ch=n['chamfer']
 pts=[(0,0),(0,r1-ch),(ch,r1),(a,r1),(a,r2),(c,r2),(c,r3),(d,r3),(d,r2),(e,r2),(e,r4),(L-ch,r4),(L,r4-ch),(L,0)]
 s=cq.Workplane('XY').polyline(pts).close().revolve(360,(0,0),(1,0)).val()
 af=n['octagon_af'];rad=af/(2*math.cos(math.pi/8));phase=n['octagon_phase_deg']
 poly=[(rad*math.cos(math.radians(phase+45*i)),rad*math.sin(math.radians(phase+45*i))) for i in range(8)]
 w=cq.Workplane('YZ',origin=(a,0,0)).polyline(poly).close().extrude(b-a).val();s=s.fuse(w).clean()
 s=s.cut(cq.Solid.makeCylinder(n['axial_bore']/2,L+2,cq.Vector(-1,0,0),cq.Vector(1,0,0)))
 s=s.cut(cq.Solid.makeCylinder(n['left_cb_d']/2,n['left_cb_depth']+1,cq.Vector(-1 if mutation!='cb_right' else L+1,0,0),cq.Vector(1 if mutation!='cb_right' else -1,0,0)))
 th=math.radians(q['inclination']);axis=cq.Vector(math.sin(th),-math.cos(th),0)
 if mutation=='hole_reverse':axis=cq.Vector(-math.sin(th),-math.cos(th),0)
 if mutation=='hole_other_flat':axis=cq.Vector(math.sin(th),math.cos(th),0)
 entry=cq.Vector(q['x'],af/2 if mutation!='hole_other_flat' else -af/2,q['z'])
 tool=cq.Solid.makeCylinder(q['diameter']/2,q['depth']+2,entry-axis*2,axis);s=s.cut(tool).clean()
 assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,14.5,1,(0,1,0)),cut_projection(s,2,5,1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0174.step')
