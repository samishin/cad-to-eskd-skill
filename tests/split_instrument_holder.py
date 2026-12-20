"""Cross-picked STEP and PDF tests for the two different-depth jaw seats."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from split_instrument_holder_sheet import audit,draw
p=ROOT/"examples/split-instrument-holder"
r=json.loads((p/"requirements.json").read_text())

def geometry(path,rp,lib):
 return subprocess.run(["/usr/bin/python3",str(ROOT/"scripts/split_instrument_holder_geometry.py"),
                        str(path),str(rp),"--freecad-lib",str(lib)],capture_output=True,text=True)

if __name__=="__main__":
 lib=Path(sys.argv[1])
 result=geometry(p/"holder.step",p/"requirements.json",lib)
 result.check_returncode()
 g=json.loads(result.stdout)
 expected=audit(p/"drawing.pdf",g,r)
 with tempfile.TemporaryDirectory() as t:
  t=Path(t)
  q=t/"drawing.pdf"
  draw(q,g,r)
  assert audit(q,g,r)==expected
  for mode,code in (("slot_bridge","HOLDER_PDF_SLOT"),("trace","HOLDER_PDF_TRACE"),
                    ("section_swap","HOLDER_PDF_SECTION"),("wrong_face","HOLDER_PDF_SECTION"),("table_swap","HOLDER_PDF_TABLE")):
   draw(q,g,r,mode)
   try:audit(q,g,r)
   except ValueError as ex:assert str(ex)==code,ex
   else:raise AssertionError(mode)
  env=dict(__import__("os").environ,PYTHONPATH=str(lib))
  subprocess.run(["/usr/bin/python3",str(p/"build.py"),str(t)],env=env,check=True)
  req=t/"bad.json"
  for m in ("swapped","opposite"):
   s=t/(m+".step")
   req.write_text(json.dumps({**r,"step_sha256":hashlib.sha256(s.read_bytes()).hexdigest()}))
   out=geometry(s,req,lib)
   assert out.returncode and "HOLDER_BORE_А" in out.stderr,out.stderr
  for k,value in (("manufacturing_release_allowed",True),("roughness",3.2)):
   req.write_text(json.dumps({**r,k:value}))
   out=geometry(p/"holder.step",req,lib)
   assert out.returncode and "HOLDER_RELEASE" in out.stderr
 print("HOLDER_REGRESSION_OK")
