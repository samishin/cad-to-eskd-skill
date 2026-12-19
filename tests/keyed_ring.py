"""Regression for a linked STEP, PDF projection, line of section and mouth callout."""
import argparse
import json
from math import cos,radians,sin
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from keyed_ring_sheet import audit,draw

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--freecad-lib",type=Path,required=True)
cli.add_argument("--cad-python",default="/usr/bin/python3")
a=cli.parse_args()
folder=ROOT/"examples/keyed-sensor-ring"
reqp=folder/"requirements.json"
req=json.loads(reqp.read_text())

def run(p):
 return subprocess.run([a.cad_python,str(ROOT/"scripts/keyed_ring_geometry.py"),str(folder/"ring.step"),
                        str(p),"--freecad-lib",str(a.freecad_lib)],capture_output=True,text=True,check=False)

result=run(reqp)
result.check_returncode()
g=json.loads(result.stdout)
baseline=audit(folder/"drawing.pdf",g,req)
cases={
 "rotate_holes":"RING_PDF_PHASE","no_key":"RING_PDF_KEY","notched_section":"RING_PDF_SECTION",
 "shift_trace":"RING_PDF_TRACE","reverse_trace":"RING_PDF_TRACE",
 "wrong_trace_label":"RING_PDF_TRACE","wrong_mouth":"RING_PDF_MOUTH",
}
alternate=dict(holes=[(32*cos(radians(5+i*360/7)),32*sin(radians(5+i*360/7))) for i in range(7)],
               axial_wires=g["substituted_wires"])
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/"drawing.pdf"
 draw(p,g,req)
 assert audit(p,g,req)==baseline
 for mutation,err in cases.items():
  draw(p,g,req,mutation,alternate)
  try:audit(p,g,req)
  except ValueError as ex:assert str(ex)==err,ex
  else:raise AssertionError(mutation)
  if mutation in {"shift_trace","reverse_trace","wrong_trace_label","wrong_mouth"}:
   audit(p,g,req,linked=False)
  print(mutation,err)
 q=Path(t)/"requirements.json"
 for k,v,code in (("manufacturing_release_allowed",True,"RING_RELEASE"),
                  ("roughness",3.2,"RING_RELEASE"),
                  ("nominal",dict(req["nominal"],first_hole_deg=5),"RING_REVISION_OR_NOMINAL")):
  q.write_text(json.dumps({**req,k:v}))
  r=run(q)
  assert r.returncode and code in r.stderr
print("RING_REGRESSION_OK")
