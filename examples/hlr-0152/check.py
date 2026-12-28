"""Independent actual involute sector, nominal common normal and vector/raster sheet audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from OCP.gp import gp_Pnt,gp_Vec
from geometry import ROOT,R,views,make_model,closed_loops,section_edges
from drawing import render,F,A,B,D,clipseg,mass_contract,U
from section_geometry import sample
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def radial(p):return math.hypot(p.X(),p.Y())
def phase(p):return math.atan2(p.Y(),p.X())
def curve_at_radius(q,r):
    a,b=q.FirstParameter(),q.LastParameter();inc=radial(q.Value(a))<radial(q.Value(b))
    for k in range(45):
        t=(a+b)/2
        if (radial(q.Value(t))<r)==inc:a=t
        else:b=t
    p=gp_Pnt();v=gp_Vec();q.D1((a+b)/2,p,v);return p,v
def independent_profile(s):
    z=44;alpha=math.radians(20);rp=44.;rb=rp*math.cos(alpha);rf=41.5;ra=46.;period=2*math.pi/z
    inva=math.tan(alpha)-alpha;h0=math.pi/(2*z)+inva
    def theta(r):
        psi=math.acos(rb/r);return h0-(math.tan(psi)-psi)
    hf,ha=theta(rf),theta(ra)
    tail=[(rf/math.sqrt(2),rf/math.sqrt(2)),(20,20),(2,18),(-10,18),(-10,-7),(-5,-14),(3,-14),(20,-20),(rf/math.sqrt(2),-rf/math.sqrt(2))]
    roots=[(-math.pi/4,-5*period-hf)]+[(j*period+hf,(j+1)*period-hf) for j in range(-5,5)]+[(5*period+hf,math.pi/4)]
    tips=[(j*period-ha,j*period+ha) for j in range(-5,6)]
    reports=[]
    for z0 in (1,6,11):
        curves={};res=[];actual_roots=[];actual_tips=[];lines=[];bores=[]
        for e in section_edges(s,z0):
            q=e._geomAdaptor();a,b=q.FirstParameter(),q.LastParameter();p=q.Value(a);w=q.Value(b)
            if e.geomType()=='BSPLINE':
                mid=q.Value((a+b)/2);j=round(phase(mid)/period);side=1 if phase(mid)-j*period>0 else -1
                assert (j,side) not in curves and -5<=j<=5,'unique actual tooth flank'
                assert eq(sorted([radial(p),radial(w)]),[rf,ra]),'true flank ends'
                curves[j,side]=q
                for k in range(101):
                    u=q.Value(a+(b-a)*k/100);r=radial(u);res.append(abs(phase(u)-j*period-side*theta(r))*r)
            elif e.geomType()=='CIRCLE':
                c=q.Circle();r=c.Radius();v=c.Location()
                if r>30:
                    assert near(v.X(),0) and near(v.Y(),0)
                    ab=tuple(sorted((phase(p),phase(w))))
                    if near(r,rf):actual_roots.append(ab)
                    elif near(r,ra):actual_tips.append(ab)
                    else:raise AssertionError('gear radius')
                else:bores.append((r,v.X(),v.Y()))
            elif e.geomType()=='LINE':lines.append((p.X(),p.Y(),w.X(),w.Y()))
            else:raise AssertionError(e.geomType())
        assert len(curves)==22 and set(curves)=={(j,k) for j in range(-5,6) for k in (-1,1)}
        assert len(actual_roots)==12 and all(sum(eq(q,w,1e-5) for q in actual_roots)==1 for w in roots),'12 true root arcs / sector limits'
        assert len(actual_tips)==11 and all(sum(eq(q,w,1e-5) for q in actual_tips)==1 for w in tips),'11 true tip arcs'
        assert len(lines)==8
        for p,q in zip(tail,tail[1:]):assert sum(eq(v,(*p,*q)) or eq(v,(*q,*p)) for v in lines)==1,'actual asymmetric contour coordinates'
        expect=[(3,21,-12),(8 if z0>8 else 5,0,0)]
        assert len(bores)==2 and all(sum(eq(q,w) for q in bores)==1 for w in expect),'actual unequal bore sections'
        assert max(res)<5e-5,('involute residual mm',max(res))
        t=math.pi*4.5/z+inva;rr=rb*math.sqrt(1+t*t);assert rf<rr<ra
        p,v=curve_at_radius(curves[(-2,-1)],rr);q,w=curve_at_radius(curves[(2,1)],rr)
        span=abs(q.Y()-p.Y());nom=2*rb*t
        assert abs(v.Y())/v.Magnitude()<.0002 and abs(w.Y())/w.Magnitude()<.0002,'actual common normal orientation'
        assert near(span,nom,5e-5),'actual ideal span W5'
        reports.append({'z_mm':z0,'flanks':22,'tip_arcs':11,'root_arcs':12,'profile_points':len(res),'max_polar_tangential_residual_mm':max(res),'ideal_span_5_mm':span,'analytic_span_5_mm':nom,'contact_radius_mm':rr})
    def f(r):return 2*r*theta(r)
    N=10000;h=(ra-rf)/N;integ=h/3*(f(rf)+f(ra)+sum((4 if k%2 else 2)*f(rf+k*h) for k in range(1,N)))
    tail_area=sum(x*v-y*u for (x,y),(u,v) in zip(tail,tail[1:]))/2
    ideal=(math.pi*rf**2/4+11*integ+tail_area)*12-math.pi*(25*8+64*4+9*12)
    return reports,ideal
def check_model(path):
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.zmin,b.zmax),(-10,46,0,12)),'envelope'
    types={g:sum(f.geomType()==g for f in s.Faces()) for g in set(f.geomType() for f in s.Faces())}
    assert types=={'PLANE':11,'CYLINDER':26,'EXTRUSION':22},('actual surfaces',types)
    small=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            q=f._geomAdaptor().Cylinder();r=q.Radius();z=f.BoundingBox()
            if r<30:
                p=q.Axis().Location();d=q.Axis().Direction();assert abs(d.Z())>.999999
                small.append((r,p.X(),p.Y(),z.zmin,z.zmax))
    assert len(small)==3 and all(sum(eq(q,w) for q in small)==1 for w in [(5,0,0,0,8),(8,0,0,8,12),(3,21,-12,0,12)]),'actual cylinders'
    v=s.Volume();assert abs(v-23673.66842065769)<.03,'independent ideal volume coarse check'
    reports,V=independent_profile(s);assert abs(v-V)<.03
    return s,{'faces':59,'surface_types':types,'actual_bores':small,'three_profile_sections':reports,'volume_default_mm3':v,'independent_ideal_volume_mm3':V,'default_residual_mm3':v-V,'adaptive_1e_10_mm3':s.Volume(1e-10)}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CACHE={}
def checked_views(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,geo):
    rough=check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Сектор зубчатый',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((257,110,263,120),'90°*'),((256,40,267,47),'⌀92*'),((299,51,344,57),'Координатыконтура±0,1'),((158,184,174,191),'21±0,05'),((92,119,99,135),'12±0,05'),((104,239,111,251),'12±0,1'),((136,220,154,227),'⌀16±0,05'),((113,230,120,244),'4±0,05'),((137,263,153,271),'⌀10+0,05'),((343,264,361,271),'⌀6±0,05'),((369,304,383,311),'Ra1,6'),((530,13,545,21),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Профильмодельныйэвольвентный;впадиныкруговые.','Переходнаякриваяиисходныйконтурнеопределены.','Недляпроизводства.'])
        stack=check_unilateral(p,'⌀10',(137.92,268.4),'+0,05',(1,0),upper=True)
        for i,(x,y) in enumerate([(20,20),(2,18),(-10,18),(-10,-7),(-5,-14),(3,-14),(20,-20)],1):
            yy=60+8*i
            for xl,xr,v in [(285,302,str(i)),(302,330,str(x)),(330,358,str(y))]:
                assert txt((xl,yy,xr,yy+8))==v,('coordinate table',i,v)
        vals=['2','44','Неопределён','20°','1','-','-','0,25*','0*','Неназначены','27,802*','Неназначен','Неназначен','88*','11','82,693*','83*']
        for i,v in enumerate(vals):assert txt((530,42+i*10,565,52+i*10))==v,('gear table',i,v)
        assert txt((455,52,520,62))=='Числозубьевколеса' and txt((455,182,520,192))=='Числозубьевсектора','reference z vs actual count'
        thick=[];thin=[];arrows=[];curves=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                seg=dr['items'];pts=[tuple(v/U for v in x[1]) for x in seg if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    (thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
            if any(i[0]=='c' for i in dr['items']):
                curves.append((dr,[[(q.x/U,q.y/U) for q in i[1:]] for i in dr['items'] if i[0]=='c']))
        def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        dims=[((145,190),(187,190)),((98,115),(98,139)),((110,233),(110,257)),((129,226),(161,226)),((119,233),(119,241)),((135,270),(155,270)),((346,270),(358,270))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            dx,dy=b[0]-a[0],b[1]-a[1];arrow_at(a,(-dx,-dy));arrow_at(b,(dx,dy))
        for x in (116,270):arrow_at((x,115),(0,-1));assert exact((x-2.5,115),(x+2.5,115),thick)
        for x in (112,265):arrow_at((x,139),(0,-1));assert exact((x-2.5,139),(x+2.5,139),thick)
        for rr,width,dashed in [(92,.6,False),(88,.22,True),(83,.22,False),(112,.22,False)]:
            p0=(145+rr/math.sqrt(2),115+rr/math.sqrt(2));p1=(145+rr/math.sqrt(2),115-rr/math.sqrt(2))
            ds=[dr for dr,cv in curves if eq(cv[0][0],p0,.025) and eq(cv[-1][-1],p1,.025)]
            assert len(ds)==1 and abs(ds[0]['width']/U-width)<.015,('addressed gear/angle arc',rr)
            assert (ds[0]['dashes']!='[] 0')==dashed,('arc line style',rr,ds[0]['dashes'])
        for sign in (-1,1):arrow_at((145+112/math.sqrt(2),115-sign*112/math.sqrt(2)),(-math.sqrt(.5),-sign*math.sqrt(.5)))
        for j,(xy,q) in enumerate(zip(R['tail']['vertices'],[(188,70),(159,70),(119,74),(119,132),(130,150),(153,150),(176,165)]),1):
            assert exact(F(xy),q,thin) and txt((q[0]-3,q[1]-6,q[0]+3,q[1]+1))==str(j),'vertex coordinate address'
        for y in (42,142,172,212):assert exact((455,y),(565,y),thick),'table part divider'
        for x in (455,565):assert exact((x,42),(x,212),thick),'table external dimensions'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='21±0,05');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б','В','В (10:1)')]
        assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b=checked_views(s);assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==2
        def samples(lines,fn,clip=None):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    if clip:
                        q=clipseg(a,b,clip)
                        if not q:continue
                        a,b=q
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        face=next(fa for fa in s.Faces() if fa.geomType()=='PLANE' and abs(fa.BoundingBox().zmin-12)<1e-6 and abs(fa.BoundingBox().zmax-12)<1e-6)
        top=[[(q.x,q.y) for q in sample(e)] for e in face.outerWire().Edges()]
        pts=[samples([r for r in f['sharp']+f['silhouette'] if min(math.hypot(*p) for p in r)<41.5-1e-5],F),samples(a['section'],A)+samples(a['full']['sharp']+a['full']['silhouette'],A,(-12,-1,41.5,13)),samples(b['section'],B),samples(top,D,(41,-4.8,46.5,4.8))]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def cand(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for j,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q)) for q in pp),('physical HLR vector',j)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.965,'raster HLR and section'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert .025<frac((165,239,205,252))<.30,'axial material hatch'
        assert frac((137,243,142,252))<.02,'axial bore hatch'
        assert frac((229,239,232,251))<.02,'tooth incorrectly hatched'
        assert .025<frac((320,239,340,252))<.30,'B-B left material hatch'
        assert .025<frac((363,239,390,252))<.30,'B-B right material hatch'
        assert frac((347,239,350,252))<.02,'B-B bore hatch'
        # Local detail flank must survive a raster mask.
        flank=[q for q in pts[-1] if 316<q[0]<330 and 308<q[1]<329]
        assert len(flank)>5 and sum(map(ink,flank))/len(flank)>.95,'local physical flank raster'
        for tip,bend in [(F((46*math.cos(math.radians(25)),46*math.sin(math.radians(25)))),(246,46)),(D((44*math.cos(math.pi/88),44*math.sin(math.pi/88))),(365,311))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        local_pairs=[((362.5,307),(365,311)),((365,311),(369.5,303.2)),((369.5,303.2),(389,303.2))]
        for a,b in local_pairs:
            assert sum(abs((dr.get('width') or 0)/U-.22)<.003 and i[0]=='l' and ((eq(a,tuple(v/U for v in i[1]),.035) and eq(b,tuple(v/U for v in i[2]),.035)) or (eq(a,tuple(v/U for v in i[2]),.035) and eq(b,tuple(v/U for v in i[1]),.035))) for dr in p.get_drawings() for i in dr['items'])==1,'actual local roughness geometry'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':len(dims),'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'section_loops':[2,2],'roughness_size_and_stroke':rough,'gear_table_parts':3,'coordinate_vertices':7}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0152.step';pdf=ROOT/'SPURV-0152.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('pressure','teeth_ref','teeth_actual','tooth_thickness','width','tip','root','primary_d','counterbore_d','counterbore_depth','secondary_d','tail_shift','tail_chamfer','not_involute','tooth_phase','primary_shift','secondary_shift','counterbore_shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
        for label in ('pitch_continuous','sector_angle','tip_d','tail_table','secondary_x','secondary_y','cut_direction','small_label','hatched_tooth','width','counterbore_d','counterbore_depth','fit','hatch_B','secondary_d','reference_z','span','sector_z','wrong_table_divider','rough_main_1x','rough_bracket_1_5x'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (319,310,327,326)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'physical flank mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
