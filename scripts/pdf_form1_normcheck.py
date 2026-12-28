"""Conservative Form 1 audit; no release or signature authentication."""
import argparse, hashlib, json, re
from collections import Counter
from pathlib import Path
import fitz
from pdf_page_geometry import check_page_geometry, PageGeometryError
from scale_series import classify as scale_class
U=72/25.4
# PDF physical millimetres. Thresholds used for diagnostic recognition, not GOST tolerances.
EPS=.16
FORMATS=((210,297),(297,420),(420,594),(594,841),(841,1189))
ASSEMBLIES={'reworked_assembly','selective_support','adjustable_support_assembly','cantilever_bearing_roller_assembly'}
# Principal cells in Appendix B form 1, origin = top-left of title block.
CELLS={'1':(65,15,135,40),'2':(65,0,175,15),'3':(65,40,135,55),
'4':(135,20,150,35),'5':(150,20,167,35),'6':(167,20,185,35),
'7':(135,35,155,40),'8':(155,35,185,40),'9':(135,40,185,55),'35':(175,5,185,15),
'10dev':(0,25,17,30),'10norm':(0,45,17,50),
'11dev':(17,25,40,30),'11norm':(17,45,40,50),
'12dev':(40,25,55,30),'12norm':(40,45,55,50),
'13dev':(55,25,65,30),'13norm':(55,45,65,50)}
GRID={'top':(0,0,185,0),'bottom':(0,55,185,55),'left':(0,0,0,55),'right':(185,0,185,55),
      'left_main':(65,0,65,55),'designation_base':(65,15,185,15),'name_base':(65,40,185,40),
      'name_right':(135,15,135,55),'labels_base':(135,20,185,20),'scale_base':(135,35,185,35),
      'sheet_divider':(155,35,155,40),'mass_left':(150,15,150,35),'mass_right':(167,15,167,35),
      'litera1':(140,20,140,35),'litera2':(145,20,145,35),
      **{f'left_row_{n}':(0,n,65,n) for n in range(5,55,5)},
      **{f'left_col_{n}':(n,0,n,55) for n in (17,40,55)},'change_divider':(7,0,7,25)}
def norm(s):return ' '.join(s.split())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get_segments(page,x,y):
    result=[]
    for path in page.get_drawings():
        if path.get('type') not in ('s','fs') or path.get('color') is None:continue
        color=path['color']
        if all(c>.8 for c in color): continue
        def add(a,b):
            result.append((a.x/U-x,a.y/U-y,b.x/U-x,b.y/U-y))
        for i in path['items']:
            if i[0]=='l': add(i[1],i[2])
            elif i[0]=='re':
                r=i[1]; corners=[r.tl,r.tr,r.br,r.bl,r.tl]
                for a,b in zip(corners,corners[1:]):add(a,b)
    return result
def coverage(lines,q,eps=EPS):
    a,b,c,d=q; horizontal=abs(b-d)<eps
    low,high=sorted((a,c) if horizontal else (b,d)); fixed=b if horizontal else a
    ranges=[]
    for x,y,z,t in lines:
        if horizontal and max(abs(y-fixed),abs(t-fixed))<=eps:l,r=sorted((x,z))
        elif not horizontal and max(abs(x-fixed),abs(z-fixed))<=eps:l,r=sorted((y,t))
        else:continue
        if r>low and l<high:ranges.append((max(low,l),min(high,r)))
    end=low;covered=0
    for l,r in sorted(ranges):
        if r>end:covered+=max(0,r-max(end,l));end=r
    return round(covered/(high-low),3)
def visible_rule(page,x,y,q):
    # Render a narrow clipped strip; physical centre is sampled away from endpoints.
    a,b,c,d=q; horizontal=abs(b-d)<EPS
    rect=fitz.Rect((x+min(a,c)-.6)*U,(y+min(b,d)-.6)*U,
                   (x+max(a,c)+.6)*U,(y+max(b,d)+.6)*U)
    scale=3
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=rect,colorspace=fitz.csGRAY,alpha=False)
    buf=pix.samples_mv;n=0
    for i in range(1,30):
        frac=i/30
        col=round((x+a+(c-a)*frac)*U*scale-pix.x)
        row=round((y+b+(d-b)*frac)*U*scale-pix.y)
        n+=any(buf[rr*pix.stride+cc]<150
               for rr in range(max(0,row-1),min(pix.height,row+2))
               for cc in range(max(0,col-1),min(pix.width,col+2)))
    return round(n/29,3)
