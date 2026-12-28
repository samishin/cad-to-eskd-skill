from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='fe7cfa62e6ea15c8de1a559c9aadb004670d8079f186bc1786037857645cb230'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
UP=[(-24,-16),(24,-16),(-4,20)];LO=[(-15,-10),(15,-10),(-2.5,12.5)]
def tri(x,y,pts):
    side=[(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a,b in zip(pts,pts[1:]+pts[:1])]
    return min(side)>0
def material(x,y,z):
    solid=(-50<x<50 and -40<y<40 and 0<z<8) or (-35<x<35 and -28<y<28 and 8<z<40)
    solid|=(35<x<49 and -21<y<-13 and 8<z<26-(x-35)*18/14)
    solid|=(-49<x<-35 and 10<y<22 and 8<z<20-(-x-35)*12/14)
    solid|=(-27<x<-5 and -39<y<-28 and 8<z<14) or (6<x<34 and 28<y<38 and 8<z<17)
    return bool(solid and not (z>30 and tri(x,y,UP)) and not (z>16 and tri(x,y,LO)))
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==33,'one solid 33 faces')
    v=100*80*8+70*56*32+14*18*8/2+14*12*12/2+22*11*6+28*10*9-(48*36/2*10+30*22.5/2*14)
    need(abs(v-s.Volume())<1e-6,'analytic volume')
    need(all(f.geomType()=='PLANE' for f in s.Faces()),'actual analytic planes')
    verts=[p.Center().toTuple() for p in s.Vertices()]
    expected=[]
    for x in (-50,50):
        for y in (-40,40):
            for z in (0,8):expected.append((x,y,z))
    for x in (-35,35):
        for y in (-28,28):expected.append((x,y,40))
    for pts,zz in ((UP,(30,40)),(LO,(16,30))):
        expected.extend((x,y,z) for x,y in pts for z in zz)
    for sign,ys,h in ((1,(-21,-13),26),(-1,(10,22),20)):
        expected.extend((sign*35,y,h) for y in ys);expected.extend((sign*49,y,8) for y in ys)
    for xs,ys,z in (((-27,-5),(-39,-28),14),((6,34),(28,38),17)):
        expected.extend((x,y,z) for x in xs for y in ys)
    for q in expected:need(any(eq(q,p) for p in verts),('addressed CAD vertex',q))
    # Full independent classification away from coincident faces and explicit local probes.
    probes=[]
    for z in (1.2,7.8,8.2,13.8,14.2,15.8,16.2,18.3,25.8,26.2,29.8,30.2,39.8):
        for x in (-49.3,-43.1,-38.7,-34.2,-26.4,-15.3,-5.7,0.3,6.4,14.7,23.3,34.4,38.1,42.4,49.2):
            for y in (-39.2,-33.5,-27.9,-20.4,-13.3,-9.6,0.7,10.3,16.8,22.3,28.4,33.2,39.2):probes.append((x,y,z))
    # Local station witnesses both sides of the actual slopes and chamber walls, same-volume swaps.
    for sign,ys,h in ((1,(-20,-14),26),(-1,(11,21),20)):
        for x in (36,40,44,48):
            z=h-(x-35)*(h-8)/14
            for y in ys:
                for dz in (-.05,.05):probes.append((sign*x,y,z+dz))
    for pts,z in ((UP,35),(LO,23)):
        for a,b in zip(pts,pts[1:]+pts[:1]):
            dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy)
            for u in (.15,.45,.75):
                x,y=a[0]+u*dx,a[1]+u*dy
                for t in (-.08,.08):probes.append((x-dy/m*t,y+dx/m*t,z))
    for x,y,z in probes:need(s.isInside(V(x,y,z),1e-6)==material(x,y,z),('material/void address',x,y,z))
    return s,{'faces':33,'analytic_volume_mm3':v,'imported_volume_mm3':s.Volume(),'addressed_vertices':len(expected),'material_void_probes':len(probes),'independent_rib_volume_mm3':[1008,1008]}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0245',name='Корпус с треугольной камерой',scale='2:1',material='',revision='01',blank_organization=True)
    lines=[];arrows=[];rects=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
            elif it[0]=='re':rects.append(tuple(v/U for v in it[1]))
        if dr['type']=='f' and pts:arrows.append(pts)
    expected_rect=[(8,302,20,362),(8,362,20,422),(8,444,20,479),(8,479,20,504),(8,504,20,529),(8,529,20,564),(8,564,20,589)]
    actual_rect=[r for r in rects if abs(r[0]-8)<.03 and abs(r[2]-20)<.03];need(len(actual_rect)==7 and all(any(eq(r,w,.03) for r in actual_rect) for w in expected_rect),'auxiliary fields correct from lower frame')
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q):
        x,y=(round(v*U*4) for v in q);return im[y-2:y+3,x-2:x+3].min()<90
    f,t,a,d=gs;F=lambda q:(345+2*q[0],180-2*q[1]);T=lambda q:(345+2*q[0],335-2*q[1]);A=lambda q:(635+2*q[0],180-2*q[1]);D=lambda q:(130+2*q[0],180-2*q[1]);counts=[]
    for fn,g in ((F,f),(T,t),(A,a['full']),(D,d)):
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    # Paper mode exact for all actual geometry drawing paths, no .20/.22 thin variant in hatch, dims, section, tables.
    need(not any(0<w<.298 for q,r,w in lines if 20<q[0]<836 and 60<q[1]<530 and 20<r[0]<836 and 60<r[1]<530),'paper thin width')
    for x in (232,458):
        need(exact((x-3,335),(x+3,335),.8),'section stroke');need(exact((x,347),(x,335),.30),'section shaft');arr((x,335),(0,-1))
    spans=[((245,207),(445,207)),((275,84),(415,84)),((245,195),(275,195)),((225,164),(225,180)),((468,100),(468,180)),((50,207),(210,207)),((74,84),(186,84)),((50,195),(74,195)),((521,120),(521,180)),((748,148),(748,180))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for q,r in [((245,180),(245,209)),((445,180),(445,209)),((275,100),(275,82)),((415,100),(415,82)),((245,180),(245,197)),((275,100),(275,197)),((245,164),(223,164)),((245,180),(223,180)),((415,100),(470,100)),((445,180),(470,180)),((50,180),(50,209)),((210,180),(210,209)),((74,100),(74,82)),((186,100),(186,82)),((50,180),(50,197)),((74,100),(74,197)),(A((-15.1111111111,30)),(519,120)),((535,180),(519,180)),(A((7.2222222222,16)),(750,148)),((735,180),(750,180))]:need(exact(q,r,.30),('dimension extension address',q,r))
    traces=p.get_texttrace()
    def traced(tx,xy,baseline=False):
        matches=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
        need(len(matches)==1,('addressed text',tx,xy));return matches[0]
    targets=[('А-А',(635,70.2)),('100',(345,204.5)),('70',(345,81.5)),('15',(260,192.5)),('8',(222.3,172)),('40',(465.3,140)),('80',(130,204.5)),('56',(130,81.5)),('12',(62,192.5)),('X',(272,433.6)),('Y',(227,388.1)),('0',(234,423.1)),('А',(232,351.2)),('А',(458,351.2)),('30',(518.3,150)),('16',(745.3,164))]
    for tx,xy in targets:traced(tx,xy)
    # Coordinate origin points and direction arrows physically tied to base corner projections.
    for q,r in [((245,420),(245,438)),((240,415),(222,415)),((245,433),(268,433)),((227,415),(227,392))]:need(exact(q,r,.30),('coordinate origin',q,r))
    arr((268,433),(1,0));arr((227,392),(0,-1))
    # Feature addresses: exact target + direction on actual projected vertices or interior of pads/ribs.
    for xyz,bend,end,label in [((-24,-16),(303,387),(325,387),'В1'),((24,-16),(387,387),(365,387),'В2'),((-4,20),(324,272),(306,272),'В3'),((-15,-10),(325,340),(337,340),'В4'),((15,-10),(363,350),(351,350),'В5'),((-2.5,12.5),(357,312),(373,312),'В6'),((42,-17),(453,368),(480,368),'Р1'),((-42,16),(237,293),(215,293),'Р2'),((-16,-33),(299,426),(281,426),'П1'),((20,33),(397,239),(415,239),'П2')]:
        q=T(xyz);need(exact(q,bend,.30) and exact(bend,end,.30),'addressed feature leader');m=math.dist(q,bend);arr(q,((q[0]-bend[0])/m,(q[1]-bend[1])/m));traced(label,((bend[0]+end[0])/2,bend[1]-2.4))
    for tip,el,val in [(F((-16,14)),(307,139),'1,6'),(D((33,17)),(204,119),'3,2'),(A((-15.1111111111,35)),(615,90),'3,2'),(A((3,16)),(650,88),'1,6')]:
        need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el
        for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'Ra physical sign')
        traced('Ra '+val,(x+5,y-2.7),True)
    # Exact coordinate cells verified against independent nominal design coordinates.
    cells=0
    for cols,y,rows,title in [([525,555,590,625],248,[('Верш.','X, мм','Y, мм')]+[(f'В{i+1}',str(x+50).replace('.0','').replace('.',','),str(y+40).replace('.0','').replace('.',',')) for i,(x,y) in enumerate(UP+LO)],'Координаты вершин камеры'),([525,554,594,634,674,714,754],343,[('Поз.','X1, мм','X2, мм','Y1, мм','Y2, мм','Z, мм'),('Р1','85','99','19','27','26'),('Р2','1','15','50','62','20'),('П1','23','45','1','12','14'),('П2','56','84','68','78','17')],'Координаты ребер и площадок')]:
        for x in cols:need(exact((x,y),(x,y+9*len(rows)),.30),'table vertical grid')
        for i in range(len(rows)+1):need(exact((cols[0],y+9*i),(cols[-1],y+9*i),.30),'table horizontal grid')
        for i,row in enumerate(rows):
            for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,y+5.6+9*i));cells+=1
    notes=['1. Координаты X, Y от кромок основания (вид сверху).','    Z от нижнего торца основания.','2. Р1 и Р2: Z в корне ребра; низ на плоскости основания.','    П1 и П2: Z верхних плоскостей площадок.','3. В1–В3 верхний профиль; В4–В6 нижний профиль.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
    for i,tx in enumerate(notes):
        r=traced(tx,(652,465+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
    hc=vc=0
    for z in (3,6,10,14,18,22,26,34,38):
        for x in (-29,-25,0,25,29):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;actualz=(180-yy)/2
            if material(x,0,actualz):need(black((xx,yy)),('material hatch',xx,yy));hc+=1
    for z in (20,24,28,34,38):
        for x in (-7,-5,1):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;actualz=(180-yy)/2
            # Back-wall contour at x=-2.5 (lower) or -4 (upper); avoid those real full-cut lines.
            if abs(x+4)<.1 and z>30:continue
            if abs(x+2.5)<.2 and z<30:continue
            if not material(x,0,actualz):need(not black((xx,yy)),('void hatch stop',xx,yy));vc+=1
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'hatch_material_witnesses':hc,'void_witnesses':vc,'addressed_Ra':4,'dimension_and_section_text_count':len(targets),'table_cells':cells,'addressed_feature_leaders':10,'paper_mode_thin_mm':.30}
def main():
    from glyph_audit import review_layer_pair
    step=ROOT/'SPURV-0245.step';pdf=ROOT/'SPURV-0245.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'] and glyph['all_text_runs']==119,'physical glyph overlaps')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['base_length','base_thickness','body_width','body_height','swapped_rib_shapes','right_rib_shift','left_rib_height','right_rib_missing','right_rib_extent','pad1_shift','pad2_height','pad2_width','pad1_missing','upper_same_area','lower_same_area','lower_shift','upper_shift','upper_vertex','lower_vertex','mirror_chambers','upper_depth','lower_depth','through_floor','lower_missing']
    pm=['no_hatch','wrong_cut_direction','missing_cut_mark','base_wrong','body_wrong','base_height_wrong','body_height_wrong','width_wrong','vertex_label_swap','rib_label_swap','upper_depth_wrong','lower_depth_wrong','pad1_ra_wrong','pad2_ra_wrong','wall_ra_wrong','floor_ra_wrong','vertex_table_swap','rib_table_swap','pad_table_wrong','wrong_coordinate_note','old_width']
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
        f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(570*U,258*U,575*U,265*U),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
        try:review_layer_pair(f,f)
        except AssertionError as e:negatives['white_mask']=str(e)
        else:raise AssertionError('accepted mask')
        f=tmp/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'PDF exact repeat')
    report={'status':'pass','designation':'СПУРВ.0245','step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'geometry':m,'pdf':p,'negative_cases':len(negatives),'negatives':negatives,'pdf_exact_repeat':True,'glyph_audit':glyph}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
