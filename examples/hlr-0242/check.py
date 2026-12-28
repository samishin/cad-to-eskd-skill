"""Finite authorial fixture: independent shape, physical PDF and replay."""
from geometry import *
from drawing import render,F,T,L,A,B,C,D,U
from paper_form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_view_arrows import view_arrow_at
from pdf_glyph_collision_screen import screen as glyph_screen
from pdf_paper_line_width_screen import screen as paper_screen
import fitz,numpy as np,tempfile
REQHASH='74394d65de76a2e26829a64b70b46a2d2e97bc86c279086b9e1d86a7dae33b95'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==15,'single solid, 15 faces'
    vol=116*80*44-(36*20+100*math.pi)*16-math.pi*(16*36+12.25*28)
    assert abs(s.Volume(1e-8)-vol)<.01,'independent analytical volume'
    def bounds(f):
        b=f.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
    assert eq(bounds(s),(0,116,0,80,0,44)),'envelope'
    cyl=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor()
        if f.geomType()=='PLANE':pl.append(f)
        elif f.geomType()=='CYLINDER':
            v=q.Cylinder();c=v.Location();a=v.Axis().Direction();cyl.append((v.Radius(),V(c.X(),c.Y(),c.Z()),V(a.X(),a.Y(),a.Z()),f))
        else:raise AssertionError('unexpected surface')
    assert len(pl)==11 and len(cyl)==4,'four real cylinders, eleven planes'
    for x,b in ((42,(32,42,38,58,28,44)),(78,(78,88,38,58,28,44))):
        assert sum(abs(r-10)<1e-6 and abs(d.z)>1-1e-6 and eq((c.x,c.y),(x,48)) and eq(bounds(f),b) and abs(f.Area()-160*math.pi)<1e-5 for r,c,d,f in cyl)==1,'actual stadium arc/wall'
    for y in (38,58):
        assert sum(eq(bounds(f),(42,78,y,y,28,44)) and abs(f.Area()-576)<1e-5 for f in pl)==1,'actual straight tangent stadium wall'
    assert sum(eq(bounds(f),(32,88,38,58,28,28)) and abs(f.Area()-(720+100*math.pi))<1e-5 for f in pl)==1,'flat chamber floor'
    gaps=[];probes=[]
    # Independent ports (not a lookup of emitted properties).
    for k,a,d,l,r in [('P1',V(45,0,17),V(0,math.sqrt(3)/2,.5),36,4),('P2',V(116,50,10),V(-math.sqrt(.5),0,math.sqrt(.5)),28,3.5)]:
        cp=a+d*l
        fs=[f for rad,c,v,f in cyl if abs(rad-r)<1e-6 and abs(abs(v.dot(d))-1)<1e-7 and (a-c).cross(d).Length<1e-6]
        assert len(fs)==1 and abs(fs[0].Area()-2*math.pi*r*l)<1e-5,'true oblique cylinder address and area'
        caps=[f for f in pl if eq(f.Center().toTuple(),cp.toTuple()) and abs(abs(f.normalAt().dot(d))-1)<1e-6 and abs(f.Area()-math.pi*r*r)<1e-5]
        assert len(caps)==1,'true plane cap normal and centre'
        e=[e for e in s.Edges() if e.geomType()=='ELLIPSE' and eq((e._geomAdaptor().Ellipse().Location().X(),e._geomAdaptor().Ellipse().Location().Y(),e._geomAdaptor().Ellipse().Location().Z()),a.toTuple())]
        theta=math.radians(30 if k=='P1' else 45)
        assert len(e)==1 and abs(e[0]._geomAdaptor().Ellipse().MajorRadius()-r/math.cos(theta))<1e-5 and abs(e[0]._geomAdaptor().Ellipse().MinorRadius()-r)<1e-5,'actual ellipse mouth'
        bb=fs[0].BoundingBox();gap=38-bb.ymax if k=='P1' else bb.xmin-88;assert gap>4.8 if k=='P1' else gap>5.7
        gaps.append(gap)
        n=V(0,-d.z,d.y) if k=='P1' else V(d.z,0,-d.x)
        for t in (1,5,l/2,l-1):
            o=a+d*t;probes.extend((o+n*q,abs(q)>r) for q in (-r-.1,-r+.1,0,r-.1,r+.1) if 0<(o+n*q).x<116 and 0<(o+n*q).y<80)
        probes.extend((cp+d*q,q>0) for q in (-.1,.1))
    # Material witnesses in both distinct webs, and actual void/floor of C1.
    probes += [(V(45,y,z),True) for y in (34,35.5,37) for z in (29,33,36,39)]
    probes += [(V(x,50,z),True) for x in (89,91,93) for z in (29,31,34,38)]
    probes += [(V(x,y,z),inside) for x,y in ((42,48),(60,48),(78,48),(60,39),(60,57)) for z,inside in ((27.9,True),(28.1,False),(43,False))]
    assert all(s.isInside(p,1e-6)==inside for p,inside in probes),'physical web, cap, wall and cavity material/void'
    return s,views(s)

