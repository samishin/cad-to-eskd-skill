"""Independent audit of named STEP occurrences, actual A2 assembly and A4 BOM."""
from pathlib import Path
import math,re,hashlib,json,tempfile,csv,itertools
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES
from form2_layout import verify_form2
from drawing import render,specification,spec_csv,front,top,A,mass_contract,U,ROOTNAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from collections import Counter
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def bounds(s):
    b=s.BoundingBox();return (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='6db62a0a2b7a563ec36c3bc230306c896a422d7886da45ce76dacc2ddf2a9a49','profile requirements revision changed'
    a,d=read_occurrences(path)
    assert a.name=='SPURV_0074' and set(d)==set(NAMES.values()),'XCAF occurrence tree or count'
    assert len(a.toCompound().Solids())==6 and len(cq.importers.importStep(str(path)).val().Solids())==6,'flat transfer count differs'
    # Bounds are fixed, occurrence-specific independent author witnesses.
    r=13/math.sqrt(3);h=r
    exp={'P1_BASE':(0,120,0,72,0,18),'P2_SLIDER':(15,105,16,56,18,52),
        'P3_BOLT_L':(23.5,36.5,36-h,36+h,9.6,34.9),'P3_BOLT_R':(83.5,96.5,36-h,36+h,9.6,34.9),
        'P4_WASHER_L':(22,38,28,44,28,29.6),'P4_WASHER_R':(82,98,28,44,28,29.6)}
    volumes={'P1_BASE':120*72*18-4*math.pi*4.5**2*18-2*math.pi*4**2*12,
             'P2_SLIDER':90*40*10+30*30*24-2*(16*9+math.pi*4.5**2)*10}
    for side in ('L','R'):
        volumes['P3_BOLT_'+side]=math.pi*4**2*20+math.sqrt(3)/2*13**2*5.3
        volumes['P4_WASHER_'+side]=math.pi*(8**2-4.2**2)*1.6
    expected_cyl={'P1_BASE':[(4.5,x,y,0,18) for x in (10,110) for y in (10,62)]+[(4,x,36,6,18) for x in (30,90)],
        'P2_SLIDER':[(4.5,x,36,18,28) for x in (22,38,82,98)]}
    for x,side in ((30,'L'),(90,'R')):
        expected_cyl['P3_BOLT_'+side]=[(4,x,36,9.6,29.6)]
        expected_cyl['P4_WASHER_'+side]=[(4.2,x,36,28,29.6),(8,x,36,28,29.6)]
    records={}
    for n,s in d.items():
        assert s.isValid() and len(s.Solids())==1,'one solid per occurrence'
        assert eq(bounds(s),exp[n]),('occurrence address or placement',n,bounds(s))
        assert near(s.Volume(),volumes[n],1e-4),('occurrence nominal volume',n)
        cylinders=[]
        for f in s.Faces():
            if f.geomType()=='CYLINDER':
                c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox()
                assert abs(c.Axis().Direction().Z())>.999999,'unexpected cylindrical direction'
                cylinders.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
            else:assert f.geomType()=='PLANE',('unexpected face',n)
        assert len(cylinders)==len(expected_cyl[n]) and all(eq(x,y) for x,y in zip(sorted(cylinders),sorted(expected_cyl[n]))),('cylinder address',n,cylinders)
        records[n]={'bbox_mm':bounds(s),'volume_mm3':s.Volume(),'cylinders':cylinders,'position':int(n[1])}
    counts=Counter(r['position'] for r in records.values())
    assert counts=={1:1,2:1,3:2,4:2},'BOM occurrence count'
    intersections={}
    for n,m in itertools.combinations(d,2):
        v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m,v);intersections[n+' '+m]=v
    # Actual nominal endpoint travel (not strength or operating clearance proof).
    motion={}
    for shift in (-9,-8,0,8,9):
        slider=d[NAMES['slider']].translate(cq.Vector(shift,0,0))
        v=sum(slider.intersect(d[NAMES['bolt_'+k]]).Volume() for k in ('left','right'))
        assert (v<1e-5)==(abs(shift)<=8),('travel',shift,v)
        motion[str(shift)]=v
    return a,{'occurrences':records,'quantities':dict(counts),'pairwise_overlap_mm3':intersections,'travel_bolt_overlap_mm3':motion}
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
        assert txt((40,36,110,44))=='СПУРВ.0074СБ' and txt((21,36,25,44))=='А2','documentation designation or format'
        assert txt((110,36,173,44))=='Сборочныйчертёж','documentation name'
        assert txt((110,28,173,36))=='Документация' and txt((110,52,173,60))=='Детали' and txt((110,84,173,92))=='Стандартныеизделия','spec heading order'
        rows=[(60,1,'СПУРВ.0074.001','Плита','1'),(68,2,'СПУРВ.0074.002','Ползун','1'),(92,3,'','БолтМ8-6g×20.58','2'),(108,4,'','ШайбаА.8.01.08кп.016','2')]
        for y,pos,des,name,count in rows:
            assert txt((33,y,39,y+8))==str(pos),'spec position'
            assert txt((41,y,109,y+8))==des and txt((111,y,172,y+8))==name,'spec designation/name'
            assert txt((174,y,182,y+8))==count==str(geo['quantities'][pos]),('spec quantity',pos)
        assert txt((111,100,172,108))=='ГОСТ7798-70' and txt((111,116,172,124))=='ГОСТ11371-78','hardware standard'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def inkfrac(rect):
            x0,y0,x1,y1=[round(q*U*2) for q in rect]
            return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
        for y,pos,des,name,count in rows:
            assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
    with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
    expected=[['Поз.','Раздел','Обозначение','Наименование','Кол.'],
        ['1','Детали','СПУРВ.0074.001','Плита','1'],
        ['2','Детали','СПУРВ.0074.002','Ползун','1'],
        ['3','Стандартные изделия','','Болт М8-6g×20.58 ГОСТ 7798-70','2'],
        ['4','Стандартные изделия','','Шайба А.8.01.08кп.016 ГОСТ 11371-78','2']]
    assert r==expected,'CSV BOM mismatch'
    return {'form2':stamp,'specification_sha256':sha(path),'csv_sha256':sha(csvpath),'four_unique_positions':True,'six_occurrences':True,'separate_specification_A4':True}
