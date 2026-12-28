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
def ismat(x,y,z):
    if not 0<x<100:return False
    if -30<y<30 and 0<z<2 and not (40<x<58 and y>24):return True
    for yc,zc,ri,ro,ang,direction in ((-30,6,4,6,240,-1),(30,8,6,8,230,1)):
        if yc>0 and 40<x<58:continue
        rr=math.hypot(y-yc,z-zc)
        th=math.degrees(math.atan2(z-zc,y-yc))
        d=((th+90)*direction)%360
        if ri<rr<ro and 0<d<ang:return True
    return False
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val()
    need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==16,'one true body, 16 faces')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':10,'CYLINDER':6},('analytic topology',types))
    want=100*60*2-18*6*2+100*.5*(6**2-4**2)*math.radians(240)+82*.5*(8**2-6**2)*math.radians(230)
    need(abs(want-s.Volume())<1e-5,'independent constant-thickness sector volumes')
    cyls=[];cfaces=[];term=[];top=None
    for f in s.Faces():
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            a=BRepAdaptor_Surface(f.wrapped);c=a.Cylinder();p=c.Axis().Location();v=c.Axis().Direction()
            need(abs(v.X())>.999999,'actual roll axis along panel length')
            record=(c.Radius(),p.Y(),p.Z(),bb.xmin,bb.xmax,math.degrees(a.LastUParameter()-a.FirstUParameter()))
            cyls.append(record);cfaces.append((record,f))
        elif abs(n.z-1)<1e-6 and abs(q.z-2)<1e-6:
            need(abs(f.Area()-(100*60-18*6))<1e-5,'true flat top with actual notch area');top=f
        elif abs(n.x)<1e-6 and abs(n.y)>.1 and abs(n.z)>.1:
            term.append(f)
    target=[(4,-30,6,0,100,240),(6,-30,6,0,100,240),(6,30,8,0,40,230),(8,30,8,0,40,230),(6,30,8,58,100,230),(8,30,8,58,100,230)]
    need(len(cyls)==6 and all(any(eq(a,b) for a in cyls) for b in target),'all distinct analytic rolling surfaces, axial interruptions and actual angle spans')
    need(top is not None and len(term)==3,'three physical open return end faces')
    gaps=[]
    for f in term:
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if q.y<0:
            yc,zc,ri,theta,expected=-30,6,4,-330,6.
        else:
            yc,zc,ri,theta,expected=30,8,6,140,8+6*math.sin(math.radians(140))-2
        th=math.radians(theta);rr=ri+1
        need(eq((q.y,q.z),(yc+rr*math.cos(th),zc+rr*math.sin(th))),('actual end face address',q.toTuple()))
        d=f.distance(top);need(abs(d-expected)<1e-6 and d>0,'actual minimum end-face clearance to flat panel')
        need(abs(f.Area()-(bb.xmax-bb.xmin)*2)<1e-5,'actual end face normal gauge')
        gaps.append({'end_face_x':[bb.xmin,bb.xmax],'center':q.toTuple(),'actual_clearance_mm':d,'normal_gauge_mm':2,'scope':'selected actual terminal face versus panel plane, not global functional gap'})
    # Independently address actual normal boundary surfaces at true angular/axial stations.
    surfpoints=0;err=0.
    for (r,yc,zc,x0,x1,angle),f in cfaces:
        direction=-1 if yc<0 else 1
        for x in (x0+.2,(x0+x1)/2,x1-.2):
            for d in (1,angle*.25,angle*.5,angle*.75,angle-1):
                th=math.radians(-90+direction*d);q=(x,yc+r*math.cos(th),zc+r*math.sin(th));delta=f.distance(cq.Vertex.makeVertex(*q));need(delta<1e-6,'true normal surface station');err=max(err,delta);surfpoints+=1
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for x in (.1,20,39.9,40.1,50,57.9,58.1,80,99.9):
        for y in (-29,-10,0,23.9,24.1,29.9):
            for z in (-.1,.1,1,1.9,2.1):probe((x,y,z))
        for yc,zc,ri,ro,angle,direction in ((-30,6,4,6,240,-1),(30,8,6,8,230,1)):
            for d in (1,30,60,90,120,150,180,210,angle-1,angle+1,angle+30):
                th=math.radians(-90+direction*d)
                for r in (ri-.05,ri+.05,(ri+ro)/2,ro-.05,ro+.05):
                    probe((x,yc+r*math.cos(th),zc+r*math.sin(th)))
    need(sha(path)==before,'unchanged source')
    return s,{'faces':16,'cylinder_addresses':cyls,'normal_thickness_mm':2,'true_normal_surface_points':surfpoints,'max_surface_error_mm':err,'actual_open_end_gaps':gaps,'material_void_probes':count,'independent_volume_mm3':want,'actual_volume_mm3':s.Volume()}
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
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0297',name='Панель с кромками',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0297');verify_aux(p,302)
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
    F=lambda q:(100+2*q[0],100-2*q[1]);T=lambda q:(100+2*q[0],250-2*q[1]);A=lambda q:(460+2*q[0],110-2*q[1]);B=lambda q:(700+2*q[0],110-2*q[1]);C=lambda q:(460+2*q[0],275-2*q[1]);D=lambda q:(650+5*(q[0]+30),315-5*q[1]);E=lambda q:(750+5*(q[0]-30),440-5*q[1]);counts=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[2:]]==[1,1,1],'three actual connected section loops')
    for fn,g in zip((F,T,A,B,C),gs):
        rows=g['section'] if 'section' in g else g['sharp']+g['silhouette']
        n=0
        for row in rows:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    # No projected rear or false contour in the removed sections.
    for fn,g,window in [(A,gs[2],(380,74,540,112)),(B,gs[3],(620,74,780,112)),(C,gs[4],(380,239,540,277))]:
        real=[]
        for row in g['section']:
            real.extend((fn(a),fn(b)) for a,b in zip(row,row[1:]) if math.dist(a,b)>1e-8)
        x0,y0,x1,y1=window
        for dr in p.get_drawings():
            if abs((dr.get('width') or 0)/U-.6)>.004:continue
            for it in dr['items']:
                if it[0]!='l':continue
                a,b=(tuple(v/U for v in x) for x in it[1:])
                if all(x0<=q[0]<=x1 and y0<=q[1]<=y1 for q in (a,b)):
                    need(any((eq(a,q,.03) and eq(b,r,.03)) or (eq(a,r,.03) and eq(b,q,.03)) for q,r in real),'wrong rear/extra contour in removed section')
    for (x,y),(dx,dy) in [((140,166),(-1,0)),((140,334),(-1,0)),((200,166),(-1,0)),((200,334),(-1,0)),((260,166),(-1,0)),((260,334),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((320,68),(320,100)),((100,350),(300,350)),((100,145),(180,145)),((180,155),(216,155)),((400,300),(520,300)),((640,145),(748,145)),((704,305),(704,315))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((300,68),(322,68)),((300,100),(322,100)),((100,322),(100,352)),((300,322),(300,352)),((100,174),(100,143)),((180,202),(180,143)),((180,202),(180,153)),((216,202),(216,153)),((400,275),(400,302)),((520,275),(520,302)),((640,110),(640,147)),((748,110),(748,147)),((695,305),(706,305)),((695,315),(706,315))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('16*',316,84),('100',200,346),('40',140,141),('18',198,151),('60',460,296),('54',694,141),('2',700,310),('А-А',460,45),('Б-Б',700,45),('В-В',460,212),('Г',650,235),('Д',750,335),('(5:1)',669,235),('(5:1)',769,335),('А',158,163),('А',158,331),('Б',228,163),('Б',218,331),('В',278,163),('В',278,331)]:
        trace(txt,x,y)
    for center,radius,pt,el,end,lab,ty in [((400,98),18,(400,80),(374,60),(350,60),'Г',55),((520,94),22,(520,72),(545,60),(570,60),'Д',53)]:
        cx,cy=center
        need(any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(x/U for x in dr['rect']),(cx-radius,cy-radius,cx+radius,cy+radius),.03) for dr in p.get_drawings()),'exact detail marker circle')
        need(exact(pt,el,.30) and exact(el,end,.30),'detail marker leader')
        trace(lab,(el[0]+end[0])/2,ty)
    detail=[]
    for fn,box,yc,zc,ri,ro,pt,el,end,lab in [(D,(-37,-.5,-21,13),-30,6,4,6,D((-34,6)),(650,285),(670,285),'R4'),(E,(20,-.5,39,17),30,8,6,8,E((36,8)),(750,400),(727,400),'R6')]:
        segments=0;arcsegments=0
        for row in gs[2]['section']:
            for a,b in zip(row,row[1:]):
                cr=clipseg(a,b,box)
                if cr:
                    need(exact(fn(cr[0]),fn(cr[1]),.6),'authentic local curl contour');segments+=1
                    if any(all(abs(math.hypot(q[0]-yc,q[1]-zc)-r)<1e-6 for q in cr) for r in (ri,ro)):arcsegments+=1
        need(segments>200 and arcsegments>200,'actual dense cylindrical arcs')
        m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
        need(exact(pt,el,.30) and exact(el,end,.30),'actual internal radius leader');arr(pt,vv);trace(lab,(el[0]+end[0])/2,el[1]-3)
        yy=box[2] if box[2]<0 else box[0]
        def br(i):
            z=2*i/16;px,py=fn((yy,z));return px+.45*math.sin(2*math.pi*i/16),py
        need(exact(br(0),br(1),.30) and exact(br(15),br(16),.30),'actual thin local break line across flat continuation')
        detail.append({'segments':segments,'true_circular_arc_segments':arcsegments})
    rows=[('Параметр','Кромка Г','Кромка Д'),('Внутренний радиус, мм','4','6'),('Наружный радиус*, мм','6','8'),('Угол дуги цилиндрической части','240°','230°'),('Зазор от торца к плоскости*, мм','6','9,857'),('Кромка','Непрерывная','С вырезом')]
    for x in (80,350,430,510):need(exact((x,430),(x,490),.30),'table columns')
    for i in range(7):need(exact((80,430+i*10),(510,430+i*10),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,[215,390,470][j],435+10*i)
    for tx in ('1. * Размеры для справок.','2. А-А, Б-Б, В-В — вынесенные сечения.','3. Вырез на кромке Д глубиной 6 мм.','4. Материал, допуски, шероховатость,','    технология, развертка и нагрузки не заданы.','5. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-20,-10,.4,1.6),density(B,-20,-10,.4,1.6),density(C,10,20,.4,1.6),density(D,-35.6,-34.4,5.4,6.6),density(E,36.4,37.6,7.4,8.6),density(D,-25,-22,.4,1.6)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,-32,-28,4,6),density(A,28,32,5,7),density(B,27,29,5,7),density(D,-32,-29,4,5),density(E,28,32,5,7)]
    need(all(x<.012 for x in void),('true open mouth/notch void',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':7,'actual_extension_checks':len(ext),'section_arrows':6,'removed_sections':3,'details':detail,'table_cells':18,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0297.step';pdf=ROOT/'SPURV-0297.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('thickness','length','left_radius','right_radius','same_radius','left_angle','right_angle','same_angle','almost_closed','left_missing','right_missing','notch_missing','notch_shift','notch_width','notch_depth','wrong_side'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_notch_position','wrong_notch_width','wrong_notch_depth','wrong_cut','wrong_radius','wrong_thickness','wrong_angle','wrong_gap','wrong_scope','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
