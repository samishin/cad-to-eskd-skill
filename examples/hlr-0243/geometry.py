from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    X=50+(1 if mut=='length' else 0);Y=40+(1 if mut=='width' else 0)
    a=90+(1 if mut=='F1_shift' else 0); b=50+(1 if mut=='F2_shift' else 0)
    m=-1 if mut=='mirror' else 1
    if mut=='mirror':b=10
    k=1.1 if mut=='F2_tilt' else 1
    h=lambda x,y:a-x
    g=lambda x,y:b+k*x-m*y
    def roof(x,y):return min(h(x,y),g(x,y))
    def ridge(y):return ((a-b+m*y)/(1+k),y,h((a-b+m*y)/(1+k),y))
    A,B,C,D=(0,0,0),(X,0,0),(X,Y,0),(0,Y,0)
    E,F,G,H=(0,0,roof(0,0)),(X,0,roof(X,0)),(X,Y,roof(X,Y)),(0,Y,roof(0,Y))
    I,J=ridge(0),ridge(Y)
    # Each face outward, seven exact planes. No tessellated surrogate.
    loops=((A,D,C,B),(A,B,F,I,E),(D,H,J,G,C),(A,E,H,D),(B,C,G,F),(I,F,G,J),(E,I,J,H))
    fs=[cq.Face.makeFromWires(cq.Wire.makePolygon([V(*p) for p in row],close=True)) for row in loops]
    s=cq.Solid.makeSolid(cq.Shell.makeShell(fs)).clean()
    if mut=='false_datum_geometry':s=s.cut(cq.Solid.makeBox(24,Y,.2,V(12,0,0))).clean()
    assert s.isValid() and len(s.Solids())==1,(mut,s.Volume())
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));top=hlr(s,(0,0,1),(1,0,0));l=hlr(s,(-1,0,0),(0,-1,0));bottom=hlr(s,(0,0,-1),(1,0,0))
    rot=s.rotate(V(),V(0,0,1),-45)
    section=cut_projection(rot,0,30/math.sqrt(2),1,(0,1,0))
    return f,top,l,bottom,section
if __name__=='__main__':make_model(ROOT/'SPURV-0243.step')
