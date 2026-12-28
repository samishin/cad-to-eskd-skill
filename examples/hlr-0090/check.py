"""Independent CAD nominal face/volume witness, PDF vector/raster and negative regressions."""
from pathlib import Path
import math,re,hashlib,json,tempfile,sys,subprocess
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='4e55f2f9a4dea4c54d1db872b18121ac9b8d9d98090eec35a49005237386e7bf','requirements'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-55,55,-45,45,0,38)),'envelope'
    assert len(s.Faces())==29,'faces'
    cylinders=[];planes=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'cylinder direction'
            cylinders.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p)))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();cones.append((math.degrees(c.SemiAngle()),l.X(),l.Y(),b.zmin,b.zmax))
        else:raise AssertionError(g)
    expected=[(32,0,0,12,38),(14,0,0,0,29),(21,0,0,29,37),(7,35,24,6,10),(9,35,24,10,12)]
    expected += [(3.5,x,y,0,12) for x in (-44,44) for y in (-34,34)]
    assert len(cylinders)==len(expected) and all(sum(eq(v,x) for v in cylinders)==1 for x in expected),'cylinder radius, address and interval'
    assert len(cones)==1 and eq(cones[0],(45,0,0,37,38)),'entry chamfer'
    fixed=[(-1,0,0,55),(1,0,0,55),(0,1,0,45),(0,-1,0,45),(0,0,-1,0),(0,0,1,12),(0,0,1,38),(0,0,1,6),(0,0,1,10),(0,0,1,29)]
    for p in fixed:assert sum(eq(v,p) for v in planes)==1,('fixed plane',p)
    rvol=0
    for theta,L,w,alpha in ((0,50,8,45),(125,47,6,35),(265,43,10,50)):
        ang=math.radians(theta);a=math.radians(alpha);u=(math.cos(ang),math.sin(ang));v=(-u[1],u[0])
        slope=(math.sin(a)*u[0],math.sin(a)*u[1],math.cos(a),math.sin(a)*L+math.cos(a)*12)
        sides=[(*v,0,w/2),(-v[0],-v[1],0,w/2)]
        for p in sides+[slope]:assert sum(eq(x,p) for x in planes)==1,('rib azimuth, width, toe or slope',theta,p)
        # Integrate exact volume outside cylinder for triangular rib. Adjacent
        # rib wedges are disjoint; no approximation of BRep via triangulation.
        fn=lambda y:.5*(L-math.sqrt(32**2-y*y))**2*math.tan(a)
        N=10000;h=w/N;rvol+=h/3*(fn(-w/2)+fn(w/2)+sum((4 if i%2 else 2)*fn(-w/2+i*h) for i in range(1,N)))
    assert len(planes)==19
    vol=110*90*12+math.pi*32**2*26+rvol-math.pi*(14**2*38+(21**2-14**2)*9+(21+1/3))-4*math.pi*3.5**2*12-math.pi*(7**2*6+(9**2-7**2)*2)
    assert near(s.Volume(),vol,1e-4),('independent volume',s.Volume(),vol)
    a,b,c=views(s)[2:];la,lb,lc=(closed_loops(g['section']) for g in (a,b,c))
    assert len(la)==2 and len(lb)==2 and len(lc)==1,'true section topology'
    assert any(all(abs(math.hypot(*p)-14)<1e-4 for p in row) for row in lb),'radial bore circle'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'planes':len(planes),'independent_rib_volume_mm3':rvol,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'section_loops':[2,2,1],'casting_blank_inferred':False}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from planar_datum_witness import check_planar_datum
    check_planar_datum(path,361,110,1.6,3,9,'Е')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Корпус подшипниковый',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert '9' in stamp['fields_checked'],'graph9'
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        texts=[
          ((133,15,157,23),'⌀64±0,3'),((281,63,290,85),'38±0,1'),((263,91,271,111),'12±0,1'),
          ((132,338,158,346),'110±0,3'),((282,227,290,250),'90±0,3'),((133,134,157,142),'88±0,1'),((263,227,271,250),'68±0,1'),
          ((424,14,456,23),'⌀42+0,025'),((425,113,455,121),'⌀28+0,1'),((550,34,560,52),'9±0,1'),
          ((505,26.5,545,33),'1±0,1×45°'),((509,179,531,187),'⌀18+0,1'),((509,239,531,248),'⌀14+0,1'),
          ((564,194,574,216),'6±0,1'),((458,190,468,202),'2±0,1')]
        for box,v in texts:assert txt(box)==v,('dimension text',box,txt(box),v)
        assert all(x in norm for x in ['А-А','Б-Б(1:1)','В-В(1:1)','Г(4:1)','Ra12,5','Ra1,6','Ra3,2','Ra6,3-4крепёжныхотверстия','4отв.⌀7+0,2','Карман:X=+35±0,1мм;Y=+24±0,1мм.','НеуказанныедопускиобработанныхразмеровпоГОСТ30893.1-2002-m.','Литейнаязаготовка,припуски,радиусыиуклонынеутверждены.','Учебноезадание.Недляпроизводства.']),'addressed requirement text'
        cols=[294,311,356,412,463,520,582];ys=[252,263,274,285,296]
        rows=[('Поз.','φ,град','L,мм','b,мм','α,град','Роль'),('1',"0°±30'",'50±0,3','8±0,2','45°±1°','Ребро'),('2',"125°±30'",'47±0,3','6±0,2','35°±1°','Ребро'),('3',"265°±30'",'43±0,3','10±0,2','50°±1°','Ребро')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.2,ys[j]+.2,cols[i+1]-.2,ys[j+1]-.2))==v,('rib table address',j,i)
        stack=[check_unilateral(p,nom,q,v,(1,0),upper=True) for nom,q,v in [
            ('4отв.⌀7',(73.1,318),'+0,2'),('⌀42',(431.8,20.4),'+0,025'),
            ('⌀28',(433.5,118.4),'+0,1'),('⌀18',(513.8,184.4),'+0,1'),
            ('⌀14',(513.8,245.4),'+0,1')]]
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for a,b,da,db in [((81,22),(209,22),(-1,0),(1,0)),((289,36),(289,112),(0,-1),(0,1)),
            ((270,88),(270,112),(0,-1),(0,1)),((35,345),(255,345),(-1,0),(1,0)),
            ((289,148),(289,328),(0,-1),(0,1)),((57,141),(233,141),(-1,0),(1,0)),
            ((270,170),(270,306),(0,-1),(0,1)),((398,22),(482,22),(-1,0),(1,0)),
            ((412,120),(468,120),(-1,0),(1,0)),((559,34),(559,52),(0,-1),(0,1)),
            ((484,186),(556,186),(-1,0),(1,0)),((492,247),(548,247),(-1,0),(1,0)),
            ((573,192),(573,216),(0,-1),(0,1)),((467,192),(467,200),(0,-1),(0,1))]:
            assert exact(a,b,thin),('dimension vector',a,b);arrow_at(a,da);arrow_at(b,db)
        for xx in (28,278):arrow_at((xx,76),(0,1))
        for yy in (238,190):
            for xx in (30,259):arrow_at((xx,yy),(0,-1))
        for theta,L,bend,end in [(0,50,(234,218),(250,218)),(125,47,(73,191),(57,191)),(265,43,(168,337),(194,337))]:
            a=math.radians(theta);q=T((L*math.cos(a),L*math.sin(a)))
            assert exact(q,bend,thin) and exact(bend,end,thin),'rib leader address';arrow_at(q,(q[0]-bend[0],q[1]-bend[1]))
        assert exact((482,22),(497,22),thin),'axis tolerance attached to seat size'
        assert txt((506,18,520,26))=='⌀0,05' and txt((521,18,526,26))=='Е','perpendicularity frame'
        # Check actual vector and raster of all six images, restricting detail to source crop.
        f,t,a,b,c=views(s)
        def samples(lines,fn,clip=False):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        v=(k+.39)/n;q=(a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v)
                        if not clip or math.dist(q,(520,216))<46.5:out.append(q)
            return out
        pts=[samples(g['sharp']+g['silhouette'],fn) for g,fn in [(f,F),(t,T),(a['full'],A),(c['full'],C)]]
        pts += [samples(b['section'],B),samples(c['section'],D,True)]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp),('actual HLR/section vector',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.965,'raster HLR/section'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        # three independent classes: unhatched longitudinal rib, hatched radial rib,
        # empty seat and pocket. Probe interior, not contour/dimension crossing.
        assert frac((509,72,520,82))<.012,'longitudinal rib must stay unhatched'
        assert .025<frac((419,182,427,186))<.30,'radial rib must hatch'
        assert frac((328.8,160,331.2,215))<.003,'removed radial section includes rear flange contour'
        assert frac((426,40,435,49))<.012,'seat void incorrectly hatched'
        assert frac((498,203,510,212))<.012,'pocket void incorrectly hatched'
        assert .025<frac((500,221,510,236))<.30,'pocket bottom material hatch'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':14,'rib_table_cells':24,'longitudinal_and_transverse_hatch_checked':True,'pocket_true_enlarged_section':True,'unilateral_stacks':stack}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0090.step';pdf=ROOT/'SPURV-0090.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        dd=tmp/'old-planar-datum.pdf';render(step,dd,'old_planar_datum');neg.append(reject(lambda:check_pdf(dd,s,g),'old inverted planar datum'))
        dd=tmp/'masked-planar-datum.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (359.5,110.4,362.5,111.1)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(dd))
        neg.append(reject(lambda:check_pdf(dd,s,g),'masked planar datum base'))
        for label in ('rib2_angle','rib3_width','rib1_slope','rib2_toe','pocket_x','pocket_y','pocket_depth','counterbore_depth','seat_depth','seat_diameter','mount_shift','base_height'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('rib_hatched','B_full','wrong_rib_label','wrong_frame','wrong_pocket_depth','wrong_rib_angle'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'pocket-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (491,198,550,218)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'pocket label/contour mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True);s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
