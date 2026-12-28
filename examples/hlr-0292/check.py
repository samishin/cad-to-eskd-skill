from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def r_outer(x):
    if x<12 or x>76:return 26
    if 28<x<60:return 30-6*math.sqrt(max(0,1-((x-44)/16)**2))
    return 30
def ismat(x,y,z):
    if not 0<x<88:return False
    r=math.hypot(y,z)
    if not 10<r<r_outer(x):return False
    if x<14 and 15<r<20:return False
    if x>70 and 16<r<22:return False
    return True
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val()
    need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==18,'one actual valid body, 18 faces')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':8,'CYLINDER':9,'REVOLUTION':1},('analytic topology',types))
    # Exact area-integral of ellipse radius squared; not a polyline approximation.
    volume=math.pi*(26**2*24+30**2*32+16*(2*30**2-30*6*math.pi+4*6**2/3)-10**2*88-(20**2-15**2)*14-(22**2-16**2)*18)
    need(abs(volume-s.Volume())<1e-5,'independent analytic outer volume minus bore and both annuli')
    ell=next(f for f in s.Faces() if f.geomType()=='REVOLUTION');a=BRepAdaptor_Surface(ell.wrapped)
    need(str(a.BasisCurve().GetType()).endswith('Ellipse'),'genuine elliptic basis, not circle or spline')
    e=a.BasisCurve().Ellipse();ax=a.AxeOfRevolution()
    need(eq((e.MajorRadius(),e.MinorRadius()),(16,6)) and eq(e.Location().Coord(),(44,30,0)),'exact elliptical semiaxes and centre')
    need(eq(e.XAxis().Direction().Coord(),(1,0,0)) and eq(e.YAxis().Direction().Coord(),(0,1,0)) and eq(ax.Location().Coord(),(0,0,0)) and eq(ax.Direction().Coord(),(1,0,0)),'true ellipse orientation and revolution axis')
    need(eq((a.FirstVParameter(),a.LastVParameter()),(math.pi,2*math.pi)),'lower half only')
    err=0.;samples=0
    for theta in np.linspace(a.FirstUParameter(),a.LastUParameter(),37):
        for t in np.linspace(math.pi,2*math.pi,41):
            q=a.Value(float(theta),float(t));err=max(err,abs(q.X()-(44+16*math.cos(t))),abs(math.hypot(q.Y(),q.Z())-(30+6*math.sin(t))));samples+=1
    need(err<1e-8,'analytic surface witnesses at all axial and angular stations')
    cyls=[];floors=[]
    for f in s.Faces():
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();a0=c.Axis().Direction()
            need(abs(a0.X())>.999999,'actual cylinder axis along X')
            cyls.append((c.Radius(),p.Y(),p.Z(),bb.xmin,bb.xmax))
        elif f.geomType()=='PLANE' and abs(q.x-14)<1e-6:
            need(abs(f.Area()-math.pi*(20**2-15**2))<1e-6 and abs(n.x)>.999999,'actual left annular blind floor')
            floors.append((q.x,15,20,f.Area()))
        elif f.geomType()=='PLANE' and abs(q.x-70)<1e-6:
            need(abs(f.Area()-math.pi*(22**2-16**2))<1e-6 and abs(n.x)>.999999,'actual right annular blind floor')
            floors.append((q.x,16,22,f.Area()))
    target=[(26,0,0,0,12),(30,0,0,12,28),(30,0,0,60,76),(26,0,0,76,88),(10,0,0,0,88),(15,0,0,0,14),(20,0,0,0,14),(16,0,0,70,88),(22,0,0,70,88)]
    need(len(cyls)==9 and all(any(eq(a,b) for a in cyls) for b in target),'all distinct coaxial groove walls and through bore')
    need(len(floors)==2,'two independent blind floors')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for x in (.1,11.9,12.1,13.9,14.1,27.9,28.2,32,40,44,48,56,59.8,60.1,69.9,70.1,75.9,76.1,87.9):
        rr=r_outer(x)
        for i in range(24):
            th=math.radians(15*i+2)
            for r in (9.9,10.1,14.9,15.1,15.9,16.1,19.9,20.1,21.9,22.1,rr-.08,rr+.08):
                probe((x,r*math.cos(th),r*math.sin(th)))
    # Full annular separator remains between two blind grooves, including their overlap radii.
    for x in (14.2,20,30,44,60,69.8):
        for r in (15.5,17,19.5,21.5):
            for i in range(8):
                th=math.radians(i*45);probe((x,r*math.cos(th),r*math.sin(th)))
    need(sha(path)==before,'unchanged source')
    return s,{'faces':18,'true_revolution_basis':'ELLIPSE','semiaxes_mm':[16,6],'ellipse_centre':[44,30,0],'surface_witnesses':samples,'max_surface_error_mm':err,'cylinder_addresses':cyls,'annular_blind_floors':floors,'material_void_probes':count,'independent_volume_mm3':volume,'actual_volume_mm3':s.Volume()}
