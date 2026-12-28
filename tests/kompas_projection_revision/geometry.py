import cadquery as cq
from pathlib import Path
p=cq.Workplane("XY").box(120,60,8,centered=(False,False,False)).faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints([(-28,0),(28,0)]).hole(20)
cq.exporters.export(p,str(Path(__file__).with_name("plate.step")))