def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];assert len(d)==1 and not p.rotation
    verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01')
    bins={};arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        if dr['type'] in ('s','fs') and width and dr.get('color')==(0.,0.,0.) and max(dr['rect'].width,dr['rect'].height)/U>=1:assert width>=.296,'paper-aware stroke'
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
                for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,width))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('physical arrow direction',t,d)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*3),round(y*U*3);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<190
    f,t,l,a,b,c,g=gs;counts=[]
    for fn,g0 in ((F,f),(T,t),(L,l),(A,a['full']),(B,b['full']),(C,c),(D,g)):
        count=0
        for line in g0['sharp']+g0['silhouette']:
            for u,v in zip(line,line[1:]):
                if math.dist(u,v)>1e-8:
                    m,n=fn(u),fn(v);assert exact(m,n,.6),('native contour',fn.__name__,u,v)
                    assert black((m[0]+n[0])/2,(m[1]+n[1])/2),'printed contour'
                    count+=1
        counts.append(count)
    for y in (222,318):
        assert exact((230,y-3),(230,y+3),.8),'A section trace';arr((230,y),(-1,0))
    for x in (177,309):
        assert exact((x-3,260),(x+3,260),.8),'B section trace';arr((x,260),(0,-1))
    p1=A((0,17));q1=A((36*math.cos(math.radians(30)),35));u=(math.sqrt(3)/2,-.5)
    p2=B((116,10));q2=B((116-28*math.sqrt(.5),10+28*math.sqrt(.5)));v=(-math.sqrt(.5),-math.sqrt(.5))
    views_arrows=[view_arrow_at(p,(p1[0]-49*u[0],p1[1]-49*u[1]),u),view_arrow_at(p,(p2[0]-49*v[0],p2[1]-49*v[1]),v)]
    # True axial lengths (not orthogonal projections), perpendicular witnesses.
    for a0,b0,off,unit in ((p1,q1,6,u),(p2,q2,-6,v)):
        normal=(-unit[1],unit[0]);a1=tuple(x+off*y for x,y in zip(a0,normal));b1=tuple(x+off*y for x,y in zip(b0,normal))
        assert exact(a1,b1,.30),'axial size physical line'
        arr(a1,(-unit[0],-unit[1]));arr(b1,unit)
        for c0,e in ((a0,a1),(b0,b1)):
            assert exact(c0,tuple(x+math.copysign(2,off)*y for x,y in zip(e,normal)),.30),'perpendicular extension'
    for cp,start,extent,r in ((p1,180,30,30),(p2,315,45,29)):
        t0=math.radians(start);t1=math.radians(start+extent)
        def point(t,l):return cp[0]+l*math.cos(t),cp[1]-l*math.sin(t)
        for t in (t0,t1):assert exact(cp,point(t,r+3),.30),'angular extension line'
        arr(point(t0,r),(math.sin(t0),math.cos(t0)));arr(point(t1,r),(-math.sin(t1),-math.cos(t1)))
        assert all(black(*point(t,r)) for t in np.linspace(t0,t1,7)),'actual printed angular arc'
    centers=[F((45,17)),L((50,10)),T((42,48)),T((78,48)),C((45,17*math.sqrt(3)/2)),D((50,126*math.sqrt(.5)))]
    for cp in centers:assert check_cross(p,cp) and check_raster_cross(p,cp),'actual centre cross'
    for cp,r,el in ((centers[-2],4,(130,487)),(centers[-1],3.5,(283,455))):
        dx,dy=el[0]-cp[0],el[1]-cp[1];m=math.hypot(dx,dy);tip=(cp[0]+r*dx/m,cp[1]+r*dy/m);assert exact(tip,el,.30),'diameter at true circle';arr(tip,(-dx/m,-dy/m))
    traces=p.get_texttrace()
    targets=[('А–А',(558,47.2)),('Б–Б',(594,239.2)),('В',(113,455.2)),('Г',(250,431.2)),('116±0,1',(243,171.5)),('44±0,1',(322.3,128)),('80±0,1',(158.3,270)),('45±0,1',(207.5,90.5)),('17±0,1',(168.3,141.5)),('50±0,1',(80,90.5)),('10±0,1',(142.3,130)),('42±0,1',(206,212.5)),('36±0,1',(245,201.5)),('48±0,1',(319.3,286)),('R10±0,1',(196.93,240.53)),('R10±0,1',(293.07,240.53)),('А',(245,223.2)),('А',(245,319.2)),('Б',(177,275.2)),('Б',(309,275.2)),('36±0,1',(510.93,121.03)),('28±0,1',(687.73,327.68)),('30°±0,5°',(432,152.1)),('45°±0,5°',(752,362.1)),('В',(422.68,177.38)),('Г',(764.09,387.98)),('16±0,1',(647.3,98)),('Ra 3,2',(585.76,59.4)),('Ra 1,6',(538.52,46.4)),('Ra 3,2',(710.76,251.4)),('⌀8±0,1',(145.5,484.6)),('⌀7±0,1',(298.5,452.6))]
    for txt,xy in targets:
        assert sum(''.join(chr(c[0]) for c in r['chars'])==txt and eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.25) for r in traces)==1,('addressed text',txt,xy)
    for tip,el in ((A((48,28)),(575,63)),(A((18*math.sqrt(3)/2-2,26+2*math.sqrt(3))),(528,50)),(B((116-14*math.sqrt(.5)+3.5*math.sqrt(.5),10+17.5*math.sqrt(.5))),(700,255))):
        assert exact(tip,el,.30),'Ra leader physical actual address'
        dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        x,y=el;assert exact((x-2.5,y-4),(x,y),.30) and exact((x,y),(x+4.5,y-7.8),.30),'Ra strokes'
    # Independent section occupancy; nominal web areas definitely painted.
    def inside(x,z,w):
        if not (0<x<(80 if w=='A' else 116) and 0<z<44):return False
        if w=='A':
            if 38<x<58 and z>28:return False
            t=x*math.sqrt(3)/2+(z-17)*.5;perp=-x*.5+(z-17)*math.sqrt(3)/2
            return not(-10<t<36 and abs(perp)<4)
        if 42-math.sqrt(96)<x<78+math.sqrt(96) and z>28:return False
        t=(116-x+z-10)*math.sqrt(.5);perp=(x-116+z-10)*math.sqrt(.5)
        return not(-10<t<28 and abs(perp)<3.5)
    hatch={}
    for w,fn,xmax in [('A',A,80),('B',B,116)]:
        hit=[0,0];count=[0,0]
        for x in np.arange(2,xmax-2,1.8):
            for z in np.arange(2,43,1.5):
                px,py=fn((x,z));py=round((px+py)/4)*4-px;z=(fn((0,0))[1]-py)/2
                n={inside(x+dx,z+dz,w) for dx in (-.7,0,.7) for dz in (-.7,0,.7)}
                if len(n)!=1 or not 1<z<43:continue
                k=int(n.pop());count[k]+=1;hit[k]+=black(px,py)
        ratios=[hit[i]/count[i] for i in (0,1)]
        assert ratios[1]>.95 and ratios[0]<.16,('actual hatch material/void',w,count,ratios)
        hatch[w]={'samples_void_material':count,'black_ratios':ratios}
    return {'native_HLR_segment_counts':counts,'addressed_texts':len(targets),'hatch_sample_results':hatch,'dedicated_view_arrows':views_arrows,'release_allowed':False}

