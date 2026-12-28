"""Profile-specific independent CAD measurements and PDF geometry/annotation audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,A,B,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='73fd484717659cc734e8c8b816b3485048038a3f114c00e834d828270ae6c42e'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-14,14,-14,14,0,82)),'envelope'
    assert len(s.Faces())==20,'faces'
    cy=[];tor=[];planes=[];cones=[];sph=[];corners=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            if abs(d.Z())>.999999:
                assert eq((l.X(),l.Y()),(0,0)),'axis';cy.append((c.Radius(),b.zmin,b.zmax))
            else:
                assert abs(d.Y())>.999999 and abs(d.X())<1e-6 and abs(d.Z())<1e-6,'window axis'
                corners.append((c.Radius(),l.X(),l.Z(),b.ymin,b.ymax,b.zmin,b.zmax))
        elif g=='TORUS':
            c=q.Torus();l=c.Location();tor.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'cone axis'
            cones.append((abs(math.degrees(c.SemiAngle())),b.zmin,b.zmax,b.xmax))
        elif g=='SPHERE':
            c=q.Sphere();l=c.Location();sph.append((c.Radius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax,b.ymin,b.ymax))
        else:raise AssertionError(g)
    assert match(cy,[(8,1,10),(6,10.5,13.5),(8,14,64),(14,64,68)]),'coaxial stages'
    assert match(tor,[(6.5,.5,0,0,10.5,10,10.5),(6.5,.5,0,0,13.5,13.5,14)]),'fillets'
    assert match(cones,[(45,0,1,8)]),'chamfer'
    assert match(sph,[(14,0,0,68,68,82)]),'true hemisphere'
    ep=[(0,0,-1,0,0,0,-7,7),(0,0,1,10,10,10,-8,8),(0,0,-1,-14,14,14,-8,8),(0,0,-1,-64,64,64,-14,14),
         (0,0,1,40,40,40,-8,8),(0,0,-1,-52,52,52,-8,8),(1,0,0,-3,41,51,-math.sqrt(55),math.sqrt(55)),(-1,0,0,-3,41,51,-math.sqrt(55),math.sqrt(55))]
    assert match(planes,ep),'window address/depth/four plane walls'
    assert match(corners,[(1,x,z,-math.sqrt(60),math.sqrt(60),z-1 if z==41 else z,z if z==41 else z+1) for x in (-2,2) for z in (41,51)]),'four real rounded window corners'
    def add(r,f):
        R0=r+f;return math.pi*((R0**2+f**2-r**2)*f-f**3/3-2*R0*math.pi*f*f/4)
    def simpson(fn,a,b,n=10000):
        h=(b-a)/n;return h/3*(fn(a)+fn(b)+sum((4 if k%2 else 2)*fn(a+k*h) for k in range(1,n)))
    window=2*(simpson(lambda x:24*math.sqrt(64-x*x),0,2)+simpson(lambda t:2*math.sqrt(64-(2+math.sin(t))**2)*(10+2*math.cos(t))*math.cos(t),0,math.pi/2))
    V=math.pi*(8**2*59+(7**2+7*8+8**2)/3+6**2*4+14**2*4+2/3*14**3)+2*add(6,.5)-window
    assert near(s.Volume(1e-10),V,1e-4),('analytic volume',s.Volume(1e-10),V)
    return s,{'faces':20,'cylinders':cy,'tori':tor,'cones':cones,'hemisphere':sph,'window_corners':corners,'window_planar_faces':4,'analytical_window_volume_mm3':window,'volume_mm3':s.Volume(1e-10),'analytical_volume_mm3':V}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CACHE={}
def checked_views(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Палец с полусферической головкой',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((208,18,216,25),'82*'),((169,33,183,40),'64±0,1'),((305,33,319,39),'4±0,05'),((27,99,34,121),'⌀16h6(-0,011)'),
              ((60,156,76,163),'10±0,05'),((89,168,103,175),'4±0,05'),((90,101,96,119),'⌀12±0,05'),
              ((80,60,98,67),'1±0,1×45°'),((130,57,161,64),'2скр.R0,5±0,05'),((395,170,426,177),'СфераR14±0,05'),
              ((121,198,135,205),'40±0,1'),((224,181,240,188),'12±0,05'),((270,311,299,318),'4скр.R1±0,05'),((488,159,502,166),'6±0,05'),
              ((176,71,190,77),'Ra1,6'),((221,269,235,275),'Ra3,2'),((544,13,558,19),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Размердлясправок.','Головкаполусферическая,диаметрприлегающего','цилиндраравендиаметрусферы.','Канавканестандартная.','Учебноезадание.Недляпроизводства.'])
        stack=check_unilateral(p,'⌀16h6',(30.7,120.36),'(-0,011)',(0,-1),upper=False)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                seg=dr['items'];pts=[tuple(v/U for v in x[1]) for x in seg if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    (thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
        def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        for a,b,short in [((48,24),(376,24),False),((48,39),(304,39),False),((304,39),(320,39),True),((33,78),(33,142),False),((48,162),(88,162),False),((88,175),(104,175),True),((96,86),(96,134),False),((48,204),(208,204),False),((208,187),(256,187),False),((480,165),(510,165),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        for x in (445,545):arrow_at((x,110),(0,-1));assert exact((x-2.5,110),(x+2.5,110),thick)
        for y in (70,158):arrow_at((232,y),(-1,0));assert exact((232,y-2.5),(232,y+2.5),thick)
        for tip,bend in [(F((7.5,.5)),(72,66)),(F((6.5-.5/math.sqrt(2),10.5-.5/math.sqrt(2))),(125,63)),(F((-14/math.sqrt(2),68+14/math.sqrt(2))),(386,176)),(A((-2-1/math.sqrt(2),51+1/math.sqrt(2))),(270,317))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='64±0,1');labs=[v for v in spans if v['text'] in ('А-А','Б-Б (5:1)','А','Б')]
        assert len(labs)==6 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b=checked_views(s);assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==2,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section'],B)]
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
        for x in (480,510):
            pp=[(x,74+72*k/40) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'window section wall raster'
        for y in (252,276):
            pp=[(212+40*k/40,y) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'window axial wall raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((485,85,492,100))<.012,'through window hatched'
        assert .025<frac((465,90,476,104))<.30 and .025<frac((514,90,525,104))<.30,'both section lobes must be hatched'
        assert frac((219,254,240,261))<.012,'axial window hatched'
        assert .025<frac((130,236,150,252))<.30,'axial section material hatch absent'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':10,'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'window_wall_raster_checked':True,'section_loops':[2,2]}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0118.step';pdf=ROOT/'SPURV-0118.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('shaft_diameter','shaft_length','end_chamfer','groove_diameter','groove_position','groove_width','groove_radius','head_diameter','collar_length','window_width','window_length','window_position','corner_radius','window_offset','window_axis','blind_window'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label))
        for label in ('hatch_bore','overall','shaft_length','collar','fit','groove_position','groove_width','groove_diameter','groove_radius','sphere_radius','window_position','window_length','window_radius','bad_cut_direction','small_label','window_width'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (478,76,482,144)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'window wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
