"""Generate nominal, reversed-depth and opposite-side training geometries."""
from pathlib import Path
import argparse
import FreeCAD,Part
V=FreeCAD.Vector

def body(mode):
 s=Part.makeBox(90,64,24)
 s=s.cut(Part.makeCylinder(15,26,V(45,31,-1)))
 s=s.cut(Part.makeBox(33,3,26,V(58,29.5,-1)))
 for x,d in zip((68,82),(7,10) if mode=='swapped' else (10,7)):
  s=s.cut(Part.makeCylinder(2.5,66,V(x,-1,12),V(0,1,0)))
  p=(V(x,-1,12) if mode=='opposite' else V(x,64-d,12))
  s=s.cut(Part.makeCylinder(4,d+1,p,V(0,1,0)))
 s=s.removeSplitter()
 assert s.isValid() and len(s.Solids)==1
 return s

if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("out",type=Path)
 p=p.parse_args().out
 p.mkdir(parents=True,exist_ok=True)
 for mode in ('holder','swapped','opposite'):
  body(mode).exportStep(str(p/(mode+".step")))