def main():
    step=ROOT/'SPURV-0242.step';pdf=ROOT/'SPURV-0242.pdf';s,gs=check_model(step);out=check_pdf(pdf,s,gs);cases=[]
    glyph=glyph_screen(pdf,600);assert glyph['state']=='NO_SELECTED_INK_OVERLAP' and not glyph['findings'],glyph
    paper=paper_screen(pdf);assert paper['pages'][0]['candidate_paths_below']==0,paper
    (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');(ROOT/'paper-audit.json').write_text(json.dumps(paper,ensure_ascii=False,indent=2)+'\n')
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','chamber_shift','chamber_floor','square_chamber','P1_connect','P2_connect','P1_depth','P2_depth','P1_angle','P2_angle','P1_diameter','P2_diameter','P1_shift','P2_shift']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ['no_hatch_A','no_hatch_B','section_only_A','section_only_B','missing_C','wrong_section_label','wrong_length','reverse_A','reverse_B','wrong_depth_P1','wrong_depth_P2','wrong_angle','short_arrow','short_arrow_G','reverse_view','wrong_floor','wrong_ra_floor','swap_diameter']:
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact replay'
    report={'status':'pass','geometry':{'faces':15,'volume_mm3':s.Volume(1e-8),'analytic_volume_mm3':R['nominal_analytic_volume_mm3'],'web_lower_bounds_mm':[R['P1']['gap_lower_bound_to_chamber_y'],R['P2']['gap_lower_bound_to_chamber_x']]},'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
