from terminal_tick import audit_pdf
from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='ece35e245a1a149128f714d9de2e751e1eb3d77e369a9fa8733ebe45d42703ad'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
P=[]
for c in (-105,-75,-45,-15,15,45,75,105):
    for k,j in [(-15,48),(-9,48),(-4,42),(4,42),(9,48),(15,48)]:
        q=polar(j,c+k)
        if not P or math.dist(P[-1],q)>1e-8:P.append(q)
def material(x,y,z):
    a=math.degrees(math.atan2(y,x));r=math.hypot(x,y)
    if not 0<z<18 or not -120<a<120 or not r<(64 if z<6 else 60):return False
    d=(math.cos(math.radians(a)),math.sin(math.radians(a)))
    for p,q in zip(P,P[1:]):
        if math.degrees(math.atan2(p[1],p[0]))-1e-7<=a<=math.degrees(math.atan2(q[1],q[0]))+1e-7:
            u=(q[0]-p[0],q[1]-p[1]);den=d[0]*u[1]-d[1]*u[0];rr=(p[0]*u[1]-p[1]*u[0])/den;break
    else:raise AssertionError('missing ray intersection')
    return r>rr and all(math.dist((x,y),c)>3 for c in ((0,-54),(54,0),(0,54)))
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==50,'one solid 50 faces')
    inner=sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(P,P[1:]))/2
    vol=math.radians(240)/2*(64**2*6+60**2*12)-inner*18-3*math.pi*3**2*18
    need(abs(vol-s.Volume())<1e-6,'analytic volume')
    cyl=[]
    for f in s.Faces():
        a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=a.Cylinder();cyl.append((c.Radius(),*c.Location().Coord()[:2],bb.zmin,bb.zmax));need(abs(c.Axis().Direction().Z())>1-1e-8,'cylinder direction')
        else:need(f.geomType()=='PLANE','actual planar tooth sides')
    exp=[(64,0,0,0,6),(60,0,0,6,18),(3,0,-54,0,18),(3,54,0,0,18),(3,0,54,0,18)]
    need(len(cyl)==5 and all(any(eq(r,w) for r in cyl) for w in exp),'outer step and hole addresses')
    vertices=[v.toTuple() for v in s.Vertices()]
    need(all(any(eq((x,y,z),q) for q in vertices) for x,y in P for z in (0,18)),'actual addressed tooth vertices both end faces')
    top=[]
    for e in s.Edges():
        q,r=e.startPoint().toTuple(),e.endPoint().toTuple()
        if e.geomType()=='LINE' and abs(q[2]-18)<1e-7 and abs(r[2]-18)<1e-7:top.append((q[:2],r[:2]))
    need(all(any((eq(p,a) and eq(q,b)) or (eq(p,b) and eq(q,a)) for a,b in top) for p,q in zip(P,P[1:])),'actual straight tooth segments, not arc or involute')
    tips=[(a,b) for a,b in top if abs(math.hypot(*a)-42)<1e-6 and abs(math.hypot(*b)-42)<1e-6]
    actual=sorted(math.degrees(math.atan2(a[1]+b[1],a[0]+b[0])) for a,b in tips)
    need(eq(actual,[-105,-75,-45,-15,15,45,75,105]),'eight inward tip chords, actual centers')
    probes=[]
    for a in range(-178,179,3):
        for r in (35,41.8,43.2,46.6,48.2,51.4,55.6,59.7,60.3,63.8,64.2):
            for z in (2,7,17):probes.append((*polar(r,a+.13),z))
    for cx,cy in ((0,-54),(54,0),(0,54)):
        for a in range(0,360,15):
            for r in (2.9,3.1):
                for z in (2,7,17):
                    dx,dy=polar(r,a);probes.append((cx+dx,cy+dy,z))
    need(all(s.isInside(V(*q),1e-6)==material(*q) for q in probes),'addresses, real interruption, through-hole probes')
    return s,{'faces':50,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'actual_cylinder_addresses':5,'actual_tooth_vertices_both_ends':2*len(P),'actual_straight_tooth_edges':len(P)-1,'actual_tooth_centers_deg':actual,'actual_teeth':8,'full_circle_count_reference_only':12,'material_void_probes':len(probes)}
