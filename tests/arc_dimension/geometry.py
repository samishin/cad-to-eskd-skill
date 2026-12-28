import math, cadquery as cq
from pathlib import Path
DATA=[(65,40,60),(200,30,90)]
def build(path):
    solids=[]
    for cx,r,a in DATA:
        u=math.radians(a/2); x=r*math.sin(u); y=r*math.cos(u)
        part=cq.Workplane("XY").moveTo(cx,0).lineTo(cx+x,y).threePointArc((cx,r),(cx-x,y)).close().extrude(5).val()
        solids.append(part)
    cq.exporters.export(cq.Compound.makeCompound(solids),str(path))
if __name__=="__main__":build(Path(__file__).with_name("sectors.step"))
