"""Physical glyph height / extraction / actual ink diagnostic, not full ESKD review.
Inputs are two already-created PDFs and original fonts. Original files untouched.
"""
from pathlib import Path
import sys,json,hashlib,io,math,copy,subprocess,os
import fitz,numpy as np
from scipy.ndimage import binary_dilation
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as RFont
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
BASE=Path(__file__).resolve().parents[2]; ROOT=Path(os.environ['SPURV_FONT_AUDIT_OUT']).resolve(); ROOT.mkdir(parents=True,exist_ok=True); sys.path.insert(0,str(BASE/'scripts'))
GOST_DIR=Path(os.environ['SPURV_GOST_FONT_DIR']).resolve()
from drawing_font_metrics import measure
U=72/25.4; Z=10 # 720 dpi, approximately 28.35 px/mm
FONTS={'osifont':Path('/usr/share/fonts/truetype/osifont/osifont-italic.ttf'),'GOSTregular':GOST_DIR/'GOST2.304-81TypeA-Regular.ttf','GOSTslanted':GOST_DIR/'GOST2.304-81TypeA-Slanted.ttf'}
def register(key):pdfmetrics.registerFont(RFont(key,str(FONTS[key])))
SRC={k:TTFont(v) for k,v in FONTS.items()}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bounds(f,n):
    g=f.getGlyphSet();p=BoundsPen(g);g[n].draw(p);return p.bounds
def fontname(s):return ''.join(chr(c[0]) for c in s['chars'])
def cap(c):return c.isdigit() or (c.isalpha() and c.upper()==c)
def ink(page,rect):
    p=page.get_pixmap(matrix=fitz.Matrix(Z,Z),clip=rect,colorspace=fitz.csGRAY,alpha=False)
    return np.frombuffer(p.samples,dtype=np.uint8).reshape(p.height,p.width)<145

def glyph_rects(span,embedded,original):
    # get_texttrace chars supply PDF glyph ID, not Unicode cmap alone.
    em=embedded['head'].unitsPerEm; em0=original['head'].unitsPerEm
    dx,dy=span['dir']; nx,ny=dy,-dx; size=span['size']; rec=[]
    for code,gid,origin,bbox in span['chars']:
        c=chr(code)
        if c.isspace():continue
        b=bounds(embedded,embedded.getGlyphName(gid));b0=bounds(original,original.getBestCmap().get(code,'.notdef'))
        if b is None or b0 is None:raise AssertionError(('invisible glyph or .notdef',c,gid))
        ratios=[v/em for v in b];target=[v/em0 for v in b0]
        assert max(abs(a-v) for a,v in zip(ratios,target))<0.0007,('embedded glyph outline bounds mismatch',c,gid,ratios,target)
        x,y=origin;corners=[(x+size*(u*dx+v*nx),y+size*(u*dy+v*ny)) for u in (ratios[0],ratios[2]) for v in (ratios[1],ratios[3])]
        rec.append({'c':c,'gid':gid,'bounds_em':ratios,'height_mm':size*(ratios[3]-ratios[1])/U,'xrange':(min(q[0] for q in corners),max(q[0] for q in corners)),'yrange':(min(q[1] for q in corners),max(q[1] for q in corners))})
    return rec

def make_ref(page,span,key):
    bs=io.BytesIO();cv=canvas.Canvas(bs,pagesize=(page.rect.width,page.rect.height),invariant=True)
    dx,dy=span['dir'];angle=math.degrees(math.atan2(-dy,dx))
    cv.setFont(key,span['size'])
    for code,gid,(x,y),bbox in span['chars']:
        cv.saveState();cv.translate(x,page.rect.height-y);cv.rotate(angle);cv.drawString(0,0,chr(code));cv.restoreState()
    cv.showPage();cv.save();return fitz.open(stream=bs.getvalue(),filetype='pdf')
