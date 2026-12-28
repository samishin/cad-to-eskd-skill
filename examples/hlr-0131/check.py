"""Profile-specific independent CAD measurements and PDF geometry/annotation audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,A,T,D,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='7e1db812a08f968ad977e1c145c08c47ce16289ac41f2c6ba92bdc57b9414f8d'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    rh=math.sqrt(43.75)
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-rh,rh,-rh,rh,0,23)),'envelope'
    assert len(s.Faces())==13,'faces'
    cy=[];planes=[];cones=[];tor=[];sph=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'coaxial stages'
            cy.append((c.Radius(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax,b.xmax))
        elif g=='TORUS':
            c=q.Torus();l=c.Location();tor.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        elif g=='SPHERE':
            c=q.Sphere();l=c.Location();sph.append((c.Radius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax,b.xmax))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0))
            cones.append((abs(math.degrees(c.SemiAngle())),b.zmin,b.zmax,b.xmax))
        else:raise AssertionError(g)
    assert match(cy,[(3.5,.5,11.6),(4.5,12,17.2),(rh,18,19.5),(2.1,.4,8.5)]),'actual diameters, staged lengths and blind hole'
    assert match(planes,[(0,0,-1,-12,12,12,4.5),(0,0,-1,-18,18,18,rh),(0,0,-1,0,0,0,3)]),'end annulus and real shoulder faces'
    assert match(tor,[(3.9,.4,0,0,11.6,11.6,12),(5.3,.8,0,0,17.2,17.2,18)]),'actual two toroidal transitions'
    assert match(cones,[(45,0,.5,3.5),(45,0,.4,2.5)]),'real inner and outer chamfers'
    assert match(sph,[(8,0,0,15,19.5,23,rh),(2.1,0,0,8.5,8.5,10.6,2.1)]),'true head spherical cap and hemispherical blind bottom'
    # Analytic independent nominal volume; no forming physics.
    def add(r,f):
        R0=r+f;return math.pi*((R0**2+f**2-r**2)*f-f**3/3-2*R0*math.pi*f*f/4)
    ext=math.pi*(3.5**2*11.5+.5/3*(3**2+3*3.5+3.5**2)+4.5**2*6+43.75*1.5+3.5**2*(8-3.5/3))+add(3.5,.4)+add(4.5,.8)
    hole=math.pi*(2.1**2*8.1+.4/3*(2.5**2+2.5*2.1+2.1**2)+2/3*2.1**3)
    V=ext-hole;vol=s.Volume(1e-10)
    assert near(vol,V,1e-6),('independent volume',vol,V)
    assert not s.isInside(cq.Vector(0,0,10.59),1e-6) and s.isInside(cq.Vector(0,0,10.61),1e-6),'blind bottom depth'
    return s,{'faces':13,'cylinders':cy,'tori':tor,'cones':cones,'spherical_head_and_bottom':sph,'analytical_hole_volume_mm3':hole,'volume_mm3':vol,'analytical_volume_mm3':V,'stage':'nominal_before_upsetting_only'}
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
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Заклёпка полупустотелая',scale='10:1',material=R['material'],revision='01',mass_contract=mass_contract(s,geo['volume_mm3']));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((176,18,184,25),'23*'),((118,31,132,38),'12±0,1'),((209,31,221,38),'6±0,1'),((42,97,48,113),'⌀7±0,05'),((208,98,216,112),'⌀9+0,04'),
              ((244,178,261,184),'1,5±0,05'),((269,191,286,198),'3,5±0,05'),((93,48,119,55),'0,5±0,05×45°'),((139,49,159,56),'R0,4±0,05'),((334,39,360,45),'СфераR8±0,1'),
              ((452,182,468,189),'⌀13,23*'),((100,209,115,216),'8,5±0,1'),((98,266,106,284),'⌀4,2+0,05'),((97,223,122,230),'0,4±0,05×45°'),
              ((174,326,198,333),'СфераR2,1*'),((125,289,139,295),'Ra3,2'),((217,223,231,229),'Ra1,6'),((391,294,411,301),'R0,8±0,05'),((544,13,558,19),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Размерыдлясправок.','Геометриядорасклёпывания.Головка-сферический','Дноглухогоотверстияполусферическое,касательное','кегоцилиндрическойстенке.','Учебноезадание.Недляпроизводства.'])
        stack=[check_unilateral(p,'⌀9',(213.2,111.44),'+0,04',(0,-1),upper=True),check_unilateral(p,'⌀4,2',(103.2,282.97),'+0,05',(0,-1),upper=True)]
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
        rh=math.sqrt(43.75)
        for a,b,short in [((65,24),(295,24),False),((65,37),(185,37),False),((185,37),(245,37),False),((48,70),(48,140),False),((215,60),(215,150),False),((245,184),(260,184),True),((260,197),(295,197),False),((460-10*rh,188),(460+10*rh,188),False),((65,215),(150,215),False),((105,254),(105,296),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        for x in (380,540):arrow_at((x,105),(0,1));assert exact((x-2.5,105),(x+2.5,105),thick)
        arrow_at((62,98),(1,0));assert exact((53,98),(62,98),thin)
        for tip,bend in [(F((3.25,.25)),(88,54)),(F((3.9-.4/math.sqrt(2),11.6+.4/math.sqrt(2))),(164,55)),(F((4,15+8*math.sqrt(3)/2)),(320,44.378)),(A((2.3,.2)),(90,229)),(A((-2.1/math.sqrt(2),8.5+2.1/math.sqrt(2))),(207,332)),(D((-5.3+.8/math.sqrt(2),17.2+.8/math.sqrt(2))),(420,300))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='12±0,1');labs=[v for v in spans if v['text'] in ('А-А','А','Б','Б (20:1)','В')]
        assert len(labs)==7 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,t,a=checked_views(s);assert len(closed_loops(a['section']))==1,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(t['sharp']+t['silhouette'],T),[q for q in samples(a['section'],D) if math.dist(q,(460,260))<43.0]]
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
        for y in (254,296):
            pp=[(69+80*k/40,y) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'blind bore wall raster'
        for q in [(171,275),D((-5.3+.8/math.sqrt(2),17.2+.8/math.sqrt(2)))]:assert ink(q),'actual spherical bottom/fillet raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((130,258,143,267))<.012,'blind hole hatched'
        assert .025<frac((90,242,100,251))<.30,'axial section material hatch missing'
        assert .025<frac((472,242,489,252))<.30,'detail material hatch missing'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':10,'unilateral_stacks':stack,'actual_letter_size_ratio':2,'blind_bottom_and_fillet_raster_checked':True,'axial_section_loops':1}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0131.step';pdf=ROOT/'SPURV-0131.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('stem_dia','stem_length','end_chamfer','shoulder_radius','neck_dia','neck_length','underhead_radius','head_radius','cap_height','rim_height','hole_dia','hole_depth','entry_chamfer','bottom_radius','hole_offset','flat_bottom'):
            p=tmp/(label+'.step');m=make_model(p,label);neg.append(reject(lambda:check_model(p),label))
        for label in ('overall','stem_length','neck_length','stem_dia','neck_tol','rim_height','cap_height','shoulder_radius','head_radius','wrong_section_direction','small_label','hole_depth','hole_tol','bottom_radius','underhead_radius'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (70,252.5,145,255.5)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'blind wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
