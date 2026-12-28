"""Independent read-only holdout; no manufacturing or train acceptance."""
import argparse,hashlib,json,math,sys,urllib.request
from pathlib import Path
import ezdxf
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('fixture_dir',type=Path,help='directory containing fixtures/ from pinned v0.2.0')
parser.add_argument('--download',action='store_true',help='explicitly allow downloading exact public test fixtures')
parser.add_argument('--report',type=Path,required=True)
args=parser.parse_args()
sys.path.insert(0,str(ROOT/'scripts'))
from step_intake import inspect_isolated
BASE='https://raw.githubusercontent.com/Coreyk888/cad-geometry-test-suite/v0.2.0/'
ITEMS=['step/box_100x50x20.step','step/box_100x50x20_ap203.step','step/box_100x50x20_ap242.step','step/box_100x50x20_inch.step','open_rectangle.dxf','join_within_tolerance.dxf']
def fetch(rel):
 p=args.fixture_dir/rel
 if not p.exists():
  if not args.download:raise FileNotFoundError(p)
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(urllib.request.urlopen(BASE+rel,timeout=25).read())
 return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=fetch('fixtures/manifest.json');assert sha(manifest)=='90cca3379f090b2a171deae2865658090ea261e5cdc72b6b5b714f9b83622b01', 'manifest revision mismatch';data=json.loads(manifest.read_text()); rows=[]
for key in ITEMS:
 meta=data[key]; candidates=['fixtures/'+key] if key.startswith('step/') else ['fixtures/dxf/'+key,'fixtures/'+key]
 for rel in candidates:
  try:p=fetch(rel);break
  except FileNotFoundError:continue
  except urllib.error.HTTPError as e:
   if e.code!=404:raise
 else:raise RuntimeError('missing '+key)
 digest=sha(p);assert digest==meta['sha256'], (key,digest,meta['sha256'])
 row={'name':key,'source_url':BASE+rel,'sha256':digest,'expected':meta['expected']}
 if key.endswith('.step'):
  res=inspect_isolated(p,digest,include_candidates=True);b=res['bounds_mm'];ex=meta['expected'];size=[b[1][i]-b[0][i] for i in range(3)];vol=sum(x['volume_mm3'] for x in res['solids']);area=sum(x['area_mm2'] for x in res['faces']);tol=meta['absolute_tolerance']
  row.update({'actual_size_mm':size,'actual_volume_mm3':vol,'actual_area_mm2':area,'solid_count':res['solid_count'],'face_count':res['face_count'],'kernel':res['kernel'],'source_unit_names':res['source_unit_names'],'transfer_target_mm_per_unit':res['transfer_target_mm_per_unit'],'manufacturing_release_allowed':res['manufacturing_release_allowed']})
  assert res['source_unit_names']['length']==(['INCH'] if ex['file_length_unit']=='in' else ['millimetre']) and res['transfer_target_mm_per_unit']==1.0,row
  assert all(abs(a-e)<=tol for a,e in zip(size,ex['size'])) and abs(vol-ex['volume'])<=tol and abs(area-ex['area'])<=tol and res['solid_count']==1 and res['face_count']==6 and not res['manufacturing_release_allowed'],row
  try:inspect_isolated(p,'0'*64)
  except ValueError: row['wrong_revision_rejected']=True
  else:raise AssertionError('wrong revision accepted')
 else:
  doc=ezdxf.readfile(p);lines=[e for e in doc.modelspace() if e.dxftype()=='LINE'];ends=[tuple(x) for l in lines for x in [l.dxf.start,l.dxf.end]];length=sum(math.dist(tuple(l.dxf.start),tuple(l.dxf.end)) for l in lines);row.update({'line_count':len(lines),'length_mm':length,'endpoints_mm':ends,'insunits':doc.units})
  assert len(lines)==4 and doc.units==4 and abs(length-meta['expected']['length_by_layer']['CUT'])<1e-8,row
 row['passed']=True;rows.append(row);print(key,'PASS',flush=True)
# A distinct interpretation needs both exact file identity and endpoint threshold in cache key.
a,b=rows[-2:];assert a['sha256']==b['sha256'];cache={};checks=[]
for t,expected in [(0.01,2),(0.11,0),(0.01,2)]:
 key=(a['sha256'],t);hit=key in cache
 if not hit:
  points=a['endpoints_mm'];cache[key]=sum(not any(i!=j and math.dist(v,w)<=t for j,w in enumerate(points)) for i,v in enumerate(points))
 actual=cache[key];assert actual==expected;checks.append({'threshold_mm':t,'unmatched_ends':actual,'expected':expected,'cache_hit':hit})
assert [c['cache_hit'] for c in checks]==[False,False,True]
report={'source_revision':'v0.2.0','manifest_sha256':sha(manifest),'license_url':'https://github.com/Coreyk888/cad-geometry-test-suite/blob/v0.2.0/LICENSE','rows':rows,'cache_policy_demonstration':checks,'limitations':'4 STEP representations of one box, 2 DXF identical bytes. Cache example is a standalone diagnostic, not integration with production DXF or CAM. No new corpus drawings.'}
args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS: 4 STEP, 4 incorrect hash rejects, 2 DXF and 3 cache sequence checks')
