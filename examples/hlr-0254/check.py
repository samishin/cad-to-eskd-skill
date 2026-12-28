"""Independent material classification, analytic face/address and actual vector/raster proof."""
from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
P=[(14,40),(35,40),(22,54)]
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def tri(x,y):
    side=[(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a,b in zip(P,P[1:]+P[:1])]
    return min(side)>0
def material(x,y,z):
    return 0<x<90 and 0<y<60 and 0<z<(48 if x<52 else 30) and not (0<x<42 and ((y-22)/9)**2+((z-30)/6)**2<1) and not (13<z<48 and tri(x,y))
def check_model(path):
    s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==14,'single solid, 14 faces')
    v=90*60*30+52*60*18-math.pi*9*6*42-21*14/2*35
    need(abs(v-s.Volume())<.002,'analytic volume')
    ff=[f for f in s.Faces() if f.geomType()=='EXTRUSION'];need(len(ff)==1 and all(f.geomType() in ('PLANE','EXTRUSION') for f in s.Faces()),'true extrusion and planes')
    surf=BRepAdaptor_Surface(ff[0].wrapped);need(surf.Direction().IsParallel(__import__('OCP.gp',fromlist=['gp_Dir']).gp_Dir(1,0,0),1e-8),'extrusion +X')
    el=surf.BasisCurve().Ellipse();c=el.Location()
    need(abs(el.MajorRadius()-9)<1e-7 and abs(el.MinorRadius()-6)<1e-7 and abs(c.Y()-22)<1e-7 and abs(c.Z()-30)<1e-7,'exact analytic elliptic support')
    ee=[e for e in ff[0].Edges() if e.geomType()!='LINE'];need(len(ee)==2,'two actual closed elliptic boundaries')
    xss=[]
    for e in ee:
        pp=[e.positionAt(i/48) for i in range(49)];xx=pp[0].x;xss.append(xx)
        for q in pp:need(abs(q.x-xx)<1e-6 and abs(((q.y-22)/9)**2+((q.z-30)/6)**2-1)<.001,'actual edge lies on ellipse')
    need(eq(sorted(xss),[0,42]),'depth and start')
    vv=[p.Center().toTuple() for p in s.Vertices()]
    for x,y in P:
        for z in (13,48):need(any(eq((x,y,z),q) for q in vv),('triangle vertex',x,y,z))
    samples=[]
    for x in (.1,20.,41.9,42.1,51.9,52.1,89.9):
        for y in (.1,12.9,13.1,21.9,30.9,31.1,39.9,40.1,45.1,54.1,59.9):
            for z in (.1,12.9,13.1,23.9,24.1,29.9,30.1,35.9,36.1,47.9):samples.append((x,y,z))
    for k in range(24):
        t=2*math.pi*(k+.3)/24
        for sign in (-1,1):
            for x in (0.1,21.,41.9,42.1):samples.append((x,22+(9+sign*.08)*math.cos(t),30+(6+sign*.08)*math.sin(t)))
    for a,b in zip(P,P[1:]+P[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy)
        for t in (.15,.45,.75):
            for u in (-.08,.08):
                for z in (12.9,13.1,47.9):samples.append((a[0]+t*dx-u*dy/m,a[1]+t*dy+u*dx/m,z))
    for q in samples:need(s.isInside(V(*q),1e-6)==material(*q),('material witness',q))
    return s,{'faces':14,'exact_elliptic_extrusion':True,'independent_triangle_vertices':6,'analytic_volume_mm3':v,'volume_mm3':s.Volume(),'material_void_probes':len(samples)}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0254',name='Корпус Г-образный',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0254');verify_aux(p,302)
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
    def black(q):
        x,y=q;box=fitz.Rect(*[v*U for v in (x-.24,y-.24,x+.24,y+.24)]);z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return min(z.samples)<130
    F=lambda q:(230+2*q[0],150-2*q[1]);T=lambda q:(230+2*q[0],320-2*q[1]);D=lambda q:(550+2*q[0],150-2*q[1]);A=lambda q:(620+2*q[0],150-2*q[1]);B=lambda q:(620+2*q[0],335-2*q[1]);counts=[]
    for fn,g in zip((F,T,D,A,B),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),d in [((222,276),(0,-1)),((418,276),(0,-1)),((280,192),(-1,0)),((280,328),(-1,0))]:
        dx,dy=d;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),d,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((230,171),(410,171)),((230,35),(334,35)),((215,54),(215,150)),((420,90),(420,150)),((207,200),(207,320)),((488,35),(524,35)),((566,78),(566,102)),((506,190),(550,190)),((606,90),(606,150)),((620,179),(704,179)),((755,239),(755,309))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((230,150),(230,173)),((410,150),(410,173)),((488,90),(488,33)),((524,90),(524,33)),((506,78),(568,78)),((506,102),(568,102)),((506,90),(506,192)),((550,150),(550,192)),((620,90),(604,90)),((620,150),(604,150)),((620,102),(620,181)),((704,102),(704,181)),((721.5384615385,239),(757,239)),((721.5384615385,309),(757,309))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('90',320,167),('52',282,31),('48',211,102),('30',416,120),('60',203,260),('18',506,31),('12',562,90),('22',528,186),('30',602,120),('42',662,175),('35',751,274),('А-А',710,14),('Б-Б',680,214)]:
        trace(txt,x,y)
    for q,r in [((230,320),(230,370)),((230,370),(265,370)),((230,320),(180,320)),((180,320),(180,285))]:need(exact(q,r,.30),'coordinate origin witness')
    arr((265,370),(1,0));arr((180,285),(0,-1));trace('0',225,324)
    for q,bend,end,label in [(P[0],(251,241),(240,241),'В1'),(P[1],(318,235),(334,235),'В2'),(P[2],(278,198),(302,198),'В3')]:
        u=T(q);need(exact(u,bend,.30) and exact(bend,end,.30),'vertex leader');m=math.dist(u,bend);arr(u,((u[0]-bend[0])/m,(u[1]-bend[1])/m));trace(label,(bend[0]+end[0])/2,bend[1]-3)
    for i,row in enumerate([('Верш.','X, мм','Y, мм'),('В1','14','40'),('В2','35','40'),('В3','22','54')]):
        for j,t in enumerate(row):trace(t,265+40*j,425.5+9*i)
    for v in ('1. Координаты X, Y от кромок основания (вид сверху).','    Z от нижнего торца основания.','2. Полости глухие, между собой не сообщаются.','3. Материал, шероховатость и предельные','    отклонения не заданы. Не для производства.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==v for r in trs),('TT identity',v))
    for fn,axis,coord in [(A,1,22),(B,0,25)]:
        m=v=0
        for u in (3.3,9.3,18.3,25.3,35.3,40.3,45.3,49.3,55.3):
            for z in (3.3,10.3,18.3,26.3,30.3,33.3,38.3,43.3):
                x,y=fn((u,z));yy=4*round((x+y)/4)-x;zz=z+(y-yy)/2
                q=(u,coord,zz) if axis==1 else (coord,u,zz)
                if material(*q):need(black((x,yy)),('material hatch',q));m+=1
                elif (axis==1 and 5<u<35 and 25<zz<35) or (axis==0 and 41<u<49 and 15<zz<45):
                    need(not black((x,yy)),('void hatch stop',q));v+=1
        need(m>15 and v>0,('hatch witnesses',m,v))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':11,'actual_extension_checks':len(ext),'table_cells':12,'section_arrows':4}
def main():
    step=ROOT/'SPURV-0254.step';pdf=ROOT/'SPURV-0254.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('length','height','step','right_height','ellipse_shift','ellipse_width','ellipse_height','ellipse_depth','ellipse_missing','equal_area_triangle','triangle_shift','triangle_depth','triangle_missing'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_location','wrong_ellipse_height','wrong_ellipse_depth','wrong_triangle_depth','wrong_cut','missing_cut_mark','swap_vertex','wrong_table','wrong_note','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
