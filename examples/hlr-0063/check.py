"""Independent nominal BRep witness and final vector/raster evidence for fixture 0063."""
import json,math,re,tempfile,hashlib,copy
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,make_model,section
from drawing import render,views,sections,top,bottom,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,tol=3e-5):return abs(a-b)<tol
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def pts(p):return (p.x,p.y,p.z)
def segkey(a,b):return tuple(sorted(tuple(round(x,5) for x in p) for p in (a,b)))
# Independent section boundary description; not derived from generator code.
EXPECTED=[(-35,0),(-35,24),(-4.5,24),(-4,23.5),(-4,16),(-10,16),(-10,6),(20,6),(20,16),(10,16),(10,23.5),(10.5,24),(35,24),(35,0)]
REQ_SHA='d325064442c0a72fc09a4babf1c3e431540fde066f25ed6c223eed22bf384694'
def validate_passport(r):
    assert sha(ROOT/'requirements.json')==REQ_SHA,'profile revision changed'
    assert r==R and r['manufacturing_release_allowed'] is False,'requirements differ from verified revision'
    assert r['requirements']['mouth_width']==[.043,0],'H9 numeric limits'

def check_model(path):
    validate_passport(R);s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,'one valid body'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,-35,35,0,24)),'overall'
    witness=[]
    expected={segkey(a,b) for a,b in zip(EXPECTED,EXPECTED[1:]+EXPECTED[:1])}
    for x in (.1,50,99.9):
        ed=section(s,(x,0,0),(1,0,0));assert len(ed)==14 and all(e.geomType()=='LINE' for e in ed),'section topology'
        actual={segkey((e.startPoint().y,e.startPoint().z),(e.endPoint().y,e.endPoint().z)) for e in ed}
        assert expected==actual,'slot offsets, throat, chamfer, floor or lips differ'
        witness.append({'x':x,'edges':len(ed)})
    cyl=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
            assert abs(d.Z())>.999999,'hole direction';cyl.append((loc.X(),loc.Y(),c.Radius(),b.zmin,b.zmax))
    assert len(cyl)==4
    exp=[(20,-23,4.25,4,24),(20,-23,7,0,4),(80,-23,4.25,4,24),(80,-23,7,0,4)]
    assert all(eq(x,y) for x,y in zip(sorted(cyl),exp)),'hole axis, diameter or entry depth'
    # Volume and full planar surface inventory: catch omissions outside the witness sections.
    v=100*(70*24-14*8-30*10-.25)-2*math.pi*(4.25**2*20+7**2*4)
    assert near(s.Volume(),v,1e-3),'unexpected extra geometry';assert len(s.Faces())==22,'surface inventory'
    return s,{'section_witness':witness,'left_lip_mm':6,'right_lip_mm':10,'mouth_y':[-4,10],'undercut_y':[-10,20],'floor_height_mm':6,'hole_cylinders':cyl,'volume_mm3':s.Volume()}

def samples(edges,fn):
    out=[]
    for e in edges:
        n=max(3,math.ceil(e.Length()/.65))
        for i in range(n):out.append(fn(pts(e.positionAt((i+.37)/n))))
    return out

