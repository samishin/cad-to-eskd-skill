from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U,F,E,A,B
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from scipy.integrate import quad
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
from pdf_glyph_collision_screen import screen
from pdf_paper_line_width_screen import screen as width_screen
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def ismat(x,y,z):
    if 0<z<25:return math.hypot(x,y)<(17 if 10<z<16 else 14)
    if 25<z<55:return x*x+y*y+(z-40)**2<625 and y<18
    if 55<z<80:return x*x+y*y<144
    return False
def check_model(path):
    before=sha(path);roots=cq.importers.importStep(str(path)).vals();need(len(roots)==1,'one imported root');s=roots[0]
    need(s.isValid() and len(s.Solids())==1,'one actual valid body')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':7,'CYLINDER':4,'SPHERE':1},('analytic topology',types))
    bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.zmin,bb.zmax),(-25,25,-25,0,80)),'signed envelope and exact plane orientation')
    sphere=next(f for f in s.Faces() if f.geomType()=='SPHERE');ad=BRepAdaptor_Surface(sphere.wrapped).Sphere()
    need(eq(ad.Location().Coord(),(0,0,40)) and abs(ad.Radius()-25)<1e-8,'actual sphere radius and axial center')
    sb=sphere.BoundingBox();need(eq((sb.zmin,sb.zmax),(25,55)),'sphere truncation axial addresses')
    flat=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().y)>.999999];need(len(flat)==1,'one distinct planar interruption')
    flat=flat[0];need(eq(flat.normalAt().toTuple(),(0,1,0)) and abs(flat.Center().y-18)<1e-7,'signed flat plane Y=+18')
    bb2=flat.BoundingBox();need(eq((bb2.zmin,bb2.zmax),(25,55)),'flat only sphere axial span')
    rc=lambda z:math.sqrt(625-(z-40)**2)
    seg=lambda z:rc(z)**2*math.acos(18/rc(z))-18*math.sqrt(rc(z)**2-324)
    area=quad(lambda z:2*math.sqrt(rc(z)**2-324),25,55,epsabs=1e-9)[0]
    vol=math.pi*(14**2*19+17**2*6+12**2*25)+quad(lambda z:math.pi*rc(z)**2-seg(z),25,55,epsabs=1e-8)[0]
    need(abs(flat.Area()-area)<1e-5 and abs(s.Volume()-vol)<2e-4,'independent clipped sphere and cylinder volume + flat area')
    cylinders=[]
    for f in s.Faces():
        if f.geomType()!='CYLINDER':continue
        c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
        need(abs(d.Z())>.999999 and abs(p.X())+abs(p.Y())<1e-7,'same physical axial cylinders')
        cylinders.append([c.Radius(),b.zmin,b.zmax])
    need(len(cylinders)==4 and all(any(eq(a,b) for a in cylinders) for b in [[14,0,10],[17,10,16],[14,16,25],[12,55,80]]),'four exact cylinder axial addresses, ring separate')
    edges=[]
    for e in sphere.Edges():
        a=BRepAdaptor_Curve(e.wrapped);need(e.geomType()=='CIRCLE','true sphere intersection arc not spline')
        c=a.Circle();edges.append([c.Radius(),*c.Location().Coord(),*c.Axis().Direction().Coord()])
    need(len(edges)==4,'four real sphere intersection arcs')
    need(sum(abs(q[0]-20)<1e-7 and abs(q[3]-25)<1e-7 for q in edges)==1 and sum(abs(q[0]-20)<1e-7 and abs(q[3]-55)<1e-7 for q in edges)==1,'true circle sphere end boundaries')
    need(sum(abs(q[0]-math.sqrt(301))<1e-7 and eq(q[1:4],(0,18,40)) and abs(q[5])>.999999 for q in edges)==2,'two true circular boundary arcs on plane')
    surfpoints=0;worst=0.
    def surface(f,p):
        nonlocal surfpoints,worst
        d=f.distance(cq.Vertex.makeVertex(*p));need(d<1e-6,('actual surface',p,d));surfpoints+=1;worst=max(worst,d)
    for z in (25.1,29,33,37,40,43,47,51,54.9):
        r=rc(z)
        for k in range(72):
            t=math.radians(5*k+1);p=(r*math.cos(t),r*math.sin(t),z)
            if p[1]<17.9:surface(sphere,p)
        half=math.sqrt(r*r-324)
        for k in (-1,-.8,-.25,0,.25,.8,1):surface(flat,(half*k,18,z))
    classifier=BRepClass3d_SolidClassifier(s.wrapped);probes=0
    def probe(q):
        nonlocal probes
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and ((state==TopAbs_IN)==ismat(*q)),('material-void witness',q));probes+=1
    for z in (0.1,5,9.9,10.1,13,15.9,16.1,20,24.9,25.1,29,33,37,40,43,47,51,54.9,55.1,65,79.9):
        r=(17 if 10<z<16 else 14) if z<25 else rc(z) if z<55 else 12
        for k in range(36):
            t=math.radians(k*10+1)
            for dr in (-.08,.08):
                probe(((r+dr)*math.cos(t),(r+dr)*math.sin(t),z))
        if 25<z<55:
            half=math.sqrt(r*r-324)
            for x in (-.8*half,-.4*half,0,.4*half,.8*half):
                for y in (17.95,18.05):probe((x,y,z))
    need(sha(path)==before,'immutable STEP')
    return s,{'faces':dict(types),'sphere_radius_mm':25,'sphere_center_xyz_mm':[0,0,40],'sphere_axial_range_mm':[25,55],'flat_plane':'Y=18, retained Y<=18','flat_area_mm2':area,'cylinder_addresses':cylinders,'sphere_circle_addresses':edges,'max_surface_error_mm':worst,'surface_points':surfpoints,'material_void_probes':probes,'independent_volume_mm3':vol,'occ_trimmed_surface_bbox_ymax_conservative_mm':bb.ymax,'actual_volume_mm3':s.Volume()}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А2',designation='СПУРВ.0310',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0310');verify_aux(p,128)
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
    counts=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[2:]]==[1,1],'two genuine connected cut loops')
    for fn,g in zip((F,E,A,B),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((151,113),(0,-1)),((329,113),(0,-1)),((240,57),(-1,0)),((240,169),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
        need(black((x-dx*3,y-dy*3)),'physical arrow shaft')
    spans=[((160,181),(320,181)),((160,37),(180,37)),((180,37),(192,37)),((192,37),(210,37)),((210,37),(270,37)),((145,85),(145,141)),((338,89),(338,137)),((144,226),(144,294)),((160,198),(240,198)),((434,143),(470,143))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),'visible dimension line')
    ext=[((160,141),(160,183)),((320,137),(320,183)),((160,85),(160,35)),((180,79),(180,35)),((192,79),(192,35)),((210,73),(210,35)),((270,73),(270,35)),((160,85),(143,85)),((160,141),(143,141)),((320,89),(340,89)),((320,137),(340,137)),((180,226),(142,226)),((180,294),(142,294)),((160,232),(160,196)),((240,214),(240,196)),((434,165.301),(434,141)),((470,150),(470,141))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('80',240,177),('10',170,33),('6',186,33),('9',201,33),('30',240,33),('⌀28',141,113),('⌀24',334,113),('⌀34',140,260),('40',200,194),('18',452,139),('А-А',240,187),('Б-Б',470,125)]:
        trace(txt,x,y)
    pt=A((43,-math.sqrt(625-9)));el=(270,332);end=(333,332);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
    need(exact(pt,el,.30) and exact(el,end,.30),'actual sphere diameter leader address');arr(pt,vv);trace('Сфера ⌀50',301.5,329)
    for tx in ('1. Размеры задают только учебную номинальную','    геометрию: сфера и одна отдельная плоская грань.','2. Материал, посадки, допуски, шероховатость,','    технология и рабочая нагрузка не заданы.','3. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,y0,y1):
        a,b=fn((x0,y1)),fn((x1,y0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,3,7,3,8),density(A,12,14,10,14),density(A,37,43,-17,-10),density(B,-15,-12,6,14),density(B,11,15,8,12)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,42,45,20,24),density(A,4,8,-22,-18),density(B,-24,-20,5,10),density(B,20,24,20,24)]
    need(all(x<.012 for x in void),('true clipped spherical zone remains unhatched',void))
    # Verify material and blank fields via Form1 and physical raster.
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':len(spans),'actual_extension_checks':len(ext),'section_arrows':4,'full_cuts':2,'actual_sphere_diameter_leader':1,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0310.step';pdf=ROOT/'SPURV-0310.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    glyph=screen(pdf);need(glyph['state']=='NO_SELECTED_INK_OVERLAP' and not glyph['findings'],'whole page physical glyph collisions');width=width_screen(pdf);need(all(x['candidate_paths_below']==0 for x in width['pages']),'line width screen');p['glyph_screen']=glyph;p['paper_line_width_screen']=width
    if '--light' in sys.argv:print(g,p);return
    rows=[];deltas={}
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('band_start','band_end','sphere_center','sphere_radius','torus','flat_offset','flat_mirror','flat_rotated','flat_partial','flat_missing','left_diameter','right_diameter','total_length','ring_missing','ring_shift','ring_width','ring_mirror','ring_radius','ring_flat'):
            b=t/'bad.step';m=make_model(b,label);deltas[label]=m.Volume()-s.Volume();reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_ring_width','wrong_band','wrong_left_dia','swap_right','swap_ring','wrong_cut','wrong_cut_B','wrong_sphere_center','wrong_sphere','wrong_sphere_address','wrong_flat_offset','false_authority','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        for label,box in [('masked_sphere_hatch',(235,278,245,294)),('masked_contour',(236,307,244,312))]:
            b=t/'bad.pdf'
            with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
            reject(lambda:check_pdf(b,s,gs),label)
        b=t/'bad.pdf'
        with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in (284,325,318,332)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
        reject(lambda:need(screen(b)['state']=='NO_SELECTED_INK_OVERLAP','masked glyph / unknown unsupported'), 'masked_sphere_label')
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'negative_volume_deltas_mm3':deltas,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