def span_check(page,span,key,h=None,expected=None,physical_tolerance=.13):
    t=fontname(span);assert expected is None or t==expected,('wrong text',t,expected)
    def fontmatch(name):return ('osifont-italic' in name.lower()) if key=='osifont' else ('gost' in name.lower())
    matches=[f for f in page.get_fonts() if fontmatch(f[3]) and f[3].split('+')[-1]==span['font']]
    assert len(matches)==1,('embedded font not identified',span['font'],matches)
    edata=page.parent.extract_font(matches[0][0])[3];embed=TTFont(io.BytesIO(edata));rec=glyph_rects(span,embed,SRC[key]);assert rec
    capheights=[r['height_mm'] for r in rec if cap(r['c'])]
    assert capheights,'no upper or digit witness'
    # Actual cap target applied to capitals/digits; punctuation has different design height.
    if h is not None:assert max(abs(v-h) for v in capheights)<=physical_tolerance,('physical embedded glyph height',h,capheights)
    bb=fitz.Rect(min(r['xrange'][0] for r in rec),min(r['yrange'][0] for r in rec),max(r['xrange'][1] for r in rec),max(r['yrange'][1] for r in rec));clip=fitz.Rect(bb.x0-.8,bb.y0-.8,bb.x1+.8,bb.y1+.8)
    with make_ref(page,span,key) as d:
        p=ink(page,clip);q=ink(d[0],clip)
    assert p.shape==q.shape
    # Pixel masks compared against standalone text reconstructed from the glyph
    # outlines and actual per-character PDF origins. A 2px neighborhood absorbs
    # minor rasterizer/hinting discrepancies at 720dpi.
    cov=float((q & binary_dilation(p,iterations=2)).sum()/q.sum());extra=float((p & ~binary_dilation(q,iterations=2)).sum()/q.sum())
    assert cov>.965,('masked or compressed visible glyph pixels',t,cov)
    assert extra<.06,('foreign ink / overlap in text rectangle',t,extra)
    # Independent ink extent along character height axis: cardinal text only.
    image=p & binary_dilation(q,iterations=2); y,x=np.where(image);dy=span['dir'][1];axis=x if abs(dy)>.9 else y
    rh=(axis.max()-axis.min()+1)/Z/U
    refy,refx=np.where(q);raxis=refx if abs(dy)>.9 else refy;refh=(raxis.max()-raxis.min()+1)/Z/U
    assert abs(rh-refh)<.10,('actual ink extent differs from expected glyph-only raster',t,rh,refh)
    return {'text':t,'glyph_count':len(rec),'target_cap_mm':h,'pdf_font_size_points':span['size'],'embedded_font_sha256':hashlib.sha256(edata).hexdigest(),'capital_digit_outline_heights_mm':[round(v,5) for v in capheights],'actual_ink_height_mm_including_punctuation':round(rh,5),'reference_ink_height_mm_including_punctuation':round(refh,5),'glyph_ink_coverage':round(cov,6),'extraneous_ink_ratio':round(extra,6),'rotation_deg':math.degrees(math.atan2(-span['dir'][1],span['dir'][0])),'outlines_and_unicode_match_source':True}

def find(page,text,hint=None):
    s=[v for v in page.get_texttrace() if fontname(v)==text];assert s,('missing expected text',text)
    if hint is not None:s=[v for v in s if abs(v['size']-hint)<.15]
    assert s,('missing target size variant',text)
    return s

def sample_real(path,fields):
    with fitz.open(path) as d:
        p=d[0];samples=[]
        for t,h,hint in fields:
            for sp in find(p,t,hint):samples.append(span_check(p,sp,'osifont',h,expected=t))
        norm=p.get_text();assert all(t in norm for t,h,hint in fields),'normal PDF text extraction differs from trace'
        return {'path':str(path.relative_to(BASE)),'sha256':sha(path),'samples':samples,'scope':'selected dimensions, labels and form1 only, not whole-sheet OCR or all annotations'}

