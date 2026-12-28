"""Measure outline cap height before selecting a renderer's point size.
A diagnostic, not a proof of ГОСТ compliance or font licensing.
"""
from pathlib import Path
import argparse, hashlib, json, math
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen


def measure(path, cap_mm, required_text='', expected_sha=None):
    p=Path(path);digest=hashlib.sha256(p.read_bytes()).hexdigest()
    if expected_sha is not None and digest!=expected_sha:raise ValueError('Несовпадение ревизии шрифта.')
    if not math.isfinite(cap_mm) or cap_mm<=0:raise ValueError('Высота прописной буквы должна быть положительной.')
    with TTFont(p) as font:
        cmap=font.getBestCmap();glyphs=font.getGlyphSet();em=font['head'].unitsPerEm
        if ord('А') not in cmap:raise ValueError('Нет кириллической прописной А для калибровки.')
        pen=BoundsPen(glyphs);glyphs[cmap[ord('А')]].draw(pen)
        if not pen.bounds or pen.bounds[3]<=pen.bounds[1]:raise ValueError('У шрифта нет валидного контура А.')
        cap=pen.bounds[3]-pen.bounds[1];missing=sorted({f'U+{ord(c):04X}' for c in required_text if not c.isspace() and ord(c) not in cmap})
        result={'font_sha256':digest,'cap_glyph':'А','cap_units':cap,'units_per_em':em,
                'target_cap_mm':cap_mm,'renderer_font_size_points':cap_mm*em/cap*72/25.4,
                'actual_cap_if_font_size_equals_target_mm':cap_mm*cap/em,'missing_codepoints':missing,
                'status':'missing_glyph' if missing else 'metrics_only','complete_normative_review':False}
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('font',type=Path);parser.add_argument('height_mm',type=float);parser.add_argument('--require-text',default='');parser.add_argument('--expect-sha256');a=parser.parse_args()
    try:
        r=measure(a.font,a.height_mm,a.require_text,a.expect_sha256);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(2 if r['missing_codepoints'] else 0)
    except (ValueError,OSError) as exc:print(json.dumps({'status':'blocked','reason':str(exc)},ensure_ascii=False));raise SystemExit(2)
