"""Actual PDF mutations, independently anchored to section regions.
Pass --before DIR to compare original historic PDFs as well.
"""
import argparse,json,sys,tempfile,hashlib
from pathlib import Path
import fitz
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream,FloatObject,NameObject
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from pdf_section_line_weights import audit,PROFILES,U
from verify_corpus import checked
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def signature(p):
 with fitz.open(str(p)) as d:
  pg=d[0];return pg.rect,pg.get_text('words'),[(x['type'],x['items'],x.get('level'),x.get('dashes')) for x in pg.get_drawings(extended=True)]
def mutate(src,out,case,cfg):
 r=PdfReader(src);w=PdfWriter(clone_from=r);page=w.pages[0];cs=ContentStream(page.get_contents(),w)
 stack=[0];index=0;changed=0
 for operands,op in cs.operations:
  if op==b'q':stack.append(stack[-1])
  elif op==b'Q':stack.pop()
  elif op in (b'W',b'W*'):index+=1;stack[-1]=index
  if op!=b'w':continue
  v=float(operands[0])/U;new=None
  if stack[-1] and abs(v-cfg['thin'])<.005:
   if case=='old_all':new=.18
   elif case=='last_hatch_thick' and stack[-1]==len(cfg['clips']):new=cfg['main']
   elif case=='first_hatch_unequal' and stack[-1]==1:new=cfg['thin']-.01
  elif not stack[-1]:
   if case=='contour_thin' and abs(v-cfg['main'])<.005:new=cfg['thin']
   elif case=='axis_ratio_below' and abs(v-cfg['axis'])<.005:new=cfg['main']/3-.005
  if new is not None and abs(v-new)>1e-5:operands[0]=FloatObject(new*U);changed+=1
 assert changed,case
 page[NameObject('/Contents')]=w._add_object(cs)
 with out.open('wb') as f:w.write(f)
 return changed
p=argparse.ArgumentParser();p.add_argument('--before',type=Path);args=p.parse_args()
manifest=json.loads((ROOT/'examples/corpus-v1.json').read_text())
rows={r['id'][-4:]:r for r in manifest['sheets'] if r['id'][-4:] in PROFILES}
report=dict(positive=[],historic_rejected=[],negative=[],integrated_rejections=[],manufacturing_release_allowed=False,native_kompas_tested=False)
with tempfile.TemporaryDirectory() as d:
 tmp=Path(d)
 for sid,cfg in PROFILES.items():
  row=rows[sid];src=ROOT/row['pdf'];original=signature(src);old_sha=sha(src);assert old_sha==row['pdf_sha256']
  result=audit(src,sid);assert not result['findings'],result['findings'];report['positive'].append(result)
  if args.before and sid!='0064':
   old=args.before/(sid+'.pdf');a=audit(old,sid)
   assert len([x for x in a['findings'] if x.get('reason')=='gost_2_303_68_ratio'])==len(cfg['clips'])
   assert signature(old)==original
   report['historic_rejected'].append(dict(profile=sid,sha256=sha(old),findings=a['findings'],sections=a['sections'],same_page_text_paths=True))
  for case in ('old_all','last_hatch_thick','first_hatch_unequal','contour_thin','axis_ratio_below'):
   out=tmp/(sid+'-'+case+'.pdf');n=mutate(src,out,case,cfg);assert signature(out)==original
   bad=audit(out,sid);assert bad['findings'],(sid,case)
   if case=='first_hatch_unequal':
    assert all(x['role']=='hatch_0' for x in bad['findings']),bad
    assert [x['reason'] for x in bad['findings']]==['same_type_width_fixed_profile'],bad
   if case=='last_hatch_thick':
    assert all(x['role']==f"hatch_{len(cfg['clips'])-1}" for x in bad['findings']),bad
   report['negative'].append(dict(profile=sid,case=case,changed_width_operators=n,findings=bad['findings'],same_page_text_paths=True))
   if case=='first_hatch_unequal':
    # Rebind PDF hash on isolated copy: genuine corpus path must reject before further geometry work.
    import shutil
    base=tmp/('kit-'+sid);base.mkdir()
    for key in ('step','pdf','requirements'):
     target=base/row[key];target.parent.mkdir(parents=True,exist_ok=True)
     shutil.copyfile(out if key=='pdf' else ROOT/row[key],target)
    changed={**row,'pdf_sha256':sha(out)}
    r=checked({**manifest,'sheets':[changed]},base,Path('/usr/lib/freecad/lib'),'/usr/bin/python3')
    assert r['verified_training_sheets']==0 and 'SECTION_LINE_WEIGHTS:' in r['sheets'][0]['reason'],r
    report['integrated_rejections'].append(dict(profile=sid,case=case,reason='normative_check_before_geometry_and_rebuild'))
  assert sha(src)==old_sha
print(json.dumps(report,ensure_ascii=False,indent=2))
