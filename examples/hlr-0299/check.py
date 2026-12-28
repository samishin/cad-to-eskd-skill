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
def dist(x,y,cx,cy,L):
    return math.hypot(max(abs(x-cx)-L/2,0),y-cy)
def ismat(x,y,z):
    if not -65<x<65 or not -40<y<40 or z<=0:return False
    circles=[(dist(x,y,-32,-17,0),8,3,14),(dist(x,y,28,14,20),6,4,16)]
    if z<2:
        for r,R,ri,h in circles:
            ro=ri+2;rc=R+ro
            if r<rc-math.sqrt(ro**2-(z-ro)**2):return False
        return True
    for r,R,ri,h in circles:
        ro=ri+2;rc=R+ro
        if not z<h:continue
        if z<ro:
            a=rc-math.sqrt(ro**2-(z-ro)**2);b=rc-math.sqrt(ri**2-(z-ro)**2)
        else:a,b=R,R+2
        if a<r<b:return True
    return False
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val()
    need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==28,'one actual valid body, 28 analytical faces')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':12,'CYLINDER':10,'TORUS':6},('analytic topology',types))
    def collar_volume(R,ri,L,h):
        ro=ri+2;rc=R+ro;area=math.pi*(ro**2-ri**2)/4;moment=rc*area-(ro**3-ri**3)/3
        return 2*math.pi*moment+2*L*area+(math.pi*((R+2)**2-R**2)+4*L)*(h-ro)
    vol=130*80*2-2*(math.pi*13**2+math.pi*12**2+2*12*20)+collar_volume(8,3,0,14)+collar_volume(6,4,20,16)
    need(abs(vol-s.Volume())<1e-5,'independent toroidal/cylindrical/plate volume')
    tor=[];cyl=[];tf=[];cf=[];planes=[]
    for f in s.Faces():
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if f.geomType()=='TORUS':
            a=BRepAdaptor_Surface(f.wrapped);c=a.Torus();p=c.Location();v=c.Axis().Direction()
            need(abs(v.Z())>.999999,'actual toroidal revolution axis along Z')
            rec=(c.MajorRadius(),c.MinorRadius(),p.X(),p.Y(),p.Z(),math.degrees(a.LastUParameter()-a.FirstUParameter()),math.degrees(a.LastVParameter()-a.FirstVParameter()))
            tor.append(rec);tf.append((rec,f))
        elif f.geomType()=='CYLINDER':
            a=BRepAdaptor_Surface(f.wrapped);c=a.Cylinder();p=c.Axis().Location();v=c.Axis().Direction()
            if abs(v.Z())>.999999:rec=('V',c.Radius(),p.X(),p.Y(),bb.zmin,bb.zmax,math.degrees(a.LastUParameter()-a.FirstUParameter()))
            elif abs(v.X())>.999999:rec=('H',c.Radius(),p.Y(),p.Z(),bb.xmin,bb.xmax,math.degrees(a.LastUParameter()-a.FirstUParameter()))
            else:raise AssertionError('actual unexpected cylinder axis')
            cyl.append(rec);cf.append((rec,f))
        elif abs(n.y)>.999 and abs(q.x-28)<1e-6 and 6<q.z<16:
            planes.append((q.y,bb.xmin,bb.xmax,bb.zmin,bb.zmax))
    target=[(13,m,-32,-17,5,360,90) for m in (3,5)]+[(12,m,x,14,6,180,90) for x in (18,38) for m in (4,6)]
    need(len(tor)==6 and all(any(eq(a,b) for a in tor) for b in target),'all distinct analytic toroidal transitions and angular extents')
    target=[('V',r,-32,-17,5,14,360) for r in (8,10)]+[('V',r,x,14,6,16,180) for r in (6,8) for x in (18,38)]+[('H',r,y,6,18,38,90) for r in (4,6) for y in (2,26)]
    need(len(cyl)==10 and all(any(a[0]==b[0] and eq(a[1:],b[1:]) for a in cyl) for b in target),'all true vertical/straight cylindrical surfaces and axial addresses')
    need(len(planes)==4 and all(any(eq(a,b) for a in planes) for b in [(y,18,38,6,16) for y in (6,8,20,22)]),'actual straight vertical face pairs')
    surfpoints=0;err=0.
    def surf(f,q):
        nonlocal surfpoints,err
        delta=f.distance(cq.Vertex.makeVertex(*q));need(delta<1e-6,('actual normal surface station',q,delta));err=max(err,delta);surfpoints+=1
    for (R,r,cx,cy,zc,ua,va),f in tf:
        phis=(0,60,120,180,240,300) if ua>300 else (110,145,180,215,250) if cx<28 else (-70,-35,0,35,70)
        for phi in phis:
            p=math.radians(phi)
            for theta in (-91,-115,-135,-155,-179):
                t=math.radians(theta);rr=R+r*math.cos(t);surf(f,(cx+rr*math.cos(p),cy+rr*math.sin(p),zc+r*math.sin(t)))
    for rec,f in cf:
        if rec[0]=='V':
            _,r,cx,cy,z0,z1,ua=rec
            phis=(0,60,120,180,240,300) if ua>300 else (110,145,180,215,250) if cx<28 else (-70,-35,0,35,70)
            for phi in phis:
                p=math.radians(phi)
                for z in (z0+.1,(z0+z1)/2,z1-.1):surf(f,(cx+r*math.cos(p),cy+r*math.sin(p),z))
        else:
            _,r,y,zc,x0,x1,ua=rec
            d=1 if y>14 else -1
            for x in (18.2,28,37.8):
                for theta in (-91,-115,-135,-155,-179):
                    t=math.radians(theta);surf(f,(x,y+d*r*math.cos(t),zc+r*math.sin(t)))
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for cx,cy,R,ri,L,h in ((-32,-17,8,3,0,14),(28,14,6,4,20,16)):
        ro=ri+2;rc=R+ro
        for z in (.1,1,1.9,2.1,3,4.9,5.1,5.9,6.1,h-.1,h+.1):
            if z<ro:
                a=rc-math.sqrt(ro**2-(z-ro)**2);b=rc-math.sqrt(ri**2-(z-ro)**2) if z>2 else rc
            else:a,b=R,R+2
            for i in range(24):
                th=math.radians(15*i+2);x0=cx+(L/2 if math.cos(th)>0 else -L/2)
                for r in (a-.06,a+.06,(a+b)/2,b-.06,b+.06):
                    probe((x0+r*math.cos(th),cy+r*math.sin(th),z))
            if L:
                for x in (cx-L/2+.1,cx,cx+L/2-.1):
                    for d in (-1,1):
                        for r in (a-.06,a+.06,(a+b)/2,b-.06,b+.06):probe((x,cy+d*r,z))
        for z in (.1,2.1,5,10,h-.1,h+.1):probe((cx,cy,z))
    for x in (-12,0,3):
        for y in (-10,0,10):
            for z in (.1,1,1.9,2.1):probe((x,y,z))
    need(sha(path)==before,'unchanged source')
    return s,{'faces':28,'toroidal_addresses':tor,'cylinder_addresses':cyl,'straight_wall_planes':planes,'normal_thickness_mm':2,'true_normal_surface_points':surfpoints,'max_surface_error_mm':err,'material_void_probes':count,'independent_volume_mm3':vol,'actual_volume_mm3':s.Volume()}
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
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0299',name='Панель с воротниками',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0299');verify_aux(p,302)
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
    F=lambda q:(180+2*q[0],165-2*q[1]);T=lambda q:(180+2*q[0],300-2*q[1]);A=lambda q:(460+2*q[0],110-2*q[1]);B=lambda q:(460+2*q[0],240-2*q[1]);C=lambda q:(705+2*q[0],240-2*q[1]);D=lambda q:(460+5*(q[0]+19),420-5*q[1]);E=lambda q:(705+5*(q[0]-26),420-5*q[1]);counts=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[2:]]==[2,2,2],'actual two disconnected full-cut islands at each station')
    for fn,g in zip((F,T,A,B,C),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((43,334),(0,-1)),((317,334),(0,-1)),((43,272),(0,-1)),((317,272),(0,-1)),((236,123),(-1,0)),((236,177),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((50,405),(310,405)),((28,220),(28,380)),((50,420),(116,420)),((75,334),(75,380)),((50,300),(236,300)),((300,272),(300,380)),((204,242),(268,242)),((721,195),(745,195)),((606,82),(606,110)),((606,208),(606,240)),((492,410),(492,420))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((50,380),(50,407)),((310,380),(310,407)),((50,220),(26,220)),((50,380),(26,380)),((50,380),(50,422)),((116,334),(116,422)),((116,334),(73,334)),((50,380),(77,380)),((50,300),(50,302)),((236,272),(236,302)),((236,272),(302,272)),((310,380),(298,380)),((204,272),(204,240)),((268,272),(268,240)),((721,208),(721,193)),((745,208),(745,193)),((412,82),(608,82)),((590,110),(608,110)),((548,208),(608,208)),((590,240),(608,240)),((480,410),(494,410)),((480,420),(494,420))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('130',180,401),('80',24,300),('33',83,416),('23',71,357),('93',143,296),('54',296,326),('32',236,238),('12',733,191),('14',602,96),('16',602,224),('2',488,415),('А-А',460,55),('Б-Б',460,185),('В-В',705,185),('Г',460,345),('Д',705,345),('(5:1)',479,345),('(5:1)',724,345),('А',43,349),('А',317,349),('Б',43,292),('Б',317,292),('В',254,120),('В',254,174)]:
        trace(txt,x,y)
    th=math.pi/4;pt=T((-32+8*math.cos(th),-17+8*math.sin(th)));el=(150,318);end=(178,318);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
    need(exact(pt,el,.30) and exact(el,end,.30),'actual circular bore diameter leader');arr(pt,vv);trace('⌀16',164,315)
    for center,radius,pt,el,end,lab,ty in [((422,100),16,(422,84),(441,72),(466,72),'Г',67),((757,228),18,(757,210),(778,198),(802,198),'Д',191)]:
        cx,cy=center
        need(any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(x/U for x in dr['rect']),(cx-radius,cy-radius,cx+radius,cy+radius),.03) for dr in p.get_drawings()),'exact detail marker circle')
        need(exact(pt,el,.30) and exact(el,end,.30),'detail marker leader');trace(lab,(el[0]+end[0])/2,ty)
    details=[]
    for fn,g,box,cx,cz,ri,ro,pt,el,end,lab in [(D,gs[2],(-25,-.3,-15,10),-19,5,3,5,D((-19+3*math.cos(-3*math.pi/4),5+3*math.sin(-3*math.pi/4))),(468,372),(497,372),'R3'),(E,gs[4],(19,-.3,30,11),26,6,4,6,E((26+4*math.cos(-3*math.pi/4),6+4*math.sin(-3*math.pi/4))),(713,372),(742,372),'R4')]:
        n=0;arcs=0
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                cr=clipseg(a,b,box)
                if cr:
                    need(exact(fn(cr[0]),fn(cr[1]),.6),'authentic local transition contour');n+=1
                    if any(all(abs(math.hypot(q[0]-cx,q[1]-cz)-r)<1e-6 for q in cr) for r in (ri,ro)):arcs+=1
        need(arcs>40,'true actual circular arc segments')
        m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
        need(exact(pt,el,.30) and exact(el,end,.30),'actual bend radius leader');arr(pt,vv);trace(lab,(el[0]+end[0])/2,el[1]-3)
        x0,z0,x1,z1=box
        for q0,q1,vertical in [((x1,0),(x1,2),True),(((-24 if x0<0 else 20),z1),((-22 if x0<0 else 22),z1),False)]:
            def br(i):
                t=i/16;px,py=fn((q0[0]+t*(q1[0]-q0[0]),q0[1]+t*(q1[1]-q0[1])));v=.45*math.sin(2*math.pi*t)
                return (px+v,py) if vertical else (px,py+v)
            need(exact(br(0),br(1),.30) and exact(br(15),br(16),.30),'thin actual detail break at wall or plate')
        details.append({'segment_count':n,'authentic_arc_segments':arcs})
    for tx in ('1. Продолговатое отверстие: две полуокружности','    R6; прямой участок 20 мм.','2. Воротники открыты и раздельны.','3. Материал, допуски, шероховатость,','    технология, развертка и нагрузки не заданы.','4. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-55,-48,.3,1.7),density(A,-41.7,-40.3,8,11),density(A,-23.7,-22.3,7,10),density(B,11,11.8,8,11),density(B,44.3,45.7,8,11),density(C,6.3,7.7,9,12),density(C,20.3,21.7,8,12),density(D,-23.7,-22.3,7,9),density(E,20.3,21.7,7,9)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,-35,-29,3,10),density(B,20,35,3,10),density(C,12,16,8,10),density(D,-21.5,-20.5,6.5,9),density(E,22.5,23.5,7,9)]
    need(all(x<.012 for x in void),('true open through void not hatched',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':11,'actual_extension_checks':len(ext),'section_arrows':6,'full_cuts':3,'details':details,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0299.step';pdf=ROOT/'SPURV-0299.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('thickness','circle_x','circle_y','stadium_x','stadium_y','stadium_rotate','circle_radius','circle_bend','circle_height','stadium_radius','stadium_bend','stadium_height','stadium_straight','circle_closed','stadium_closed','circle_missing','stadium_missing','bridge'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_circle_x','wrong_circle_y','wrong_stadium_x','wrong_stadium_y','wrong_stadium_length','wrong_circle_dia','wrong_cut','reverse_C','wrong_height','wrong_radius','wrong_thickness','false_closed','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