def diagnostic(path,key,mode='ok',height=3.5):
    cv=canvas.Canvas(str(path),pagesize=(210*U,70*U),invariant=True);x,y=25*U,35*U;cap_pt=measure(FONTS[key],height)['renderer_font_size_points'];text='АБВ 0123456789 ⌀24H7 ±0,02 Ra 1,6';cv.setTitle('Font physical height diagnostic')
    cv.setFont(key,height*U if mode=='small' else cap_pt);cv.saveState();cv.translate(x,y)
    if mode=='compress_y':cv.scale(1,.70)
    if mode=='compress_x':cv.scale(.65,1)
    if mode=='substitute':text=text.replace('⌀','Ø')
    cv.drawString(0,0,text);cv.restoreState()
    if mode=='mask':cv.setFillColorRGB(1,1,1);cv.rect(x+12*U,y-1*U,11*U,8*U,fill=1,stroke=0)
    if mode=='collision':cv.setLineWidth(.3*U);cv.line(x,y+height*.55*U,x+60*U,y+height*.55*U)
    cv.showPage();cv.save()
    return 'АБВ 0123456789 ⌀24H7 ±0,02 Ra 1,6'

def check_diagnostic(path,key,expected,height):
    with fitz.open(path) as d:
        p=d[0];ss=find(p,expected);assert len(ss)==1,'unique text'
        # Explicit x compression check via advances between consecutive origins,
        # using calibrated font size, independent of trace.size and glyph heights.
        result=span_check(p,ss[0],key,height,expected)
        pts=[c[2][0] for c in ss[0]['chars']];font=SRC[key];em=font['head'].unitsPerEm;sz=measure(FONTS[key],height)['renderer_font_size_points'];cmap=font.getBestCmap();advance=[font['hmtx'][cmap[ord(c)]][0]*sz/em for c in expected[:-1]]
        assert max(abs((b-a)-v) for a,b,v in zip(pts,pts[1:],advance))<.08,'horizontal glyph advance compression'
        return result
def main():
    source82=BASE/'examples/hlr-0082/SPURV-0082.pdf';source83=BASE/'examples/hlr-0083/SPURV-0083.pdf'
    f82=[('А-А',7,None),('А',7,26.91),('⌀34±0,15',3.5,None),('СПУРВ.0082',None,None),('2:1',None,None)]
    f83=[('А-А',7,None),('А',7,None),('Б',7,None),('Б (5:1)',7,None),('⌀54±0,15',3.5,None),('28±0,1',3.5,None),('СПУРВ.0083',None,None),('2:1',None,None),('0,367',None,None)]
    register('osifont')
    real=[sample_real(source82,f82),sample_real(source83,f83)];out={'scope':'selected raster/vector witnesses; not normative certification, OCR or font substitution approval','font_metrics':[],'actual_pdfs':real,'diagnostic_positive':[],'diagnostic_negative':[]}
    for key in FONTS:
        out['font_metrics'].append({'font':key,'calibration':measure(FONTS[key],3.5,'АБВ 0123456789 ⌀24H7 ±0,02 Ra 1,6'),'license_caveat':'source font license separate; no blanket claim' if key=='osifont' else 'OFL release 0.7.6, local original unmodified TTF'})
        # Both OFL variants have identical internal PostScript name. ReportLab
        # deduplicates dynamic faces; isolate all font registrations explicitly.
        data=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'worker',key]))
        out['diagnostic_positive']+=data['positive'];out['diagnostic_negative']+=data['negative']
    out['font_registration_risk']='GOSTregular and GOSTslanted share PostScript name GOST2.304-81TypeA; simultaneous ReportLab registration produced wrong advance for slanted diameter glyph. Isolate worker or resolve identity safely; not interchangeable.'
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
def worker(key):
    register(key);out={'positive':[],'negative':[]}
    for h in (3.5,7):
        p=ROOT/f'{key}-good-{h}.pdf';ex=diagnostic(p,key,height=h);out['positive'].append({'file':p.name,'font':key,'result':check_diagnostic(p,key,ex,h)})
    if key=='GOSTslanted':
        for mode in ('small','compress_y','compress_x','mask','substitute','collision'):
            p=ROOT/f'negative-{mode}.pdf';ex=diagnostic(p,key,mode)
            try:check_diagnostic(p,key,ex,3.5)
            except (AssertionError,ValueError) as e:out['negative'].append({'file':p.name,'mode':mode,'sha256':sha(p),'rejection':str(e)})
            else:raise AssertionError('Accepted malformed PDF '+mode)
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':worker(sys.argv[2])
    else:main()
