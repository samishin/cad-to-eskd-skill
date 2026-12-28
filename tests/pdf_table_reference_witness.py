"""Actual five real drawing grids plus raster masks. Review classification only."""
from pathlib import Path
import sys,json,tempfile,fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from pdf_table_reference_witness import reference_witness,U
from pdf_label_font_ratio import audit
from pdf_text_normcheck import inspect

def witnesses(p):
 return [(s['text'],reference_witness(p,s['text'],s['bbox'],s['size'])) for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] if reference_witness(p,s['text'],s['bbox'],s['size'])]

def check():
 m=json.loads((ROOT/'examples/corpus-v1.json').read_text());q={r['id'][-4:]:ROOT/r['pdf'] for r in m['sheets']}
 count=0
 for i,n in [('0045',2),('0139',3),('0148',3),('0164',2),('0177',2)]:
  with fitz.open(q[i]) as d:w=witnesses(d[0]);assert len(w)==n,(i,w);count+=n
  assert sum(a['classification']=='confirmed_table_reference_not_image_label' for a in audit(q[i]))==n
  assert not any(a['code']=='IMAGE_LABEL_SIZE_RATIO' for a in inspect(q[i]))
 with tempfile.TemporaryDirectory() as td:
  # Overlay masks preserve the original vector/text stream. The grid witness must
  # still fail closed when a rule, header, or matching heading is hidden.
  for i,B in enumerate([(505-.4,257,505+.4,293),(516,259,535,266),(135,177,154,190)]):
   p=Path(td)/f'mask-{i}.pdf'
   with fitz.open(q['0139']) as d:
    page=d[0];page.draw_rect(fitz.Rect(*(v*U for v in B)),color=None,fill=(1,1,1),overlay=True);d.save(p)
   with fitz.open(p) as d:w=witnesses(d[0]);assert len(w)==(2 if i==2 else 0),(i,w)
   assert any(a['code']=='IMAGE_LABEL_SIZE_RATIO' for a in inspect(p))
  for i,B in enumerate([(360,280,381,287),(434,30,450,42),(366,290,375,296),(341,278,343,305)]):
   p=Path(td)/f'depth-mask-{i}.pdf'
   with fitz.open(q['0164']) as d:
    d[0].draw_rect(fitz.Rect(*(v*U for v in B)),color=None,fill=(1,1,1),overlay=True);d.save(p)
   with fitz.open(p) as d:w=witnesses(d[0]);assert not any(x[0]=='А-А' for x in w),(i,w)
   assert any(a['code']=='IMAGE_LABEL_SIZE_RATIO' for a in inspect(p))
  for i,B in enumerate([(277,355,279,385),(320,358,337,365),(99,265,115,277)]):
   p=Path(td)/f'wide-column-mask-{i}.pdf'
   with fitz.open(q['0177']) as d:
    d[0].draw_rect(fitz.Rect(*(v*U for v in B)),color=None,fill=(1,1,1),overlay=True);d.save(p)
   with fitz.open(p) as d:w=witnesses(d[0]);assert not any(x[0]=='В-В' for x in w),(i,w)
   assert any(a['code']=='IMAGE_LABEL_SIZE_RATIO' for a in inspect(p))
 # The two apparent non-table small-scale captions are physically 7mm
 # letters versus 3.5mm numerals. Only the exact visible witness suppresses
 # the low-confidence text font-size flag.
 for i in ('0060','0143'):
  cap=next(a for a in audit(q[i]) if a['label']=='Д (5:1)')
  assert cap['classification']=='selected_ratio_screen_ok' and cap['selected_letter_ink_visible']
  assert not any(x['code']=='IMAGE_LABEL_SIZE_RATIO' and '(5:1)' in x['text'] for x in inspect(q[i]))
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'masked-real-letter.pdf'
   with fitz.open(q[i]) as d:
    span=next(s for s in d[0].get_texttrace() if ''.join(chr(c[0]) for c in s['chars']).strip()=='Д (5:1)')
    box=next(c[3] for c in span['chars'] if chr(c[0])=='Д')
    rect=fitz.Rect(*box);rect+=(-.4,-.4,.4,.4)
    d[0].draw_rect(rect,color=None,fill=(1,1,1),overlay=True);d.save(path)
   assert any(x['code']=='IMAGE_LABEL_SIZE_RATIO' and '(5:1)' in x['text'] for x in inspect(path))
 print(json.dumps({'actual_table_reference_cells':count,'actual_mask_cases_rejected':10,'physical_non_table_captions_confirmed':2,'masked_physical_captions_rejected':2,'production_allowed':False},ensure_ascii=False))
if __name__=='__main__':check()
