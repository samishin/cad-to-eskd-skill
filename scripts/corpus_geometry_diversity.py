"""Independent profile-neutral near-duplicate SCREEN for the fixed corpus.
Rotation/translation invariant face-area and solid-volume signatures from actual
STEP BRep, not file names or profile labels. Equal signatures are review
candidates only; different segmentation, tolerances, import kernels can hide
near duplicates. No fabrication/engineering release or requirement inference.
"""
import argparse,hashlib,gzip,json,math,sys,tempfile,concurrent.futures,subprocess
from pathlib import Path
from collections import Counter

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_shape(path):
 import cadquery as cq
 with tempfile.TemporaryDirectory() as td:
  if path.name.endswith('.step.gz'):
   real=Path(td)/'source.step';real.write_bytes(gzip.decompress(path.read_bytes()))
  else:real=path
  work=cq.importers.importStep(str(real));vals=work.vals();solids=[]
  for v in vals:solids.extend(v.Solids())
  if not solids:raise ValueError('no solid')
  # Invariant to rigid transform and component ordering. Numerical quadrature
  # is a screen; profile-specific analytic geometry remains authoritative.
  out=[]
  for s in solids:
   faces=sorted((f.geomType(),float(f.Area())) for f in s.Faces());vol=float(s.Volume());area=sum(v for _,v in faces)
   if not math.isfinite(vol) or vol<=0 or not math.isfinite(area) or area<=0 or any(not math.isfinite(v) or v<=0 for _,v in faces):raise ValueError('non-finite BRep signature')
   out.append({'volume_mm3':vol,'face_area_by_type_mm2':faces,'edge_count':len(s.Edges()),'vertex_count':len(s.Vertices()),'face_count':len(faces)})
  return sorted(out,key=lambda q:(q['face_count'],q['edge_count'],q['volume_mm3'],q['face_area_by_type_mm2']))

def close(a,b,absval):return math.isclose(a,b,rel_tol=2e-5,abs_tol=absval)
def similar(a,b):
 if len(a)!=len(b):return False
 for x,y in zip(a,b):
  if (x['face_count'],x['edge_count'],x['vertex_count'])!=(y['face_count'],y['edge_count'],y['vertex_count']) or not close(x['volume_mm3'],y['volume_mm3'],.02):return False
  for (t,s),(v,z) in zip(x['face_area_by_type_mm2'],y['face_area_by_type_mm2']):
   if t!=v or not close(s,z,.01):return False
 return True

def worker(root,rows):
 import gc
 out=[]
 for row in rows:
  p=(root/row['step']).resolve();assert p.is_relative_to(root/'examples') and sha(p)==row['cad_sha256']
  try:g=read_shape(p);out.append({'id':row['id'],'profile':row['profile'],'cad_sha256':row['cad_sha256'],'status':'observed','signature':g})
  except (ValueError,RuntimeError,TypeError) as e:out.append({'id':row['id'],'profile':row['profile'],'cad_sha256':row['cad_sha256'],'status':'unknown','reason':str(e)[:200]})
  gc.collect()
 return out

def scan(root,manifest,jobs):
 root=root.resolve();rows=json.loads(manifest.read_text())['sheets'];h=sha(manifest);assert len(set(q['id'] for q in rows))==len(rows)
 with tempfile.TemporaryDirectory() as td:
  files=[]
  for i in range(jobs):
   f=Path(td)/f'rows{i}.json';f.write_text(json.dumps(rows[i::jobs]));files.append(f)
  def child(f):
   q=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(f),'--root',str(root)],capture_output=True,text=True,timeout=240,check=True);return json.loads(q.stdout)
  with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:res=[q for batch in ex.map(child,files) for q in batch]
 assert sha(manifest)==h;by={q['id']:q for q in res};assert len(by)==len(rows)
 seen=[];cand=[]
 for row in rows:
  q=by[row['id']];assert sha(root/row['step'])==q['cad_sha256']
  if q['status']!='observed':continue
  for v in seen:
   if similar(q['signature'],v['signature']):cand.append({'a':v['id'],'b':q['id'],'same_declared_profile':v['profile']==q['profile'],'classification':'review_near_duplicate_intrinsic_signature'})
  seen.append(q)
 return {'schema':1,'scope':'selected actual BRep near-duplicate screen; not proof of distinct functional designs; unknown imports not passes','manifest_sha256':h,'registered':len(rows),'observed':len(seen),'unknown':len(rows)-len(seen),'candidate_pairs':cand,'manufacturing_release_allowed':False,'rows':res}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path);p.add_argument('--jobs',type=int,choices=(1,2),default=2);p.add_argument('--worker',type=Path);a=p.parse_args()
 if a.worker:print(json.dumps(worker(a.root.resolve(),json.loads(a.worker.read_text())),ensure_ascii=False))
 else:print(json.dumps(scan(a.root,a.manifest or a.root/'examples/corpus-v1.json',a.jobs),ensure_ascii=False,indent=2))
