"""Actual source/geometry/metadata falsifications for the corrected datum bundle."""
from pathlib import Path
import tempfile,shutil,json,sys,hashlib,math
import fitz
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/annotation_export'))
from verify_bundle_roughness_0063 import check
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def reject(label,f,rows):
 try:f()
 except (AssertionError,ValueError) as e:
  rows[label]=str(e)[:250] or 'assertion';print('REJECT',label,rows[label],flush=True);return
 raise AssertionError('accepted '+label)
def audit(old,bundle,leaf):
 rows={};old,bundle,leaf=map(Path,(old,bundle,leaf));reject('stale_bound_bundle',lambda:check(old,leaf),rows)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for key in ('wrong_supersedes','inverted_datum_metadata','wrong_coherent_datum_bbox','wrong_witness_source_hash','wrong_arrow_direction'):
   q=t/key;shutil.copytree(bundle,q)
   p=q/'annotations.json';r=json.loads(p.read_text());o=next(x for x in r['objects'] if x['id']=='datum_A')
   if key=='wrong_supersedes':r['source']['supersedes_pdf_sha256']='0'*64
   elif key=='inverted_datum_metadata':o['datum_orientation_witness']['base_support_mm']=[[405.3,282.1],[408.7,282.1]];o['datum_orientation_witness']['apex_mm']=[407,279]
   elif key=='wrong_coherent_datum_bbox':
    # Change both semantic detector bbox and YOLO line coherently; actual
    # physical datum address must still reject it, not just label consistency.
    b=[404,279,412,294];o['symbol_bbox_mm']=b;o['bbox_mm']=b
    sc=r['page']['dpi']/25.4;px=[math.floor(b[0]*sc),math.floor(b[1]*sc),math.ceil(b[2]*sc),math.ceil(b[3]*sc)];o['bbox_px']=px
    W,H=r['page']['pixel_size'];x0,y0,x1,y1=px;classes=(q/'classes.txt').read_text().splitlines();labels=(q/'labels.txt').read_text().splitlines();i=r['objects'].index(o)
    labels[i]=str(classes.index('datum'))+' '+' '.join(f'{v:.9f}' for v in ((x0+x1)/(2*W),(y0+y1)/(2*H),(x1-x0)/W,(y1-y0)/H));(q/'labels.txt').write_text('\n'.join(labels)+'\n')
   elif key=='wrong_witness_source_hash':r['source']['generator_sha256']['datum_planar_witness.py']='0'*64
   else:r['arrow_tips'][0]['direction']=[-v for v in r['arrow_tips'][0]['direction']]
   p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
   reject(key,lambda:check(q,leaf),rows)
  # Rebind exact masked PDF and sheet image so physical raster witness, rather
  # than mere metadata hash, rejects the invisible triangle.
  q=t/'masked_bundle';shutil.copytree(bundle,q);lf=t/'masked_leaf';shutil.copytree(leaf,lf)
  p=lf/'SPURV-0063.pdf';oldp=leaf/'SPURV-0063.pdf';U=72/25.4
  with fitz.open(str(oldp)) as d:
   d[0].draw_rect(fitz.Rect(*[v*U for v in (405,279.3,409,282.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
  r=json.loads((q/'annotations.json').read_text());r['source']['pdf_sha256']=sha(p);sc=r['page']['dpi']/72
  with fitz.open(str(p)) as d:
   px=d[0].get_pixmap(matrix=fitz.Matrix(sc,sc),alpha=False);Image.frombytes('RGB',(px.width,px.height),px.samples).save(q/'sheet.png')
  r['page']['sheet_image_sha256']=sha(q/'sheet.png');(q/'annotations.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
  reject('masked_datum_rebound_pdf_and_sheet',lambda:check(q,lf),rows)
 return {'negative_rejections':rows,'negative_count':len(rows),'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['negative_count'])
