"""Selected vector/text screen, historical-compatible scope, no physical ink or full conformity claim."""
from pathlib import Path
import hashlib,json,sys,collections,fitz
U=72/25.4
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def close(a,b,t=.12):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def mm(v):return [float(x)/U for x in v]
def text(t):return ''.join(chr(c[0]) for c in t['chars']).strip()
def within(t,box):
 a,b,c,d=mm(t['bbox']);return box[0]-.12<=a<c<=box[2]+.12 and box[1]-.12<=b<d<=box[3]+.12
def scan(root):
 registry=root/'examples/corpus-v1.json';m=json.loads(registry.read_text());out=[]
 for r in m['sheets']:
  path=root/r['pdf'];assert sha(path)==r['pdf_sha256'];pp=json.loads((root/r['requirements']).read_text());rawp=path.with_name('requirements.json');rq=json.loads(rawp.read_text()) if rawp.is_file() else pp
  full=rq.get('drawing_designation',pp.get('drawing_designation',r['id']));src=rawp.relative_to(root).as_posix() if rq.get('drawing_designation') else r['requirements'] if pp.get('drawing_designation') else 'registry.id; exact field2 may require manual authority for СБ';assert isinstance(full,str) and full.startswith(r['id'])
  with fitz.open(path) as d:
   assert len(d)==1;p=d[0];w,h=mm((p.rect.width,p.rect.height));rects=[]
   for x in p.get_drawings():
    if x.get('type')=='s' and len(x['items'])==1 and x['items'][0][0]=='re':rects.append(mm(x['rect']))
   lh=[];y=h-292
   for i,dy in enumerate((60,60,35,25,25,35,25)):
    if i==2:y=h-150
    lh.append([8,y,20,y+dy]);y+=dy
   left=sorted([q for q in rects if abs(q[0]-8)<.12 and abs(q[2]-20)<.12],key=lambda q:q[1]);match=len(left)==7 and all(close(a,b) for a,b in zip(left,lh));aux='MATCHED_POSITION' if match else 'NOT_OBSERVED' if not left else 'REVIEW_POSITION_OR_COUNT'
   traces=p.get_texttrace();g2=[w-125,h-60,w-15,h-45];c2=[text(t) for t in traces if within(t,g2) and text(t).startswith('СПУРВ.') and close(t['dir'],[1,0])];actual2=' '.join(c2);f2='EXACT' if actual2==full else 'REVIEW_IDENTITY'
   a4=abs(w-210)<.2 and abs(h-297)<.2
   if w<h and not a4:box=[w-19,5,w-5,75];direction=[0,-1]
   else:box=[20,5,90,19];direction=[-1,0]
   grid=any(close(x,box,.06) for x in rects);texts=[{'text':text(t),'dir':list(t['dir']),'bbox_mm':mm(t['bbox'])} for t in traces if within(t,box) and text(t)]
   if grid:f26='MATCHED_TEXT_AND_ORIENTATION_ONLY' if len(texts)==1 and texts[0]['text']==full and close(texts[0]['dir'],direction) else 'REVIEW_WRONG_OR_MISSING_TEXT_ORIENTATION'
   else:f26='REVIEW_TEXT_IN_EXPECTED_REGION_NO_RECTANGLE' if texts else 'ABSENT_RECTANGLE_TEXT_NOT_OBSERVED'
   # Native A4 has its own confirmed FreeCAD source proof, not a digital-landscape pass.
   if r['id']=='СПУРВ.0010':f26='REVIEW_NATIVE_A4_SEPARATE'
   out.append({'id':r['id'],'page':1,'pdf_sha256':r['pdf_sha256'],'designation_authority':full,'authority_source':src,'paper_mm':[round(w,3),round(h,3)],'auxiliary':aux,'actual_left_cells_mm':[[round(v,3) for v in x] for x in left],'expected_left_cells_mm':[[round(v,3) for v in x] for x in lh],'field2_actual':actual2,'field2_identity_status':f2,'field26_status':f26,'field26_expected_box_mm':box,'field26_box_recognized':grid,'field26_expected_direction':direction,'field26_actual_text':texts})
 return {'scope':'source-bound preliminary physical-vector/text recognition only; no ink, format applicability or conformity approval','standard':'ГОСТ Р 2.104-2023 Таблица 1; App.Б Б.1, App.В В.1–В.3','source_url':'https://files.stroyinf.ru/Data/816/81679.pdf#page=15','manifest_sha256':sha(registry),'registered':len(out),'auxiliary_counts':dict(collections.Counter(x['auxiliary'] for x in out)),'field26_counts':dict(collections.Counter(x['field26_status'] for x in out)),'field2_counts':dict(collections.Counter(x['field2_identity_status'] for x in out)),'sheets':out,'manufacturing_release_allowed':False,'complete_normative_review':False}
if __name__=='__main__':print(json.dumps(scan(Path(sys.argv[1]).resolve()),ensure_ascii=False,indent=2))