def extract(page,x,y,cells=CELLS):
    words=page.get_text('words')
    res={}
    for key,(a,b,c,d) in cells.items():
        matches=[w for w in words if a<(w[0]+w[2])/2/U-x<c and b<(w[1]+w[3])/2/U-y<d]
        res[key]=norm(' '.join(w[4] for w in matches))
    return res
def scale_glyph_witness(page,x,y,printed):
    """Selected raster evidence for the actual scale-cell glyphs, not typography or scale geometry."""
    x0,y0,x1,y1=CELLS['6'];chars=[]
    for span in page.get_texttrace():
        for code,gid,origin,bbox in span['chars']:
            ch=chr(code)
            if ch.isspace():continue
            a,b,c,d=bbox;cx=(a+c)/2/U-x;cy=(b+d)/2/U-y
            if x0<cx<x1 and y0<cy<y1:chars.append((ch,bbox))
    expected=''.join(printed.split());found=''.join(ch for ch,_ in chars)
    if not expected or found!=expected or not all(ch in '0123456789,.: ' for ch,_ in chars):
        return {'state':'unknown_text_trace_binding','expected':expected,'found':found}
    samples=[]
    for ch,box in chars:
        rect=fitz.Rect(*box)
        if rect.is_empty:return {'state':'unknown_glyph_bbox','expected':expected}
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=rect,colorspace=fitz.csGRAY,alpha=False)
        # Tight individual glyph boxes reduce the risk of counting adjacent grid edges.
        ink=sum(v<145 for v in pix.samples_mv)
        samples.append({'char':ch,'dark_pixels':ink})
    return {'state':'selected_visible_glyphs' if all(q['dark_pixels']>=3 for q in samples) else 'missing_glyph_ink','samples':samples,'scope':'selected local raster presence, not semantic or physical scale conformity'}

def authority(base,row):
    p=base/row['requirements']; data=json.loads(p.read_text()); sources=[str(p.relative_to(base))]
    if data.get('profile_requirements_sha256'):
        v=(base/row['pdf']).parent/'requirements.json'
        if v.is_file() and sha(v)==data['profile_requirements_sha256']:
            data=json.loads(v.read_text())
            sources.append(str(v.relative_to(base)))
    assembly=row['profile'] in ASSEMBLIES or str(data.get('drawing_designation','')).endswith('СБ')
    designation=data.get('drawing_designation',data.get('designation',row['id']))
    if assembly and designation==row['id']: designation=None # assembly-specific designation not inferred
    material=data.get('material')
    if not isinstance(material,str): material=None
    return {'designation':designation,'material':material,'assembly':assembly,
        'scale':data.get('scale') if isinstance(data.get('scale'),str) else None,
        'name':data.get('title',data.get('name')),'sources':sources}
