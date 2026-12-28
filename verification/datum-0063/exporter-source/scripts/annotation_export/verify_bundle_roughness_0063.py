"""Independent checks of final annotation bundles; no external datasets or OCR model."""
from pathlib import Path
import hashlib,json,math,sys,argparse,tempfile,subprocess
import fitz
from PIL import Image
U=72/25.4

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def union(bs):return [min(b[0] for b in bs),min(b[1] for b in bs),max(b[2] for b in bs),max(b[3] for b in bs)]
def approx(a,b,t=.0002):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def ptr(r,p):
 for k in p.strip('/').split('/'):r=r[int(k)] if isinstance(r,list) else r[k]
 return r

def paths(case,root):
 if case in ('0063','0059'):
  return root/('SPURV-'+case+'.pdf'),root/'requirements.json',[root/('SPURV-'+case+'.step')]
 f=root/'examples/reworked-assembly';return f/('drawing.pdf' if case=='assembly' else 'specification.pdf'),f/'requirements.json',[f/'finished.step',f/'blank.step']

def check(bundle,root):
 doc=json.loads((bundle/'annotations.json').read_text());case=doc['profile'];pdf,req,steps=paths(case,root);r=json.loads(req.read_text());src=doc['source']
 assert src['pdf_sha256']==sha(pdf) and src['requirements_sha256']==sha(req) and src['step_sha256']=={p.name:sha(p) for p in steps},'source hashes mismatch'
 assert doc['manufacturing_release_allowed'] is False,'no release' 
 assert doc['training_only'] is True and doc['split']=='unassigned','training/holdout gate'
 assert doc['part_group_id']==r['designation'],'group split';assert src['related_specification_sha256']==r.get('specification_sha256')
 classes=(bundle/'classes.txt').read_text().splitlines();labels=(bundle/'labels.txt').read_text().splitlines();objects=doc['objects'];ss=doc['ocr_spans'];aa=doc['arrow_tips'];assert len(set(o['id'] for o in objects))==len(objects),'object duplicate'
 assert sorted(v for o in objects for v in o['span_ids'])==list(range(len(ss))),'text coverage'
 assert sorted(v for o in objects for v in o['arrow_ids'])==list(range(len(aa))),'arrow coverage'
 im=Image.open(bundle/'sheet.png').convert('RGB');assert sha(bundle/'sheet.png')==doc['page']['sheet_image_sha256'];assert list(im.size)==doc['page']['pixel_size']
 sc=doc['page']['dpi']/72
 with fitz.open(str(pdf)) as d:
  p=d[0];px=p.get_pixmap(matrix=fitz.Matrix(sc,sc),alpha=False);assert im.size==(px.width,px.height) and im.tobytes()==px.samples,'sheet image not final PDF'
  if case=='0063':
   assert src.get('supersedes_pdf_sha256')=='c3dd3779131ee450486f7778f7c81c7f8a1e4d6954dce628b0b83c6017aec12d','previous exact revision binding'
   assert src['generator_sha256']['datum_planar_witness.py']==sha(root/'datum_planar_witness.py'),'datum witness source changed'
   sys.path.insert(0,str(root))
   from datum_planar_witness import check as datum_check
   local=[o for o in objects if o['id']=='datum_A'];assert len(local)==1 and local[0].get('datum_orientation_witness')==datum_check(p,'0063'),'actual datum orientation metadata'
   expected_box=[403,279,411,294]
   assert local[0]['symbol_bbox_mm']==expected_box and approx(local[0]['bbox_mm'],expected_box),'actual datum complete symbol bbox'
   x0,y0,x1,y1=[v*U*sc for v in expected_box];expected_px=[math.floor(x0),math.floor(y0),math.ceil(x1),math.ceil(y1)]
   assert local[0]['bbox_px']==expected_px,'actual datum pixel bbox'
  traces=p.get_texttrace();assert len(traces)==len(ss)
  for i,(s,t) in enumerate(zip(ss,traces)):
   assert s['id']==i and s['text']==''.join(chr(c[0]) for c in t['chars']) and s['seqno']==t['seqno'],'text trace mismatch'
   actual=union([c[3] for c in t['chars'] if c[0]!=32]);assert approx(actual,s['bbox_pt']),'text bbox altered'
   assert approx([q/U for q in actual],s['bbox_mm'])
   xp=[max(0,math.floor(actual[0]*sc)),max(0,math.floor(actual[1]*sc)),min(im.width,math.ceil(actual[2]*sc)),min(im.height,math.ceil(actual[3]*sc))];assert xp==s['bbox_px']
   cb=[max(0,xp[0]-1),max(0,xp[1]-1),min(im.width,xp[2]+1),min(im.height,xp[3]+1)];assert cb==s['crop_bbox_px']
   overlapping=[v['id'] for v in ss if v['id']!=s['id'] and max(cb[0],v['bbox_px'][0])<min(cb[2],v['bbox_px'][2]) and max(cb[1],v['bbox_px'][1])<min(cb[3],v['bbox_px'][3])];assert s['ocr_eligible']==(not overlapping) and s['overlapping_text_spans']==overlapping,'false OCR crop eligibility'
   c=im.crop(cb);rot=s['crop_rotation_deg'];assert rot in (0,-90,90,180)
   if rot:c=c.rotate(rot,expand=True)
   cp=bundle/s['crop'];saved=Image.open(cp).convert('RGB');assert sha(cp)==s['crop_sha256'] and c.size==saved.size and c.tobytes()==saved.tobytes(),'OCR crop changed'
  paths_by_seq={x['seqno']:x for x in p.get_drawings()}
  for i,a in enumerate(aa):
   assert a['id']==i;path=paths_by_seq[a['seqno']];assert path['type']=='f' and path['fill']==(0.,0.,0.),'arrow not actual filled path'
   verts=[v for it in path['items'] if it[0]=='l' for v in it[1:]]
   x,y=a['tip_mm'];dx,dy=a['direction'];b,c=x-dx*2.7,y-dy*2.7
   expected=[(x,y),(b-.55*dy,c+.55*dx),(b+.55*dy,c-.55*dx)]
   assert all(any(math.dist((v.x/U,v.y/U),q)<.06 for v in verts) for q in expected),'arrow tip/direction changed'
   assert approx(a['bbox_pt'],list(path['rect'])) and approx(a['tip_px'],[x*U*sc,y*U*sc]),'arrow bbox or pixel tip'
 for o in objects:
  assert o['printed_text_parts']==[ss[i]['text'] for i in o['span_ids']],'group text mismatch'
  assert o['source_values']=={p:ptr(r,p) for p in o['requirement_refs']},'requirement source mismatch'
  if 'grouped_ocr' in o:
   q=o['grouped_ocr'];assert q['printed_parts']==o['printed_text_parts'];cp=bundle/q['file'];assert sha(cp)==q['sha256'];im2=im.crop(q['crop_bbox_px']);rot=q['rotation_deg'];im2=im2.rotate(rot,expand=True) if rot else im2;saved=Image.open(cp).convert('RGB');assert im2.size==saved.size and im2.tobytes()==saved.tobytes(),'group crop mismatch'
 expected=[];W,H=im.size
 for o in objects+[dict(a,kind='arrow_tip') for a in aa]:
  x0,y0,x1,y1=o['bbox_px'];assert 0<=x0<x1<=W and 0<=y0<y1<=H,'bbox outside page'
  k=classes.index(o['kind']);expected.append(str(k)+' '+' '.join(f'{v:.9f}' for v in ((x0+x1)/(2*W),(y0+y1)/(2*H),(x1-x0)/W,(y1-y0)/H)))
 assert expected==labels,'YOLO label mismatch'
 assert doc['counts']['objects']==len(objects) and doc['counts']['ocr_spans']==len(ss) and doc['counts']['arrows']==len(aa) and doc['counts']['yolo_rows']==len(labels)
 return doc

