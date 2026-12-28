"""One real mixed solid/edge STEP must not be accepted as one solid."""
from pathlib import Path
import tempfile,cadquery as cq
from opposed_inner_cone_spindle_live_geometry import read,build
FIX=Path(__file__).parent
g=read(FIX/'novel.step');read(FIX/'boundary.step')
with tempfile.TemporaryDirectory() as td:
 q=Path(td)/'extra_wire.step'
 body=cq.Compound.makeCompound([build(g['nominals']),cq.Edge.makeLine(cq.Vector(0,40,0),cq.Vector(10,40,0))])
 cq.exporters.export(body,str(q))
 try:read(q)
 except ValueError as exc:print('PASS: '+str(exc))
 else:raise AssertionError('unexpected non-solid root accepted')