def dist(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Планка с Т-образным пазом',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        cross_checks=[check_cross(p,xy) for xy in [(102,156),(222,156),(132,257),(192,257)]]
        assert all(check_raster_cross(p,c['center_mm']) for c in cross_checks)
        rows=[('14H9',(442.8,54.4),'(+0,043)',(1,0),True),('⌀8,5',(364.9,228),'+0,1',(1,0),True),('⌀14',(485.6,293.4),'+0,2',(1,0),True)]
        deviations=[check_unilateral(p,n,xy,v,d,upper=u) for n,xy,v,d,u in rows]
        norm=re.sub(r'\s+','',p.get_text());req=['100±0,2','70±0,15','20±0,1','80±0,1','12±0,1','В(1:1)','А-А(2,5:1)','Б-Б','31±0,1','14H9(+0,043)','25±0,1','30±0,1','24±0,1','8±0,1','6±0,1','2фаски0,5±0,1×45°','Ra1,6','Ra3,2','⌀8,5+0,1','⌀14+0,2','4±0,1','2отв.одинаковые;цековкисостороныВ.','0,05А','Ra6,3','Raбоковыхстенокгорловины1,6;поднутрения3,2','Raнижнейопорнойплоскости1,6','Допускпараллельностираспространяетсянаобеплощадки.','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def region(x0,y0,x1,y1):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in (x0,y0,x1,y1)])))
        for q,rect in [('14H9(+0,043)',(430,45,475,58)),('30±0,1',(420,158,500,167)),('25±0,1',(352,167,430,179)),('⌀8,5+0,1',(350,219,394,232)),('⌀14+0,2',(474,284,510,297)),('4±0,1',(544,261,557,280)),('Ra3,2',(452,130,495,141)),('Ra1,6',(460,78,474,115))]:
            assert q in region(*rect),(q,region(*rect))
        thick=[];thin=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            for kind,*pp in dr['items']:
                if kind!='l':continue
                q=tuple((a.x/U,a.y/U) for a in pp)
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,seg):return any((math.dist(a,x)<.055 and math.dist(b,y)<.055) or (math.dist(a,y)<.055 and math.dist(b,x)<.055) for x,y in seg)
        # Independent screen coordinate witnesses to nominal features; width at straight walls,
        # not top chamfer, and counterbore depth from lower face, not upper.
        strokes=[((62,25),(262,25)),((42-4,40),(38,180)),((62,192),(102,192)),((62,204),(222,204)),((287,156),(287,180)),((357.5,43),(435,43)),((435,56),(470,56)),((357.5,178),(420,178)),((420,166),(495,166)),((340,95),(340,155)),((552,95),(552,115)),((552,140),(552,155)),((554,271),(554,279)),((435,105),(435,54)),((470,105),(470,54)),((420,140),(420,180)),((495,140),(495,168)),((506,271),(556,271)),((532,279),(556,279))]
        # Some strokes are short external arrows, and lower extension endpoints are verified separately.
        assert all(exact(a,b,thin) for a,b in strokes),[(a,b) for a,b in strokes if not exact(a,b,thin)]
        allpts=[samples(ee,fn) for ee,fn in zip(views(s)+sections(s),[top,bottom,A,B])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for ni,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),'native contour omitted/shifted '+str(ni)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=2):
            c,r=round(x*U*2),round(y*U*2);return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for points in allpts:assert sum(ink(*q) for q in points)/len(points)>.97,'raster contour occluded'
        from datum_planar_witness import check as datum_check
        return {'tokens':len(req),'outline_samples':[len(p) for p in allpts],'BRep_edges':[len(x) for x in views(s)+sections(s)],'dimension_strokes_bound':len(strokes),'planar_datum_witness':datum_check(p,'0063')}

def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('wrong variant accepted: '+label)
def main():
    from datum_planar_witness import check as datum_check
    step=ROOT/'SPURV-0063.step';pdf=ROOT/'SPURV-0063.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];contrast={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('mirror_undercut','equal_lips','floor','lip','mouth','chamfer','hole_shift','counterbore_top','cb_depth','cb_diameter'):
            p=tmp/(label+'.step');make_model(p,label)
            if label in ('mirror_undercut','equal_lips','counterbore_top','hole_shift'):
                other=cq.importers.importStep(str(p)).val();delta=other.Volume()-s.Volume();assert abs(delta)<1e-4;contrast[label]=delta
            neg.append(reject(lambda:check_model(p),label))
        for label in ('ref','width','floor','ra','anchor','printed_zero','wrong_deviation_row','missing_parentheses','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'white-mask.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (418,119,437,142)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_pdf(p,s,g),'masked undercut'))
        old=tmp/'datum-old.pdf';render(step,old,'datum_old_orientation')
        def bad_datum(q):
            with fitz.open(str(q)) as doc:datum_check(doc[0],'0063')
        neg.append(reject(lambda:bad_datum(old),'datum_old_orientation'))
        mask=tmp/'datum-mask.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (405,279.3,409,282.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(mask))
        neg.append(reject(lambda:bad_datum(mask),'datum_white_mask'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
        r=copy.deepcopy(R);r['requirements']['mouth_width']=[.052,0];neg.append(reject(lambda:validate_passport(r),'wrong H9 limit'))
    report={'status':'educational verified only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'same_volume_negative_delta_mm3':contrast,'negative_rejections':neg,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
