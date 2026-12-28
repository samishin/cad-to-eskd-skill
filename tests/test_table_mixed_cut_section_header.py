"""Selected mixed reference column in real 0269; don't suppress actual image headings."""
from pathlib import Path
import sys,tempfile,fitz,json,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from pdf_table_reference_witness import reference_witness,_spans,U
from pdf_text_normcheck import inspect
p=R/'examples/hlr-0269/SPURV-0269.pdf';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d16b187f5eded13c59ca05220eee16074033da87f9c460d763d70d6ef374ce1a'
with fitz.open(p) as d:
 pg=d[0];refs={s['text']:s for s in _spans(pg) if s['text'] in ('А-А','Б-Б') and s['bbox'][1]/U>400};assert len(refs)==2
 for s in refs.values():w=reference_witness(pg,s['text'],s['bbox'],s['size']);assert w and w['column_header']=='Разрез/сечение' and w['rendered_rule_samples']==74
 for s in _spans(pg):
  if s['text'] in refs and s['bbox'][1]/U<400:assert reference_witness(pg,s['text'],s['bbox'],s['size']) is None
 assert not inspect(p)
 n=[]
 with tempfile.TemporaryDirectory() as td:
  for name,box in [('header',(534,424.4,594,434.6)),('row_grid',(533.1,445.6,594.9,446.4)),('actual_heading',(542,225,558,237)),('cell_text',(559,449.1,569,455.1))]:
   x=Path(td)/'mask.pdf';q=fitz.open(p);q[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);q.save(x);q.close()
   with fitz.open(x) as q:
    s=refs['Б-Б'];assert reference_witness(q[0],s['text'],s['bbox'],s['size']) is None,name;n.append(name)
 print(json.dumps({'actual_positive_reference_cells':2,'actual_headings_not_excluded':2,'same_text_physical_negative_cases':n,'manufacturing_release_allowed':False},ensure_ascii=False))
