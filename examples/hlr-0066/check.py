"""Independent CAD face addresses; physical PDF dimensions and thread conventions."""
import math,re,hashlib,json,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model
from drawing import render,main_left,main_right,left_detail,right_detail,cut_segment,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_thread_section_witness import audit_fixed_thread_arc
from pdf_dimension_terminators import check as terminator
REQUIREMENT_HASH='58e0190eab07985bbe7c32ba84a11a811d792c04bc991f374ba616cf84c9ff24'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQUIREMENT_HASH,'requirements revision'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1 and len(vals[0].Solids())==1
    s=vals[0];assert s.isValid() and len(s.Faces())==13,'one solid, known faces'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,620,-15,15,-15,15)),'overall bounds'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();a=c.Axis();p=a.Location();d=a.Direction()
            assert abs(d.X())>.999999 and near(p.Y(),0) and near(p.Z(),0),'coaxial'
            cylinders.append((b.xmin,b.xmax,c.Radius()))
        elif f.geomType()=='CONE':
            c=q.Cone();a=c.Axis();p=a.Location();d=a.Direction()
            assert abs(d.X())>.99999 and near(p.Y(),0) and near(p.Z(),0)
            cones.append((b.xmin,b.xmax,math.degrees(c.SemiAngle()),b.ymax))
        elif f.geomType()=='PLANE':planes.append((b.xmin,b.xmax,b.ymax))
        else:raise AssertionError('unrecognized face')
    expected=[(1,50,12),(50,53,10.5),(53,565,15),(565,570,8.75),(570,619,10)]
    assert len(cylinders)==5 and all(eq(a,b) for a,b in zip(sorted(cylinders),expected)),'physical cylinder address'
    assert len(cones)==2 and all(eq(a,b) for a,b in zip(sorted(cones),[(0,1,45,12),(619,620,45,10)])),'chamfer'
    assert len(planes)==6 and all(eq(a,b) for a,b in zip(sorted(planes),[(0,0,11),(50,50,12),(53,53,15),(565,565,15),(570,570,10),(620,620,9)])),'shoulder/end planes'
    return s,{'cylinders':cylinders,'cones':cones,'planes':planes,'faces':13,'volume_mm3':s.Volume()}
SPEC=[
dict(kind='broken_object_length',target_id='overall620',y=43,window=[65,455],ends=[70,450],true_length=620,text='620±0,3',label_bbox=[240,34,280,42.5],contour_witnesses=[[70,99],[450,101]]),
dict(kind='external_step',target_id='left_relief3',y=72,window=[100,130],ends=[120,123],scale=1,text='3±0,1',label_bbox=[100,63,118,71.5],contour_witnesses=[[120,99.5],[123,99.5]]),
dict(kind='external_step',target_id='right_relief5',y=72,window=[388,421],ends=[395,400],scale=1,text='5±0,1',label_bbox=[402,63,420,71.5],contour_witnesses=[[395,101.25],[400,101.25]])]
def dist(q,a,b):
    vx,vy=b[0]-a[0],b[1]-a[1];r=vx*vx+vy*vy
    k=max(0,min(1,((q[0]-a[0])*vx+(q[1]-a[1])*vy)/r)) if r else 0
    return math.dist(q,(a[0]+k*vx,a[1]+k*vy))