def clipseg(a,b,box):
    lo,hi=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if abs(p)<1e-12:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
            if lo>hi:return None
    if hi-lo<1e-8:return None
    return (a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy)
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0292',name='Ролик полый',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0292');verify_aux(p,302)
    bins={};arrows=[]
    for dr in p.get_drawings():
        w=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]!='l':continue
            a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('arrow address',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(100+2*q[0],110-2*q[1]);Lf=lambda q:(410+2*q[0],105-2*q[1]);Rf=lambda q:(650+2*q[0],105-2*q[1]);A=lambda q:(100+2*q[0],310-2*q[1]);D=lambda q:(530+5*(q[0]-44),430-5*q[1]);counts=[]
    from section_geometry import closed_loops
    need(len(closed_loops(gs[3]['section']))==2,'two actual axial cut islands; full cut with real rear HLR')
    for fn,g in zip((F,Lf,Rf,A),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((340,105),(0,1)),((480,105),(0,1))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((100,188),(276,188)),((100,202),(124,202)),((252,202),(276,202)),((100,25),(156,25)),((156,38),(220,38)),((76,58),(76,162)),((300,50),(300,170)),((302,258),(302,362)),((76,290),(76,330)),((100,390),(128,390)),((240,390),(276,390)),((450,264),(610,264)),((642,280),(642,310))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((100,162),(100,190)),((276,162),(276,190)),((100,162),(100,204)),((124,162),(124,204)),((252,162),(252,204)),((276,162),(276,204)),((100,58),(100,23)),((156,50),(156,23)),((156,50),(156,36)),((220,50),(220,36)),((100,58),(74,58)),((100,162),(74,162)),((252,50),(302,50)),((252,170),(302,170)),((276,258),(304,258)),((276,362),(304,362)),((100,290),(74,290)),((100,330),(74,330)),((100,350),(100,392)),((128,350),(128,392)),((240,354),(240,392)),((276,354),(276,392)),((450,280),(450,262)),((610,280),(610,262)),((530,280),(644,280)),((530,310),(644,310))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('88',188,184),('12',112,198),('12',264,198),('28',128,21),('32',188,34),('⌀52',72,110),('⌀60',296,110),('⌀52',298,310),('⌀20',72,310),('14',114,386),('18',258,386),('32*',530,260),('6',638,295),('А-А',188,211),('А',340,84),('А',480,84),('Б',530,245),('(5:1)',549,245),('Б',255.5,211+20)]:
        trace(txt,x,y)
    for fn,rad,angle,el,end,lab in [(Lf,15,math.pi/4,(480,50),(505,50),'⌀30'),(Lf,20,-math.pi/4,(480,160),(505,160),'⌀40'),(Rf,16,3*math.pi/4,(585,50),(560,50),'⌀32'),(Rf,22,5*math.pi/4,(585,160),(560,160),'⌀44')]:
        pt=fn((rad*math.cos(angle),rad*math.sin(angle)));m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
        need(exact(pt,el,.30) and exact(el,end,.30),'actual concentric groove diameter leader');arr(pt,vv);trace(lab,(el[0]+end[0])/2,el[1]-3)
    need(any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(x/U for x in dr['rect']),(152,217,224,289),.03) for dr in p.get_drawings()),'exact detail marker circle')
    need(exact((224,253),(245,236),.30) and exact((245,236),(266,236),.30),'detail marker leader')
    segments=0;ell_segments=0;box=(26,22.5,62,31.5)
    for row in gs[3]['section']:
        for a,b in zip(row,row[1:]):
            cr=clipseg(a,b,box)
            if cr:
                need(exact(D(cr[0]),D(cr[1]),.6),'authentic local elliptic profile fragment');segments+=1
                if all(28-1e-6<=q[0]<=60+1e-6 and abs(((q[0]-44)/16)**2+((q[1]-30)/6)**2-1)<1e-5 for q in cr):ell_segments+=1
    need(segments>100 and ell_segments>100,'actual dense elliptic curve in enlarged detail')
    def br(i):
        x=26+(62-26)*i/40;px,py=D((x,22.5));return px,py+.7*math.sin(4*math.pi*i/40)
    need(exact(br(0),br(1),.30) and exact(br(39),br(40),.30),'thin local break line')
    rows=[('Параметр меридионального эллипса','мм'),('Большая полуось a (вдоль оси ролика)','16'),('Малая полуось b (радиально)','6'),('Минимальный наружный диаметр*','48')]
    for x in (420,755,815):need(exact((x,340),(x,380),.30),'table columns')
    for i in range(5):need(exact((420,340+i*10),(815,340+i*10),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,[587.5,785][j],345+10*i)
    for tx in ('1. * Размеры для справок.','2. Наружная выемка — поверхность вращения','    эллиптической дуги, не круговой радиус.','3. Кольцевые торцевые проточки глухие,','    между собой и проходом не сообщаются.','4. Материал, посадки, допуски, шероховатость','    и рабочие требования не установлены.','5. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,4,10,11,14),density(A,4,10,21,24),density(A,17,21,16,19),density(A,74,80,12,15),density(A,74,80,23,25),density(A,43,45,19,22),density(D,41,43,22.8,23.5)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,4,10,16,19),density(A,76,82,17,21),density(A,30,50,3,7),density(D,41,43,26,28)]
    need(all(x<.012 for x in void),('true blind annular and bore/ellipse void',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':13,'actual_extension_checks':len(ext),'section_arrows':2,'axial_section_loops':2,'full_cut':True,'annular_diameter_leaders':4,'elliptic_detail_segments':ell_segments,'all_detail_segments':segments,'table_cells':8,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0292.step';pdf=ROOT/'SPURV-0292.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('ellipse_shift','ellipse_width','ellipse_depth','end_radius','outer_radius','circle_relief','straight_relief','bore_radius','bore_shift','left_depth','right_depth','left_radial_shift','right_radial_shift','left_width','right_width','swap_grooves','left_missing','right_missing','left_eccentric','right_eccentric','bridge'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_ellipse_width','wrong_left_depth','wrong_right_depth','wrong_cut','swap_diameters','wrong_ellipse_depth','false_circle','wrong_scope','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