def cross_link(a,b):
 assert a['profile']=='assembly' and b['profile']=='spec' and a['part_group_id']==b['part_group_id'] and a['revision']==b['revision'],'assembly/spec split'
 assert a['source']['related_specification_sha256']==b['source']['pdf_sha256'] and a['source']['requirements_sha256']==b['source']['requirements_sha256'] and a['source']['step_sha256']==b['source']['step_sha256'],'assembly/spec identity'
 pos=next(o for o in a['objects'] if o['kind']=='position')['fields'];row={o['fields']['column']:o['fields']['printed'] for o in b['objects'] if o['fields'].get('row')=='assembly_unit'}
 assert int(row['position'])==pos['position'] and row['designation']==pos['designation'] and int(row['quantity'])==pos['quantity'],'position or quantity mismatch'
 return {'part_group_id':a['part_group_id'],'position':pos['position'],'designation':pos['designation'],'quantity':pos['quantity']}

def compare(expected,actual):
 files=lambda p:{str(q.relative_to(p)):sha(q) for q in p.rglob('*') if q.is_file()}
 assert files(expected)==files(actual),'bundle differs from reproducible reference'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('root',type=Path);p.add_argument('--regenerate',action='store_true');a=p.parse_args();d=check(a.bundle,a.root)
 if a.regenerate:
  with tempfile.TemporaryDirectory() as td:
   new=Path(td)/'bundle';subprocess.run([sys.executable,str(Path(__file__).with_name('annotate_roughness_0063_0073.py')),d['profile'],str(a.root),str(new)],check=True,capture_output=True,text=True);compare(a.bundle,new)
 print(json.dumps(d['counts'],ensure_ascii=False))
