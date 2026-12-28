"""Independent nominal CAD inventory and actual PDF paths/text/raster; bounded profile only."""
from pathlib import Path
import math,re,hashlib,json,tempfile,sys,subprocess
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,D,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def angle(x,y):return math.degrees(math.atan2(y,x))%360
def ad(a,b):return abs((a-b+180)%360-180)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='e806d4596c9f1049ac4e2381502b4da2ce244ef7eb3e02e3a6b024d49270e60a','requirement revision'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-32,32,-32,32,0,48)),'envelope'
    assert len(s.Faces())==39,'faces'
    od=[];lands=[];roots=[];flanks=[];ends=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();p=f.Center()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();r=c.Radius()
            assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'cylinder coaxiality'
            if r>22:od.append((r,b.zmin,b.zmax))
            else:
                assert eq((b.zmin,b.zmax),(0,48)),'full spline length'
                rec=(angle(p.x,p.y),r,f.Area())
                if near(r,16):lands.append(rec)
                elif near(r,21):roots.append(rec)
                else:raise AssertionError('unexpected root/land diameter')
        elif g=='PLANE':
            n=f.normalAt()
            if abs(n.z)<1e-6:flanks.append((n.toTuple(),p.toTuple(),n.dot(p),f.Area(),b.zmin,b.zmax,[v.Center().toTuple() for v in f.Vertices()]))
            else:ends.append((b.zmin,b.zmax,n.z))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'cone coaxiality'
            cones.append((math.degrees(c.SemiAngle()),b.zmin,b.zmax,b.xmax,b.xmin))
        else:raise AssertionError(g)
    def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
    assert match(od,[(32,1.5,18),(25,18,47)]),'outer seats'
    assert match(cones,[(45,0,1.5,32,-32),(45,47,48,25,-25)]),'real external chamfers'
    assert match(ends,[(0,0,-1),(18,18,1),(48,48,1)]),'axial shoulders'
    assert len(roots)==len(lands)==8 and len(flanks)==16,'tooth count'
    root_area=21*48*2*math.asin(2.5/21);land_area=16*48*(math.pi/4-2*math.asin(2.5/16))
    inner=math.sqrt(16**2-2.5**2);outer=math.sqrt(21**2-2.5**2)
    for k in range(8):
        theta=45*k;z=math.radians(theta);u=(math.cos(z),math.sin(z));v=(-u[1],u[0])
        assert sum(ad(a,theta)<.0001 and near(r,21) and near(area,root_area) for a,r,area in roots)==1,('root arc phase/area',theta)
        assert sum(ad(a,theta+22.5)<.0001 and near(r,16) and near(area,land_area) for a,r,area in lands)==1,('land arc phase/area',theta)
        for side in (-1,1):
            t=side*2.5
            expect=[(rad*u[0]+t*v[0],rad*u[1]+t*v[1],zz) for rad in (inner,outer) for zz in (0,48)]
            wanted=(tuple(-side*a for a in v)+(0,),-2.5,(outer-inner)*48,0,48)
            m=[x for x in flanks if eq(x[0],wanted[0]) and eq(x[2:6],wanted[1:]) and len(x[6])==4 and all(any(eq(a,b) for b in x[6]) for a in expect)]
            assert len(m)==1,('flank plane width, length and angular address',theta,side)
    # Exact area for eight disjoint radial rectangular sectors clipped by root
    # cylinder; independent from OCCT booleans and projected tessellation.
    Fq=lambda r:2.5*math.sqrt(r*r-2.5**2)+r*r*math.asin(2.5/r)
    void_area=math.pi*16**2+8*(Fq(21)-Fq(16))
    outer_volume=math.pi*(32**2*16.5+1.5/3*(30.5**2+30.5*32+32**2)+25**2*29+1/3*(25**2+25*24+24**2))
    vol=outer_volume-48*void_area
    assert near(s.Volume(),vol,1e-4),('independent volume',s.Volume(),vol)
    a=views(s)[2];loops=closed_loops(a['section']);assert len(loops)==2,'axial cut loops'
    bounds=[(min(q[0] for q in l),max(q[0] for q in l),min(q[1] for q in l),max(q[1] for q in l)) for l in loops]
    assert match(bounds,[(-32,-21,0,48),(21,32,0,48)]),'cut through actual opposed roots'
    return s,{'faces':39,'root_arc_count':8,'land_arc_count':8,'flank_plane_count':16,'root_azimuths_deg':sorted(round(a%360,6)%360 for a,r,area in roots),'slot_minor_major_diameters_mm':[32,42],'slot_width_mm':5,'slot_length_mm':48,'analytical_void_area_mm2':void_area,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'section_loops':2,'standardized_spline':False}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Втулка шлицевая ступенчатая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert '9' in stamp['fields_checked'],'graph9'
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        data=[((130,12,159,20),'⌀50h6(-0,016)'),((50,72,57,88),'48±0,1'),((225,101,233,119),'18±0,05'),((135,143,155,151),'⌀64±0,1'),((230,22,253,29),'1±0,1×45°'),((34,138,60,145),'1,5±0,1×45°'),
              ((420,17,439,25),'⌀42+0,05'),((154,244,173,259),'⌀32+0,025'),((213,224,225,241),"45°±15'"),((494,250,503,262),'5+0,04')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in norm for q in ['А-А','В(10:1)','8одинаковыхсквозныхпазов','Профильнестандартный;показанывсезубьяивпадины.','Ra1,6-боковыегранипазов;Ra3,2-впадиныивершины.','Ra0,8','Ra6,3','Центрированиешлицевисопряжённаяпосадканеназначены.','Учебноезадание.Недляпроизводства.']),'explicit special profile, full-length teeth or surface requirements'
        stack=[check_unilateral(p,nom,q,v,di,upper=upper) for nom,q,v,di,upper in [
            ('⌀50h6',(134.1,17.4),'(-0,016)',(1,0),False),('⌀42',(422.5,22.4),'+0,05',(1,0),True),
            ('⌀32',(157,255.7),'+0,025',(math.cos(math.radians(22.5)),-math.sin(math.radians(22.5))),True),
            ('5',(500.2,260.96),'+0,04',(0,-1),True)]]
        paths=p.get_drawings();thick=[];thin=[];arrows=[];curves=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]=='c' and .17<=w<=.30:curves.append([tuple((v.x/U,v.y/U)) for v in it[1:]])
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for a,b,da,db in [((95,19),(195,19),(-1,0),(1,0)),((57,32),(57,128),(0,-1),(0,1)),
            ((232,92),(232,128),(0,-1),(0,1)),((81,150),(209,150),(-1,0),(1,0)),
            ((388,24),(472,24),(-1,0),(1,0)),((502,231),(502,281),(0,-1),(0,1))]:
            assert exact(a,b,thin),('dimension vector',a,b);arrow_at(a,da);arrow_at(b,db)
        # Actual land diametrical endpoints at angular midpoint between grooves.
        u=(math.cos(math.radians(22.5)),-math.sin(math.radians(22.5)));c=(145,263);a0=(145-32*u[0],263-32*u[1]);a1=(145+32*u[0],263+32*u[1])
        assert exact(a0,a1,thin),'land diameter address';arrow_at(a0,(-u[0],-u[1]));arrow_at(a1,u)
        x=442+10*(math.sqrt(21**2-2.5**2)-18.5)
        assert exact((x,231),(504,231),thin) and exact((x,281),(504,281),thin),'enlarged width addressed to true flank/root intersection'
        for xx in (70,235):arrow_at((xx,263),(0,-1))
        assert exact((195,19),(215,19),thin) and txt((207,6,215,13))=='А','datum axis tied to journal size'
        assert txt((520,85,529,92))=='0,03' and txt((532,85,538,92))=='А','shoulder perpendicularity'
        assert txt((520,121,529,128))=='0,04' and txt((532,121,538,128))=='А','large OD runout'
        for tip,bend in [(A((28,18)),(501,88)),(A((32,8)),(502,122)),(A((-25,35)),(350,55)),(D((18.5,2.5)),(420,215)),(D((21,0)),(432,248))]:
            assert exact(tip,bend,thin),'physical finish/geometry leader address';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        # Angular dimension must have actual radius, true vertex and tangent arrow directions.
        a0=(221,263);a1=(145+76/math.sqrt(2),263-76/math.sqrt(2))
        seq=[q for q in curves if math.dist(q[0],a0)<.06 and math.dist(q[-1],a1)<.06]
        assert len(seq)==1,'angular dimension curve and radius'
        q=seq[0];sample=[]
        for k in range(61):
            t=k/60;v=1-t;sample.append(tuple(v**3*q[0][i]+3*v*v*t*q[1][i]+3*v*t*t*q[2][i]+t**3*q[3][i] for i in (0,1)))
        assert max(abs(math.dist(c,p0)-76) for p0 in sample)<.04,'angular dimension arc concentricity'
        arrow_at(a0,(0,1));arrow_at(a1,(-1/math.sqrt(2),-1/math.sqrt(2)))
        assert exact((210,263),(224,263),thin) and exact((145+65/math.sqrt(2),263-65/math.sqrt(2)),(145+79/math.sqrt(2),263-79/math.sqrt(2)),thin),'radial extension address'
        spans=[(v,l['dir']) for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v,di in spans if v['text']=='⌀64±0,1')
        labs=[v for v,di in spans if v['text'] in ('А-А','В','В (10:1)') or v['text']=='А' and v['origin'][1]/U>250 and v['origin'][1]/U<300]
        assert len(labs)==5 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        ang=[di for v,di in spans if v['text']=="45°±15'"];assert len(ang)==1 and eq(ang[0],(math.cos(math.radians(67.5)),math.sin(math.radians(67.5))),.001),'angular text tangent'
        # Check actual root/flank geometry by CAD-independent analytic addresses.
        inner=math.sqrt(16**2-2.5**2);outer=math.sqrt(21**2-2.5**2)
        for k in range(8):
            theta=45*k;z=math.radians(theta);u=(math.cos(z),math.sin(z));v=(-u[1],u[0])
            for side in (-1,1):
                t=side*2.5;a=T((inner*u[0]+t*v[0],inner*u[1]+t*v[1]));b=T((outer*u[0]+t*v[0],outer*u[1]+t*v[1]))
                assert exact(a,b,thick),'actual straight flank'
            for alpha in (-5,-2,0,2,5):
                ang=math.radians(theta+alpha);pt=T((21*math.cos(ang),21*math.sin(ang)))
                assert any(dist(pt,a,b)<.06 for a,b in thin),'true thin root arc'
                assert not any(dist(pt,a,b)<.065 for a,b in thick),'root arc drawn thick on end view'
            pt=T((16*math.cos(z+math.pi/8),16*math.sin(z+math.pi/8)))
            assert any(dist(pt,a,b)<.06 for a,b in thick),'true land arc'
        # Entire actual HLR plus enlarged crop. End root thin per 2.409 §1.2.
        f,t,a=views(s);pts=[]
        for g,fn,end,clip in [(f,F,False,False),(t,T,True,False),(a['full'],A,False,False),(t,D,True,True)]:
            out=[]
            for row in g['sharp']+g['silhouette']:
                isroot=end and len(row)>2 and all(abs(math.hypot(*p0)-21)<1e-4 for p0 in row)
                for q,r in zip(row,row[1:]):
                    q,r=fn(q),fn(r);n=max(1,int(math.dist(q,r)/.8))
                    for i in range(n):
                        v=(i+.39)/n;z=(q[0]+(r[0]-q[0])*v,q[1]+(r[1]-q[1])*v)
                        if not clip or math.dist(z,(442,256))<44.5:out.append((z,isroot))
            pts.append(out)
        grid={}
        for ss,k in [(thick,False),(thin,True)]:
            for a,b in ss:
                for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j,k),[]).append((a,b))
        def cand(q,k):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v,k),())]
        for j,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q,k)) for q,k in pp),('physical HLR vector',j)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(ink(q) for q,k in pp)/len(pp)>.965,'raster HLR'
        assert sum(map(ink,sample))/len(sample)>.96,'raster angular arc'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[q*U for q in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((415,64,419,76))<.012,'axial tooth-space void hatched'
        assert .025<frac((380.5,71,386,89))<.30,'axial material hatch missing'
        return {'stamp_graph9_blank':True,'actual_HLR_raster_sample_counts':[len(q) for q in pts],'dimension_lines_checked':7,'unilateral_stacks':stack,'root_arc_thin_end_count':8,'actual_letter_size_ratio':2,'true_axial_cut_root_hatch':True,'angular_arc_raster_fraction':sum(map(ink,sample))/len(sample)}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0095.step';pdf=ROOT/'SPURV-0095.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('outer_diameter','journal_diameter','length','shoulder','large_chamfer','small_chamfer','land_diameter','root_diameter','slot_width','slot_count','slot_phase','slot_step','offset','one_slot_phase','one_slot_width','blind_one_slot'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('root_thick','missing_root','wrong_hatch','wrong_fit','wrong_fit_limit','wrong_shoulder','wrong_chamfer','wrong_root_tol','wrong_datum','wrong_land_tol','wrong_angle_radius','wrong_angle','wrong_angle_arrow','wrong_width_address','wrong_width_tol','small_label','reverse_cut'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'detail-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (418,228,468,237)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'detail contour mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
