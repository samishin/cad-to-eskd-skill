"""Actual 0065 annotation mutations; no source STEP/PDF edits."""
from pathlib import Path
import tempfile,shutil,json
from PIL import Image,ImageDraw
from verify_wave import verify,sha,ROOT
bundle=Path(__file__).parent/'0065';source=ROOT/'examples/hlr-0065'
def mutate(name,d,folder):
 by={q['id']:q for q in d['objects']}
 if name=='pdf_hash':d['source']['pdf_sha256']='0'*64
 elif name=='requirement_address':by['seat_fit']['requirement_refs']=['/mounts/centers']
 elif name=='arrow_direction':d['arrow_tips'][0]['direction']=[1,1]
 elif name=='arrow_owner':d['arrow_tips'][0]['object_id']='bottom_datum'
 elif name=='ocr_bbox':d['ocr_spans'][0]['bbox_pt'][0]+=.5
 elif name=='ocr_crop':
  s=d['ocr_spans'][0];p=folder/s['crop'];im=Image.open(p).convert('RGB');ImageDraw.Draw(im).rectangle((0,0,im.width//2,im.height-1),fill=(255,255,255));im.save(p);s['crop_sha256']=sha(p)
 elif name=='yolo_bbox':
  p=folder/'labels.txt';ls=p.read_text().splitlines();a=ls[0].split();a[1]=str(float(a[1])+.02);ls[0]=' '.join(a);p.write_text('\n'.join(ls)+'\n')
 elif name=='general_ra_anchor':by['general_ra']['symbol_anchor_mm']=[524,23]
 elif name=='seat_ra_anchor':by['seat_ra']['symbol_anchor_mm']=[440,106]
 elif name=='seat_ra_wrong_tip':by['seat_ra']['surface_tip_xyz_mm']=[45,30,11]
 elif name=='datum_inverted':by['bottom_datum']['datum_triangle_vertices_mm']=[[420,265],[418.3,268.1],[421.7,268.1]]
 elif name=='table_wrong_address':by['cell_1_X']['fields']['nominal_mm']=80
 elif name=='thread_pitch':by['internal_thread']['fields']['pitch_mm']=1.25
 elif name=='depth_swap':by['full_thread_extent']['fields']['nominal']=12
 else:raise ValueError(name)
 (folder/'annotations.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 d=verify(bundle,source);out=[]
 for n in ('pdf_hash','requirement_address','arrow_direction','arrow_owner','ocr_bbox','ocr_crop','yolo_bbox','general_ra_anchor','datum_inverted','table_wrong_address','thread_pitch','depth_swap','seat_ra_anchor','seat_ra_wrong_tip'):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'bundle';shutil.copytree(bundle,f);v=json.loads((f/'annotations.json').read_text());mutate(n,v,f)
   try:verify(f,source)
   except (AssertionError,ValueError,KeyError) as e:out.append({'mutation':n,'rejected':True,'reason':str(e)[:200]})
   else:raise AssertionError('accepted invalid annotation '+n)
 print(json.dumps({'status':'exact_final_pdf_educational_annotation_only','source_pdf_sha256':d['source']['pdf_sha256'],'counts':d['counts'],'negative_mutations':out,'manufacturing_release_allowed':False,'model_training_run':False},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
