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
G=((34,45,12,18.5,.18,8,24),(17,27,14,17.5,-.28,6,30))
def ismat(x,y,z):
    r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))
    if not 10<r<48 or z<=0:return False
    if z<8 or (r<28 and z<14) or (r>33 and z<12):return True
    for ri,ro,land,h,k,n,w in G:
        d=((t+180/n)%(360/n))-180/n
        if ri<r<ro and abs(d)<w/2 and z<h+k*r*math.sin(math.radians(d)):return True
    return False
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==78,'one solid 78 BRep faces')
    v=math.pi*((48**2-10**2)*8+(48**2-33**2)*4+(28**2-10**2)*6)
    for ri,ro,land,h,k,n,w in G:v+=math.pi*(ro**2-ri**2)*(h-land)*n*w/360
    need(abs(v-s.Volume())<1e-5,'independent analytical volume')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':46,'CYLINDER':32},('real analytic types',types))
    slopes=[];radials=[];cyls=[]
    for f in s.Faces():
        q=f.Center();n=f.normalAt()
        if f.geomType()=='PLANE' and abs(n.z)<1e-7:
            need(abs(n.x*q.x+n.y*q.y)<1e-6,'radial flank through origin')
            radials.append((math.hypot(q.x,q.y),math.degrees(math.atan2(q.y,q.x))%360))
        if f.geomType()=='PLANE' and .01<abs(n.z)<.999:
            rad=math.hypot(q.x,q.y);th=math.degrees(math.atan2(q.y,q.x))%360
            group=G[0] if rad>30 else G[1];ri,ro,land,h,k,N,w=group
            i=round(th/(360/N))%N;a=math.radians(i*360/N)
            need(abs(((th-i*360/N+180)%360)-180)<1e-6 and abs(q.z-h)<1e-6,'true addressed planar slope centre')
            need(abs(n.x/n.z-k*math.sin(a))<1e-7 and abs(n.y/n.z+k*math.cos(a))<1e-7,'true signed rotated slope normal')
            slopes.append((N,i,float(math.degrees(math.atan(math.hypot(n.x/n.z,n.y/n.z))))))
        if f.geomType()=='CYLINDER':
            c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();need(abs(p.X())<1e-7 and abs(p.Y())<1e-7,'concentric cylindrical wall')
            cyls.append(c.Radius())
    need(len(radials)==28 and len(slopes)==14 and len(set((a,b) for a,b,c in slopes))==14,'all 14 signed slope addresses')
    for ri,ro,land,h,k,N,w in G:
        actual=[a for r,a in radials if (r>30)==(ri>30)]
        target=[(i*360/N+d)%360 for i in range(N) for d in (-w/2,w/2)]
        need(len(actual)==2*N and all(any(abs(((a-b+180)%360)-180)<1e-6 for a in actual) for b in target),'all independent flank angular addresses')
    need(Counter(round(r,5) for r in cyls)=={10:1,48:1,28:1,33:1,34:8,45:8,17:6,27:6},'distinct ring and groove cylindrical radii')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for ri,ro,land,h,k,N,w in G:
        for i in range(N):
            for d in (-180/N+.5,-w/2-.2,-w/2+.2,0,w/2-.2,w/2+.2,180/N-.5):
                th=math.radians(i*360/N+d)
                for r in (ri-.15,ri+.15,(ri+ro)/2,ro-.15,ro+.15):
                    for z in (land+.1,h+k*r*math.sin(math.radians(d))-.05,h+k*r*math.sin(math.radians(d))+.05):
                        probe((r*math.cos(th),r*math.sin(th),z))
    for i in range(24):
        th=math.radians(i*15+1)
        for r in (9,10.2,27.8,28.2,30,32.8,33.2,47.8,48.2):
            for z in (4,8.2,11.8,12.2,13.8,14.2):probe((r*math.cos(th),r*math.sin(th),z))
    need(sha(path)==before,'unchanged STEP')
    return s,{'faces':78,'planar_slopes':slopes,'radial_flanks':len(radials),'analytic_cylinders':dict(Counter(round(r,5) for r in cyls)),'material_void_probes':count,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume()}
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
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0285',name='Диск профильный',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0285');verify_aux(p,302)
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
    F=lambda q:(155+2*q[0],100-2*q[1]);T=lambda q:(155+2*q[0],260-2*q[1]);A=lambda q:(435+2*q[0],100-2*q[1]);B=lambda q:(435+2*q[0],230-2*q[1]);C=lambda q:(690+2*q[0],230-2*q[1]);D=lambda q:(460+5*q[0],395-5*q[1]);E=lambda q:(690+5*q[0],395-5*q[1]);counts=[]
    for fn,g in zip((F,T,A,B,C),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((51,260),(0,-1)),((259,260),(0,-1)),((235,151),(-1,0)),((235,369),(-1,0)),((199,151),(-1,0)),((199,369),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((59,123),(251,123)),((415,125),(455,125)),((325,84),(325,100)),((545,76),(545,100)),((558,72),(558,100)),((379,141),(491,141)),((369,153),(501,153))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((59,100),(59,125)),((251,100),(251,125)),((415,100),(415,127)),((455,100),(455,127)),((369,84),(323,84)),((339,100),(323,100)),((531,76),(547,76)),((531,100),(547,100)),((491,72),(560,72)),((531,100),(560,100)),((379,84),(379,143)),((491,84),(491,143)),((369,84),(369,155)),((501,84),(501,155))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('⌀96',155,119),('⌀20',435,121),('8',321,92),('12',541,88),('14',554,86),('⌀56',435,137),('⌀66',435,149),('А-А',435,37),('Б-Б',435,161),('В-В',690,161),('Г',460,279),('Д',690,279),('(5:1)',479,279),('(5:1)',709,279)]:
        trace(txt,x,y)
    for center,radius,pt,el,end,lab,ty in [((435,193),23,(458,193),(482,174),(505,174),'Г',169),((690,195),17,(707,195),(733,174),(756,174),'Д',167)]:
        cx,cy=center
        need(any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(x/U for x in dr['rect']),(cx-radius,cy-radius,cx+radius,cy+radius),.03) for dr in p.get_drawings()),'actual thin detail marker circle')
        need(exact(pt,el,.30) and exact(el,end,.30),'detail marker leader')
        trace(lab,(el[0]+end[0])/2,ty)
    # Each true central section slope verified from exact BRep; physical selected segment and two enlarged witnesses.
    details=[]
    for g,fn,box,k,h,half,label,el,end in [(gs[3],D,(-11,11,11,22),.18,18.5,40*math.tan(math.radians(12)),'К1',(500,287),(530,287)),(gs[4],E,(-8,13,8,21),-.28,17.5,22*math.tan(math.radians(15)),'К2',(730,286),(760,286))]:
        q=(-half,h-k*half);r=(half,h+k*half)
        need(any(len(row)==2 and ((eq(row[0],q) and eq(row[1],r)) or (eq(row[1],q) and eq(row[0],r))) for row in g['section']),'actual true signed slope segment')
        need(exact(fn(q),fn(r),.6),'printed exact slope')
        actual=0
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                z=clipseg(a,b,box)
                if z:need(exact(fn(z[0]),fn(z[1]),.6),'authentic local detail contour');actual+=1
        need(actual>=3,'real detailed segments')
        pt=fn((0,h));need(exact(pt,el,.30) and exact(el,end,.30),'slope address physical leader')
        trace(label,(el[0]+end[0])/2,el[1]-3)
        # actual thin local break line first and last segment witnesses
        x0,z0,x1,z1=box
        def br(i):
            x=x0+(x1-x0)*i/40;px,py=fn((x,z0));return px,py+.7*math.sin(4*math.pi*i/40)
        need(exact(br(0),br(1),.30) and exact(br(39),br(40),.30),'thin local break line')
        details.append({'segment_count':actual,'angle_deg':math.degrees(math.atan(abs(k))),'signed_slope':k})
    rows=[('Параметр','К1 (наружный)','К2 (внутренний)'),('Число выступов','8','6'),('Угловой шаг','45°','60°'),('Угловая ширина','24°','30°'),('Диаметры границ пояса, мм','68 / 90','34 / 54'),('Высота опорной поверхности, мм','12','14'),('Высота в середине склона, мм','18,5','17,5'),('Наклон к плоскости основания*','10,204°','15,642°'),('Направление в разрезе','Возрастание','Убывание')]
    for x in (300,490,560,630):need(exact((x,376),(x,466),.30),'table columns')
    for i in range(10):need(exact((300,376+i*10),(630,376+i*10),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,[395,525,595][j],381+10*i)
    for tx in ('1. Авторский профиль, не нормативное зацепление.','2. Склоны К1, К2 — плоские.','3. * Углы для справок.','4. Материал, допуски, шероховатость,','    технология и рабочие свойства не заданы.','5. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,35,39,2,6),density(A,19,23,10,12),density(B,-5,-2,14,16),density(C,-2,2,14.5,16),density(D,-5,-2,14,16),density(E,-2,2,14.5,16)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,3,6,2,6),density(A,29,31,9,10)]
    need(all(x<.012 for x in void),('true void not hatched',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':7,'actual_extension_checks':len(ext),'section_arrows':6,'detail_slopes':details,'table_cells':27,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0285.step';pdf=ROOT/'SPURV-0285.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('groove_outer','groove_inner','outer_radius','outer_slope','outer_height','outer_count','outer_span','inner_radius','inner_slope','inner_height','inner_count','inner_span','inner_phase','missing_outer','single_width_swap','one_shift'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_dia','wrong_cut','wrong_pitch','swap_slopes','wrong_count','wrong_scope','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
