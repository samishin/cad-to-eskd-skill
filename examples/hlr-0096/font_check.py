"""Physical heights from actual embedded glyph contours in final PDF.
Limited to selected capital/digit witnesses. Not complete normative font certification.
"""
import io,json,hashlib
from pathlib import Path
import fitz
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
ROOT=Path(__file__).resolve().parent
U=72/25.4
def check(path):
    with fitz.open(str(path)) as d:
        p=d[0];records=[]
        fref=[f for f in p.get_fonts() if 'osifont-italic' in f[3].lower()];assert len(fref)==1
        data=d.extract_font(fref[0][0])[3];font=TTFont(io.BytesIO(data));glyphs=font.getGlyphSet();em=font['head'].unitsPerEm
        expect={'А-А':7,'А':7,'Б':7,'Б (5:1)':7,'Г':7,'Г (5:1)':7,'⌀80±0,1':3.5,'42±0,1':3.5}
        for sp in p.get_texttrace():
            text=''.join(chr(c[0]) for c in sp['chars'])
            if text not in expect:continue
            heights=[]
            for code,gid,origin,bbox in sp['chars']:
                ch=chr(code)
                if not (ch.isdigit() or ch.isalpha() and ch.upper()==ch):continue
                pen=BoundsPen(glyphs);glyphs[font.getGlyphName(gid)].draw(pen)
                h=(pen.bounds[3]-pen.bounds[1])/em*sp['size']/U
                assert abs(h-expect[text])<.13,(text,ch,h,expect[text]);heights.append(round(h,6))
            assert heights;records.append({'text':text,'target_mm':expect[text],'outline_heights_mm':heights})
        assert len(records)==9 and set(r['text'] for r in records)==set(expect),len(records)
        return {'scope':'embedded glyph contours, selected capital/digit witnesses only; visible raster checked separately','PDF_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'font_sha256':hashlib.sha256(data).hexdigest(),'records':records}
if __name__=='__main__':
    r=check(ROOT/'SPURV-0096.pdf');(ROOT/'font-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
