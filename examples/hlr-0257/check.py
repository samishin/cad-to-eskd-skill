from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from OCP.BRepAdaptor import BRepAdaptor_Surface
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
OUT=[(40,0),(40,24),(50,24),(50,29),(38,29),(18,65)]
IN=[(36,0),(36,22),(34,22),(34,29),(16,60),(15,60),(15,65)]
def integ(p):
    return sum(math.pi*(z1-z0)*(a*a+a*b+b*b)/3 for (a,z0),(b,z1) in zip(p,p[1:]))
def rad(p,z):
    for (a,z0),(b,z1) in zip(p,p[1:]):
        if z0<z<z1:return a+(b-a)*(z-z0)/(z1-z0)
    return 0
def material(x,y,z):
    r=math.hypot(x,y)
    return 0<z<65 and rad(IN,z)<r<rad(OUT,z) and not (24<z<29 and any((x-a)**2+(y-b)**2<9 for a,b in [(44,0),(-44,0),(0,44),(0,-44)]))
def check_model(path):
    s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==17,'one valid body 17 faces')
    v=integ(OUT)-integ(IN)-4*math.pi*9*5;need(abs(v-s.Volume())<1e-5,'annular analytic volume')
    con=[f for f in s.Faces() if f.geomType()=='CONE'];need(len(con)==2,'two true cones')
    angles=sorted(abs(BRepAdaptor_Surface(f.wrapped).Cone().SemiAngle()) for f in con);need(eq(angles,sorted([math.atan(20/36),math.atan(18/31)])),'two cone angles')
    cyl=[]
    for f in s.Faces():
        if f.geomType()!='CYLINDER':continue
        c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();bb=f.BoundingBox()
        cyl.append((c.Radius(),p.X(),p.Y(),bb.zmin,bb.zmax))
    target=[(40,0,0,0,24),(50,0,0,24,29),(36,0,0,0,22),(34,0,0,22,29),(15,0,0,60,65)]+[(3,x,y,24,29) for x,y in [(44,0),(-44,0),(0,44),(0,-44)]]
    need(len(cyl)==len(target) and all(any(eq(a,b) for b in cyl) for a in target),'independent cylinder/holes addresses')
    probes=[]
    for z in (.1,10.3,21.9,22.1,23.9,24.1,26.5,28.9,29.1,35.3,45.3,59.9,60.1,64.9):
        for r in (rad(IN,z)-.08,rad(IN,z)+.08,rad(OUT,z)-.08,rad(OUT,z)+.08):
            for ang in (9,39,69,99,129,159,189,219,249,279,309,339):
                a=math.radians(ang);probes.append((r*math.cos(a),r*math.sin(a),z))
    for x,y in [(44,0),(-44,0),(0,44),(0,-44)]:
        for i in range(12):
            a=2*math.pi*i/12
            for r in (2.9,3.1):
                for z in (24.1,26.5,28.9):probes.append((x+r*math.cos(a),y+r*math.sin(a),z))
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
    classifier=BRepClass3d_SolidClassifier(s.wrapped)
    for q in probes:
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State();need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==material(*q),('material witness',q))
    # Local conical wall witness (not global minimum). Orthogonal distance from outer point to true inner analytical surface.
    z=45.;r=rad(OUT,z);dist=abs(r-rad(IN,z))/math.sqrt(1+(18/31)**2)
    inner=min(con,key=lambda f: f.Center().z)
    actual=cq.Vertex.makeVertex(r,0,z).distance(inner)
    need(abs(actual-dist)<1e-6,'true local cone wall thickness')
    return s,{'faces':17,'cones':2,'analytic_volume_mm3':v,'volume_mm3':s.Volume(),'material_void_probes':len(probes),'cylinders_and_holes':len(cyl),'local_normal_wall_witness_at_z45_mm':actual}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0257',name='Корпус-колокол',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0257');verify_aux(p,302)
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
    F=lambda q:(150+2*q[0],180-2*q[1]);T=lambda q:(150+2*q[0],350-2*q[1]);A=lambda q:(410+2*q[0],180-2*q[1]);B=lambda q:(660+2*q[0],180-2*q[1]);D=lambda q:(410+5*(q[0]-15),350-5*(q[1]-60));counts=[]
    for fn,g in zip((F,T,A,B),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    c=math.sqrt(.5)
    for (x,y),d in [((39,350),(0,-1)),((261,350),(0,-1)),((150+111*c,350-111*c),(-c,-c)),((150-111*c,350+111*c),(-c,-c))]:
        dx,dy=d;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),d,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((70,200),(230,200)),((50,227),(250,227)),((114,35),(186,35)),((35,132),(35,180)),((265,50),(265,180)),((280,122),(280,132)),((334,35),(486,35)),((338,211),(482,211)),((342,162),(478,162)),((378,16),(442,16)),((525,136),(525,180)),((630,35),(690,35)),((777,60),(777,180))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((70,180),(70,202)),((230,180),(230,202)),((50,132),(50,229)),((250,132),(250,229)),((334,122),(334,33)),((486,122),(486,33)),((338,180),(338,213)),((482,180),(482,213)),((342,136),(342,164)),((478,136),(478,164)),((378,60),(378,14)),((442,60),(442,14)),((630,50),(630,33)),((690,50),(690,33))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('⌀80',150,196),('⌀100',150,223),('⌀36',150,31),('24',31,156),('65',261,115),('5',276,127),('⌀76',410,31),('⌀72',410,207),('⌀68',410,158),('⌀32',410,12),('22',521,158),('⌀30',660,31),('60',773,120),('А-А',415,24),('Б-Б',660,14),('В',425,301),('(5:1)',443,301),('4 отв. ⌀6 на ⌀88',240,235)]:
        trace(txt,x,y)
    q,r=(156,262),(205,239);need(exact(q,r,.30) and exact(r,(275,239),.30),'hole leader exact address');m=math.dist(q,r);arr(q,((q[0]-r[0])/m,(q[1]-r[1])/m))
    need(any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and dr.get('dashes')!='[] 0' and eq(tuple(x/U for x in dr['rect']),(62,262,238,438),.04) for dr in p.get_drawings()),'physical PCD')
    for txt in ('1. Материал, шероховатость и предельные','    отклонения не заданы.','2. Отверстия на делительной окружности равномерно,','    через 90°.','3. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==txt for r in trs),('TT identity',txt))
    # Detail must contain all actual profile segments clipped at z=57, not a guessed generic upper rim.
    lo=34-18*28/31;hi=38-20*28/36
    points=[(lo,57),(16,60),(15,60),(15,65),(18,65),(hi,57)]
    for q,r in zip(points,points[1:]):need(exact(D(q),D(r),.6),'actual local section boundary')
    p0,p1=D((lo,57)),D((hi,57));w=[]
    for i in range(41):
        u=i/40;w.append((p0[0]+u*(p1[0]-p0[0]),p0[1]+.7*math.sin(4*math.pi*u)))
    for q,r in zip(w,w[1:]):need(exact(q,r,.30),'local break')
    hc=vc=0
    for fn, ang in ((A,0),(B,45)):
        cc=math.cos(math.radians(ang));ss=math.sin(math.radians(ang))
        for z in (5.1,12.1,19.1,23.1,26.1,32.1,39.1,48.1,55.1,62.1):
            for r in (rad(IN,z)-5,rad(IN,z)+1,rad(OUT,z)-1):
                x,y=fn((r,z));yy=4*round((x+y)/4)-x;zz=z+(y-yy)/2
                q=(r*cc,r*ss,zz)
                if material(*q):need(black((x,yy)),('material hatch',q));hc+=1
                elif r<rad(IN,zz)-.5:need(not black((x,yy)),('void hatch',q));vc+=1
    need(hc>20 and vc>12,'both material and void witnesses')
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':13,'actual_extension_checks':len(ext),'section_arrows':4,'local_true_edges':5,'wavy_break_segments':40,'hatch_material':hc,'hatch_void':vc}
def main():
    step=ROOT/'SPURV-0257.step';pdf=ROOT/'SPURV-0257.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('outer_cone','base_diameter','flange_diameter','flange_z','flange_height','height','lower_bore','lower_land','middle_bore','inner_cone','upper_bore','upper_land','missing_hole','hole_phase','hole_pcd','hole_diameter'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_dia','wrong_inner','wrong_cut','wrong_holes','wrong_pitch','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
