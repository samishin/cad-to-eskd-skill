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
    assert sha(ROOT/'requirements.json')=='65fe3736c496b97f774a675dc7002c143125738104671076bce4f72fb5d2f557'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-20,20,-20,20,0,90)),'envelope'
    assert len(s.Faces())==22,'faces'
    cy=[];tor=[];planes=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'axis'
            cy.append((c.Radius(),b.zmin,b.zmax))
        elif g=='TORUS':
            c=q.Torus();l=c.Location();tor.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'cone axis'
            cones.append((abs(math.degrees(c.SemiAngle())),b.zmin,b.zmax,b.xmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax))
        else:raise AssertionError(g)
    assert match(cy,[(14,1,26.5),(20,28,43),(16,43,52),(14,52.5,55.5),(16,56,68),(2.5,78,90)]),'coaxial stages and blind wall'
    assert match(tor,[(15.5,1.5,0,0,26.5,26.5,28),(14.5,.5,0,0,52.5,52,52.5),(14.5,.5,0,0,55.5,55.5,56)]),'fillets'
    assert match(cones,[(45,0,1,14),(math.degrees(math.atan(2.5/2)),76,78,2.5)]),'conical tip and chamfer'
    ep=[(0,0,-1,0,0,0),(0,0,-1,-28,28,28),(0,0,1,43,43,43),(0,0,1,52,52,52),(0,0,-1,-56,56,56),(0,0,1,68,68,68),(0,0,1,90,90,90)]
    ep += [(math.cos(k*math.pi/2),math.sin(k*math.pi/2),0,9,68,90) for k in range(4)]
    assert match(planes,ep),'square phase, width and shoulders'
    def add(r,f):
        R0=r+f;return math.pi*((R0**2+f**2-r**2)*f-f**3/3-2*R0*math.pi*f*f/4)
    V=math.pi*(14**2*27+(13**2+13*14+14**2)/3+20**2*15+16**2*21+14**2*4-2.5**2*(12+2/3))+18**2*22+add(14,1.5)+2*add(14,.5)
    assert near(s.Volume(1e-10),V,1e-5),('analytic volume',s.Volume(1e-10),V)
    return s,{'faces':22,'cylinders':cy,'tori':tor,'cones':cones,'square_planar_faces':4,'volume_mm3':s.Volume(1e-10),'analytical_volume_mm3':V}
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
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Цапфа с квадратным концом',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((221,18,235,25),'90±0,1'),((97,31,111,38),'28±0,1'),((183,31,197,38),'15±0,1'),((263,31,277,38),'25±0,1'),
        ((27,116,34,140),'⌀28h6(-0,013)'),((184,120,190,136),'⌀40±0,1'),((299,118,305,138),'⌀32±0,05'),((231,210,245,217),'9±0,05'),((257,197,271,205),'4±0,05'),((258,118,264,138),'⌀28±0,05'),
        ((80,56,98,63),'1±0,1×45°'),((100,79,117,86),'R1,5±0,1'),((282,50,311,57),'2скр.R0,5±0,1'),((485,158,505,165),'□18±0,05'),((377,249,391,256),'12±0,1'),((350,336,362,344),'2±0,1'),((414,285,420,303),'⌀5±0,05'),
        ((89,65,103,71),'Ra0,8'),((380,297,394,303),'Ra3,2'),((544,13,558,19),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Центровоеотверстиенестандартное;формудна','см.разрезА-А.','Учебноезадание.','Недляпроизводства.'])
        stack=check_unilateral(p,'⌀28h6',(30.7,138.9),'(-0,013)',(0,-1),upper=False)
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
        for a,b,short in [((48,24),(408,24),False),((48,37),(160,37),False),((160,37),(220,37),False),((220,37),(320,37),False),((33,72),(33,184),False),((190,48),(190,208),False),((305,64),(305,192),False),((220,216),(256,216),False),((256,204),(272,204),True),((264,72),(264,184),False),((459,164),(531,164),False),((360,255),(408,255),False),((352,343),(360,343),True),((420,284),(420,304),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        for x in (450,540):arrow_at((x,110),(0,-1));assert exact((x-2.5,110),(x+2.5,110),thick)
        for y in (82,170):arrow_at((384,y),(-1,0));assert exact((384,y-2.5),(384,y+2.5),thick)
        for tip,bend in [(F((13.5,.5)),(72,62)),(F((15.5-1.5/math.sqrt(2),26.5+1.5/math.sqrt(2))),(125,85)),(F((14.5-.5/math.sqrt(2),52.5-.5/math.sqrt(2))),(278,56))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='90±0,1');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б')]
        assert len(labs)==6 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b=checked_views(s);assert len(closed_loops(a['section']))==1 and len(closed_loops(b['section']))==2,'cut topology'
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
        for y in (284,304):
            pp=[(360+48*k/40,y) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'blind bore wall raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((488,103,492,107))<.012,'square hole hatched'
        assert .025<frac((465,80,480,95))<.30,'square section material hatch absent'
        assert frac((365,286,375,291))<.012,'blind hole hatched'
        assert .025<frac((100,250,120,265))<.30,'axial section material hatch absent'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':14,'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'blind_wall_raster_checked':True,'section_loops':[1,2]}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0113.step';pdf=ROOT/'SPURV-0113.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('journal_diameter','journal_length','transition_radius','end_chamfer','collar_diameter','collar_length','shank_diameter','shank_length','groove_diameter','groove_position','groove_width','groove_radius','square_side','square_phase','total_length','bore_diameter','bore_depth','tip_depth','bore_offset'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label))
        for label in ('hatch_bore','overall','journal_length','collar_length','shank_length','fit','collar','shank','groove_position','groove_width','groove_diameter','transition','groove_radius','bad_cut_direction','small_label','square','hole_depth','tip_depth','hole_diameter'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (363,282,406,286)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'blind bore wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