def audit(page,expected,total=1):
    w,h=page.rect.width/U,page.rect.height/U;x,y=w-190,h-60
    lines=get_segments(page,x,y); grid={k:coverage(lines,v) for k,v in GRID.items()}
    f=extract(page,x,y)
    errors=[];review=[]
    def issue(code,detail,definite=True): (errors if definite else review).append({'code':code,'detail':detail})
    if not any(all(abs(a-b)<.2 for a,b in zip(sorted((w,h)),fmt)) for fmt in FORMATS):
        issue('PAGE_FORMAT','Not a supported A0–A4 page size',False)
    if abs(min(w,h)-210)<.2 and w>h:issue('A4_ORIENTATION','A4 landscape contradicts B.5')
    try:check_page_geometry(page)
    except PageGeometryError as exc:issue('PAGE_TRANSFORM',str(exc),False)
    if min(grid[k] for k in ('top','bottom','left','right'))<.99:
        issue('STAMP_LOCATION','Expected 185×55 at lower-right not confirmed',False)
    missing=[k for k,v in grid.items() if v<.99]
    if missing:
        issue('GRID_MISSING',missing,False)
        # Legacy stamp may have the content in another position. Do not equate wrong
        # cell coordinates with missing content or wrong material.
        legacy_words=page.get_text('words')
        legacy_text=norm(' '.join(t[4] for t in legacy_words
            if -EPS<(t[0]+t[2])/2/U-x<185+EPS and -EPS<(t[1]+t[3])/2/U-y<55+EPS))
        if expected.get('material') and norm(expected['material']) in legacy_text:
            issue('LEGACY_MATERIAL_PRESENT','Expected material visible elsewhere in legacy stamp',False)
    else: legacy_text=None
    bad_divider=coverage(lines,(155,40.5,155,54.5))
    bad_divider_visible=visible_rule(page,x,y,(155,40.5,155,54.5)) if bad_divider>.95 else 0
    if bad_divider>.95:
        issue('GRID_ORG_SPLIT','Continuous x155 line through graph 9, unlike Form 1',bad_divider_visible>.95)
    strong_grid=not missing
    # Explicit grid confirmation gates a hard cell-semantic comparison.
    for k in ('1','2','6','8','9'):
        if not f[k]:issue('EMPTY_'+k,'Required graph empty in expected cell',strong_grid)
    if f['9'].lower() in ('учебный образец','учебный пример','эскиз','учебный чертеж','учебный чертёж'):
        issue('ORG_PLACEHOLDER','Training status is not developer organization',strong_grid)
    if expected.get('designation') and f['2']!=expected['designation']:
        issue('DESIGNATION_MISMATCH',{'expected':expected['designation'],'actual':f['2']},strong_grid)
    # Graph 7 may be empty for a one-sheet document per table 1.
    sheet=f['7'].removeprefix('Лист').strip()
    sheets=f['8'].removeprefix('Листов').strip()
    if sheet and sheet!='1':issue('SHEET_NUMBER',f['7'],strong_grid)
    if sheets!=str(total):issue('SHEET_COUNT',{'expected':total,'actual':f['8']},strong_grid)
    scale_visible=scale_glyph_witness(page,x,y,f['6']) if strong_grid else {'state':'unknown_grid'}
    if strong_grid and scale_visible['state']=='missing_glyph_ink':issue('SCALE_GLYPH_VISIBILITY',scale_visible)
    if not re.fullmatch(r'\d+(?:[.,]\d+)?\s*:\s*\d+(?:[.,]\d+)?',f['6']):
        issue('SCALE_SYNTAX',f['6'],strong_grid)
    else:
        state=scale_class(f['6'])
        if state=='outside_standard_series':
            issue('SCALE_OUTSIDE_GOST_SERIES',f['6'],strong_grid)
        elif state=='conditional_large_enlargement_review':
            issue('SCALE_CONDITIONAL_ENLARGEMENT',f['6'],False)
        elif state=='decimal_separator_review':
            issue('SCALE_DECIMAL_SEPARATOR',f['6'],False)
        if expected.get('scale') and f['6']!=expected['scale']:
            issue('SCALE_MISMATCH',{'expected':expected['scale'],'actual':f['6']},strong_grid)
    if not expected.get('assembly') and expected.get('material') and f['3']!=norm(expected['material']) and (strong_grid or norm(expected['material']) not in (legacy_text or '')):
        issue('MATERIAL_MISMATCH',{'expected':expected['material'],'actual':f['3']},strong_grid)
    elif not expected.get('assembly') and not expected.get('material'):
        issue('MATERIAL_AUTHORITY_UNKNOWN','No verified textual requirement; do not infer from model',False)
    if expected.get('assembly') and f['3']:
        issue('ASSEMBLY_MATERIAL_REVIEW',f['3'],False)
    if expected.get('name') and isinstance(expected['name'],str) and f['1']!=norm(expected['name']):
        issue('NAME_REVIEW',{'expected':expected['name'],'actual':f['1']},False)
    for k in ('10dev','10norm'):
        if not f[k]:issue('ROLE_'+k,'Expected mandatory role not confirmed',strong_grid)
    if any(not f[k] for k in ('11dev','11norm','13dev','13norm')):
        issue('RELEASE_REQUISITES_UNVERIFIED','No visible complete names/dates; electronic metadata/signatures not examined',False)
    if not f['5']:issue('MASS_CONTEXT_UNKNOWN','Empty mass: stage/exception/context must be verified, do not impute',False)
    return {'page_mm':[round(w,3),round(h,3)],'grid':grid,'legacy_text':legacy_text,'org_divider_vector_coverage':bad_divider,'org_divider_render_coverage':bad_divider_visible,'cells':f,'scale_glyph_witness':scale_visible,'errors':errors,'review':review,
            'release_checked':False,'authority':expected}
def run(base,max_id=None):
    registry=json.loads((base/'examples/corpus-v1.json').read_text())
    output=[]
    for row in registry['sheets']:
        if max_id is not None and int(row['id'].rsplit('.',1)[1])>max_id:continue
        p=base/row['pdf']; d=fitz.open(p)
        item=audit(d[0],authority(base,row),len(d))
        item.update(id=row['id'],pdf=row['pdf'],sha256=sha(p),registry_pdf_match=sha(p)==row['pdf_sha256'])
        output.append(item)
    return {'total':len(output),'errors':Counter(x['code'] for r in output for x in r['errors']),
            'review':Counter(x['code'] for r in output for x in r['review']),'sheets':output}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('output',type=Path);p.add_argument('--max-id',type=int)
    a=p.parse_args();a.output.write_text(json.dumps(run(a.base,a.max_id),ensure_ascii=False,indent=2))
