"""Independent analytic sphere, actual STEP faces, addressed PDF and mutation checks."""
from pathlib import Path
import math,re,hashlib,json,tempfile,subprocess,sys
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,top,detail,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='e0b9ec2c0661ec0a47d94846ab6e4a902cd24c5e2bb53aaa94ab36b784c3eb7c','profile requirement revision changed'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-30,30,-30,30,0,14)),'bounds'
    assert len(s.Faces())==10,'face count'
    cylinders=[];cones=[];plane=[];sphere=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'vertical cylinder axis';cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone axis';cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();plane.append((b.zmin,b.zmax,n.z,f.Area()))
        elif g=='SPHERE':
            c=q.Sphere();loc=c.Location();sphere.append((c.Radius(),loc.X(),loc.Y(),loc.Z(),b.zmin,b.zmax,f.Area()))
            # Analytic spherical face plus its two circular truncation boundaries.
            # OCCT's meridian seam is itself circular R50; it is not a third rim.
            rims=[]
            for e in f.Edges():
                assert e.geomType()=='CIRCLE','sphere bounded by circular meridian/rims'
                rad=e.radius();p=e.arcCenter();eb=e.BoundingBox()
                if near(eb.zmin,eb.zmax):rims.append((rad,p.x,p.y,p.z))
                else:assert near(rad,50),'meridional seam R50'
            assert match(rims,[(30,0,0,6),(14,0,0,14)]),'physical sphere truncation rims'
        else:raise AssertionError('not analytic sphere/cylinder/cone/plane: '+g)
    assert match(cylinders,[(30,0,0,.8,6),(15,0,0,.5,4),(11,0,0,4,13)]),'actual cylinders, bore location/seat diameter/depth'
    assert match(cones,[(45,0,0,-29.2,0,.8),(45,0,0,15.5,0,.5),(45,0,0,2,13,14)]),'chamfer apex/range/angle'
    assert match(plane,[(0,0,-1,math.pi*(29.2**2-15.5**2)),(4,4,-1,math.pi*(15**2-11**2)),(14,14,1,math.pi*(14**2-12**2))]),'end/shoulder plane geometry and area'
    assert match(sphere,[(50,0,0,-34,6,14,2*math.pi*50*8)]),'sphere radius and true centre on bore axis, full analytical area'
    # Volume independent of OCCT topology, from frustum/cylinders and
    # integral of circular cross-sectional area over the true sphere.
    vouter=math.pi*(.8*(29.2**2+29.2*30+30**2)/3+30**2*(6-.8)+50**2*(14-6)-((14+34)**3-(6+34)**3)/3)
    void=math.pi*(.5*(15.5**2+15.5*15+15**2)/3+15**2*3.5+11**2*9+(11**2+11*12+12**2)/3)
    volume=vouter-void;assert near(s.Volume(),volume,1e-4),'volume independent integral'
    f,t,a=views(s);assert len(closed_loops(a['section']))==2 and len(a['full']['sharp'])>len(a['section']),'actual full cut'
    return s,{'faces':10,'cylinders':cylinders,'cones':cones,'planes':plane,'sphere':sphere,'analytical_volume_mm3':volume,'volume_mm3':s.Volume(),'sphere_true_radius_mm':50,'sphere_axis_center_offset_mm':0,'closed_section_loops':2}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g):
    from planar_datum_witness import check_planar_datum
    check_planar_datum(path,231,140,1.7,3.1,8,'В')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2,5:1',material=R['material'],revision='01',mass_contract=mass_contract(s),blank_organization=True)
        norm=re.sub(r'\s+','',p.get_text());assert 'Учебныйобразец' not in norm and 'Техническиетребования' not in norm,'unconfirmed organization or redundant TT header'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((151,20,169,32),'А-А'),((58,116,65,129),'14±0,1'),((41,129,48,136),'6*'),((46,92,74,99),'СфераR50±0,1'),((255,98,269,105),'Ra0,8'),((29,157,52,164),'0,8±0,1×45°'),((148,149,172,157),'⌀22H7(+0,021)'),((152,167,168,174),'⌀30±0,1'),((172,117,184,123),'4±0,1'),((247,158,270,165),'0,5±0,1×45°'),((85,171,99,178),'Ra3,2'),((151,350,169,357),'⌀60±0,15'),((255,174,272,181),'⌀28±0,1'),((406,47,434,59),'Б(10:1)'),((339,67,358,74),'1±0,1×45°'),((388,143,395,156),'Ra1,6'),((515,76,524,83),'0,05'),((544,24,558,31),'Ra6,3')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        assert txt((540,402,588,414))=='','graph 9 unconfirmed organization stays blank'
        assert txt((229,149,233,156))=='В' and txt((528,76,533,83))=='В','datum and tolerance frame same distinct label'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀60±0,15');letters=[v for v in spans if v['text'] in ('А-А','А','Б','Б (10:1)')];assert len(letters)==5 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels'
        tts=[v for v in spans if re.match(r'^[1-5]\. |^    не более',v['text'])];assert len(tts)==6 and all(404<v['bbox'][0]/U<v['bbox'][2]/U<589 and 298<v['bbox'][1]/U<v['bbox'][3]/U<350 for v in tts),'TT above stamp'
        for q in ['*Размердлясправок.','ОбщиедопускипоГОСТ30893.1-2002-m.','Смещениецентрасферыотосиотверстиянеболее0,05мм.','Учебноезадание.Недляпроизводства.']:assert q in norm,q
        fit=check_unilateral(p,'⌀22H7',(149.016,154.4),'(+0,021)',(1,0),upper=True)
        paths=p.get_drawings();thick=[];thin=[];arrows=[];cubics=[]
        for rr in paths:
            w=(rr.get('width') or 0)/U
            if rr['type']=='f' and rr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in rr['items'] if o[0]=='l' for v in o[1:]])
            for i in rr['items']:
                if i[0]=='c' and .17<=w<=.30:cubics.append(tuple((v.x/U,v.y/U) for v in i[1:]))
                if i[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in i[1:]);(thick if w>=.5 else thin if .17<=w<=.30 else []).append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;want=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in want) for vv in arrows),('arrow',t,d)
        for a,b,da,db in [((64,105),(64,140),(0,-1),(0,1)),((47,125),(47,140),(0,-1),(0,1)),((132.5,156),(187.5,156),(-1,0),(1,0)),((122.5,173),(197.5,173),(-1,0),(1,0)),((85,356),(235,356),(-1,0),(1,0))]:
            assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,da);arrow_at(b,db)
        assert exact((171,123),(171,144),thin) and exact((171,123),(185,123),thin),'actual counterbore depth dim line and shelf';arrow_at((171,130),(0,1));arrow_at((171,140),(0,-1))
        assert exact((197.5,130),(169,130),thin) and exact((198.75,140),(169,140),thin),'depth witnesses'
        for q in [(75,265),(245,265)]:arrow_at(q,(0,-1))
        # Sphere arrow points exactly to R50 surface along radius direction.
        z=-34+math.sqrt(50**2-25**2);tip=(97.5,140-2.5*z);bend=(tip[0]-11,tip[1]-22*(z+34)/50)
        assert exact(tip,bend,thin) and exact(bend,(33,bend[1]),thin),'radial sphere dimension witness';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        z2=-34+math.sqrt(50**2-23**2);t2=(217.5,140-2.5*z2)
        leads=[(t2,(251,105)),((86,139),(56,163)),((198.125,139.375),(237,164)),((106,140),(81,178)),((160+35/math.sqrt(2),265-35/math.sqrt(2)),(245,180)),((400,125),(366,73)),((415,120),(482,77))]
        for a,b in leads:assert exact(a,b,thin),('addressed surface leader',a,b);arrow_at(a,(a[0]-b[0],a[1]-b[1]))
        assert exact((395,160),(391,162.5),thin) and exact((395,160),(387.2,155.5),thin),'bore Ra sign touches actual bore wall'
        tc=check_cross(p,(160,265));assert check_raster_cross(p,tc['center_mm'])
        # Source detail circle actually encloses selected upper transition.
        rr=11.25;cx,cy=193.75,107.5
        circ=[v for v in cubics if all(math.dist(q,(cx,cy))<rr*1.25 for q in v)]
        assert len(circ)==4 and all(any(math.dist(q,w)<.06 for v in circ for q in (v[0],v[-1])) for w in ((cx+rr,cy),(cx-rr,cy),(cx,cy+rr),(cx,cy-rr))),'actual source crop circle'
        # Actual contours from STEP HLR on main cut, top and genuine enlarged detail.
        ff,tt,aa=views(s);pts=[]
        for ii,(q,fn) in enumerate([(aa['full'],A),(tt,top),(aa['full'],detail)]):
            pp=[]
            for row in q['sharp']+q['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        t=(k+.39)/n;z=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                        if ii!=2 or math.dist(z,(420,130))<44.0:pp.append(z)
            pts.append(pp)
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp),('full HLR contour missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR contour'
        # Clear bore and visible hatching on true cut material, not unrelated white masks.
        for rect,max_density in [((143,114,151,121),.01),((401,129,408,136),.01)]:
            # second witness lies just inside solid detail? use main and known clear
            # detail air left of wall instead (387..391, 133..137).
            if rect==(401,129,408,136):rect=(382,132,390,137)
            p0=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[q*U for q in rect]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<145 for v in p0.samples)/len(p0.samples)<max_density,('hatch crosses empty bore',rect)
        for rect in [(110,122,117,131),(408,140,418,149)]:
            p0=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[q*U for q in rect]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<145 for v in p0.samples)/len(p0.samples)>.025,('material hatch missing',rect)
        for rect,value in texts:
            a,b,c0,d0=map(lambda n:round(n*U*4),rect)
            assert sum(buf[yy*pix.stride+xx]<125 for yy in range(b,d0) for xx in range(a,c0))>100,'addressed label raster invisible'
        return {'HLR_sample_counts':[len(q) for q in pts],'dimension_lines':6,'sphere_radial_leader':True,'detail_scale':10,'unilateral_fit':fit,'actual_surface_leaders':len(leads),'form1_organization_blank':True,'TT_above_stamp_without_heading':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0087.step';pdf=ROOT/'SPURV-0087.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];delta={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        dd=tmp/'old-planar-datum.pdf';render(step,dd,'old_planar_datum');neg.append(reject(lambda:check_pdf(dd,s,g),'old inverted planar datum'))
        dd=tmp/'masked-planar-datum.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (229.5,140.4,232.5,141.1)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(dd))
        neg.append(reject(lambda:check_pdf(dd,s,g),'masked planar datum base'))
        for label in ('outer_diameter','height','outer_bevel','sphere_radius','sphere_boundary','sphere_fake','bore','bore_bevel','counterbore','counter_depth','counter_bevel','bore_eccentric'):
            p=tmp/(label+'.step');m=make_model(p,label);delta[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','small_label','wrong_height','radius_off_sphere','wrong_radius','wrong_sphere_ra','wrong_fit_anchor','wrong_fit','wrong_counter','wrong_depth','reverse_cut','wrong_outer','wrong_boundary','wrong_bore_ra','TT_heading','wrong_center_note'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for label,rect in [('sphere radius masked',(46,92,74,99)),('detail contour masked',(394,120,420,150))]:
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        p=tmp/'rebuilt.step';q=tmp/'rebuilt.pdf';subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(p)],cwd=ROOT,check=True);s2,g2=check_model(p);render(p,q);check_pdf(q,s2,g2)
        def normalized(p):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
        assert normalized(p)==normalized(step),'STEP regenerated content except header timestamp';assert sha(q)==sha(pdf),'PDF byte repeatability'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':delta,'reproducibility':{'STEP_same_except_FILE_NAME_time':True,'PDF_byte_identical':True},'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
