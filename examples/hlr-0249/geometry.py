from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def model(path,mut=None):
    rows=[list(q) for q in R['axial_cylinders']]
    if mut=='left_neck':rows[0][2]=26
    if mut=='roll_diameter':rows[1][2]=48;rows[3][2]=48
    if mut=='no_relief':rows[2][2]=50
    if mut=='relief_x':rows[1][1]=57;rows[2][:2]=[57,63];rows[3][0]=63
    if mut=='relief_width':rows[2][1]=64;rows[3][0]=64
    if mut=='right_neck':rows[4][2]=32
    if mut=='right_shoulder':rows[3][1]=140;rows[4][0]=140
    if mut=='wrong_length':rows[4][1]=162
    z=[cq.Solid.makeCylinder(d/2,b-a,V(a,0,0),V(1,0,0)) for a,b,d in rows]
    s=z[0].fuse(*z[1:]);x=130 if mut!='bore_depth' else 132
    if mut=='through_bore':x=-1
    radius=6 if mut!='bore_diameter' else 7
    if mut!='no_bore':s=s.cut(cq.Solid.makeCylinder(radius,163-x,V(x,1 if mut=='bore_eccentric' else 0,0),V(1,0,0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
    xs=cq.importers.importStep(str(path)).vals();assert len(xs)==1 and xs[0].isValid() and len(xs[0].Solids())==1
    return xs[0].Solids()[0]
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0249.step')
