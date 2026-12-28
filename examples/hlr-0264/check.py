from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='0d48f14703e9144c5d784e68661b72ba1493d13e223a0d8ba1001e15af195eb1'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
P=[]
for c in (15,75,135,195,255,315):
    for k,j in [(-30,30),(-15,30),(-7,24),(7,24),(15,30)]:P.append(polar(j,c+k))
P.append(P[0])
def section_scale(z):return 1-(z-6)/108
def ray_boundary(x,y,z):
    a=math.degrees(math.atan2(y,x));a=a if a>=-15 else a+360
    d=(math.cos(math.radians(a)),math.sin(math.radians(a)))
    for i,(p,q) in enumerate(zip(P,P[1:])):
        p0=math.degrees(math.atan2(p[1],p[0]));q0=math.degrees(math.atan2(q[1],q[0]));p0=p0 if p0>=-15-1e-8 else p0+360;q0=q0 if q0>=-15-1e-8 else q0+360
        if i==29:q0=345
        if p0-1e-7<=a<=q0+1e-7:
            u=(q[0]-p[0],q[1]-p[1]);den=d[0]*u[1]-d[1]*u[0];rr=(p[0]*u[1]-p[1]*u[0])/den;return rr*section_scale(z)
    raise AssertionError(('missing ray',a))
def material(x,y,z):
    r=math.hypot(x,y)
    if not 0<z<42 or x>38 or r>42:return False
    if z<6:return r>34
    return r>ray_boundary(x,y,z)
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==36,'one solid 36 faces')
    area=sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(P,P[1:]))/2
    cap=42**2*math.acos(38/42)-38*math.sqrt(42**2-38**2);vol=(math.pi*42**2-cap)*42-math.pi*34**2*6-area*36/3*(1+2/3+4/9)
    need(abs(vol-s.Volume())<1e-6,'analytic frustum volume')
    cyl=[];plane=[]
    for f in s.Faces():
        a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=a.Cylinder();cyl.append((c.Radius(),*c.Location().Coord()[:2],bb.zmin,bb.zmax));need(abs(c.Axis().Direction().Z())>1-1e-8,'cylinder direction')
        elif f.geomType()=='PLANE':
            c=a.Plane();plane.append((c.Location().Coord(),c.Axis().Direction().Coord(),bb))
        else:raise AssertionError('all true planes/cylinders, no approximated surfaces')
    need(len(cyl)==2 and all(any(eq(r,w) for r in cyl) for w in [(42,0,0,0,42),(34,0,0,0,6)]),'outer cylinder, independent counterbore')
    need(len(plane)==34 and sum(abs(n[2])>1-1e-8 for _,n,_ in plane)==3,'two end and counterbore bottom planes')
    need(any(abs(abs(n[0])-1)<1e-8 and abs(b.xmin-38)<1e-6 and abs(b.xmax-38)<1e-6 for _,n,b in plane),'outer flat address')
    need(sum(.001<abs(n[2])<.9 for _,n,_ in plane)==30,'30 true tapered planar wall faces')
    vv=[v.toTuple() for v in s.Vertices()]
    for z,sc in ((6,1),(42,2/3)):
        need(all(any(eq((x*sc,y*sc,z),q) for q in vv) for x,y in P[:-1]),'same-phase addressed end vertices')
    cuts=views(s)[3:];actual=[]
    for z,cut in zip((15,33),cuts):
        sc=section_scale(z);need(abs(cut['plane_coord_mm']-z)<1e-8,'actual station')
        seg=[(r[0],r[-1]) for r in cut['section'] if len(r)==2]
        need(all(any((eq(a,(p[0]*sc,p[1]*sc)) and eq(b,(q[0]*sc,q[1]*sc))) or (eq(b,(p[0]*sc,p[1]*sc)) and eq(a,(q[0]*sc,q[1]*sc))) for a,b in seg) for p,q in zip(P,P[1:])),'actual 30 straight intersection segments at addressed station')
        tip=24*sc;tips=[(a,b) for a,b in seg if abs(math.hypot(*a)-tip)<1e-6 and abs(math.hypot(*b)-tip)<1e-6]
        angles=sorted((math.degrees(math.atan2(a[1]+b[1],a[0]+b[0]))+360)%360 for a,b in tips)
        need(eq(angles,[15,75,135,195,255,315]),'six actual tip chord phases in both stations');actual.append({'z_mm':z,'tip_radius_mm':tip,'root_radius_mm':30*sc,'tooth_centers_deg':angles})
    probes=[]
    for a in range(-175,180,5):
        a+=.13
        for z in (2,5.8,6.2,15,24,33,41.8):
            boundary=34 if z<6 else ray_boundary(*polar(1,a),z)
            for r in (boundary-.12,boundary+.12,37.7,38.3,41.7,42.3,10):probes.append((*polar(r,a),z))
    need(all(s.isInside(V(*q),1e-6)==material(*q) for q in probes),'independent material and void taper probes')
    return s,{'faces':36,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'actual_tapered_planar_walls':30,'actual_end_vertices':60,'actual_cylinder_addresses':2,'actual_station_segments':60,'actual_station_features':actual,'material_void_probes':len(probes)}
