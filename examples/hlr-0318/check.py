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
from pdf_glyph_collision_screen import screen
from pdf_paper_line_width_screen import screen as width_screen
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def independent():
    L=math.sqrt(6**2+48**2);M=math.sqrt(12**2+48**2)
    return [
     {'name':'left','p':(-30,-24),'e':(6/L,48/L),'n':(-48/L,6/L),'length':L,'interval':(9,L-3),'R':4,'sg':1,'zc':6,'flange':14,'relief':(3,9),'station':16},
     {'name':'right','p':(30,-24),'e':(-12/M,48/M),'n':(48/M,12/M),'length':M,'interval':(3,M-9),'R':6,'sg':-1,'zc':-6,'flange':10,'relief':(M-9,M-3),'station':M-16}]
def xy(f,s,n=0):return tuple(f['p'][i]+s*f['e'][i]+n*f['n'][i] for i in range(2))
def xyz(f,s,n,z):return (*xy(f,s,n),z)
def coord(f,p):d=tuple(p[i]-f['p'][i] for i in range(2));return dot(d,f['e']),dot(d,f['n'])
def point(f,s,rad,ang):
    theta=math.radians(ang);return xyz(f,s,rad*math.sin(theta),f['zc']-f['sg']*rad*math.cos(theta))
def check_model(path):
    before=sha(path);roots=cq.importers.importStep(str(path)).vals();need(len(roots)==1,'one imported root');s=roots[0]
    need(s.isValid() and len(s.Solids())==1,'one valid body')
    ff=s.Faces();from collections import Counter
    types=Counter(f.geomType() for f in ff);need(types=={'PLANE':22,'CYLINDER':4},('analytic topology',types))
    fr=independent();angle=math.degrees(math.acos(dot(fr[0]['e'],fr[1]['e'])));need(20<angle<22,'two skew nonparallel and nonorthogonal axes')
    # Trapezoid's independent area minus two true V-reliefs.
    area=(60+42)*48/2-2*6*5/2
    vol=area*2+sum((f['interval'][1]-f['interval'][0])*(math.pi/4*((f['R']+2)**2-f['R']**2)+2*f['flange']) for f in fr)
    need(abs(s.Volume()-vol)<1e-6,'independent sum of nonoverlapping exact bend sectors/flanges and notched base')
    for z,sg in ((0,-1),(2,1)):
        f=[f for f in ff if f.geomType()=='PLANE' and abs(f.Center().z-z)<1e-7 and eq(f.normalAt().toTuple(),(0,0,sg))]
        need(len(f)==1 and abs(f[0].Area()-area)<1e-6,'actual central notched planar area and thickness')
    surfpoints=0;worst=0.;surface_rows=[]
    def on(face,p):
        nonlocal surfpoints,worst
        d=face.distance(cq.Vertex.makeVertex(*p));need(d<1e-6,('actual surface',p,d));surfpoints+=1;worst=max(worst,d)
    used=[]
    for f in fr:
        a,b=f['interval'];L=b-a;R=f['R'];sg=f['sg'];Z=f['zc'];fl=f['flange']
        for rad in (R,R+2):
            h=[]
            for face in ff:
                if face.geomType()!='CYLINDER':continue
                ad=BRepAdaptor_Surface(face.wrapped);c=ad.Cylinder();d=c.Axis().Direction().Coord();pt=c.Axis().Location().Coord()
                if abs(dot(d,(*f['e'],0)))<.999999 or abs(c.Radius()-rad)>1e-7:continue
                _,u=coord(f,pt);need(abs(u)<1e-7 and abs(pt[2]-Z)<1e-7,'exact cylinder axis position')
                st=[coord(f,v.Center().toTuple())[0] for v in face.Vertices()]
                need(eq((min(st),max(st)),(a,b)),'actual finite axial extent')
                need(abs(math.degrees(ad.LastUParameter()-ad.FirstUParameter())-90)<1e-6 and abs(face.Area()-math.pi/2*rad*L)<1e-6,'actual circular sector length and area')
                h.append(face)
            need(len(h)==1,'one true concentric quarter cylinder per physical side');face=h[0];used.append(face)
            for u in (a+.1,a+.25*L,(a+b)/2,a+.75*L,b-.1):
                for th in (1,10,22.5,45,67.5,80,89):on(face,point(f,u,rad,th))
            surface_rows.append({'side':f['name'],'radius':rad,'axis_origin':(*f['p'],Z),'axis_direction':f['e'],'s_interval':(a,b),'sweep_deg':90,'area_mm2':face.Area()})
        # Distinct exact parallel planar flange surfaces, with true normal t=2.
        for n in (R,R+2):
            hits=[]
            for face in ff:
                if face.geomType()!='PLANE':continue
                c=face.Center().toTuple();d=face.normalAt().toTuple();u,nn=coord(f,c)
                if abs(nn-n)>1e-7 or abs(dot(d,(*f['n'],0)))<.999999 or abs(c[2]-(Z+sg*fl/2))>1e-7:continue
                vs=[v.Center().toTuple() for v in face.Vertices()]
                ss=[coord(f,q)[0] for q in vs];zz=[q[2] for q in vs]
                need(eq((min(ss),max(ss),min(zz),max(zz)),(a,b,min(Z,Z+sg*fl),max(Z,Z+sg*fl))) and abs(face.Area()-L*fl)<1e-6,'true straight flange station bounds')
                hits.append(face)
            need(len(hits)==1,'actual straight flange plane')
            for u in (a+.3,(a+b)/2,b-.3):
                for k in (.2,.5,.8):on(hits[0],xyz(f,u,n,Z+sg*k*fl))
        # Open angular relief: V-mouth ends and apex at actual side-plane edges.
        aa,bb=f['relief'];mid=(aa+bb)/2
        q0=xy(f,aa);q1=xy(f,mid,-5);q2=xy(f,bb)
        for u,v in ((q0,q1),(q1,q2)):
            hits=[]
            for face in ff:
                if face.geomType()!='PLANE':continue
                vs=[v.Center().toTuple() for v in face.Vertices()]
                if len(vs)!=4:continue
                want=[(*u,0),(*u,2),(*v,0),(*v,2)]
                if all(any(eq(a,b) for b in vs) for a in want):hits.append(face)
            need(len(hits)==1 and abs(hits[0].Area()-2*math.sqrt(3**2+5**2))<1e-6,'actual V-relief plane, mouth and apex')
    need(len(used)==4,'all four real cylinders independently matched')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);probes=0
    def probe(q,exp):
        nonlocal probes
        classifier.Perform(gp_Pnt(*q),1e-6);r=classifier.State();need(r in (TopAbs_IN,TopAbs_OUT) and ((r==TopAbs_IN)==exp),('actual material/void witness',q,exp));probes+=1
    for f in fr:
        a,b=f['interval'];R=f['R'];sg=f['sg'];Z=f['zc'];fl=f['flange']
        for k in range(11):
            u=a+(b-a)*(.05+.09*k)
            for th in (3,15,30,45,60,75,87):
                for r,inside in ((R-.06,False),(R+.06,True),(R+1,True),(R+1.94,True),(R+2.06,False)):probe(point(f,u,r,th),inside)
            for z in (Z+sg*fl*.1,Z+sg*fl*.5,Z+sg*fl*.9):
                for n,inside in ((R-.06,False),(R+.06,True),(R+1,True),(R+1.94,True),(R+2.06,False)):probe(xyz(f,u,n,z),inside)
            # Material directly both sides of tangent join. Not an asserted fabrication/strain result.
            probe(xyz(f,u,-.05,1),True);probe(point(f,u,R+1,.5),True)
        aa,bb=f['relief'];mid=(aa+bb)/2
        for frac in (-.7,-.35,0,.35,.7):
            u=mid+3*frac;dep=5*(1-abs(frac))
            for z in (.1,1,1.9):
                probe(xyz(f,u,-dep+.05,z),False);probe(xyz(f,u,-dep-.05,z),True)
        for u in (aa-.1,bb+.1):
            for z in (.1,1,1.9):probe(xyz(f,u,-.05,z),True)
        # Bend absent at the relief center but present in adjacent actual interval.
        for th in (15,45,75):probe(point(f,mid,R+1,th),False)
    need(sha(path)==before,'immutable STEP')
    return s,{'faces':dict(types),'axis_angle_deg':angle,'true_cylinders':surface_rows,'central_area_mm2':area,'normal_thickness_mm':2,'actual_open_reliefs':2,'independent_nonoverlap_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'surface_points':surfpoints,'max_surface_error_mm':worst,'material_void_probes':probes}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А2',designation='СПУРВ.0318',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0318');verify_aux(p,128)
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
    l,r=independent()
    def F(q):return 125+2*q[0],77-2*q[1]
    def T(q):return 125+2*q[0],245-2*q[1]
    def A(q):return 455+2*(q[0]-dot(l['p'],l['n'])),90-2*q[1]
    def B(q):return 455+2*(q[0]-dot(r['p'],r['n'])),225-2*q[1]
    counts=[];rear=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[2:]]==[1,1],'two genuine connected cut loops')
    for fn,g in zip((F,T,A,B),gs):
        if 'full' in g:
            sect=[(x,y) for row in g['section'] for x,y in zip(row,row[1:])]
            def dst(q,a,b):
                a=np.array(a);b=np.array(b);q=np.array(q);v=b-a
                return float(np.linalg.norm(q-a-min(1,max(0,float((q-a)@v/max(v@v,1e-20))))*v))
            rear0=0
            for row in g['full']['sharp']+g['full']['silhouette']:
                for x,y in zip(row,row[1:]):
                    mid=((x[0]+y[0])/2,(x[1]+y[1])/2)
                    if min(dst(mid,a,b) for a,b in sect)>.2:need(exact(fn(x),fn(y),.6) and black(fn(mid)),'actual rear-visible contour');rear0+=1
            need(rear0>0,'nontrivial rear geometry, not removed section');rear.append(rear0);g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,t=fn(x),fn(y);need(exact(q,t,.6),('native contour',q,t));m=max(1,math.ceil(math.dist(q,t)/.5));need(all(black(tuple(q[j]+(t[j]-q[j])*(k+.5)/m for j in range(2))) for k in range(m)),('visible native contour incl endpoints',q,t));n+=1
        counts.append(n)
    # Independent cut trace coordinates and physical arrow directions, normal to corresponding bend axes.
    for f,g in zip((l,r),gs[2:]):
        p0=xy(f,f['station']);n=(*f['n'],0);sg=1 if f['name']=='left' else -1;observer=tuple(sg*q for q in (*f['e'],0))
        need(eq(g['normal'],observer) and eq(g['origin'],(*p0,0)) and eq(g['xdir'],n),'actual oblique cutting plane station and basis')
        d=(-observer[0],observer[1]);dx,dy=d
        for dis in (-70,12):
            x,y=T(xy(f,f['station'],dis))
            need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),d,5.5,5.5*math.tan(math.radians(17.5)))
            need(black((x-dx*3,y-dy*3)),'physical arrow shaft')
    for q,t in [((486,50),(486,78)),((488,237),(488,257))]:
        need(exact(q,t,.30),'normal flange true length');m=math.dist(q,t);v=((q[0]-t[0])/m,(q[1]-t[1])/m);arr(q,v);arr(t,(-v[0],-v[1]))
    ext=[((467,50),(488,50)),((467,78),(488,78)),((471,237),(490,237)),((471,257),(490,257)),((463,50),(463,38)),((467,50),(467,38)),((458,40),(482,40))]
    for q,t in ext:need(exact(q,t,.30),('actual extension address',q,t))
    arr((463,40),(1,0));arr((467,40),(-1,0))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('14',482,64),('10',484,247),('2',476,35),('А-А',385,20),('Б-Б',385,155),('+X',125,300),('+Y',48,201),('90°',455-14.2+8-3,90-4-14.2-5),('90°',440,231)]:
        trace(txt,x,y,6 if txt=='90°' else 4)
    for f,center,rad,up in ((l,(463,86),20,True),(r,(467,225),20,False)):
        cx,cy=center
        if up:arr((cx,cy-rad),(1,0));arr((cx-rad,cy),(0,1));angs=(100,115,130,145,160,175)
        else:arr((cx-rad,cy),(0,-1));arr((cx,cy+rad),(1,0));angs=(190,205,220,235,250,265)
        need(all(black((cx+rad*math.cos(math.radians(th)),cy-rad*math.sin(math.radians(th)))) for th in angs),'physical true angular dimension arc')
    for q,el,end,tx in (((-30,-24),(48,306),(30,306),'П0'),((30,-24),(202,306),(225,306),'П1'),((18,24),(186,178),(210,178),'П2'),((-24,24),(52,178),(30,178),'П3'),(xy(l,6,-5),(52,270),(30,270),'В1'),(xy(r,r['length']-6,-5),(205,215),(230,215),'В2')):
        pt=T(q);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m);need(exact(pt,el,.30) and exact(el,end,.30),'actual projected vertex/relief address');arr(pt,vv);trace(tx,(el[0]+end[0])/2,el[1]-3)
    for f,loc,el,end,txt in ((l,(455+8/math.sqrt(2),90-2*(6-4/math.sqrt(2))),(422,61),(399,61),'R4'),(r,(455+12/math.sqrt(2),225-2*(-6+6/math.sqrt(2))),(419,255),(394,255),'R6')):
        m=math.dist(loc,el);vv=((loc[0]-el[0])/m,(loc[1]-el[1])/m);need(exact(loc,el,.30) and exact(el,end,.30),'actual inner radius arc leader');arr(loc,vv);trace(txt,(el[0]+end[0])/2,el[1]-3)
    for cols,y,rows in [([55,105,155,205],119,[('Узел','X','Y'),('П0','0','0'),('П1','60','0'),('П2','48','48'),('П3','6','48')]),([25,185,260,340],320,[('Гиб','Левый','Правый'),('Ось','П0-П3','П1-П2'),('От начала до гиба, мм','9','3'),('От конца до гиба, мм','3','9'),('Выемка','В1','В2'),('Отступы устья от ближ. края, мм','3 / 9','3 / 9'),('Глубина В1/В2, мм','5','5')])]:
        for x in cols:need(exact((x,y),(x,y+10*len(rows)),.30),'table columns')
        for i in range(len(rows)+1):need(exact((cols[0],y+i*10),(cols[-1],y+i*10),.30),'table rows')
        for i,row in enumerate(rows):
            for j,tx in enumerate(row):trace(tx,(cols[j]+cols[j+1])/2,y+5+10*i)
    for tx in ('1. X, Y от П0, X по П0-П1; координаты в плоскости панели.','2. А-А от П0 16 мм по оси П0-П3; Б-Б от П2 16 мм по оси П2-П1.','3. В1 от П0, В2 от П2; устья на краях, вершины посередине','    устьев, глубины по нормали к соответствующему краю в плоскости.','4. Материал, допуски, шероховатость, нагрузки, технология,','    развёртка, K-фактор и пружинение не заданы.','5. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    tt=[r for r in trs if ''.join(chr(c[0]) for c in r['chars']).startswith('2. А-А от П0')];need(len(tt)==1 and 404<tt[0]['bbox'][0]/U<407 and 295<tt[0]['bbox'][1]/U<350,'TT placed above main title')
    def density(fn,x0,x1,y0,y1):
        a,b=fn((x0,y1)),fn((x1,y0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    AA=lambda q:(455+2*q[0],90-2*q[1]);BB=lambda q:(455+2*q[0],225-2*q[1])
    mat=[density(AA,4.35,5.65,10,15),density(BB,6.35,7.65,-13,-9),density(AA,-30,-24,.3,1.7),density(BB,-30,-24,.3,1.7)]
    need(all(x>.018 for x in mat),('actual material hatching normal thickness',mat))
    void=[density(AA,-25,-20,4,8),density(BB,-25,-20,-7,-4),density(AA,1,2,7,9),density(BB,2,3,-13,-11)]
    need(all(x<.012 for x in void),('true unobstructed void',void))
    return {'native_vector_raster_segments':counts,'full_cut_rear_visible_segments':rear,'actual_section_arrows':4,'normal_flange_lengths':2,'normal_thickness_size':1,'angular_dimension_arcs':2,'radius_leads':2,'coordinate_leads':6,'table_cells':36,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0318.step';pdf=ROOT/'SPURV-0318.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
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
        for label in ('parallel_axes','left_vertical_axis','corner_shift','thickness','left_radius','right_radius','left_flange','right_flange','left_angle','right_angle','left_relief_depth','right_relief_depth','same_bend_sign','left_axial_shift','right_axial_shift','left_relief_shift','right_relief_width','left_relief_missing','right_relief_missing','both_relief_missing','left_bend_missing','right_bend_missing'):
            b=t/'bad.step';m=make_model(b,label);deltas[label]=m.Volume()-s.Volume();reject(lambda:check_model(b),label)
        for label in ('wrong_cut','wrong_cut_B','wrong_A_station','wrong_B_station','wrong_corner_address','wrong_relief_address','wrong_radius_address','wrong_R4','wrong_R6','wrong_L14','wrong_L10','wrong_thickness','wrong_angle','wrong_corner_table','wrong_relief_table','swap_intervals','false_developed','no_hatch','removed_sections','tt_left_position'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        for label,box in [('masked_flange_hatch',(463.6,60,466.4,71)),('masked_contour',(466,49,468.5,54))]:
            b=t/'bad.pdf'
            with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
            reject(lambda:check_pdf(b,s,gs),label)
        b=t/'bad.pdf'
        with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in (400,55,419,62)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
        reject(lambda:need(screen(b)['state']=='NO_SELECTED_INK_OVERLAP','masked glyph / unknown unsupported'), 'masked_radius_label')
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'negative_volume_deltas_mm3':deltas,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
