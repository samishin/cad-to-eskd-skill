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
def rad(a,b,phi):
    t=math.radians(phi);return 1/math.sqrt((math.cos(t)/a)**2+(math.sin(t)/b)**2)
def circles(delta):
    c=12*math.sqrt(2)
    return ((c,0,12+delta,-45),(0,-c,36+delta,45),(-c,0,12+delta,135),(0,c,36+delta,225))
def arcrad(phi,delta):
    th=math.radians(phi);u=(math.cos(th),math.sin(th));hits=[]
    for cx,cy,r,a in circles(delta):
        h=cx*u[0]+cy*u[1];disc=r*r-cx*cx-cy*cy+h*h
        if disc<0:continue
        for t in (h+math.sqrt(disc),h-math.sqrt(disc)):
            if t<=0:continue
            n=math.degrees(math.atan2(t*u[1]-cy,t*u[0]-cx))
            if -1e-8<=(n-a)%360<=90+1e-8:hits.append(t)
    need(hits and max(hits)-min(hits)<1e-6,'one closed four-arc radial intersection')
    return hits[0]
def toptrack(x,y):
    x+=3;y-=2;rr=math.hypot(x,y);phi=math.degrees(math.atan2(y,x))
    return arcrad(phi,-2)<rr<arcrad(phi,2)
def bottomtrack(x,y):
    x-=4;y+=2;rr=math.hypot(x,y);phi=math.degrees(math.atan2(y,x))-30
    return rad(28,16,phi)<rr<rad(35,25,phi)
