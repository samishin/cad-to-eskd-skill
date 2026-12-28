"""Civil educational open shell with separately addressed planar pairs, no casting inference."""
from pathlib import Path
import math,json,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def box(bb):return cq.Solid.makeBox(*(hi-lo for lo,hi in bb),V(*(lo for lo,hi in bb)))
def model(path,m=None):
 g=copy.deepcopy(R['geometry']);bb=g['bosses'];ff=g['feet'];c=g['open_cavity_xyz']
 if m=='P_shift':bb['P']['box_xyz'][0]=[21,61]
 if m=='Q_shift':bb['Q']['box_xyz'][0]=[72,112]
 if m=='R_shift':bb['R']['box_xyz'][0]=[91,131]
 if m=='P_width':bb['P']['box_xyz'][0]=[15,56]
 if m=='Q_width':bb['Q']['box_xyz'][0]=[78,119]
 if m=='R_width':bb['R']['box_xyz'][0]=[86,125]
 if m=='R_height':bb['R']['box_xyz'][2]=[8,35]
 if m=='Q_depth':bb['Q']['box_xyz'][1]=[100,117]
 if m=='cavity_depth':c[2]=[9,48]
 if m=='cavity_width':c[0]=[11,134]
 if m=='F1_shift':ff['F1']['hole_center_xy']=[23,24]
 if m=='F2_shift':ff['F2']['hole_center_xy']=[118,75]
 if m=='F1_d':ff['F1']['hole_d']=9
 if m=='F2_d':ff['F2']['hole_d']=11
 if m=='F2_blind':ff['F2']['hole_z'][1]=7
 if m=='F1_thickness':ff['F1']['box_xyz'][2]=[-7,0];ff['F1']['hole_z'][0]=-7
 s=box(g['outer_box_xyz']).cut(box(c))
 for b in bb.values():s=s.fuse(box(b['box_xyz']))
 for f in ff.values():s=s.fuse(box(f['box_xyz']))
 for f in ff.values():x,y=f['hole_center_xy'];z0,z1=f['hole_z'];s=s.cut(cq.Solid.makeCylinder(f['hole_d']/2,z1-z0,V(x,y,z0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,0,22,1,(0,1,0)),cut_projection(s,0,117,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0354.step')
