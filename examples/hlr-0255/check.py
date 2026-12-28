from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='240cc1a0dba2d8400dd87be395ed0d1916f8b87b74f6584c96f85ebd14fcc81a'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def material(x,y,z):
    if not(-55<x<55 and -37<y<37 and 0<z<36):return False
    if (x+32)**2+(y+8)**2<49 or (x+4)**2+(y+8)**2<81:return False
    if z>18 and (x-30)**2+(y-13)**2<36:return False
    if -42<x<7 and -37<y<-4 and 10<z<22:return False
    return True
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==17,'one solid 17 faces')
    ov=sum(math.pi*r*r/2+r*r*math.asin(4/r)+4*math.sqrt(r*r-16) for r in (7,9));vol=110*74*36-math.pi*(49+81)*36-math.pi*36*18-49*33*12+12*ov;need(abs(vol-s.Volume())<1e-6,'analytic volume')
    cyl=[];plane=[]
    for f in s.Faces():
        a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox();t=f.geomType()
        if t=='CYLINDER':
            c=a.Cylinder();cyl.append((c.Radius(),*c.Location().Coord()[:2],bb.zmin,bb.zmax));need(abs(c.Axis().Direction().Z())>1-1e-8,'cylinder direction')
        elif t=='PLANE':
            c=a.Plane();n=c.Axis().Direction();need(max(abs(v) for v in n.Coord())>1-1e-8,'orthogonal plane');plane.append((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax))
        else:raise AssertionError(t)
    exp=[(7,-32,-8,0,36),(9,-4,-8,0,36),(6,30,13,18,36)];need(len(cyl)==3 and all(any(eq(r,w) for r in cyl) for w in exp),'cylinder addresses / blind depth')
    v1=math.sqrt(49-16);v2=math.sqrt(81-16)
    expp=[(-55,-55,-37,37,0,36),(-55,55,-37,-37,0,36),(-55,55,-37,37,36,36),(-55,55,37,37,0,36),(-55,55,-37,37,0,0),(55,55,-37,37,0,36),(-42,7,-37,-4,22,22),(7,7,-37,-4,10,22),(-42,7,-37,-4,10,10),(-42,-42,-37,-4,10,22),(-42,-32-v1,-4,-4,10,22),(-32+v1,-4-v2,-4,-4,10,22),(-4+v2,7,-4,-4,10,22),(24,36,7,19,18,18)]
    need(len(plane)==len(expp) and all(any(eq(r,w) for r in plane) for w in expp),'planar window, block, blind floor addresses')
    probes=[]
    for z in (2,9.8,10.2,15,17.8,18.2,20,21.8,22.2,34):
        for x in (-54.5,-42.2,-41.8,-39,-32.3,-24.7,-18.7,-12.7,-4.3,4.7,6.8,7.2,15.2,24.3,30.1,35.8,36.2,54.8):
            for y in (-36.8,-30.3,-12.7,-8.2,-4.2,-3.8,0.2,7.2,12.8,19.2,36.8):probes.append((x,y,z))
    for cx,cy,r in ((-32,-8,7),(-4,-8,9),(30,13,6)):
        for z in (5,15,20,30):
            for i in range(24):
                th=2*math.pi*i/24
                for rr in (r-.08,r+.08):probes.append((cx+rr*math.cos(th),cy+rr*math.sin(th),z))
    need(all(s.isInside(V(x,y,z),1e-6)==material(x,y,z) for x,y,z in probes),'material/void analytic probes')
    links=[];barrier=[]
    for x in (-32,-4):
        for z in (10.2,16,21.8):
            for y in np.linspace(-36.9,-8,30):links.append((x,float(y),z))
    for x in np.linspace(-32,-4,29):links.append((float(x),-20,16))
    for z in (1,9.8,10.2,17.9,18.1,21.9,22.1,35):
        for y in np.linspace(-36,36,25):barrier.append((15,float(y),z))
    need(all(not s.isInside(V(*q),1e-6) for q in links),'explicit open connection witness')
    need(all(s.isInside(V(*q),1e-6) for q in barrier),'third bore isolated barrier')
    return s,{'faces':17,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'actual_cylinder_addresses':3,'actual_plane_addresses':14,'material_void_probes':len(probes),'connected_path_witnesses':len(links),'isolation_barrier_witnesses':len(barrier)}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0255',name='Корпус с тремя расточками',scale='2:1',material='',revision='02',blank_organization=True)
    aux=check_aux(p,'СПУРВ.0255')
    lines=[];arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
        if dr['type']=='f' and pts:arrows.append(pts)
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q,r=2):
        x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
    f,t,a,b,c=gs;F=lambda q:(180+2*q[0],155-2*q[1]);T=lambda q:(180+2*q[0],320-2*q[1]);A=lambda q:(490+2*q[0],155-2*q[1]);B=lambda q:(490+2*q[0],320-2*q[1]);C=lambda q:(720+2*q[0],155-2*q[1]);counts=[]
    for fn,g in ((F,f),(T,t),(A,a['full']),(B,b['full']),(C,c['full'])):
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for tip,direction in [((57,336),(0,-1)),((303,336),(0,-1)),((57,115),(0,1)),((303,115),(0,1)),((240,233),(-1,0)),((240,407),(-1,0))]:
        x,y=tip;dx,dy=direction;need(exact((x-4*dy,y+4*dx),(x+4*dy,y-4*dx),.8),'section stroke');need(exact((x-12*dx,y-12*dy),(x,y),.30),'section shaft');arr(tip,direction)
    spans=[((70,179),(290,179)),((38,83),(38,155)),((70,167),(96,167)),((96,71),(194,71)),((214,111),(214,135)),((226,135),(226,155)),((35,246),(35,394)),((628,328),(628,394)),((810,83),(810,119))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for q,r in [((70,155),(70,181)),((290,155),(290,181)),((70,83),(36,83)),((70,155),(36,155)),((70,155),(70,169)),((96,135),(96,169)),((96,111),(96,69)),((194,111),(194,69)),((194,111),(216,111)),((194,135),(216,135)),((194,135),(228,135)),((290,155),(224,155)),((70,246),(33,246)),((70,394),(33,394)),((504,328),(630,328)),((600,394),(630,394)),((758,83),(812,83)),((758,119),(812,119))]:need(exact(q,r,.30),('dimension extension address',q,r))
    traces=p.get_texttrace()
    def traced(tx,xy,baseline=False):
        matches=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
        need(len(matches)==1,('addressed text',tx,xy));return matches[0]
    targets=[('А-А',(490,60.197)),('Б-Б',(490,225.197)),('В-В',(720,60.197)),('А',(57,353.197)),('А',(303,353.197)),('Б',(57,94.197)),('Б',(303,94.197)),('В',(260,228.197)),('В',(260,402.197)),('110',(180,176.499)),('36',(35.298,119)),('13',(83,164.499)),('49',(145,68.499)),('12',(211.298,123)),('10',(223.298,145)),('74',(32.298,320)),('33',(625.298,361)),('18',(807.298,101)),('X',(97,414.599)),('Y',(50,366.099)),('0',(59,402.099))]
    for tx,xy in targets:traced(tx,xy)
    for tip,el,end,lab in [((116-14/math.sqrt(2),336-14/math.sqrt(2)),(97,303),(83,303),'1'),((172+18/math.sqrt(2),336-18/math.sqrt(2)),(190,302),(208,302),'2'),((240+12/math.sqrt(2),294-12/math.sqrt(2)),(267,273),(282,273),'3')]:
        need(exact(tip,el,.30) and exact(el,end,.30),'hole number leader');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));traced(lab,((el[0]+end[0])/2,el[1]-2.4))
    for q,r in [((70,399),(70,418)),((65,394),(45,394)),((70,414),(92,414)),((50,394),(50,372))]:need(exact(q,r,.30),'coordinate origin')
    arr((92,414),(1,0));arr((50,372),(0,-1))
    from centerlines import check_raster_cross
    for fn in (T,B):
        for x,y in ((-32,-8),(-4,-8),(30,13)):
            q=fn((x,y));xx,yy=q
            need(any(abs(w-.30)<.004 and abs(a[1]-yy)<.03 and abs(b[1]-yy)<.03 and min(a[0],b[0])<xx-1 and max(a[0],b[0])>xx+1 for a,b,w in lines),'actual horizontal center stroke')
            need(any(abs(w-.30)<.004 and abs(a[0]-xx)<.03 and abs(b[0]-xx)<.03 and min(a[1],b[1])<yy-1 and max(a[1],b[1])>yy+1 for a,b,w in lines),'actual vertical center stroke')
            need(check_raster_cross(p,q),'actual center cross')
    for tip,el,val in [(A((-39,30)),(397,70),'1,6'),(A((5,30)),(522,70),'3,2'),(C((7,29)),(749,68),'0,8'),(B((-42,-20)),(430,420),'3,2')]:
        need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el
        for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'Ra physical sign')
        traced('Ra '+val,(x+5,y-2.7),True)
    cols=[70,96,140,183,226,290];y=464;rows=[('№','⌀, мм','X, мм','Y, мм','Отверстие'),('1','14±0,1','23','29','Сквозное'),('2','18±0,1','51','29','Сквозное'),('3','12±0,05','85','50','Глухое')]
    for x in cols:need(exact((x,y),(x,y+9*len(rows)),.30),'table vertical grid')
    for i in range(len(rows)+1):need(exact((cols[0],y+9*i),(cols[-1],y+9*i),.30),'table horizontal grid')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,y+5.6+9*i))
    notes=['1. X, Y от кромок основания (вид сверху).','2. Боковое окно сообщается с отверстиями 1 и 2.','    Отверстие 3 глухое, с окном не сообщается.','3. Ra 3,2 окна — для его плоских поверхностей.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
    for i,tx in enumerate(notes):
        r=traced(tx,(652,466+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
    counts_h=[]
    for fn,axis,coord,stations in [(A,'Y',-8,[(x,z) for x in (-50,-42,-20,10,25,48) for z in (3,7,15,25,32)]),(B,'Z',20,[(x,y) for x in (-50,-20,10,20,45) for y in (-30,-15,0,20,31)]),(C,'X',30,[(y,z) for y in (-30,-10,0,23,30) for z in (3,8,15,24,32)])]:
        hc=0
        for u,v in stations:
            xx,yy=fn((u,v));yy=4*round((xx+yy)/4)-xx;v+=(fn((u,v))[1]-yy)/2
            xyz=(u,coord,v) if axis=='Y' else (u,v,coord) if axis=='Z' else (coord,u,v)
            if material(*xyz):need(black((xx,yy)),('material hatch',axis,xx,yy));hc+=1
        need(hc>5,'hatch witnesses');counts_h.append(hc)
    voids=[]
    for fn,pts in [(A,[(-34,4),(-30,8),(-6,30),(-2,25),(-20,15)]),(B,[(-20,-20),(-20,-28),(-10,-25),(28,10),(32,10)]),(C,[(10,24),(16,24),(10,32),(16,32)])]:
        n=0
        for u,v in pts:
            xx,yy=fn((u,v));yy=4*round((xx+yy)/4)-xx;need(not black((xx,yy)),('void hatch stop',xx,yy));n+=1
        voids.append(n)
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'hatch_material_witnesses':counts_h,'void_witnesses':voids,'addressed_Ra':4,'dimension_and_section_text_count':len(targets),'table_cells':20,'hole_leaders':3,'paper_mode_thin_mm':.30,'auxiliary':aux}
def main():
    from glyph_audit import review_layer_pair
    step=ROOT/'SPURV-0255.step';pdf=ROOT/'SPURV-0255.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['height','length','width','center_x1','center_x2','center_x3','center_y1','center_y2','center_y3','diameter1','diameter2','diameter3','swapped_diameter','bore3_mirror','blind_depth','bore3_through','bore3_wrong_side','bore1_blind','missing_bore3','window_x','window_width','window_depth','window_height','window_z','window_disconnect_2','window_connect_3','window_closed','missing_window']
    pm=['old_width','no_A_hatch','no_B_hatch','no_C_hatch','wrong_label','missing_cut_A','missing_cut_B','missing_cut_C','reverse_A','wrong_length','wrong_height','wrong_window_x','wrong_window_width','wrong_window_height','wrong_window_z','wrong_width','wrong_window_depth','wrong_blind_depth','swap_hole_label','wrong_Ra1','wrong_Ra2','wrong_Ra3','wrong_RaW','swap_table_centers','wrong_table_d','wrong_connectivity']
    negatives={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=__import__('pathlib').Path(tmp)
        for mode in modes:
            f=tmp/'bad.step';make_model(f,mode)
            try:check_model(f)
            except AssertionError as e:negatives[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode in pm:
            f=tmp/'bad.pdf';render(step,f,mode)
            try:check_pdf(f,solid,gs)
            except AssertionError as e:negatives[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390))]:
            f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
            try:check_pdf(f,solid,gs)
            except (AssertionError,ValueError) as e:negatives[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
    report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(negatives),'negatives':negatives,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'reconstruction_scope':'new revision 02, not old byte recovery'}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(negatives),report['pdf_sha256'])
if __name__=='__main__':main()
