from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U,F,T,A,B
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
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
N=[(-30,0,9),(18,-24,8),(18,24,12),(0,0,4)]
FACES=[(0,1,3),(1,2,3),(2,0,3)]
COEF=[(-1/6,-7/24,4),(1/3,1/12,4),(-1/6,11/24,4)]
def in_tri(x,y,ids):
    q=np.array([N[i][:2] for i in ids],float);a,b,c=q
    t=np.linalg.solve(np.stack([b-a,c-a],axis=1),[x-a[0],y-a[1]])
    return min(t)>=-1e-8 and sum(t)<=1+1e-8
def floor(x,y):
    zz=[a*x+b*y+c for ids,(a,b,c) in zip(FACES,COEF) if in_tri(x,y,ids)]
    if not zz:return None
    need(max(zz)-min(zz)<1e-7,'agreeing analytical seams');return zz[0]
def ismat(x,y,z):
    if not(-42<x<30 and -34<y<34 and 0<z<20):return False
    h=floor(x,y)
    if h is None:return True
    if -13<x<-7 and z>16:return True
    return z<h
def check_model(path):
    before=sha(path);roots=cq.importers.importStep(str(path)).vals();need(len(roots)==1,'one imported root');s=roots[0]
    need(s.isValid() and len(s.Solids())==1,'one actual valid body')
    ff=s.Faces();need(len(ff)==15 and all(f.geomType()=='PLANE' for f in ff),'15 actual plane BRep faces')
    bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-42,30,-34,34,0,20)),'actual outer dimensions')
    areas=[360,432,360];avg=[7,8,25/3]
    bridge_area=6*(30-10);vol=72*68*20-sum(a*(20-z) for a,z in zip(areas,avg))+4*bridge_area
    need(abs(s.Volume()-vol)<1e-6,'independent triangle integrals and retained bridge volume')
    planes=[];surface_points=0;worst=0.
    def surface(f,p):
        nonlocal surface_points,worst
        d=f.distance(cq.Vertex.makeVertex(*p));need(d<1e-6,('actual planar witness',p,d));surface_points+=1;worst=max(worst,d)
    pf=[]
    for ids,(a,b,c),xy_area in zip(FACES,COEF,areas):
        mag=math.sqrt(1+a*a+b*b);normal=(-a/mag,-b/mag,1/mag)
        hits=[f for f in ff if eq(f.normalAt().toTuple(),normal) and abs(f.Center().z-a*f.Center().x-b*f.Center().y-c)<1e-7]
        need(len(hits)==1,'three actual uniquely addressed nonparallel floor faces');f=hits[0];pf.append(f)
        need(abs(f.Area()-xy_area*mag)<1e-6,'true triangular floor area')
        p,q,r=[np.array(N[i],float) for i in ids]
        for j in range(11):
            for k in range(11-j):surface(f,tuple(p+(q-p)*j/10+(r-p)*k/10))
        planes.append({'nodes':ids,'z_coefficients':(a,b,c),'normal':normal,'area_mm2':f.Area()})
    # Explicit three true crease line segments with shared endpoints.
    for i,faces in enumerate(((0,2),(0,1),(1,2))):
        tip=N[i];ctr=N[3]
        for f_index in faces:
            edges=[e for e in pf[f_index].Edges() if e.geomType()=='LINE' and (eq(e.startPoint().toTuple(),tip) and eq(e.endPoint().toTuple(),ctr) or eq(e.startPoint().toTuple(),ctr) and eq(e.endPoint().toTuple(),tip))]
            need(len(edges)==1,'true full shared floor seam')
    underside=[f for f in ff if eq(f.normalAt().toTuple(),(0,0,-1)) and abs(f.Center().z-16)<1e-7]
    need(len(underside)==1 and abs(underside[0].Area()-bridge_area)<1e-7,'real integral bridge underside area and thickness')
    uf=underside[0]
    for x in (-12.99,-12,-11,-10,-9,-8,-7.01):
        h=(x+30)/2
        for frac in (-1,-.8,-.4,0,.4,.8,1):surface(uf,(x,frac*h,16))
    for x,a in [(-13,68),(-7,92)]:
        side=[f for f in ff if abs(f.Center().x-x)<1e-7 and abs(f.normalAt().x)>.999999]
        need(len(side)==1 and abs(side[0].Area()-a)<1e-7,'actual bridge vertical face and independent polygon span')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);probes=0
    def probe(q,expected=None):
        nonlocal probes
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        exp=ismat(*q) if expected is None else expected
        need(state in (TopAbs_IN,TopAbs_OUT) and ((state==TopAbs_IN)==exp),('actual material/void',q,exp));probes+=1
    # Regular physical floor material and void stations, nowhere a boundary.
    for ids,(a,b,c) in zip(FACES,COEF):
        p,q,r=[np.array(N[i][:2],float) for i in ids]
        for i in range(1,10):
            for j in range(1,10-i):
                x,y=p+(q-p)*i/10+(r-p)*j/10;h=a*x+b*y+c
                for z in (h-.08,h+.08,15.9,16.1,19.9):probe((x,y,z))
    # Two support zones remain material; contiguous underside void across bridge.
    for x in (-12.8,-11.5,-10,-8.5,-7.2):
        yh=(x+30)/2
        for y in (-yh-1,-yh-.1,yh+.1,yh+1):
            for z in (12,15.9,16.1,19.9):probe((x,y,z),True)
        for fr in (-.95,-.5,0,.5,.95):
            y=fr*yh
            for z in (12,15.9):probe((x,y,z),False)
            for z in (16.1,19.9):probe((x,y,z),True)
    # P0–P3 is traversable below bridge from both open sides at Z12.
    for i in range(141):
        x=-19.75+i*.14
        for y in (-.11,0,.11):probe((x,y,12),False)
    # Other two creases remain exposed/open all the way up; both adjacent sides.
    for t in (.1,.25,.5,.75,.9):
        for sign in (-1,1):
            x=18*t;y=sign*24*t
            for dy in (-.07,0,.07):
                for z in (14,16.1,19.9):probe((x,y+dy,z),False)
    need(sha(path)==before,'immutable STEP')
    return s,{'faces':15,'floor_planes':planes,'shared_crease_lines':3,'actual_bridge_underside_area_mm2':uf.Area(),'actual_bridge_volume_mm3':4*bridge_area,'surface_points':surface_points,'max_surface_error_mm':worst,'material_void_probes':probes,'connected_underpass_probes':423,'two_anchor_regions_material':True,'two_other_seams_open':True,'independent_volume_mm3':vol,'actual_volume_mm3':s.Volume()}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А2',designation='СПУРВ.0313',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0313');verify_aux(p,128)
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
    need([len(closed_loops(g['section'])) for g in gs[2:]]==[2,1],'two genuine full cuts, disconnected bridge island at A-A')
    rear_counts=[]
    for fn,g in zip((F,T,A,B),gs):
        if 'full' in g:
            # Full cuts preserve physical rear edges distant from actual cutting-plane intersections.
            sect=[(x,y) for row in g['section'] for x,y in zip(row,row[1:])]
            def dst(q,a,b):
                a=np.array(a);b=np.array(b);q=np.array(q);v=b-a
                return float(np.linalg.norm(q-a-min(1,max(0,float((q-a)@v/max(v@v,1e-20))))*v))
            rear=0
            for row in g['full']['sharp']+g['full']['silhouette']:
                for x,y in zip(row,row[1:]):
                    mid=((x[0]+y[0])/2,(x[1]+y[1])/2)
                    if min(dst(mid,a,b) for a,b in sect)>.2:need(exact(fn(x),fn(y),.6) and black(fn(mid)),'actual rear-visible contour');rear+=1
            need(rear>0,'nontrivial rear geometry, not removed section');rear_counts.append(rear)
            g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((43,231),(0,-1)),((205,231),(0,-1)),((43,191),(0,-1)),((205,191),(0,-1))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
        need(black((x-dx*3,y-dy*3)),'physical arrow shaft')
    spans=[((51,103),(195,103)),((35,43),(35,83)),((31,147),(31,283)),((51,300),(135,300)),((221,215),(221,283)),((281,37),(339,37)),((339,37),(351,37)),((365,56),(365,64))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),'visible dimension line')
    ext=[((51,83),(51,105)),((195,83),(195,105)),((51,43),(33,43)),((51,83),(33,83)),((51,147),(29,147)),((51,283),(29,283)),((51,283),(51,302)),((135,283),(135,302)),((195,215),(223,215)),((195,283),(223,283)),((281,56),(281,35)),((339,56),(339,35)),((351,56),(351,35)),((351,56),(367,56)),((351,64),(367,64))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('72',123,99),('20',31,63),('68',27,215),('42',93,296),('34',217,249),('29',310,33),('6',345,33),('4',361,60),('А-А',365,15),('Б-Б',365,177),('+X',190,208),('+Y',142,139)]:
        trace(txt,x,y)
    for q,el,end,tx in (((-30,0),(68,201),(55,201),'П0'),((18,-24),(185,270),(211,270),'П1'),((18,24),(185,159),(211,159),'П2'),((0,0),(152,228),(167,228),'П3')):
        pt=T(q);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
        need(exact(pt,el,.30) and exact(el,end,.30),'actual projected node identity');arr(pt,vv);trace(tx,(el[0]+end[0])/2,el[1]-3)
    # Table cells linked to the four actual geometric nodes, precisely addressed.
    cols=[453,486,517,549,581];rows=[('Узел','X','Y','Z')]+[(f'П{i}',str(x),str(y),str(z)) for i,(x,y,z) in enumerate(N)]
    for x in cols:need(exact((x,146),(x,196),.30),'table columns')
    for i in range(6):need(exact((453,146+i*10),(581,146+i*10),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,(cols[j]+cols[j+1])/2,151+10*i)
    for tx in ('1. X, Y от проекции узла П3; Z от нижнего торца.','2. Плоские грани: П0-П1-П3, П1-П2-П3, П2-П0-П3.','3. Мостик — часть одной детали над границей П0-П3.','4. Материал, допуски, шероховатость, технология,','    доступ инструмента и нагрузки не заданы.','5. Секущие: А-А Y=-8; Б-Б Y=12.','6. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,y0,y1):
        a,b=fn((x0,y1)),fn((x1,y0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-32,-28,5,12),density(A,-12.5,-7.5,16.6,19.4),density(A,-10,-8,1,3),density(B,-22,-18,8,13),density(B,24,28,8,13)]
    need(all(x>.018 for x in mat),('actual material hatch including isolated bridge island',mat))
    # Void near bridge below Z16 and above actual plane: no hatch, except true rear-edge lines (carefully chosen away).
    void=[density(A,-12.5,-8.5,12,15),density(A,-5,-3,17,18.5),density(B,4,8,14,18)]
    need(all(x<.012 for x in void),('true connected cavity void not hatched',void))
    return {'native_vector_raster_segments':counts,'full_cut_rear_visible_segments':rear_counts,'addressed_dimension_spans':len(spans),'actual_extension_checks':len(ext),'section_arrows':4,'full_cuts':2,'actual_node_leads':4,'table_cells':20,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0313.step';pdf=ROOT/'SPURV-0313.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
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
        for label in ('floor0_height','floor1_height','floor2_height','node_height','mirror_slope','center_shift','opening_shift','removed_slope','missing_facet','bridge_missing','bridge_shift','bridge_width','bridge_thickness','bridge_wrong_seam','bridge_not_overhang','bridge_hidden','thickness','blocked_underpass','bridge_left_anchor_cut','through_floor'):
            b=t/'bad.step';m=make_model(b,label);deltas[label]=m.Volume()-s.Volume();reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_thickness','wrong_width','wrong_x_origin','wrong_y_origin','wrong_node_address','wrong_cut','wrong_cut_B','wrong_cut_A_station','wrong_cut_B_station','wrong_bridge_position','wrong_bridge_width','wrong_bridge_thick','wrong_node_height','swap_node_heights','false_authority','no_hatch','removed_sections'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        for label,box in [('masked_bridge_hatch',(340,57,350,63)),('masked_contour',(338,55,352,65))]:
            b=t/'bad.pdf'
            with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
            reject(lambda:check_pdf(b,s,gs),label)
        b=t/'bad.pdf'
        with fitz.open(str(pdf)) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in (535,161,567,166)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(b))
        reject(lambda:need(screen(b)['state']=='NO_SELECTED_INK_OVERLAP','masked glyph / unknown unsupported'), 'masked_table_value')
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'negative_volume_deltas_mm3':deltas,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
