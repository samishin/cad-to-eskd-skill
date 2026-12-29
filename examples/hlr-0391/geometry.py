"""Original civilian nonfunctional cylindrical open panel, constant actual radial thickness."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def polar(r,a,z=0):t=math.radians(a);return V(r*math.cos(t),r*math.sin(t),z)
def sector(r0,r1,a0,a1,z0,z1):
 mid=(a0+a1)/2;p0,p1,p2,p3=polar(r0,a0,z0),polar(r1,a0,z0),polar(r1,a1,z0),polar(r0,a1,z0)
 e=[cq.Edge.makeLine(p0,p1),cq.Edge.makeThreePointArc(p1,polar(r1,mid,z0),p2),cq.Edge.makeLine(p2,p3),cq.Edge.makeThreePointArc(p3,polar(r0,mid,z0),p0)]
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(e),[],V(0,0,z1-z0)).clean()
def outer(mut=''):return sector(29.5 if mut=='thickness' else 30,32,0,121 if mut=='angle' else 120,0,48)
def make_model(path,mut=''):
 s=outer(mut)
 p={'A':[20,32,12,24],'B':[110,120,32,40],'C':[55,65,0,8]}
 if mut=='A_angle_shift':p['A'][:2]=[22,34]
 if mut=='A_z_shift':p['A'][2:]=[14,26]
 if mut=='A_open':p['A'][2:]=[0,12]
 if mut=='B_mirror':p['B'][:2]=[0,10]
 if mut=='B_closed':p['B'][:2]=[108,118]
 if mut=='C_mirror':p['C'][2:]=[40,48]
 if mut=='C_closed':p['C'][2:]=[2,10]
 if mut=='A_width':p['A'][1]=33
 for n,(a,b,z0,z1) in p.items():
  if mut!='no_'+n:s=s.cut(sector(31 if mut=='A_blind' and n=='A' else 29,33,a,b,z0,z1))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 p=s.rotate(V(0,0,0),V(0,0,1),-26)
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),D=hlr(s,(1,0,0),(0,1,0)),T=hlr(s,(0,0,1),(1,0,0)),A=cut_projection(s,2,18,1,(1,0,0)),B=cut_projection(s,2,36,1,(1,0,0)),V=cut_projection(s,2,4,1,(1,0,0)),G=cut_projection(p,1,0,-1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0391.step')
