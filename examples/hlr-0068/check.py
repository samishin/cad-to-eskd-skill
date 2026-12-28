"""Independent nominal STEP/PDF address audit and explicit negative regressions."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='102f98316ddbaeeb792148e8d66b25a32852bd98a797a6ad1cb8d919581ae1cc','profile requirements revision changed'
    sols=cq.importers.importStep(str(path)).vals();assert len(sols)==1,'one transfer root'
    s=sols[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,70,0,38)),'bounds'
    assert len(s.Faces())==30,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            if abs(d.Z())>.999999:cylinders.append((0,c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
            elif abs(d.Y())>.999999:cylinders.append((1,c.Radius(),loc.X(),loc.Z(),b.ymin,b.ymax))
            else:raise AssertionError('axis')
        elif g=='CONE':
            c=q.Cone();a=c.Apex();cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z()))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face')
    expected=[(0,5,x,y,18,38) for x in (17,60) for y in (15,49)]
    expected += [(1,3,x,z,0,14) for x in (73,91) for z in (10,22)]
    expected += [(0,6,35,32,.6,18),(0,5,82,48,25,38),(1,4,82,16,14,26)]
    assert len(cylinders)==len(expected) and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinder address or depth'
    ce=[(45,35,32,6.6),(59,82,48,25-5/math.tan(math.radians(59))),(59,82,26+4/math.tan(math.radians(59)),16)]
    assert len(cones)==3 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'cone address or angle'
    for p in [(12,65,10,54,18,18),(70,94,14,14,7,25),(12,12,15,49,18,38),(65,65,15,49,18,38),(73,91,0,14,7,7),(73,91,0,14,25,25)]:
        assert any(eq(q,p) for q in planes),('pocket face',p)
    # Independent formula: two rounded rectangular pockets, nonoverlapping holes.
    rr=lambda w,h,r:w*h-(4-math.pi)*r*r
    vol=100*70*38-rr(53,44,5)*20-rr(24,18,3)*14-math.pi*6**2*18
    vol-=math.pi*.6*(6**2+6*6.6+6.6**2)/3-math.pi*6**2*.6
    vol-=math.pi*4**2*(12+4/math.tan(math.radians(59))/3)+math.pi*5**2*(13+5/math.tan(math.radians(59))/3)
    assert near(vol,s.Volume(),1e-3),'volume formula'
    f,t,a,b=views(s)
    assert len(a['section'])==14 and len(b['section'])==18 and len(a['full']['sharp'])==20 and len(b['full']['sharp'])==25,'full-cut geometry'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'pocket_plane_count':6,'volume_mm3':s.Volume(),'formula_mm3':vol,'A_section_edges':14,'A_full_sharp_edges':20,'B_section_edges':18,'B_full_sharp_edges':25}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from pdf_text_layout import check_text_norm

def check_pdf(path,s,geo):
    from datum_orientation_gate import check as check_planar_datum
    datum_orientation=check_planar_datum(path,510,111,'А',8)
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,tip=(527, 19),bracket_tip=(574, 17),value='Ra 6,3')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Корпус измерительного прибора',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        text_norm=check_text_norm(p,[('А-А', (445, 20)), ('Б-Б', (450, 154)), ('А', (43, 258)), ('А', (254, 249)), ('Б', (202, 152)), ('Б', (202, 311.5))],('100±0,2', (150, 24.4)),[('1. Неуказанные предельные отклонения: линейных ±0,2 мм, углов ±1°.', 310), ('2. Угол конусов доньев отверстий 2 и 3: 118°±1°.', 318), ('3. Стенки и дно карманов, отверстия 2 и 3: Ra 3,2.', 326), ('4. Заусенцы удалить.', 334), ('5. Учебное задание. Не для производства.', 342)])
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','100±0,2','38±0,2','24±0,1','6±0,1','18±0,1','7±0,1','R3(4места)','70±0,2','44±0,1','10±0,1','53±0,1','12±0,1','R5(4места)','20±0,1','⌀12H7(+0,018)','0,6±0,1×45°','Ra1,6','14±0,1','⌀10±0,1','13±0,1','⌀8±0,1','118°±1°','0,05','Ra3,2','Ra6,3','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((435,12,460,21))=='А-А' and txt((438,146,462,155))=='Б-Б','section labels'
        fit=check_unilateral(p,'⌀12H7',(404.22,132.4),'(+0,018)',(1,0),upper=True)
        assert txt((418,88,427,107))=='Ra1,6','seat roughness address'
        assert txt((465,158,494,169))=='12±0,1','front blind cylindrical depth address'
        assert txt((493,172,522,180))=='14±0,1','front pocket depth address'
        cols=[26,65,123,181,239,297];ys=[342,352,362,372,382]
        rows=[('Поз.','X±0,1','Y±0,1','Z±0,1','Размеры'),('1','35','32','-','см.А-А'),('2','82','48','-','см.Б-Б'),('3','82','-','16','см.Б-Б')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3))==v,('coordinate table',j,i)
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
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
        for t,d in [((45,238),(0,-1)),((258,238),(0,-1)),((214,156),(1,0)),((214,314),(1,0))]:arrow_at(t,d)
        s2=math.sqrt(2)
        leads=[((214+8/s2,79-8/s2),(224,45)),((232+6/s2,111-44-6/s2),(252,50)),((120-12/s2,238-12/s2),(95,222)),((214+10/s2,206-10/s2),(237,180)),((170+10/s2,204-10/s2),(177,180)),((427.6,110.4),(450,124)),((445,75),(427,51)),((480,249),(473,287)),((492,229),(542,221))]
        # R3 centre is 232,67? its actual centre x=232,z=22 -> y67.
        for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        # All independent dimension lines, including a short externally-arrowed dimension.
        dims=[((50,26),(250,26)),((190,130),(238,130)),((74,315),(180,315)),((50,326),(74,326)),((403,134),(427,134)),((492,180),(520,180)),((468,169),(492,169)),((414,185),(434,185)),
              ((33,35),(33,111)),((265,61),(265,97)),((278,97),(278,111)),((29,162),(29,302)),((38,194),(38,282)),((38,282),(38,302)),((557,35),(557,75)),((367,197),(367,223))]
        for l,r in dims:
            assert exact(l,r,thin),('dimension',l,r)
            d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
        assert exact((233,140),(255,140),thin),'outside arrow extensions'
        arrow_at((238,140),(1,0));arrow_at((250,140),(-1,0))
        c=[check_cross(p,xy) for xy in [(214,79),(120,238),(214,206)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        ff,tt,aa,bb=views(s);geo2=[ff,tt,aa['full'],bb['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[front,top,A,B])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        # Actual full-cut-only circular far-wall edges, not plane intersections.
        for ab in [((403,75),(427,75)),((414,223),(434,223)),((468,249),(468,233))]:
            assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in sampled([ab],lambda p:p)),('full cut rear wall edge missing',ab)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Check actual hatch pixels in independently chosen interior squares and blank void.
        def frac(x,y):
            coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
            return sum(ink(q,0) for q in coords)/len(coords)
        for x,y in [(350,50),(505,88),(390,245),(500,258)]:assert frac(x,y)>.025,('material hatch missing',x,y)
        for x,y in [(379,44),(450,62),(418,203),(508,236)]:assert frac(x,y)<.04,('void hatched',x,y)
        for x,y in [(410,75),(423,75),(418,223),(430,223),(468,237),(468,245)]:assert ink((x,y)),'full cut rear edge masked'
        return {'datum_orientation':datum_orientation,'text_layout_normative_subset':text_norm,'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':20,'checked_crosses':len(c),'checked_dim_lines':len(dims)+1,'checked_positional_leaders':len(leads),'fit':fit}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0068.step';pdf=ROOT/'SPURV-0068.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('pocket_shift','side_depth','corner_radius','seat_shift','front_axis','top_axis','top_depth','chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('small_image_labels','old_tt_header','tt_left','missing_tt_mm','wrong_section','wrong_caption','reverse_cut','wrong_depth','wrong_fit','wrong_ra','wrong_side_depth','wrong_coord','duplicate_size_table','wrong_view_table','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (416,222,427,224)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'full section far edge masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
        old=tmp/'old_datum_orientation.pdf';render(step,old,'old_datum_orientation');neg.append(reject(lambda:check_pdf(old,s,g),'old planar datum apex to contour'))
        masked=tmp/'masked_datum_triangle.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (509.05,111.35,509.32,111.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(masked))
        neg.append(reject(lambda:check_pdf(masked,s,g),'physical datum base interior masked'))
        same=tmp/'datum_exact_replay.pdf';render(step,same);assert sha(same)==sha(pdf),'datum exact replay mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
