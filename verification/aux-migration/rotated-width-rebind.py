import json,hashlib,math
from pathlib import Path
import fitz
from pypdf import PdfReader
from pypdf.generic import ContentStream
import numpy as np
R=Path(__file__).resolve().parents[1]
old=R/'preview25-exact';new=R/'preview26-corrected218'
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
results=[]
for name,seqno,expected in [('0051',13,.24),('0243',469,.20)]:
 oldreport=json.load(open(old/'verification/preview25'/f'{name}-rotated-width-review.json'))
 rows=[next(x for x in json.load(open(root/'examples/corpus-v1.json'))['sheets'] if x['id'].endswith('.'+name)) for root in (old,new)]
 paths=[root/row['pdf'] for root,row in zip((old,new),rows)]
 assert sha(paths[0])==oldreport['pdf_sha256']
 assert all(sha(path)==row['pdf_sha256'] for path,row in zip(paths,rows))
 def get_ops(path):
  rd=PdfReader(path); ops=ContentStream(rd.pages[0].get_contents(),rd).operations
  starts=[i for i,(a,op) in enumerate(ops) if op==b'cm' and len(a)==6 and all(abs(float(x)-y)<1e-5 for x,y in zip(a,oldreport['rotation_ctm']))]
  assert len(starts)==1
  i=starts[0];j=next(k for k in range(i+1,len(ops)) if ops[k][1]==b'Q')
  return [(str(a),op.decode()) for a,op in ops[i:j+1]],i
 a,ia=get_ops(paths[0]);b,ib=get_ops(paths[1]);assert a==b
 docs=[fitz.open(p) for p in paths]
 groups=[[dr for dr in doc[0].get_drawings() if dr.get('seqno')==seqno] for doc in docs]
 assert all(len(g)==1 for g in groups); dr0,dr1=[g[0] for g in groups]
 assert dr0==dr1
 rect=fitz.Rect(dr1['rect']);rect.x0-=9;rect.y0-=9;rect.x1+=9;rect.y1+=9
 pix=[doc[0].get_pixmap(dpi=1200,clip=rect,colorspace=fitz.csGRAY,alpha=False) for doc in docs]
 assert pix[0].samples==pix[1].samples and pix[0].width==pix[1].width and pix[0].height==pix[1].height
 # Exact unchanged screen pixel window (includes complete selected stroke); explicit old empirical widths preserved.
 results.append({'id':rows[1]['id'],'old_pdf_sha256':sha(paths[0]),'new_pdf_sha256':sha(paths[1]),'old_operator_index':ia,'new_operator_index':ib,'operators_equal':True,'drawing_seqno':seqno,'full_selected_draw_record_equal':True,'clip_mm':[round(v*25.4/72,5) for v in rect],'dpi':1200,'raster_pixels':pix[0].width*pix[0].height,'raster_sha256':hashlib.sha256(pix[0].samples).hexdigest(),'raster_exact':True,'old_measured_width_nominal_mm':expected,'old_pdf_proof_sha256':sha(old/'verification/preview25'/f'{name}-rotated-width-review.json'),'interpretation':'False selected extractor candidate, unchanged physical region not general sheet or print conformance.'})
 for doc in docs:doc.close()
print(json.dumps({'scope':'exact before/after selected rotated candidate content and raster; old actual measurement valid in unchanged region only','manufacturing_release_allowed':False,'rows':results},ensure_ascii=False,indent=2))
