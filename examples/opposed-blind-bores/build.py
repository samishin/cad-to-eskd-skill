"""Original training geometry: two disconnected blind bores in a turned blank."""
import sys
from pathlib import Path
import FreeCAD as F
import Part

def build(path, mode='nominal'):
    V=F.Vector
    s=Part.makeCylinder(31,42).cut(Part.makeCylinder(31,8).cut(Part.makeCylinder(27,8)))
    a,b=(19,17) if mode=='swapped_depths' else (17,19)
    for radius,z,length in [(17,-1,5),(14,-1,a+1),(15,36,7),(11,42-b,b+1)]:
        s=s.cut(Part.makeCylinder(radius,length,V(0,0,z)))
    if mode=='pierced_web':
        s=s.cut(Part.makeCylinder(1,44,V(0,0,-1)))
    if mode=='wrong_mouth':
        s=s.cut(Part.makeCylinder(18,5,V(0,0,-1)))
    s=s.removeSplitter()
    assert s.isValid() and len(s.Solids)==1
    s.exportStep(str(path))

if __name__=='__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    for mode in ('nominal','swapped_depths','pierced_web','wrong_mouth'):
        build(dest/(mode+'.step'),mode)