from terminal_tick import audit_pdf
def check_pdf(path,s,gs):
    audit_pdf(path,"0264")
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0264',name='Втулка с коническим профилем',scale='2:1',material='',revision='01',blank_organization=True)
    aux=check_aux(p,'СПУРВ.0264');lines=[];arrows=[]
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
    def leader(t,e,end):
        need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');m=math.dist(t,e);arr(t,((t[0]-e[0])/m,(t[1]-e[1])/m))
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q,r=2):
        x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
    F=lambda q:(170+2*q[0],145-2*q[1]);T=lambda q:(170+2*q[0],315-2*q[1]);C=lambda q:(400+2*q[0],145-2*q[1]);A=lambda q:(420+2*q[0],324-2*q[1]);B=lambda q:(650+2*q[0],324-2*q[1])
    f,t,c,a,b=gs;counts=[]
    for fn,g in ((F,f),(T,t),(C,c['full']),(A,{'sharp':a['section'],'silhouette':[]}),(B,{'sharp':b['section'],'silhouette':[]})):
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for y,xs,dy in [(115,(72,260),1),(79,(72,260),1),(315,(72,263),-1)]:
        for x in xs:
            need(exact((x,y-dy*12),(x,y),.30),'cut mark');arr((x,y),(0,dy))
    for q,r in [((48,61),(48,145)),((500,115),(500,145)),((517,79),(517,145)),((332,174),(468,174)),((430,133),(430,145)),((420,430),(496,430))]:
        need(exact(q,r,.30),'dimension span');m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for q,r in [((86,61),(46,61)),((86,145),(46,145)),((476,115),(502,115)),((476,145),(502,145)),((476,79),(519,79)),((476,145),(519,145)),((332,145),(332,176)),((468,145),(468,176)),((468,133),(428,133)),((468,145),(428,145)),((420,415),(420,432)),((496,324+2*math.sqrt(42**2-38**2)),(496,432))]:need(exact(q,r,.30),'extension from actual addresses')
    traces=p.get_texttrace()
    def traced(tx,xy,baseline=False):
        matches=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
        need(len(matches)==1,('addressed text',tx,xy));return matches[0]
    targets=[('В-В',(400,40.197)),('А-А',(420,223.197)),('Б-Б',(650,223.197)),('А',(72,94.197)),('А',(260,94.197)),('Б',(72,58.197)),('Б',(260,58.197)),('В',(72,332.197)),('В',(263,332.197)),('42',(45.298,102.999)),('15',(497.298,130.001)),('33',(514.298,112.001)),('⌀68',(400,171.498)),('6',(427.298,139)),('0°',(265,308.099)),('38',(458,427.499)),('R42',(65.075,397.451))]
    for tx,xy in targets:traced(tx,xy)
    el=(170+120*math.cos(math.radians(-135)),315-120*math.sin(math.radians(-135)));leader(T(polar(42,-135)),el,(45,el[1]))
    for i,(q,(dx,dy)) in enumerate(zip(P[:6],[(-17,10),(-23,4),(-16,1),(-15,-2),(-20,0),(-23,4)])):
        x,y=A((q[0]*11/12,q[1]*11/12));e=(x+dx,y+dy);need(exact((x,y),e,.30),'vertex address leader');traced(str(i+1),(e[0]-5,e[1]+.599))
    for tip,el,val in [(T(polar(42,-45)),(265,413),'3,2'),(C((-34,3)),(372,163),'3,2'),(B(tuple((x+y)/2 for x,y in zip(polar(18,128),polar(18,142)))),(661,344),'1,6'),(C((32,42)),(510,38),'3,2')]:
        need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el;traced('Ra '+val,(x+5,y-2.7),True)
        for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
    cols=[547,584,628,680,729,779,825];y=79
    rows=[('№','δ, град','R при 6','R при 15','R при 33','R при 42'),('1','-30','30','27,5','22,5','20'),('2','-15','30','27,5','22,5','20'),('3','-7','24','22','18','16'),('4','7','24','22','18','16'),('5','15','30','27,5','22,5','20'),('6','30','30','27,5','22,5','20')]
    for x in cols:need(exact((x,y),(x,y+9*len(rows)),.30),'table vertical grid')
    for i in range(len(rows)+1):need(exact((cols[0],y+9*i),(cols[-1],y+9*i),.30),'table horizontal grid')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,y+5.599+9*i))
    notes=['1. Z от нижнего торца на виде спереди. Сечения:','    А-А при Z=15 мм, Б-Б при Z=33 мм.','2. Оси 6 зубьев: φ=15°, 75°, 135°, 195°, 255°, 315°.','    Отсчет против часовой стрелки от луча 0° (к лыске).','3. δ — угол вершины от оси зуба; 1–6 соединить','    прямыми, крайние вершины соседних зубьев общие.','4. Одноименные вершины торцов профиля (Z=6-42 мм)','    соединить прямыми. Профиль авторский.','5. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','6. Материал, технология не заданы. Не для производства.']
    for i,tx in enumerate(notes):
        r=traced(tx,(652,445+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
    hcounts=[];vcounts=[]
    for fn,z in ((A,15),(B,33)):
        hc=vc=0
        for x in (-35,-27,-20,15,24,30,35):
            for y in (-30,-16,11,23,30):
                xx,yy=fn((x,y));yy=4*round((xx+yy)/4)-xx;yy0=(324-yy)/2
                if material(x,yy0,z) and math.hypot(x,yy0)<41 and x<37:need(black((xx,yy)),('section material hatch',x,yy0,z));hc+=1
        for x,y in [(-6,-8),(-10,6),(8,-8),(5,8),(-6,13)]:
            xx,yy=fn((x,y));yy=4*round((xx+yy)/4)-xx
            need(not black((xx,yy)),('section void hatch stop',x,y,z));vc+=1
        need(hc>8,'hatch witnesses');hcounts.append(hc);vcounts.append(vc)
    hc=vc=0
    for x in (-39,-35,-31,31,34,36):
        for z in (3,8,14,23,31,39):
            xx,yy=C((x,z));yy=4*round((xx+yy)/4)-xx;zz=(145-yy)/2
            if material(x,0,zz):need(black((xx,yy)),('axial hatch',x,z));hc+=1
    for x,z in [(-15,2),(-12,4),(12,2),(18,3)]:
        xx,yy=C((x,z));yy=4*round((xx+yy)/4)-xx
        need(not black((xx,yy)),('counterbore void hatch stop',x,z));vc+=1
    need(hc>10,'axial hatch');hcounts.append(hc);vcounts.append(vc)
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'hatch_witnesses':hcounts,'void_witnesses':vcounts,'addressed_Ra':4,'dimension_and_section_text_count':len(targets),'table_cells':42,'paper_mode_thin_mm':.30,'auxiliary':aux}
def main():
    from glyph_audit import review_layer_pair
    step=ROOT/'SPURV-0264.step';pdf=ROOT/'SPURV-0264.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['tooth_missing','root_radius','tip_radius','tip_angle','phase','upper_phase','tooth_phase','wrong_side','equal_radii','height','counterbore_depth','equal_sections','taper','outer_radius','flat_offset','flat_missing','counterbore_radius','extra_hole']
    pm=['old_width','no_A_hatch','no_B_hatch','no_C_hatch','swap_sections','missing_A','missing_B','missing_C','reverse_A','reverse_B','reverse_C','wrong_height','wrong_a_station','wrong_b_station','wrong_counter_d','wrong_counter_depth','wrong_flat','wrong_outer','swap_vertex','cross_vertex_leaders','wrong_out_ra','wrong_counter_ra','wrong_tooth_ra','wrong_face_ra','swap_station_values','wrong_vertex_radius','wrong_phase_note','wrong_station_note','false_standard','field26_wrong_angle','field26_wrong_text','field26_missing']
    neg={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=__import__('pathlib').Path(tmp)
        for mode in modes:
            f=tmp/'bad.step';make_model(f,mode)
            try:check_model(f)
            except AssertionError as e:neg[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode in pm:
            f=tmp/'bad.pdf';render(step,f,mode)
            try:check_pdf(f,solid,gs)
            except (AssertionError,ValueError) as e:neg[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390))]:
            f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
            try:check_pdf(f,solid,gs)
            except (AssertionError,ValueError) as e:neg[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
    report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()
