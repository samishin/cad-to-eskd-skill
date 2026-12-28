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
 if case=='0084':
  return root/('SPURV-'+case+'.pdf'),root/'requirements.json',[root/('SPURV-'+case+'.step')]
 f=root/'examples/reworked-assembly';return f/('drawing.pdf' if case=='assembly' else 'specification.pdf'),f/'requirements.json',[f/'finished.step',f/'blank.step']

def check(bundle,root):
 doc=json.loads((bundle/'annotations.json').read_text());case=doc['profile'];pdf,req,steps=paths(case,root);r=json.loads(req.read_text());src=doc['source']
 assert case=='0084' and src['pdf_sha256']=='b3dc996b17159fa63490840995933ac1601e935549dcb63c19c2d6f0c25fe0b1' and src['step_sha256']=={'SPURV-0084.step':'ab2227b6aa8eb4776b1b97b820ff1db0b44a39b51e76e63310f8c713fe897d33'} and src['requirements_sha256']=='85a5a1c2215bccf19679cef2f91eed5e7258d776dd488a9d82aecfc409474320','pinned source identity'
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
  paths_by_seq={x['seqno']:x for x in p.get_drawings()};all_arrow_paths=set();emissions=[];pixgray=im.convert('L')
  def ink_mm(q,rad=1):
   x,y=map(round,[q[0]*U*sc,q[1]*U*sc]);return min(pixgray.getpixel((x+i,y+j)) for i in range(-rad,rad+1) for j in range(-rad,rad+1))<145
  for i,a in enumerate(aa):
   assert a['id']==i;path=paths_by_seq[a['seqno']];assert path['type']=='f' and path['fill']==(0.,0.,0.),'arrow not actual filled path'
   verts=[v for it in path['items'] if it[0]=='l' for v in it[1:]]
   x,y=a['tip_mm'];dx,dy=a['direction'];b,c=x-dx*2.7,y-dy*2.7
   expected=[(x,y),(b-.55*dy,c+.55*dx),(b+.55*dy,c-.55*dx)]
   assert all(any(math.dist((v.x/U,v.y/U),q)<.06 for v in verts) for q in expected),'arrow tip/direction changed'
   assert approx(a['bbox_pt'],list(path['rect'])) and approx(a['tip_px'],[x*U*sc,y*U*sc]),'arrow bbox or pixel tip'
   assert ink_mm((x,y),2) and ink_mm((x-dx*1.35,y-dy*1.35),1),'arrow raster not present'
   assert a['seqno'] not in all_arrow_paths;all_arrow_paths.add(a['seqno']);emissions+=a['emission_ids']
   assert len(a['emission_ids'])==1+len(a['coincident_seqnos'])==1+len(a['coincident_groups'])
   for seq in a['coincident_seqnos']:
    assert seq not in all_arrow_paths;all_arrow_paths.add(seq);dp=paths_by_seq[seq];assert dp['type']=='f' and dp['fill']==(0.,0.,0.) and approx(a['bbox_pt'],list(dp['rect'])),'overprint path mismatch'
    vv=[v for it in dp['items'] if it[0]=='l' for v in it[1:]];assert all(any(math.dist((v.x/U,v.y/U),q)<.06 for v in vv) for q in expected),'overprint geometry mismatch'
  assert sorted(emissions)==list(range(53)) and len(all_arrow_paths)==53,'all raw arrow emissions represented'
  duplicates=[a for a in aa if a['coincident_seqnos']];assert len(duplicates)==1 and math.dist(duplicates[0]['tip_mm'],[73,347])<.055 and duplicates[0]['coincident_groups']==[11] and duplicates[0]['group']==10,'coincident arrow source'
  by={o['id']:o for o in objects};assert by['mount_x_pitch']['shared_arrow_ids']==[duplicates[0]['id']] and duplicates[0]['id'] in by['mount_x_origin']['arrow_ids'],'shared arrow semantic link'
  # Verify equal-valued dimension addresses and asymmetric bores without trusting exporter group identifiers.
  for id,nominal,pointer,span,tip in [('left_ear_width',20,'/ear_x_left',4,(97,26)),('right_ear_width',20,'/ear_x_right',6,(169,26)),('left_bore',16,'/left_bore/diameter',22,(433,47)),('right_bore',20,'/right_bore/diameter',24,(557,43)),('counterbore',24,'/right_counterbore/diameter',26,(578,39))]:
   o=by[id];assert o['fields']['nominal']==nominal and pointer in o['requirement_refs'] and span in o['span_ids'] and any(math.dist(aa[i]['tip_mm'],tip)<.055 for i in o['arrow_ids']),('semantic address',id)
  for id,fit,dev,sid in [('left_bore','H7',.018,23),('right_bore','H8',.033,25)]:
   o=by[id];assert o['fields']['fit']==fit and o['fields']['upper_deviation']==dev and o['fields']['lower_deviation']==0 and sid in o['span_ids'],'fit fields differ'

  # New independent roughness physical semantic association: exact local symbol, arrow and same source requirement.
  for ident,anchor,tip,elbow,ref,nominal in [
      ('left_ra',(345,72.5),(403,79),(373,72.5),'/left_bore/Ra',1.6),
      ('right_ra',(516,61),(465,43),(516,61),'/right_bore/Ra',1.6),
      ('counterbore_ra',(515,115),(485,87),(515,115),'/right_counterbore/Ra',3.2)]:
   o=by[ident];assert o['fields']['nominal']==nominal and o['requirement_refs']==[ref] and approx(o['symbol_anchor_mm'],anchor),'roughness physical symbol or requirement address'
   x,y=anchor
   assert approx(o['symbol_bbox_mm'],[x-2.5,y-7.8,x+24,y]),'roughness true graphic bounds'
   assert len(o['arrow_ids'])==1,'one surface arrow';a=aa[o['arrow_ids'][0]];m=math.dist(tip,elbow);direction=[(tip[k]-elbow[k])/m for k in range(2)]
   assert approx(a['tip_mm'],tip) and approx(a['direction'],direction),'roughness surface arrow association'
  # Exact physical orientation of the addressed planar datum, distinct from derived-axis symbol.
  from pathlib import Path as _Path
  import sys as _sys
  _sys.path.insert(0,str(root))
  from datum_planar_witness import check as _datum_check
  assert _datum_check(p,'0084') and by['datum_A']['datum_triangle_vertices_mm']==[[509.3,143],[512.7,143],[511,146.1]],'datum geometry annotation'
  # Physical paths of datum triangles are intentionally not arrow-tip targets.
  filled=[d for d in paths_by_seq.values() if d['type']=='f' and d['fill']==(0.,0.,0.)];assert len(filled)==55,'triangle/path census changed'
  for o in objects:
   assert o['text_bbox_mm']==[round(v/U,6) for v in union([ss[i]['bbox_pt'] for i in o['span_ids']])] or approx(o['text_bbox_mm'],[v/U for v in union([ss[i]['bbox_pt'] for i in o['span_ids']])]),'text group bbox mismatch'
   expected_bbox=union([ss[i]['bbox_pt'] for i in o['span_ids']]);shape=o.get('symbol_bbox_mm')
   if shape and o['kind'] in ('datum','feature_control_frame'):expected_bbox=[v*U for v in shape]
   elif shape and o['kind']=='roughness':expected_bbox=union([expected_bbox,[v*U for v in shape]])
   expected_px=[max(0,math.floor(expected_bbox[0]*sc)),max(0,math.floor(expected_bbox[1]*sc)),min(im.width,math.ceil(expected_bbox[2]*sc)),min(im.height,math.ceil(expected_bbox[3]*sc))]
   assert expected_px==o['bbox_px'] and approx(o['bbox_mm'],[v/U for v in expected_bbox]),('object bbox altered',o['id'])
  # Stamp true extents and blank field 9; note: no fake text annotation for empty cell.
  assert not p.get_text(clip=fitz.Rect(*[v*U for v in [540,400,588,414]])).strip(),'stamp graph9 not empty'
  assert {o['fields'].get('field') for o in objects if o['kind']=='title_value'}=={'designation','revision','name','material','scale','mass','sheet_number','sheet_count','format'},'stamp semantic fields'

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
 assert doc['counts']['raw_arrow_emissions']==53 and doc['counts']['coincident_arrow_overprints']==1 and doc['counts']['objects']==len(objects) and doc['counts']['ocr_spans']==len(ss) and doc['counts']['arrows']==len(aa) and doc['counts']['yolo_rows']==len(labels)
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
   new=Path(td)/'bundle';subprocess.run([sys.executable,str(Path(__file__).with_name('annotate.py')),d['profile'],str(a.root),str(new)],check=True,capture_output=True,text=True);compare(a.bundle,new)
 print(json.dumps(d['counts'],ensure_ascii=False))
