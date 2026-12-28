"""Conservative screening for selected written ЕСКД requirements.
Not full normal-control; never rewrite source PDFs automatically.
"""
import json,re,sys
from pathlib import Path
import fitz
from pdf_table_reference_witness import reference_witness
from scale_series import caption as scale_caption
U=72/25.4
def inspect(path):
    findings=[];physical_labels=None
    def overlaps(q,a):
        l=max(q[0],a[0]);t=max(q[1],a[1]);r=min(q[2],a[2]);b=min(q[3],a[3]);inter=max(0,r-l)*max(0,b-t);small=min((q[2]-q[0])*(q[3]-q[1]),(a[2]-a[0])*(a[3]-a[1]));return small>0 and inter/small>.65
    with fitz.open(path) as d:
        for i,p in enumerate(d):
            spans=[s for b in p.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
            lines=[]
            for b in p.get_text('dict')['blocks']:
                if b['type']!=0:continue
                for l in b['lines']:
                    text=''.join(s['text'] for s in l['spans']).strip()
                    lines.append((text,[round(v/U,3) for v in l['bbox']]))
            def issue(code,confidence,txt,box,standard):findings.append({'page':i+1,'code':code,'classification':confidence,'text':txt,'bbox_mm':box,'source':standard})
            headers=[q for q in lines if re.fullmatch(r'Технические требования\s*:?',q[0],re.I)]
            tech=any(re.fullmatch(r'Техническая характеристика\s*:?',q[0],re.I) for q in lines)
            for txt,box in headers:
                if not tech:issue('TT_HEADER_NO_CHARACTERISTICS','requires_context_review',txt,box,'ГОСТ Р 2.316-2023 п.6.9')
            # Standalone Roman label followed by scale and matching callout;
            # flag only this high-confidence paired form, not arbitrary Latin text.
            for txt,box in lines:
                label=re.fullmatch(r'([IVX]+)\s*\(\s*[0-9]+(?:[.,][0-9]+)?\s*:\s*[0-9]+(?:[.,][0-9]+)?\s*\)',txt)
                if label and any(t==label.group(1) for t,_ in lines):
                    issue('ROMAN_IMAGE_LABEL','paired_image_label_not_allowed',txt,box,'ГОСТ Р 2.316-2023 п.5.9')
            # A printed additional-view/cut/detail caption has a different
            # context from a slope ratio or a colon in technical requirements.
            for txt,box in lines:
                cap=scale_caption(txt)
                if cap and cap[2]=='outside_standard_series':
                    issue('IMAGE_SCALE_OUTSIDE_GOST_SERIES','requires_scale_review',txt,box,'ГОСТ 2.302-68 п.2')
                elif cap and cap[2]=='conditional_large_enlargement_review':
                    issue('IMAGE_SCALE_CONDITIONAL_ENLARGEMENT','requires_scale_review',txt,box,'ГОСТ 2.302-68 п.4')
                elif cap and cap[2]=='decimal_separator_review':
                    issue('IMAGE_SCALE_DECIMAL_SEPARATOR','requires_notation_review',txt,box,'ГОСТ 2.302-68 п.2')
            # Only explicit technical requirement clauses with missing mm,
            # not all dimension numbers. A line may be a wrap; inspect context.
            for txt,box in lines:
                if re.match(r'^\s*\d+\.\s*.*линейн\w*\s*±\s*\d+(?:[.,]\d+)?',txt,re.I):
                    q=re.search(r'линейн\w*\s*±\s*\d+(?:[.,]\d+)?\s*мм',txt,re.I)
                    if not q:issue('TT_LINEAR_UNIT_NOT_IN_LINE','requires_context_review',txt,box,'ГОСТ 2.307-2011 п.4.7')
            # Technical requirement position can only be reviewed with a
            # complete addressed block and known stamp. Screen headers wholly
            # left of the standard form1 zone; no claim about ambiguous layouts.
            if p.rect.width/U>210 and p.rect.height/U>297:
                left_limit=p.rect.width/U-190
                flagged=False
                for txt,box in headers:
                    if box[2]<left_limit and box[1]>p.rect.height/U*.45:
                        issue('TT_LEFT_LOWER_POSITION','requires_layout_review',txt,box,'ГОСТ Р 2.316-2023 пп.6.2–6.3');flagged=True
                # Header-free block can still be found by two neighboring
                # numbered independent sentences, not bare table numbers.
                clauses=[(t,b) for t,b in lines if re.match(r'^\s*\d+\.\s*[А-Яа-яЁё]',t) and len(t)>12]
                if not flagged:
                    for t,b in clauses:
                        if not (b[2]<left_limit and b[1]>p.rect.height/U*.45):continue
                        if any(abs(q[0]-b[0])<2 and 1<q[1]-b[1]<15 for _,q in clauses):
                            issue('TT_LEFT_LOWER_POSITION','requires_layout_review',t,b,'ГОСТ Р 2.316-2023 пп.6.2–6.3');break
            # Font size ratio is a heuristic screen only. Actual cap-height,
            # font family, mixed deviation spans, and the declared drawing
            # style require manual confirmation.
            import statistics
            nums=[q for q in spans if re.fullmatch(r'\s*[Ø⌀R]?[0-9]+(?:[.,][0-9]+)?±[0-9]+(?:[.,][0-9]+)?(?:°)?\s*',q['text'])]
            if len(nums)>=3:
                dim_font=statistics.median(q['size'] for q in nums)
                for q in spans:
                    t=q['text'].strip()
                    if re.fullmatch(r'([А-Я])[-–]\1(?:\s*\(.*\))?|[А-Я]\s*\(\d+(?:[.,]\d+)?\s*:\s*\d+(?:[.,]\d+)?\)',t) and q['size']/dim_font<1.7:
                        if reference_witness(p,t,q['bbox'],q['size']) is None:
                            box=[round(v/U,3) for v in q['bbox']]
                            if physical_labels is None:
                                from pdf_label_font_ratio import audit
                                physical_labels=audit(path)
                            witnesses=[v for v in physical_labels if v['page']==i+1 and v['label']==t and overlaps(box,v['bbox_mm'])]
                            # Never discard a lower-level flag unless the exact image
                            # label has a unique better physical outline and raster witness.
                            if len(witnesses)==1 and witnesses[0]['classification']=='selected_ratio_screen_ok' and witnesses[0]['selected_letter_ink_visible']:
                                continue
                            issue('IMAGE_LABEL_SIZE_RATIO','requires_font_review',t,box,'ГОСТ Р 2.316-2023 п.5.10')
    return findings
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    if len(sys.argv)>1:
        print(json.dumps(inspect(Path(sys.argv[1])),ensure_ascii=False,indent=2))
    else:
        m=json.loads((root/'examples/corpus-v1.json').read_text())
        rows=[{'id':r['id'],'pdf_sha256':r['pdf_sha256'],'findings':inspect(root/r['pdf'])} for r in m['sheets']]
        from collections import Counter
        print(json.dumps({'scope':'selected text screen only; flags need context and geometry review; no manufacturing approval','sheets':rows,'counts':dict(Counter(f['code'] for r in rows for f in r['findings']))},ensure_ascii=False,indent=2))
