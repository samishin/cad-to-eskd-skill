"""Independent XCAF address, nominal B-rep, full A2 assembly and A4 BOM audit."""
from pathlib import Path
import math,re,hashlib,json,tempfile,csv,itertools
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES
from form2_layout import verify_form2
from drawing import render,specification,spec_csv,front,end,A,mass_estimate,U,ROOTNAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from collections import Counter
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def bounds(s):
    b=s.BoundingBox();return (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='977ac4d0c29405c2a504b998ac423de816d7d75e581a68e8068c12705481dc92','profile requirements revision changed'
    a,d=read_occurrences(path)
    assert a.name=='SPURV_0080' and set(d)==set(NAMES.values()),'XCAF occurrence tree or count'
    assert len(a.toCompound().Solids())==6 and len(cq.importers.importStep(str(path)).val().Solids())==6,'flat transfer count differs'
    r=17/math.sqrt(3)
    exp={'P1_BASE':(0,12,0,72,0,60),'P2_ROLLER':(16,44,13,59,7,53),
        'P3_AXLE':(2,51,27.5,44.5,30-r,30+r),'P4_SPACER':(26,34,28,44,22,38),
        'P5_BEARING_L':(16,26,20,52,14,46),'P5_BEARING_R':(34,44,20,52,14,46)}
    volumes={'P1_BASE':12*72*60-4*math.pi*3.5**2*12-math.pi*5**2*11,
             'P2_ROLLER':math.pi*(23**2*28-16**2*20-12**2*8),
             'P3_AXLE':math.pi*(25*10+64*4+36*28+64*2)+math.sqrt(3)/2*17**2*5,
             'P4_SPACER':math.pi*(64-36)*8}
    for side in ('L','R'):volumes['P5_BEARING_'+side]=math.pi*(256-36)*10
    expected_cyl={'P1_BASE':[(3.5,y,z,0,12) for y in (10,62) for z in (10,50)]+[(5,36,30,1,12)],
        'P2_ROLLER':[(23,36,30,16,44),(16,36,30,16,26),(16,36,30,34,44),(12,36,30,26,34)],
        'P3_AXLE':[(5,36,30,2,12),(8,36,30,12,16),(6,36,30,16,44),(8,36,30,44,46)],
        'P4_SPACER':[(6,36,30,26,34),(8,36,30,26,34)],
        'P5_BEARING_L':[(6,36,30,16,26),(16,36,30,16,26)],
        'P5_BEARING_R':[(6,36,30,34,44),(16,36,30,34,44)]}
    records={}
    for n,s in d.items():
        assert s.isValid() and len(s.Solids())==1,'one solid per occurrence'
        assert eq(bounds(s),exp[n]),('occurrence address or placement',n,bounds(s))
        assert near(s.Volume(),volumes[n],1e-4),('occurrence nominal volume',n)
        cylinders=[]
        for f in s.Faces():
            if f.geomType()=='CYLINDER':
                c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox()
                assert abs(c.Axis().Direction().X())>.999999,'unexpected cylindrical direction'
                cylinders.append((c.Radius(),loc.Y(),loc.Z(),bb.xmin,bb.xmax))
            else:assert f.geomType()=='PLANE',('unexpected face',n)
        assert len(cylinders)==len(expected_cyl[n]) and all(eq(x,y) for x,y in zip(sorted(cylinders),sorted(expected_cyl[n]))),('cylinder address',n,cylinders)
        records[n]={'bbox_mm':bounds(s),'volume_mm3':s.Volume(),'cylinders':cylinders,'position':int(n[1])}
    counts=Counter(r['position'] for r in records.values())
    assert counts=={1:1,2:1,3:1,4:1,5:2},'BOM occurrence count'
    intersections={}
    for n,m in itertools.combinations(d,2):
        v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m,v);intersections[n+' '+m]=v
    # Nominal outer roller and cylindrical envelope rotate without positive
    # B-rep overlap at these samples. This is not a bearing kinematic model.
    rotation={}
    for angle in (0,45,90,135,180):
        roll=d[NAMES['roller']].rotate(cq.Vector(0,36,30),cq.Vector(1,36,30),angle)
        v=sum(roll.intersect(s).Volume() for n,s in d.items() if n!=NAMES['roller'])
        assert v<1e-5,('nominal rotation sample overlap',angle,v)
        rotation[str(angle)]=v
    m=sum(volumes[n] for n in ('P1_BASE','P2_ROLLER','P3_AXLE','P4_SPACER'))*.00000785+.074
    assert near(m,.7265278,.001),'mixed mass estimate'
    return a,{'occurrences':records,'quantities':dict(counts),'pairwise_overlap_mm3':intersections,'nominal_rotation_overlap_mm3':rotation,'mass_estimate_kg':m}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_spec(path,csvpath,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        assert near(p.rect.width/U,210,.05) and near(p.rect.height/U,297,.05) and not p.rotation,'spec A4'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        lines=[]
        for dr in p.get_drawings():
            for it in dr['items']:
                if it[0]=='l':lines.append(tuple((v.x/U,v.y/U) for v in it[1:]))
        def exact(a,b):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in lines)
        for x in (26,32,40,110,173,183):assert exact((x,5),(x,252)),'spec form columns'
        for y in (20,28,36,44,52,60,68,76,84,92,100,108,116,124,252):assert exact((20,y),(205,y)),'spec form rows'
        stamp=verify_form2(p,R['designation'],ROOTNAME)
        assert txt((40,36,110,44))=='СПУРВ.0080СБ' and txt((21,36,25,44))=='А2','documentation designation or format'
        assert txt((110,36,173,44))=='Сборочныйчертёж','documentation name'
        assert txt((110,28,173,36))=='Документация' and txt((110,52,173,60))=='Детали' and txt((110,100,173,108))=='Стандартныеизделия','spec heading order'
        rows=[(60,1,'СПУРВ.0080.001','Плита','1'),(68,2,'СПУРВ.0080.002','Ролик','1'),(76,3,'СПУРВ.0080.003','Ось','1'),(84,4,'СПУРВ.0080.004','Втулкараспорная','1'),(108,5,'','Подшипник201','2')]
        for y,pos,des,name,count in rows:
            assert txt((33,y,39,y+8))==str(pos),'spec position'
            assert txt((41,y,109,y+8))==des and txt((111,y,172,y+8))==name,'spec designation/name'
            assert txt((174,y,182,y+8))==count==str(geo['quantities'][pos]),('spec quantity',pos)
        assert txt((111,116,172,124))=='ГОСТ520-2011','bearing standard'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def inkfrac(rect):
            x0,y0,x1,y1=[round(q*U*2) for q in rect]
            return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
        for y,pos,des,name,count in rows:
            assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
    with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
    expected=[['Поз.','Раздел','Обозначение','Наименование','Кол.'],
        ['1','Детали','СПУРВ.0080.001','Плита','1'],
        ['2','Детали','СПУРВ.0080.002','Ролик','1'],
        ['3','Детали','СПУРВ.0080.003','Ось','1'],
        ['4','Детали','СПУРВ.0080.004','Втулка распорная','1'],
        ['5','Стандартные изделия','','Подшипник 201 ГОСТ 520-2011','2']]
    assert r==expected,'CSV BOM mismatch'
    return {'form2':stamp,'specification_sha256':sha(path),'csv_sha256':sha(csvpath),'five_unique_positions':True,'six_occurrences':True,'separate_specification_A4':True}
