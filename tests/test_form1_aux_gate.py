"""Actual migrated PDF positive and intentionally damaged copy rejection tests."""
from pathlib import Path
import tempfile,sys,json,fitz
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from pdf_form1_aux_gate import review,U
rows={r['id'].split('.')[-1]:r for r in json.loads((root/'examples/corpus-v1.json').read_text())['sheets']}
def source(sid):return root/rows[sid]['pdf']
def designation(sid):
 r=rows[sid];f=(root/r['pdf']).parent/'requirements.json';q=json.loads((f if f.is_file() else root/r['requirements']).read_text());return q.get('drawing_designation',r['id'])
def must_fail(f,name):
 try:f()
 except ValueError as e:print('NEGATIVE',name,str(e))
 else:raise AssertionError('accepted invalid '+name)
for sid in ('0012','0013','0018','0052','0059','0074','0241','0245'):
 x=review(source(sid),designation(sid));assert x['status']=='CHECKED_SELECTED_GRAPH19_26' and x['register_cells']==7 and x['ink_line_witnesses']==351 and not x['manufacturing_release_allowed'];print('POSITIVE',sid,x['ink_glyph_witnesses'])
must_fail(lambda:review(source('0074'),'СПУРВ.0074'),'missing assembly suffix')
must_fail(lambda:review(source('0059'),'wrong'),'wrong identity')
must_fail(lambda:review(source('0059'),designation('0059'),document_form='2'),'Form2 excluded')
must_fail(lambda:review(source('0027'),designation('0027')),'absent required')
assert review(source('0027'),designation('0027'),required=False)['status']=='NOT_OBSERVED'
must_fail(lambda:review(source('0010'),designation('0010')),'unsupported A4 full register context')
with tempfile.TemporaryDirectory() as td:
 def variant(name,mutate):
  p=Path(td)/(name+'.pdf')
  with fitz.open(source('0059')) as d:mutate(d);d.save(p)
  must_fail(lambda:review(p,designation('0059')),name)
 variant('rotated-page',lambda d:d[0].set_rotation(90))
 variant('multipage',lambda d:d.new_page())
 variant('extra-register-cell',lambda d:d[0].draw_rect(fitz.Rect(*(v*U for v in (8,78,20,138))),color=(0,0,0),width=.35*U))
 def maskbox(d,r):d[0].draw_rect(fitz.Rect(*(v*U for v in r)),color=None,fill=(1,1,1),overlay=True)
 variant('hidden-field26',lambda d:maskbox(d,(21,6,89,18)))
 variant('hidden-upper-label',lambda d:maskbox(d,(8.2,129,12.9,187)))
 variant('hidden-line',lambda d:maskbox(d,(12.6,129,13.4,187)))
 variant('foreign-text',lambda d:d[0].insert_text((25*U,10*U),'FOREIGN',fontname='helv',fontsize=8))
print('PASS: 8 exact positives, 12 rejection cases, explicit absent diagnostic; no production claim.')
