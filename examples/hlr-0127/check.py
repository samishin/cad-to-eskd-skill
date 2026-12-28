"""Profile-specific independent CAD measurements and PDF geometry/annotation audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,A,T,V,D,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.gp import gp_Lin,gp_Pnt,gp_Dir
    assert sha(ROOT/'requirements.json')=='8f637acc7bfca8f20df1dfc40654c0cb4090751eacd9cc2af16e760da423dd7d'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-16,16,-16,16,0,50)),'envelope'
    assert len(s.Faces())==12,'faces'
    cy=[];planes=[];rad=[];caps=[];spl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            if abs(d.Z())>.999999:
                assert eq((l.X(),l.Y()),(0,0)),'coaxial cylinder'
                cy.append((c.Radius(),b.zmin,b.zmax))
            else:
                assert abs(d.X())>.999999 and abs(d.Y())<1e-6 and abs(d.Z())<1e-6,'radial hole axis'
                rad.append((c.Radius(),l.Y(),l.Z(),b.ymin,b.ymax,b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center()
            if abs(n.z)>.999999:planes.append((n.z,b.zmin,b.zmax,b.xmax))
            else:caps.append((n.toTuple(),n.dot(p),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
        elif g=='BSPLINE':spl.append((b.zmin,b.zmax))
        else:raise AssertionError(g)
    assert len(cy)==4 and sum(near(v[0],16) for v in cy)==2 and any(eq(v,(14,36,50)) for v in cy) and any(eq(v,(9,0,50)) for v in cy),'outer cylinder, seat and through bore'
    assert match(planes,[(1,36,36,16),(-1,0,0,16),(1,50,50,14)]),'axial shoulders'
    assert match(rad,[(1.25,0,24,-1.25,1.25,22.75,25.25)]),'radial feed hole position/diameter'
    alpha=math.atan(16/(2*math.pi*16));c=math.cos(alpha);si=math.sin(alpha)
    assert len(spl)==2 and len(caps)==2,'actual swept surfaces and cap planes'
    expected=[((0,c,si),8*si,(14.8,16,-1.2*si,1.2*si,8-1.2*c,8+1.2*c)),
              ((0,c,-si),-32*si,(-16,-14.8,-1.2*si,1.2*si,32-1.2*c,32+1.2*c))]
    for n,h,b in expected:
        assert sum(eq(n,v) and near(h,w) and eq(b,k,.002) for v,w,k in caps)==1,'start/end phase, elevation, normal and extent'
    inter=IntCurvesFace_ShapeIntersector();inter.Load(s.wrapped,1e-8)
    def ray(origin,direction,maxdist):
        inter.Perform(gp_Lin(gp_Pnt(*origin),gp_Dir(*direction)),0,maxdist);assert inter.IsDone(),'ray failure'
        return sorted(inter.WParameter(k) for k in range(1,inter.NbPnt()+1))
    # Actual periodic depth measured from repeated ray intersections, not from parameters of sweep generator.
    periods={}
    for angle,expected_centers in [(45,[10,26]),(90,[12,28]),(135,[14,30]),(270,[20])]:
        theta=math.radians(angle);v=ray((15.5*math.cos(theta),15.5*math.sin(theta),0),(0,0,1),36)
        assert len(v)==2+2*len(expected_centers) and near(v[0],0) and near(v[-1],36),'actual groove interval count/hand'
        centers=[(v[k]+v[k+1])/2 for k in range(1,len(v)-1,2)]
        assert eq(centers,expected_centers,.002),'actual pitch/phase'
        periods[angle]={'measured_z_centers_mm':centers,'measured_pitch_mm':centers[1]-centers[0] if len(centers)>1 else None}
    depths=[]
    for z in (8.5,10,12,14,16,18,20,22,26,28,30,31.5):
        theta=2*math.pi*(z-8)/16;v=ray((0,0,z),(math.cos(theta),math.sin(theta),0),20)
        assert eq(v,(9,14.8),.002),'actual radial depth'
        depths.append((z,16-v[-1]))
    normal=[]
    for z in (16,28):
        t=2*math.pi*(z-8)/16
        for beta in (-70,-45,-20,0,20,45,70):
            b=math.radians(beta)
            d=(-math.cos(t)*math.cos(b)+si*math.sin(t)*math.sin(b),-math.sin(t)*math.cos(b)-si*math.cos(t)*math.sin(b),c*math.sin(b))
            v=ray((16*math.cos(t),16*math.sin(t),z),d,3)
            assert eq(v,(1.2,),.002),'true normal profile radius'
            normal.append((z,beta,v[0]))
    assert ray((0,0,24),(1,0,0),20)==[],'actual feed through entire wall'
    assert eq(ray((0,0,24),(-1,0,0),20),(9,16),.002),'no opposite wall breach'
    # Not an analytic exact swept volume. This is measured BRep mass, bounded by uncut stock.
    uncut=math.pi*((16**2-9**2)*36+(14**2-9**2)*14);vol=s.Volume(1e-8)
    assert 300<uncut-vol<450,'plausibility of actual removed volume'
    return s,{'faces':12,'cylinders':cy,'radial_hole':rad,'actual_swept_bspline_faces':len(spl),'actual_cap_planes':caps,'periodic_measured_centers':periods,'radial_depth_samples_mm':depths,'normal_profile_samples_mm':normal,'through_feed_positive_X_only':True,'volume_mm3':vol,'uncut_stock_volume_mm3':uncut,'removed_volume_mm3':uncut-vol,'exact_analytic_sweep_volume_not_claimed':True}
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
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Втулка с винтовой канавкой',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s,geo['volume_mm3']));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((157,18,174,25),'50±0,1'),((129,30,146,37),'36±0,1'),((42,100,48,120),'⌀32±0,1'),((276,95,283,125),'⌀28h6(-0,013)'),
              ((105,184,121,191),'24±0,1'),((151,196,171,204),'⌀2,5±0,05'),((234,264,242,296),'⌀18H7+0,018'),((470,221,479,240),'1,2±0,05'),
              ((237,47,251,54),'Ra0,8'),((199,309,212,316),'Ra1,6'),((544,13,558,19),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Канавкавинтоваяправая,шаг16±0,1мм,1,5витка;нерезьба.','Начало:Z=8±0,1мм,угол0°±1°;конец:Z=32*мм,','угол180°*.Zотлевоготорца;0°справанавидеГ,','положительныйуголпочасовойстрелкенавидеГ.','ПрофильвнормальномсеченииR1,2±0,05мм.','Отверстиесоединяетканавкуиосевойпроход.','Учебноезадание.Недляпроизводства.','Схемаосевойлинии канавки(1:1)*'.replace(' ',''),'Развёрткатолькоосевойлинии'])
        stack=[check_unilateral(p,'⌀28h6',(280,120),'(-0,013)',(0,-1),upper=False),check_unilateral(p,'⌀18H7',(239,290),'+0,018',(0,-1),upper=True)]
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
        for a,b,short in [((65,24),(265,24),False),((65,36),(209,36),False),((48,46),(48,174),False),((282,54),(282,166),False),((241,244),(241,316),False),((156,203),(166,203),True),((65,190),(161,190),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        assert exact((478,220),(478,260),thin) and exact((430,242),(480,242),thin) and exact((449,254),(480,254),thin),'actual localized groove depth dimension'
        arrow_at((478,242),(0,1));arrow_at((478,254),(0,-1))
        for x in (380,460):arrow_at((x,68),(0,1));assert exact((x-2.5,68),(x+2.5,68),thick)
        arrow_at((420,106),(0,-1));assert exact((420,119),(420,106),thin)
        arrow_at((62,98),(1,0));assert exact((53,98),(62,98),thin)
        C=32*math.pi
        assert exact((220,395),(220+C,379),thin) and exact((220,379),(220+C/2,371),thin),'reference unwrapped line geometry'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='50±0,1');labs=[v for v in spans if v['text'] in ('А-А','А','Б','Б (10:1)','В','В (2:1)','Г','Г (2:1)')]
        assert len(labs)==9 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,t,a,back=checked_views(s);assert len(closed_loops(a['section']))==3,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(t['sharp']+t['silhouette'],T),samples(back['sharp']+back['silhouette'],V),[q for q in samples(a['section'],D) if math.dist(q,(430,254))<39.0]]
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
        for x in (156,166):
            pp=[(x,222+21*k/40) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'feed hole axial wall raster'
        for q in [(430,242),(129,339.2)]:assert ink(q),'actual groove bottom raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((158,226,164,241))<.012,'radial feed hatched'
        assert .025<frac((90,224,105,238))<.30,'axial section material hatch missing'
        assert frac((427,248,433,252))<.012,'detail groove void hatched'
        assert .025<frac((420,227,436,236))<.30,'detail material hatch missing'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':8,'unilateral_stacks':stack,'actual_letter_size_ratio':2,'actual_groove_and_feed_raster_checked':True,'axial_section_loops':3,'development_is_reference_centerline_only':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0127.step';pdf=ROOT/'SPURV-0127.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('body_dia','body_length','seat_dia','seat_length','bore_dia','pitch','groove_start','groove_height','tool_radius','groove_phase','groove_radial_offset','wrong_hand','hole_dia','hole_z','hole_axis','hole_offset','hole_blind'):
            p=tmp/(label+'.step');m=make_model(p,label);neg.append(reject(lambda:check_model(p),label))
        for label in ('overall','body_length','body_dia','fit','wrong_section_direction','small_label','bore_fit','hole_dia','hole_z','groove_depth','pitch','groove_start','groove_end','groove_radius'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (154.5,222,157.5,243)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'feed wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