def check_detail_letters(page):
    """Fixed-profile callout geometry, glyph and rendered physical height."""
    from fontTools.ttLib import TTFont
    from sheet_style import FONT
    chars=[(ch,sp["size"],sp["font"]) for block in page.get_text("rawdict")["blocks"] if block["type"]==0
           for line in block["lines"] for sp in line["spans"] for ch in sp["chars"]]
    def in_zone(ch,box):
        x,y,X,Y=ch["bbox"];a,b,c,d=box
        return a<(x+X)/2/U<c and b<(y+Y)/2/U<d
    with TTFont(str(FONT)) as tt:
        em=tt["head"].unitsPerEm
        def glyph_h(ch,sz,font):
            assert 'osifont' in font.lower(),('DETAIL_FONT',font)
            g=tt["glyf"][tt.getBestCmap()[ord(ch["c"])]]
            return (g.yMax-g.yMin)/em*sz/U
        def raster_h(ch,sz,font):
            h=glyph_h(ch,sz,font);baseline=ch["origin"][1]/U
            r=fitz.Rect(ch["bbox"][0]-.05*U,(baseline-h-.25)*U,ch["bbox"][2]+.05*U,(baseline+.2)*U)
            scale=8;px=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=r,colorspace=fitz.csGRAY,alpha=False)
            buf=px.samples_mv
            rows=[i for i in range(px.height) if any(v<145 for v in buf[i*px.stride:i*px.stride+px.width])]
            return (max(rows)-min(rows)+1)/(U*scale) if rows else 0.
        nums=[(ch,sz,font) for ch,sz,font in chars if ch["c"]=="6" and in_zone(ch,(245,34,258,42.5))]
        assert len(nums)==1,'DETAIL_DIM_DIGIT'
        dfont=glyph_h(*nums[0]);draster=raster_h(*nums[0])
        assert abs(dfont-draster)<.25,'DETAIL_DIM_DIGIT_RASTER'
        checks=[]
        for letter,box in [('А',(98,145,111,158)),('Б',(428,145,441,158)),('А',(125,177,142,193)),('Б',(362,177,379,193))]:
            rows=[(ch,sz,font) for ch,sz,font in chars if ch["c"]==letter and in_zone(ch,box)]
            assert len(rows)==1,('DETAIL_LABEL_BINDING',letter,box)
            ch,sz,font=rows[0];h=glyph_h(ch,sz,font);actual=raster_h(ch,sz,font)
            assert abs(h-actual)<.25 and 1.8<=actual/draster<=2.2,('DETAIL_HEIGHT',letter,h,actual,draster)
            checks.append({'letter':letter,'glyph_height_mm':round(h,3),'raster_height_mm':round(actual,3),'ratio':round(actual/draster,3)})
    paths=page.get_drawings()
    lines=[tuple((v.x/U,v.y/U) for v in i[1:]) for p in paths if p["type"]=="s" and .17<=(p["width"] or 0)/U<=.30 for i in p["items"] if i[0]=="l"]
    def eqp(a,b):return math.dist(a,b)<.06
    for cx in (95,425):
        circles=[p for p in paths if p["type"]=="s" and len(p["items"])==4 and all(i[0]=="c" for i in p["items"]) and
                 all(abs(v/U-w)<.06 for v,w in zip(p["rect"],(cx-32,78,cx+32,142))) and .17<=(p["width"] or 0)/U<=.30 and p["dashes"]=="[] 0"]
        assert len(circles)==1,'DETAIL_CIRCLE'
        assert all(any(eqp(a,p) and eqp(b,q) or eqp(a,q) and eqp(b,p) for p,q in lines)
                   for a,b in [((cx,142),(cx,158)),((cx,158),(cx+18,158))]),'DETAIL_SHELF'
    return {'dimension_digit_height_mm':round(dfont,3),'dimension_digit_raster_height_mm':round(draster,3),
            'letters':checks,'circles_checked':2,'shelves_checked':2}
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Шпилька стяжная длинная',scale='1:1',material=R['material'],revision=R['revision'],mass_contract=mass_contract(s))
        for spec in SPEC:
            errs=terminator(p,spec);assert not errs,(spec['target_id'],errs)
        details=check_detail_letters(p)
        norm=re.sub(r'\s+','',p.get_text())
        for q,n in [('50±0,1',2),('⌀30-0,05',1),('M24×2-6g',1),('M20×1,5-6g',1),('⌀21±0,1',1),('⌀17,5±0,1',1),('1±0,1×45°',2),('Ra3,2',3),('Ra6,3',1),('А(2:1)',1),('Б(2:1)',1)]:
            # Explicit Cyrillic detail identifiers, not Roman numerals.
            assert norm.count(q)==n,(q,n,norm.count(q))
        assert 'Учебноезадание.Недляпроизводства.' in norm
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
        assert txt((140,199,169,207))=='M24×2-6g','left thread label must attach to diameter line shelf'
        assert txt((386,203,414,211))=='M20×1,5-6g','right thread label must attach to diameter line shelf'
        assert 'линейных±0,2мм,углов±1°.' in txt((404,302,585,346))
        assert 'Техническиетребования' not in norm
        marks=[q for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for q in l['spans'] if '⌀30' in q['text'] or '-0,05' in q['text']]
        assert marks and all(q['bbox'][3]/U<82.5 for q in marks),'shaft diameter text must be above contour, not on axis'
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7;expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for t,b in [((188,219),(235,207)),((335,257.5),(350,282))]:
            assert exact(t,b,thin),('leader',t);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        for x,a,b in [(205,95,125),(214,219,261),(306,222.5,257.5),(135,216,264),(380,220,260)]:
            assert exact((x,a),(x,b),thin),'diameter line'
            arrow_at((x,a),(0,-1));arrow_at((x,b),(0,1))
        for xx,yu in [(135,216),(380,220)]:
            assert exact((xx,yu),(xx,yu-10),thin) and exact((xx,yu-10),(xx+40,yu-10),thin),'thread designation shelf must meet diametric line'
        for a,b,y,lo,hi in [(85,87,205,47,94),(438,440,206,431,482)]:
            assert exact((lo,y),(hi,y),thin),'45 degree chamfer dimension line';arrow_at((a,y),(1,0));arrow_at((b,y),(-1,0))
        for y in (110-10.775,110+10.775):assert exact((70,y),(120,y),thin),'left minor line'
        for y in (110-9.08,110+9.08):assert exact((400,y),(449.92,y),thin),'right minor line clipped to chamfer'
        for y in (217.5,262.5):assert exact((85.5,y),(185,y),thin),'left enlarged minor line clipped to chamfer'
        for y in (221.2,258.8):assert exact((340,y),(439.2,y),thin),'right enlarged minor line clipped to chamfer'
        for gap,pitch in ((1.225,2),(.92,1.5),(1.5,2),(1.2,1.5)):assert .8<=gap<=pitch,'paper graphic thread gap'
        arcs=[audit_fixed_thread_arc(p,(42,110),9.08,expected_start_deg=40),audit_fixed_thread_arc(p,(483,110),10.775,expected_start_deg=40)]
        crosses=[check_cross(p,xy) for xy in [(42,110),(483,110)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
        # Match actual HLR segments independently for both displayed portions
        # and both enlarged details; two end views omit ordinary chamfers.
        g,vl,vr=views(s);allpts=[]
        for vv,fn,lo,hi in [(g,main_left,0,180),(g,main_right,440,620),(g,left_detail,0,57),(g,right_detail,561,620),(vr,lambda p:(42+p[0],110-p[1]),-100,100),(vl,lambda p:(483+p[0],110-p[1]),-100,100)]:
            pp=[]
            for row in vv['sharp']+vv['silhouette']:
                if vv is not g:
                    rr=9 if vv is vr else 11
                    if all(abs(math.hypot(*pt)-rr)<.0001 for pt in row):continue
                for a,b in zip(row,row[1:]):
                    q=cut_segment(a,b,lo,hi)
                    if q is None:continue
                    a,b=fn(q[0]),fn(q[1]);n=max(1,int(math.dist(a,b)/.8))
                    pp += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            allpts.append(pp)
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('HLR missing or shifted',i)
        for cx,r in ((42,9),(483,11)):
            for deg in (25,70,115,160,205,250,295,340):
                t=math.radians(deg);q=(cx+r*math.cos(t),110+r*math.sin(t))
                assert not any(dist(q,a,b)<.06 for a,b in candidates(q)),'ordinary end chamfer incorrectly drawn'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        assert all(ink((x,95)) and ink((x,125)) for x in (210,215,220,225,230,235,240)), 'main shank silhouette masked'
        return {'detail_letters':details,'dimension_terminators':3,'end_thread_arcs':arcs,'axis_crosses':2,'hlr_sample_counts':[len(q) for q in allpts],'checked_leaders':2,'checked_thread_diameter_lines':2,'checked_chamfer_dimensions':2}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0066.step';pdf=ROOT/'SPURV-0066.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('left_relief_width','right_relief_diameter','end_chamfer','length','left_thread_end'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('broken_overall','shortened_value','inside_step','wrong_tolerance','wrong_Ra','wrong_pitch','wrong_thread_leader','thread_second_arrow_missing','wrong_thread_gap','omit_thread','end_arc','end_chamfer_visible','small_detail_mark','small_detail_heading','swap_detail_labels','wrong_detail_circle','missing_detail_shelf','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (220,94,240,96)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_pdf(p,s,g),'main contour white mask'))
        p=tmp/'masked-detail.pdf'
        with fitz.open(str(pdf)) as d:
            w=next(w for w in d[0].get_text('words') if w[4]=='А' and w[0]/U<120)
            d[0].draw_rect(fitz.Rect(w[:4]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_pdf(p,s,g),'detail letter white mask'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'repeat_pdf_byte_exact':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'terminator-manifest.json').write_text(json.dumps({'schema':1,'scope':'addressed-horizontal-dimensions','pdf_sha256':sha(pdf),'specifications':SPEC},ensure_ascii=False,indent=2))
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