def check_pdf(path,a,geo,*,spec=None,csvpath=None):
    spec=Path(spec) if spec else Path(path).with_name('specification.pdf');csvpath=Path(csvpath) if csvpath else Path(path).with_name('specification.csv')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01',mass_contract=mass_contract(a))
        norm=re.sub(r'\s+','',p.get_text())
        for t in ['А-А','120*','52*','72*','100±0,2','52±0,2','10±0,1','4отв.⌀9±0,1','30*','Ходползуна±8отпоказанногосреднегоположения.','Учебноезадание.Недляпроизводства.']:assert t in norm,('missing text',t)
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        thick=[];thin=[];arrows=[];dots=[]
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
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for t,d in [((45,261),(0,-1)),((295,261),(0,-1))]:arrow_at(t,d)
        anchors=[
            ('P1_BASE',(351,128),(337,162),(325,162),1),
            ('P2_SLIDER',(451,64),(467,31),(480,31),2),
            ('P3_BOLT_L',(387,80),(369,52),(352,52),3),
            ('P3_BOLT_R',(515,80),(535,52),(552,52),3),
            ('P4_WASHER_L',(378,86.4),(356,73),(343,73),4),
            ('P4_WASHER_R',(524,86.4),(546,73),(559,73),4)]
        assert len(dots)==6,'six occurrence dots'
        for n,t,b,e,k in anchors:
            assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),('occurrence dot',n)
            assert exact(t,b,thin) and exact(b,e,thin),('occurrence leader',n)
            x0,x1=sorted((b[0],e[0]));assert txt((x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('occurrence position',n)
            # Convert printed tip to section coordinates, independently verify
            # target is inside named nominal solid (not another body).
            x=(t[0]-331)/2;z=(144-t[1])/2
            sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
            assert sh.isInside(cq.Vector(x,36,z),1e-6),('leader not in actual occurrence',n)
        dims=[((50,157),(290,157)),((33,40),(33,144)),((33,189),(33,333)),((70,351),(270,351)),((50,363),(70,363)),((306,209),(306,313)),((306,313),(306,333)),((140,216),(200,216)),((192,231),(192,291))]
        for l,r in dims:
            assert exact(l,r,thin),('dimension',l,r)
            d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
        mtip=(270+9/math.sqrt(2),209-9/math.sqrt(2))
        assert exact(mtip,(285,172),thin),'mount diameter target';arrow_at(mtip,(mtip[0]-285,mtip[1]-172))
        c=[check_cross(p,xy) for xy in [(70,313),(270,313),(70,209),(270,209),(110,261),(230,261)]]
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
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa),[front,top,A])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Actual hatching signs in material squares; signs differ. Clipped
        # vector hatching may be invisible outside its path, so check raster.
        # Test diagonal raster lines on 8 mm square, excluding labels.
        def frac(x,y):
            coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
            return sum(ink(q,0) for q in coords)/len(coords)
        for x,y in [(345,132),(445,75),(480,100)]:assert frac(x,y)>.025,('material hatch missing',x,y)
        for x,y in [(385,92),(505,92)]:assert frac(x,y)<.04,('bolt section not unhatched',x,y)
        detail=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);dbuf=detail.samples_mv
        def ink4(q):
            x,y=[round(v*U*4) for v in q];return dbuf[y*detail.stride+x]<145
        for x0,x1 in [(379,382.4),(399.7,406.3),(519.7,522.3),(496,502)]:
            pts=[(x0+i*.2,85.3+j*.2) for i in range(round((x1-x0)/.2)) for j in range(12)]
            assert sum(ink4(q) for q in pts)/len(pts)<.045,'washer section not unhatched'
        def hatch_score(x,y,sign):
            # For each line candidate through probe, pick max fraction of ink
            # along a 7mm diagonal. Hatching is y=-x in base, y=x in slide.
            return max(sum(ink((x+k*.35,y+off+sign*k*.35),0) for k in range(19))/19 for off in [i*.28 for i in range(-5,6)])
        assert hatch_score(343,132,-1)>.55 and hatch_score(343,132,1)<.45,'base hatch direction'
        assert hatch_score(438,59,1)>.55 and hatch_score(438,59,-1)<.45,'slider hatch direction'
        for n,t,b,e,k in anchors:assert ink(t),'occurrence dot masked'
        e={'full_HLR_sample_counts':[len(q) for q in allpts],'six_addressed_position_dots':True,'checked_dim_lines':len(dims),'checked_crosses':len(c),'full_cut_with_component_hatching':True}
    e.update(check_spec(spec,csvpath,geo));return e
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0074.step';pdf=ROOT/'SPURV-0074.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
    a,g=check_model(step);e=check_pdf(pdf,a,g)
    neg=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('slider_shift','swap_bolts','bolt_missing','bolt_lift','washer_missing','washer_shift'):
            p=tmp/(label+'.step');make_model(p,label)
            neg.append(reject(lambda:check_model(p),label))
        for label in ('same_hatch','hatched_bolt','hatched_washer','reverse_cut','swap_position','omit_washer_position','wrong_travel'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g,spec=spec,csvpath=csvpath),label))
        for label in ('wrong_quantity','wrong_standard','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
            p=tmp/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
        p=tmp/'masked.pdf'
        with fitz.open(str(spec)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (175,109,181,114.5)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(reject(lambda:check_spec(p,csvpath,g),'quantity masked'))
        # Byte-identical PDF re-render for both documents and CSV.
        for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
            p=tmp/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender mismatch',n)
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