def ismat(x,y,z):
    if not 0<z<24 or not 8<math.hypot(x,y)<46:return False
    if z>18 and toptrack(x,y):return False
    if z<7 and bottomtrack(x,y):return False
    return True
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val()
    need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==18,'one actual valid body, 18 analytical faces')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':6,'CYLINDER':10,'EXTRUSION':2},('analytic topology',types))
    vol=math.pi*((46**2-8**2)*24-192*6-427*7);need(abs(vol-s.Volume())<1e-5,'independent tangent-arc-offset and ellipse annulus volumes')
    cyl=[];cf=[];ell=[];ef=[];floors=[]
    for f in s.Faces():
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            a=BRepAdaptor_Surface(f.wrapped);c=a.Cylinder();p=c.Axis().Location();v=c.Axis().Direction()
            need(abs(v.Z())>.999999,'actual cylindrical axis along Z')
            rec=(c.Radius(),p.X(),p.Y(),bb.zmin,bb.zmax,math.degrees(a.LastUParameter()-a.FirstUParameter()))
            cyl.append(rec);cf.append((rec,f))
        elif f.geomType()=='EXTRUSION':
            a=BRepAdaptor_Surface(f.wrapped);need(str(a.BasisCurve().GetType()).endswith('Ellipse'),'true ellipse extrusion not spline')
            e=a.BasisCurve().Ellipse();p=e.Location();v=e.XAxis().Direction()
            need(eq(v.Coord(),(math.cos(math.radians(30)),math.sin(math.radians(30)),0)),'actual signed ellipse orientation')
            rec=(e.MajorRadius(),e.MinorRadius(),p.X(),p.Y(),bb.zmin,bb.zmax)
            ell.append(rec);ef.append((rec,f))
        elif f.geomType()=='PLANE' and abs(q.z-18)<1e-6:
            need(abs(f.Area()-math.pi*192)<1e-5 and abs(n.z)>.999999,'actual upper blind groove floor');floors.append((18,f.Area()))
        elif f.geomType()=='PLANE' and abs(q.z-7)<1e-6:
            need(abs(f.Area()-math.pi*427)<1e-5 and abs(n.z)>.999999,'actual lower blind groove floor');floors.append((7,f.Area()))
    target=[(46,0,0,0,24,360),(8,0,0,0,24,360)]+[(r,cx-3,cy+2,18,24,90) for delta in (-2,2) for cx,cy,r,a in circles(delta)]
    need(len(cyl)==10 and all(any(eq(a,b) for a in cyl) for b in target),'all eight actual constant-width arc walls and distinct bore/body')
    need(len(ell)==2 and all(any(eq(a,b) for a in ell) for b in [(35,25,4,-2,0,7),(28,16,4,-2,0,7)]),'independent true ellipse axes, centers, depths')
    need(len(floors)==2,'two independent actual blind floors')
    surfpoints=0;err=0.
    def surf(f,q):
        nonlocal surfpoints,err
        delta=f.distance(cq.Vertex.makeVertex(*q));need(delta<1e-6,('actual surface station',q,delta));err=max(err,delta);surfpoints+=1
    tangent_joints=[]
    for delta in (-2,2):
        ca=circles(delta)
        ff=[]
        for cx,cy,r,ang in ca:
            f=next(f for rec,f in cf if eq(rec,(r,cx-3,cy+2,18,24,90)));ff.append(f)
            for theta in (ang+1,ang+22.5,ang+45,ang+67.5,ang+89):
                t=math.radians(theta)
                for z in (18.1,21,23.9):surf(f,(cx-3+r*math.cos(t),cy+2+r*math.sin(t),z))
        for i,(cx,cy,r,a) in enumerate(ca):
            cx1,cy1,r1,a1=ca[(i+1)%4];t=math.radians(a+90);u=(math.cos(t),math.sin(t))
            p=(cx+r*u[0]-3,cy+r*u[1]+2,21);q=(cx1+r1*u[0]-3,cy1+r1*u[1]+2,21)
            need(eq(p,q),'tangent arc joint common endpoint')
            surf(ff[i],p);surf(ff[(i+1)%4],q)
            # actual adjacent cylindrical radial normal directions agree at joint.
            v=((p[0]-(cx-3))/r,(p[1]-(cy+2))/r);v1=((q[0]-(cx1-3))/r1,(q[1]-(cy1+2))/r1)
            need(eq(v,v1),'tangent normal continuity');tangent_joints.append(p)
    c=math.cos(math.radians(30));v=math.sin(math.radians(30))
    for (a,b,cx,cy,z0,z1),f in ef:
        for i in range(36):
            th=math.radians(i*10);xx=a*math.cos(th);yy=b*math.sin(th)
            for z in (.1,3.5,6.9):
                ad=BRepAdaptor_Surface(f.wrapped);q=ad.Value(th,-z).Coord();expected=(cx+c*xx-v*yy,cy+v*xx+c*yy,z);delta=math.dist(q,expected);need(delta<1e-8,'actual analytic ellipse extrusion surface point');surfpoints+=1;err=max(err,delta)
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for i in range(72):
        phi=i*5+1;th=math.radians(phi)
        for cx,cy,a,b,zs in ((-3,2,arcrad(phi,-2),arcrad(phi,2),(17.9,18.1,21,23.9)),(4,-2,rad(28,16,phi-30),rad(35,25,phi-30),(.1,3.5,6.9,7.1))):
            for r in (a-.06,a+.06,(a+b)/2,b-.06,b+.06):
                for z in zs:probe((cx+r*math.cos(th),cy+r*math.sin(th),z))
        for r in (7.9,8.1):
            for z in (.1,7.1,17.9,23.9):probe((r*math.cos(th),r*math.sin(th),z))
    overlap=[]
    for x in range(-38,39,2):
        for y in range(-38,39,2):
            if toptrack(x+.17,y+.29) and bottomtrack(x+.17,y+.29):
                q=(x+.17,y+.29)
                # require generous radial distance from each boundary for robust material probes.
                r1=math.hypot(q[0]+3,q[1]-2);p1=math.degrees(math.atan2(q[1]-2,q[0]+3));r2=math.hypot(q[0]-4,q[1]+2);p2=math.degrees(math.atan2(q[1]+2,q[0]-4))-30
                if min(r1-arcrad(p1,-2),arcrad(p1,2)-r1,r2-rad(28,16,p2),rad(35,25,p2)-r2)<.15:continue
                for z in (.2,6.9,7.1,12,17.9,18.1,23.8):probe((*q,z))
                overlap.append(q)
    need(len(overlap)>10,'actual overlap of projected grooves and 11mm independent web verified')
    need(sha(path)==before,'unchanged source')
    return s,{'faces':18,'cylinder_addresses':cyl,'ellipse_extrusion_addresses':ell,'two_blind_floors':floors,'tangent_joints':tangent_joints,'actual_surface_points':surfpoints,'max_surface_error_mm':err,'material_void_probes':count,'actual_web_overlap_points':overlap,'axial_floor_separation_mm':11,'independent_volume_mm3':vol,'actual_volume_mm3':s.Volume()}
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
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0306',name='Диск профильный',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0306');verify_aux(p,302)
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
    F=lambda q:(150+2*q[0],130-2*q[1]);T=lambda q:(150+2*q[0],300-2*q[1]);Uv=lambda q:(440+2*q[0],300-2*q[1]);A=lambda q:(440+2*q[0],130-2*q[1]);B=lambda q:(700+2*q[0],130-2*q[1]);counts=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[3:]]==[2,2],'actual two disconnected full-cut islands at each station')
    for fn,g in zip((F,T,Uv,A,B),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((50,296),(0,-1)),((250,296),(0,-1)),((448,198),(-1,0)),((448,402),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    need(exact((270,166),(270,152),.30),'lower-end view shaft');arr((270,152),(0,-1),5.5,5.5*math.tan(math.radians(17.5)))
    xi=-3+12*math.sqrt(2)+10;xo=xi+4;xi0, xo0=A((xi,24))[0],A((xo,24))[0]
    ri,ro=rad(28,16,60),rad(35,25,60);yi=-2+ri;yo=-2+ro;yi0,yo0=B((yi,0))[0],B((yo,0))[0]
    spans=[((58,150),(242,150)),((42,82),(42,130)),((548,82),(548,94)),((yi0,150),(yo0,150)),((805,116),(805,130))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    need(exact((xi0-5,70),(xo0+5,70),.30),'actual short top width dimension');arr((xi0,70),(1,0));arr((xo0,70),(-1,0))
    ext=[((58,130),(58,152)),((242,130),(242,152)),((58,82),(40,82)),((58,130),(40,130)),((xi0,82),(xi0,68)),((xo0,82),(xo0,68)),((xo0,82),(550,82)),((xo0,94),(550,94)),((yi0,130),(yi0,152)),((yo0,130),(yo0,152)),((yo0,116),(807,116)),((yo0,130),(807,130))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('⌀92',150,146),('24',38,106),('4',(xi0+xo0)/2,66),('6',544,88),(f'{ro-ri:.3f}'.replace('.',',')+'*',(yi0+yo0)/2,146),('7',801,123),('А-А',440,57),('Б-Б',700,57),('Г',440,185),('Г',279,160),('+X',268,305),('+Y',158,203),('+X',544,298),('+Y',429,412),('Верхний торец',150,191),('Нижний торец',440,423)]:
        trace(txt,x,y)
    for fn,xy,l,el,end in ((T,(-3,2),'К1',(115,282),(96,282)),(Uv,(4,2),'К2',(469,322),(493,322))):
        x,y=fn(xy)
        need(exact((x-2,y),(x+2,y),.30) and exact((x,y-2),(x,y+2),.30),'actual separate track centre cross')
        need(exact((x,y),el,.30) and exact(el,end,.30),'actual centre address leader');trace(l,(el[0]+end[0])/2,el[1]-3)
    th=-math.pi/4;pt=T((8*math.cos(th),8*math.sin(th)));el=(185,359);end=(210,359);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
    need(exact(pt,el,.30) and exact(el,end,.30),'actual independent bore diameter leader');arr(pt,vv);trace('⌀16',197.5,356)
    rows=[('Параметр','К1 верхний','К2 нижний'),('Координата X центра, мм','-3','4'),('Координата Y центра, мм','2','-2'),('Профиль','4 дуги, 90°','2 эллипса'),('Малые радиусы, мм (внутр./наруж.)','10 / 14','—'),('Большие радиусы, мм (внутр./наруж.)','34 / 38','—'),('Большие полуоси, мм (внутр./наруж.)','—','28 / 35'),('Малые полуоси, мм (внутр./наруж.)','—','16 / 25'),('Угол большой оси к +X','—','30°'),('Глубина дорожки, мм','6','7')]
    for x in (560,700,758,815):need(exact((x,246),(x,346),.30),'table columns')
    for i in range(11):need(exact((560,246+i*10),(815,246+i*10),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,[630,729,786.5][j],251+10*i)
    rr=[('Угол луча от большой оси','Ширина*, мм')]+[(f'{phi}°',f'{rad(35,25,phi)-rad(28,16,phi):.3f}'.replace('.',',')) for phi in (0,30,60,90)]
    for x in (560,710,815):need(exact((x,365),(x,415),.30),'station table columns')
    for i in range(6):need(exact((560,365+i*10),(815,365+i*10),.30),'station table rows')
    for i,row in enumerate(rr):
        for j,tx in enumerate(row):trace(tx,[635,762.5][j],370+10*i)
    for tx in ('1. * Размеры для справок.','2. К1: центры малых дуг (±c,0); больших (0,±c),','    c=12, умноженное на корень из 2, мм.','3. К2: угол отсчитывается от +X к +Y.','4. Осевой промежуток между донными','    плоскостями дорожек* 11 мм.','5. Материал, допуски, шероховатость,','    кинематика и нагрузки не заданы.','6. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-40,-36,10,14),density(A,14,18,10,15),density(A,32,36,19,23),density(B,-38,-34,10,14),density(B,11,15,10,14),density(B,30,34,8,12)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,-5,5,8,15),density(A,xi+.4,xo-.4,19,22),density(B,yi+.5,yo-.5,1,5),density(B,-3,3,8,15)]
    need(all(x<.012 for x in void),('true separate groove/bore void not hatched',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':6,'actual_extension_checks':len(ext),'section_arrows':4,'lower_view_arrow':1,'full_cuts':2,'actual_track_centre_leads':2,'actual_bore_diameter_leader':1,'table_cells':40,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0306.step';pdf=ROOT/'SPURV-0306.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('thickness','outer_dia','bore_missing','bore_radius','bore_shift','top_shift_x','top_shift_y','top_depth','top_width','top_radius','top_large_radius','top_circle','top_ellipse','bottom_shift_x','bottom_shift_y','bottom_depth','bottom_outer_axes','bottom_inner_axes','bottom_rotate','bottom_equal_width','top_missing','bottom_missing','swap_faces','web_breach'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_dia','wrong_bore','wrong_cut','reverse_B','wrong_top_width','wrong_bottom_width','wrong_depth','swap_table','false_curve','wrong_station','false_function','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
