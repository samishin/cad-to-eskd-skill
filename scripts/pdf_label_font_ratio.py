"""Selected actual embedded outline cap-height ratios, not full normal-control.
Unknown/subset ambiguity is review, never assumed correct. Selected local letter ink is separate from full glyph visibility.
"""
import argparse,io,json,re,statistics,math
from pathlib import Path
import fitz
from pdf_table_reference_witness import reference_witness
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
U=72/25.4
DIM=re.compile(r'\s*[Ø⌀R]?[0-9]+(?:[.,][0-9]+)?\s*±\s*[0-9]+(?:[.,][0-9]+)?°?\s*')
LABEL=re.compile(r'([А-Я])[-–]\1(?:\s*\(.*\))?|[А-Я]\s*\(\d+(?:[.,]\d+)?\s*:\s*\d+(?:[.,]\d+)?\)')
def fontname(base):return re.sub(r'^[A-Z]{6}\+','',base)
def select_font(page,name):
    matches={f[0] for f in page.get_fonts(full=True) if fontname(f[3])==name}
    if not matches:
        # MuPDF occasionally truncates native font face names; only accept
        # unique prefix match, never choose between different faces.
        matches={f[0] for f in page.get_fonts(full=True) if fontname(f[3]).startswith(name) and len(name)>10}
    if len(matches)!=1:return None
    try:
        _,_,_,data=page.parent.extract_font(next(iter(matches)))
        if not data:return None
        return TTFont(io.BytesIO(data))
    except Exception:return None  # unsupported/invalid embedded font; no fabricated metric

def heights(page,span,kind,cache):
    name=span['font']
    if name not in cache:cache[name]=select_font(page,name)
    f=cache[name]
    if f is None:return None
    try:
        gs=f.getGlyphSet();em=f['head'].unitsPerEm;values=[]
        for code,gid,origin,box in span['chars']:
            ch=chr(code)
            if kind=='digits' and ch not in '0123456789':continue
            if kind=='letters' and not ('А'<=ch<='Я'):continue
            pen=BoundsPen(gs);gs[f.getGlyphName(gid)].draw(pen)
            if not pen.bounds or gid==0:return None
            value=(pen.bounds[3]-pen.bounds[1])/em*span['size']/U
            if not math.isfinite(value) or value<=0:return None
            values.append(value)
            if kind=='letters' and len(values)==1:break
        return statistics.median(values) if values else None
    except (ValueError,IndexError,KeyError,AttributeError,TypeError):return None

def letter_ink(page,span):
    samples=[]
    for code,gid,origin,box in span['chars']:
        if not ('А'<=chr(code)<='Я'):continue
        rect=fitz.Rect(*box)
        if rect.is_empty:return []
        px=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=rect,colorspace=fitz.csGRAY,alpha=False)
        samples.append(sum(v<145 for v in px.samples_mv))
    return samples

def audit(path):
    out=[]
    with fitz.open(path) as d:
        for i,p in enumerate(d):
            c={};ss=[(s,''.join(chr(v[0]) for v in s['chars']).strip()) for s in p.get_texttrace()];nums=[];labels=[]
            for s,t in ss:
                if DIM.fullmatch(t):
                    h=heights(p,s,'digits',c)
                    if h is not None:nums.append(h)
                if LABEL.fullmatch(t):labels.append((s,t))
            dim=statistics.median(nums) if len(nums)>=3 else None
            for s,t in labels:
                h=heights(p,s,'letters',c);ratio=h/dim if h is not None and dim is not None else None
                witness=reference_witness(p,t,s['bbox'],s['size'])
                classification='confirmed_table_reference_not_image_label' if witness else 'unknown_embedded_metrics_or_sample' if ratio is None else 'requires_font_review' if not 1.7<=ratio<=2.3 else 'selected_ratio_screen_ok'
                ink=letter_ink(p,s)
                out.append({'page':i+1,'label':t,'bbox_mm':[round(q/U,3) for q in s['bbox']],'letter_dark_pixels':ink,'selected_letter_ink_visible':bool(ink) and min(ink)>=3,'label_outline_h_mm':h,'median_dimension_digit_outline_h_mm':dim,'dimension_samples':len(nums),'ratio':ratio,'classification':classification,'table_reference_witness':witness,'scope':'physical embedded glyph outline from text trace; selected local letter raster ink separately; numerical screen threshold is internal, not ЕСКД tolerance'})
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path);a=p.parse_args();print(json.dumps(audit(a.pdf),ensure_ascii=False,indent=2))