def check_pdf(path,a,geo,*,spec=None,csvpath=None):
    spec=Path(spec) if spec else Path(path).with_name('specification.pdf');csvpath=Path(csvpath) if csvpath else Path(path).with_name('specification.csv')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
        norm=re.sub(r'\s+','',p.get_text())
        for t in ['А-А','51*','60*','72*','52±0,2','40±0,2','10±0,1','4отв.⌀7±0,1','28±0,1','⌀46±0,1','36±0,1','30±0,1ммотустановочнойплоскостиплиты.','Учебноезадание.Недляпроизводства.']:
            assert t in norm,('missing text',t)
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert 'Техническиетребования' not in norm,'unnecessary TT heading'
        assert 'Осьролика:36±0,1ммотлевойи30±0,1ммотнижнейграниплиты.' in norm,'TT units'
        spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
        dim=next(sz for t,sz in spans if t.strip()=='51*')
        aa=next(sz for t,sz in spans if t.strip()=='А-А')
        assert abs(aa/dim-2)<.01,'section label height'
        mass_value=mass_estimate(a);assert txt((554,380,571,394))==mass_value=='0,726','mixed catalog/geometry mass'
        thick=[];thin=[];medium=[];arrows=[];dots=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                linepts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
                if linepts:arrows.append(linepts)
                if len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
                    b=dr['rect'];dots.append(((b.x0+b.x1)/2/U,(b.y0+b.y1)/2/U,b.width/U))
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if .49<=w<=.62:thick.append(q)
                if .18<=w<=.30:thin.append(q)
                if .32<=w<=.38:medium.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for t,d in [((122,48),(1,0)),((122,189),(1,0))]:arrow_at(t,d)
        anchors=[
            ('P1_BASE',(368,292),(334,327),(320,327),1),
            ('P2_ROLLER',(400,242),(410,215),(423,215),2),
            ('P3_AXLE',(456,280),(490,259),(503,259),3),
            ('P4_SPACER',(420,296),(440,350),(453,350),4),
            ('P5_BEARING_L',(400,254),(380,207),(367,207),5),
            ('P5_BEARING_R',(440,254),(477,210),(491,210),5)]
        assert len(dots)==6,'six occurrence dots'
        for n,t,b,e,k in anchors:
            assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),('occurrence dot',n)
            assert exact(t,b,thin) and exact(b,e,thin),('occurrence leader',n)
            x0,x1=sorted((b[0],e[0]));assert txt((x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('occurrence position',n)
            x=(t[0]-360)/2;z=(342-t[1])/2
            sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
            assert sh.isInside(cq.Vector(x,36,z),1e-6),('leader not in actual occurrence',n)
        dims=[((267,187),(369,187)),((249,54),(249,174)),((299,31),(355,31)),((382,68),(382,160)),
            ((50,201),(194,201)),((70,212),(174,212)),((50,224),(70,224)),((212,74),(212,154)),((212,154),(212,174))]
        for l,r in dims:
            assert exact(l,r,thin),('dimension',l,r)
            d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
        mtip=(174+7/math.sqrt(2),74-7/math.sqrt(2))
        assert exact(mtip,(200,45),thin),'mount diameter target';arrow_at(mtip,(mtip[0]-200,mtip[1]-45))
        c=[check_cross(p,xy) for xy in [(70,154),(174,154),(70,74),(174,74),(122,114)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        occ={ch.name:ch.toCompound() for ch in a.children}
        ff,tt,aa,sec=views(a,occ)
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa),[front,end,A])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        # Exact bearing crosses in four half-section rectangles; no diagonal
        # substitute or arbitrary one cross in the central bore.
        cross_centers=[(402,260),(402,304),(438,260),(438,304)]
        for x,y in cross_centers:
            assert exact((x-2.5,y),(x+2.5,y),medium) and exact((x,y-2.5),(x,y+2.5),medium),('bearing cross',x,y)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        for x,y in cross_centers:
            assert all(ink(q) for q in ((x,y),(x-2,y),(x+2,y),(x,y-2),(x,y+2))),'bearing cross masked'
        def frac(x,y):
            coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
            return sum(ink(q,0) for q in coords)/len(coords)
        for x,y in [(366,232),(409,240),(425,320)]:assert frac(x,y)>.025,('material hatch missing',x,y)
        for x,y in [(394,263),(430,263),(394,307),(430,307),(405,277),(446,277)]:assert frac(x,y)<.04,('bearing or axle section hatched',x,y)
        for n,t,b,e,k in anchors:assert ink(t),'occurrence dot masked'
        e={'full_HLR_sample_counts':[len(q) for q in allpts],'six_addressed_position_dots':True,'checked_dim_lines':len(dims),'checked_crosses':len(c),'bearing_half_crosses':4,'full_cut_with_component_hatching':True,'mass_estimate':mass_value}
    e.update(check_spec(spec,csvpath,geo));return e
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0080.step';pdf=ROOT/'SPURV-0080.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
    a,g=check_model(step);e=check_pdf(pdf,a,g)
    neg=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('bottom_touch','roller_shift','swap_bearings','spacer_missing','spacer_shift','bearing_missing','bearing_shift'):
            p=tmp/(label+'.step');make_model(p,label)
            neg.append(reject(lambda:check_model(p),label))
        for label in ('hatched_bearing','hatched_axle','missing_cross','wrong_cross','reverse_cut','wrong_position','wrong_axis_x'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g,spec=spec,csvpath=csvpath),label))
        for label in ('wrong_quantity','wrong_bearing','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
            p=tmp/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
        p=tmp/'masked.pdf'
        with fitz.open(str(spec)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (175,109,181,114.5)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_spec(p,csvpath,g),'quantity masked'))
        p=tmp/'masked_cross.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (399,257,405,263)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_pdf(p,a,g,spec=spec,csvpath=csvpath),'bearing cross masked'))
        for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
            p=tmp/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender mismatch',n)
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
