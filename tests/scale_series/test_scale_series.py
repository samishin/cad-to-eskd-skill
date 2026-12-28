"""Actual PDF scale regions and a masked/replaced scale in a disposable copy."""
from pathlib import Path
from fractions import Fraction
import sys,json,fitz,tempfile
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from scale_series import classify,caption
from pdf_scale import scale_at,compare,PT_PER_MM as U
from pdf_text_normcheck import inspect
for s in ('1:1','1:2,5','2,5:1','4:1','1:1000','100:1'):
    assert classify(s)=='standard_series',s
for s in ('3:1','1:3','2:2','1:2000','0:1','1:0','2,0:1'):
    assert classify(s)=='outside_standard_series',s
assert classify('200:1')=='conditional_large_enlargement_review'
assert classify('2.5:1')=='decimal_separator_review'
assert caption('3:8') is None and caption('Ребро 1: Z вершины 20') is None
p=ROOT/'examples/hlr-0178/SPURV-0178.pdf';records=[]
with fitz.open(p) as d:
    page=d[0]
    hits=page.search_for('2,5:1');assert len(hits)>=3
    for hit in hits:
        box=tuple(z/U for z in fitz.Rect(hit.x0-.5,hit.y0-.5,hit.x1+.5,hit.y1+.5))
        v=scale_at(page,box);assert v==('2,5:1',Fraction(5,2));records.append({'actual_decimal_label':list(box)})
    h=hits[0];b=tuple(z/U for z in fitz.Rect(h.x0-1,h.y0-1,h.x1+1,h.y1+1))
    # Replace the actual printed region, not merely a requirement token.
    page.add_redact_annot(h,fill=(1,1,1));page.apply_redactions(images=0,graphics=0,text=0)
    page.insert_text((h.x0,h.y1-1),'3:1',fontsize=max(5,h.height*.65),fontname='helv',color=(0,0,0))
    try:scale_at(page,b)
    except ValueError as e:assert '3:1' in str(e) or 'единственный масштаб' in str(e);records.append({'actual_scale_replacement_rejected':True})
    else:raise AssertionError('nonstandard scale accepted')
    try:compare('A',('2,5:1',Fraction(5,2)),[('wrong physical length',30,10)])
    except ValueError:records.append({'physical_3_to_1_rejected_under_2_5':True})
    else:raise AssertionError('incorrect physical geometry scale accepted')
assert not any('SCALE' in q['code'] for q in inspect(ROOT/'examples/hlr-0119/SPURV-0119.pdf'))
print(json.dumps({'actual_decimal_caption_count':len(hits),'actual_pdf_and_geometry_records':records,'slope_ratio_not_scale':True,'production_allowed':False},ensure_ascii=False))
