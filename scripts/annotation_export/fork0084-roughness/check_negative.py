"""Mutations of materialized annotation bundle, source PDF never changed."""
from pathlib import Path
import tempfile,shutil,json,sys
from PIL import Image,ImageDraw
from verify_bundle import check,sha
ROOT=Path(__file__).resolve().parents[3];bundle=ROOT/'verification/annotation-datum-0084/0084';source=ROOT/'examples/hlr-0084'

def mutate(kind,d,folder):
 if kind=='source_hash':d['source']['pdf_sha256']='0'*64
 elif kind=='swapped_fit':
  left=next(o for o in d['objects'] if o['id']=='left_bore');left['fields']['nominal']=20;left['fields']['fit']='H8';left['fields']['upper_deviation']=.033
 elif kind=='swapped_equal_dimension_address':
  a,b=(next(o for o in d['objects'] if o['id']==id) for id in ('left_ear_width','right_ear_width'))
  a['requirement_refs'],b['requirement_refs']=b['requirement_refs'],a['requirement_refs'];a['source_values'],b['source_values']=b['source_values'],a['source_values']
 elif kind=='arrow_direction':d['arrow_tips'][0]['direction']=[1,0]
 elif kind=='ocr_bbox':d['ocr_spans'][0]['bbox_pt'][0]+=.5
 elif kind=='ocr_crop':
  p=folder/d['ocr_spans'][0]['crop'];im=Image.open(p).convert('RGB');ImageDraw.Draw(im).rectangle((0,0,im.width//2,im.height-1),fill=(255,255,255));im.save(p);d['ocr_spans'][0]['crop_sha256']=sha(p)
 elif kind=='overprint_lost':
  a=next(a for a in d['arrow_tips'] if a['coincident_seqnos']);a['coincident_seqnos']=[];a['coincident_groups']=[];a['emission_ids']=a['emission_ids'][:1]
 elif kind=='roughness_stale_anchor':
  o=next(o for o in d['objects'] if o['id']=='left_ra');o['symbol_anchor_mm']=[417,104]
 elif kind=='roughness_wrong_surface':
  a,b=(next(o for o in d['objects'] if o['id']==id) for id in ('left_ra','right_ra'));a['arrow_ids'],b['arrow_ids']=b['arrow_ids'],a['arrow_ids']
 elif kind=='yolo_bbox':
  p=folder/'labels.txt';ls=p.read_text().splitlines();v=ls[0].split();v[1]=str(float(v[1])+.002);ls[0]=' '.join(v);p.write_text('\n'.join(ls)+'\n')
 elif kind=='datum_old_orientation':
  o=next(o for o in d['objects'] if o['id']=='datum_A');o['datum_triangle_vertices_mm']=[[511,143],[509.3,146.1],[512.7,146.1]]
 elif kind=='stamp_value':
  o=next(o for o in d['objects'] if o['fields'].get('field')=='revision');o['fields']['field']='organization'
 else:raise ValueError(kind)
 (folder/'annotations.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 src=check(bundle,source);out=[]
 for name in ('source_hash','swapped_fit','swapped_equal_dimension_address','arrow_direction','ocr_bbox','ocr_crop','overprint_lost','yolo_bbox','stamp_value','roughness_stale_anchor','roughness_wrong_surface','datum_old_orientation'):
  with tempfile.TemporaryDirectory() as td:
   folder=Path(td)/'bundle';shutil.copytree(bundle,folder);doc=json.loads((folder/'annotations.json').read_text());mutate(name,doc,folder)
   try:check(folder,source)
   except (AssertionError,ValueError,KeyError) as e:out.append({'mutation':name,'rejected':True,'reason':str(e)[:200]})
   else:raise AssertionError('accepted invalid annotation: '+name)
 report={'status':'exact_final_pdf_educational_annotation_only','source_pdf_sha256':src['source']['pdf_sha256'],'counts':src['counts'],'negative_mutations':out,'manufacturing_release_allowed':False,'model_training_run':False};(ROOT/'results/0084-annotation-negatives.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