def check_pdf(path,s,gs):
    audit_pdf(path,'0262')
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0262',name='Венец с разрывом сектора',scale='2:1',material='',revision='01',blank_organization=True)
    aux=check_aux(p,'СПУРВ.0262')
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
    def leader(t,e,end):
        need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');m=math.dist(t,e);arr(t,((t[0]-e[0])/m,(t[1]-e[1])/m))
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q,r=2):
        x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
    F=lambda q:(225+2*q[0],110-2*q[1]);T=lambda q:(225+2*q[0],290-2*q[1]);A=lambda q:(505+2*q[0],110-2*q[1]);dc=polar(46,15);D=lambda q:(646+5*(q[0]-dc[0]),218-5*(q[1]-dc[1]))
    t,f,a=gs;counts=[]
    for fn,g in ((T,t),(F,f),(A,a['full'])):
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for q,r in zip(P[20:26],P[21:26]):
        q,r=D(q),D(r);need(exact(q,r,.6) and all(black((q[0]+(r[0]-q[0])*v,q[1]+(r[1]-q[1])*v)) for v in (.01,.2,.4,.6,.8,.99)),'actual visible enlarged tooth segment')
    for x in (145,375):
        need(exact((x,302),(x,290),.30),'cut mark');arr((x,290),(0,-1))
    for q,r in [((136,74),(136,110)),((391,98),(391,110))]:
        need(exact(q,r,.30),'dimension span');arr(q,(0,-1));arr(r,(0,1))
    for q,r in [((165,74),(134,74)),((161,110),(134,110)),((353,98),(393,98)),((353,110),(393,110))]:need(exact(q,r,.30),'extension from actual edge')
    traces=p.get_texttrace()
    def traced(tx,xy,baseline=False):
        matches=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
        need(len(matches)==1,('addressed text',tx,xy));return matches[0]
    targets=[('А-А',(545,53.197)),('Б',(377,218.697)),('Б (5:1)',(646,128.197)),('А',(145,307.197)),('А',(375,307.197)),('18',(133.298,92)),('6',(388.298,104)),('0',(218,281.099)),('0°',(362,283.099)),('К1',(107,421.599)),('К2',(105,152.599)),('R64',(394.628,385.107)),('R60',(378.848,179.61)),('1',(261.5,432.599)),('2',(398,327.599)),('3',(261,152.599))]
    for tx,xy in targets:traced(tx,xy)
    for az,e,end in [(-120,(120,424),(94,424)),(120,(118,155),(92,155))]:leader(T(polar(55,az)),e,end)
    for az,rad,dist,endx in [(-35,64,170,425),(40,60,168,404)]:
        e=(225+dist*math.cos(math.radians(az)),290-dist*math.sin(math.radians(az)));leader(T(polar(rad,az)),e,(endx,e[1]))
    for az,e,end in [(-90,(249,435),(274,435)),(0,(383,330),(413,330)),(90,(249,155),(273,155))]:
        x,y=polar(54,az);leader(T((x+3/math.sqrt(2),y-3/math.sqrt(2))),e,end)
    source=T(dc);q=(source[0]+29/math.sqrt(2),source[1]-29/math.sqrt(2))
    need(exact(q,(365,222),.30) and exact((365,222),(389,222),.30),'detail source leader')
    for k in range(32):
        th=2*math.pi*k/32;need(black((source[0]+29*math.cos(th),source[1]+29*math.sin(th))),'source circle visible')
    for i,(q,(dx,dy)) in enumerate(zip(P[20:26],[(-15,8),(-17,5),(-15,8),(-17,-3),(15,-4),(15,-6)])):
        x,y=D(q);e=(x+dx,y+dy);need(exact((x,y),e,.30),'vertex address leader');traced(str(i+1),(e[0]+(-5 if dx<0 else 5),e[1]+.599))
    for tip,el,val in [(D(tuple((x+y)/2 for x,y in zip(polar(42,11),polar(42,19)))),(557,183),'3,2'),(A((50.5,18)),(568,55),'1,6'),(A((57,10)),(688,145),'3,2'),(A((60,15)),(680,65),'3,2')]:
        need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el;traced('Ra '+val,(x+5,y-2.7),True)
        for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
    tables=[([457,487,524,565,612],320,[('№','φ, град','R, мм','⌀, мм'),('1','-90','54','6±0,1'),('2','0','54','6±0,1'),('3','90','54','6±0,1')]),([632,658,712,738,800],320,[('№','φ, град','№','φ, град'),('1','-105','5','15'),('2','-75','6','45'),('3','-45','7','75'),('4','-15','8','105')]),([457,505,555,605],386,[('Вершина','δ, град','R, мм'),('1','-15','48'),('2','-9','48'),('3','-4','42'),('4','4','42'),('5','9','48'),('6','15','48')])]
    cells=0
    for cols,y,rows in tables:
        for x in cols:need(exact((x,y),(x,y+9*len(rows)),.30),'table vertical grid')
        for i in range(len(rows)+1):need(exact((cols[0],y+9*i),(cols[-1],y+9*i),.30),'table horizontal grid')
        for i,row in enumerate(rows):
            for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,y+5.599+9*i));cells+=1
    notes=['1. К1: φ=-120°; К2: φ=120°. Отсчет против часовой','    стрелки от луча 0° на виде сверху, центр 0.','2. δ — угол от оси зуба; вершины 1–6 соединить','    прямыми, крайние вершины соседних зубьев общие.','3. Фактически 8 зубьев; шаг осей 30°; условный','    полный круг: 12* зубьев. Разрыв: 120°.','4. * Для справок. Профиль авторский, не эвольвентный.','5. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','6. Материал, технология не заданы. Не для производства.']
    for i,tx in enumerate(notes):
        r=traced(tx,(652,453+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
    hc=vc=0
    for x in (49,50,58,59,61,62,63):
        for z in (2,4,8,12,16):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;z=(110-yy)/2
            if (48<x<51 or 57<x<64) and material(x,0,z):need(black((xx,yy)),('section material hatch',x,z));hc+=1
    for x in (52,54,56):
        for z in (3,7,11,15):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx
            need(not black((xx,yy)),('hole hatch stop',x,z));vc+=1
    need(hc>12,'hatch witnesses')
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'detail_true_segments':5,'detail_vertex_addresses':6,'hatch_witnesses':hc,'hole_void_witnesses':vc,'addressed_Ra':4,'dimension_and_section_text_count':len(targets),'table_cells':cells,'paper_mode_thin_mm':.30,'auxiliary':aux}
def main():
    from glyph_audit import review_layer_pair
    step=ROOT/'SPURV-0262.step';pdf=ROOT/'SPURV-0262.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['tooth_missing','tip_radius','tip_width','tooth_phase','wrong_side','root_radius','swapped_tooth','arc_flank','sector_start','sector_end','step_height','height','lower_radius','upper_radius','full_circle','hole_missing','hole_radius','hole_phase','hole_diameter','hole_blind','extra_hole']
    pm=['old_width','no_hatch','wrong_detail_address','wrong_scale','missing_cut','reverse_cut','wrong_height','wrong_step','wrong_lower_r','wrong_upper_r','swap_hole_address','wrong_teeth_ra','wrong_face_ra','wrong_hole_ra','wrong_outer_ra','swap_hole_azimuth','swap_tooth_centers','wrong_vertex','swap_vertex_labels','wrong_count','wrong_hypothetical_count','normative_claim']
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
            except AssertionError as e:neg[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390))]:
            f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
            try:check_pdf(f,solid,gs)
            except AssertionError as e:neg[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
    report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()
