"""One fixed datum correction: compare exact latest bound old/new bundles."""
from pathlib import Path
import math,json,hashlib,copy,sys
from PIL import Image
import numpy as np
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def files(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
def compare(old,new):
 old,new=Path(old),Path(new)
 a=json.loads((old/'annotations.json').read_text());b=json.loads((new/'annotations.json').read_text())
 assert a['source']['pdf_sha256']=='c3dd3779131ee450486f7778f7c81c7f8a1e4d6954dce628b0b83c6017aec12d'
 assert b['source']['supersedes_pdf_sha256']==a['source']['pdf_sha256']
 assert a['counts']==b['counts'] and a['ocr_spans']==b['ocr_spans'] and a['arrow_tips']==b['arrow_tips']
 assert [(x['id'],x['seqno']) for x in a['ocr_spans']]==[(x['id'],x['seqno']) for x in b['ocr_spans']]
 assert [(x['id'],x['seqno']) for x in a['arrow_tips']]==[(x['id'],x['seqno']) for x in b['arrow_tips']]
 assert len(a['objects'])==len(b['objects'])
 changed=[];datum=None
 for x,y in zip(a['objects'],b['objects']):
  assert x['id']==y['id']
  if x!=y:
   changed.append(x['id']);z=copy.deepcopy(y);datum=z.pop('datum_orientation_witness')
   assert x==z and x['id']=='datum_A'
 assert changed==['datum_A']
 fa,fb=files(old),files(new);assert fa.keys()==fb.keys()
 changed_files=sorted(k for k in fa if fa[k]!=fb[k]);assert changed_files==['annotations.json','overlay.png','sheet.png']
 assert a['page'].keys()==b['page'].keys()
 assert {k:v for k,v in a['page'].items() if k!='sheet_image_sha256'}=={k:v for k,v in b['page'].items() if k!='sheet_image_sha256'}
 for k in ('requirements_sha256','related_specification_sha256','step_sha256','regenerated_pdf_exact'):
  assert a['source'][k]==b['source'][k]
 ga,gb=a['source']['generator_sha256'],b['source']['generator_sha256']
 changed_sources=[k for k in sorted(ga.keys()|gb.keys()) if ga.get(k)!=gb.get(k)]
 assert set(changed_sources)=={'drawing.py','check.py','datum_planar_witness.py','annotate_roughness_0063_0073.py','verify_bundle_roughness_0063.py'}
 # Actual dataset images at native 180dpi: one approved datum region only.
 pix=np.array(Image.open(old/'sheet.png').convert('RGB'));p2=np.array(Image.open(new/'sheet.png').convert('RGB'));assert pix.shape==p2.shape
 d=np.any(pix!=p2,axis=2);changed_pixels=int(d.sum());box=[404.95,278.45,409.05,282.65];sc=a['page']['dpi']/25.4
 x0,y0=map(lambda z:math.floor(z*sc),box[:2]);x1,y1=map(lambda z:math.ceil(z*sc)+1,box[2:]);d[y0:y1,x0:x1]=False;assert changed_pixels>0 and not d.any()
 return {'old_annotation_sha256':sha(old/'annotations.json'),'new_annotation_sha256':sha(new/'annotations.json'),'old_pdf_sha256':a['source']['pdf_sha256'],'new_pdf_sha256':b['source']['pdf_sha256'],'counts':b['counts'],'changed_object_ids':changed,'unchanged_other_objects':len(b['objects'])-1,'actual_datum_added_metadata':datum,'all_ocr_spans_and_crops_equal':True,'all_arrow_tips_and_operator_seqnos_equal':True,'all_text_operator_seqnos_equal':True,'changed_bundle_files':changed_files,'unchanged_bundle_files':len(fa)-len(changed_files),'changed_generator_sources':{k:{'before':ga.get(k),'after':gb.get(k)} for k in changed_sources},'native_dataset_raster':{'dpi':a['page']['dpi'],'changed_pixels':changed_pixels,'outside_roi':0},'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=compare(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
