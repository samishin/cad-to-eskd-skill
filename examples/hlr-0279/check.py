"""Actual BRep, vector/raster drawing and independent local section review."""
from geometry import ROOT,R,sha,model
from check_model import check_model
from drawing import render,actual,U
from paper_form1_layout import verify_form1
from field26 import check as verify26
from locality import inspect as verify_aux
import math,fitz,numpy as np,json,tempfile,sys
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_pdf(path,g,f,t,cut):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0279',name='Пружина коническая',scale='4:1',material='',revision='01',blank_organization=True)
    verify26(p,'СПУРВ.0279');verify_aux(p,302)
    bins={};arrows=[];thick=[];circles=[]
    for dr in p.get_drawings():
        w=(dr.get('width') or 0)/U;pts=[]
        if len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']):circles.append((tuple(v/U for v in dr['rect']),w))
        for it in dr['items']:
            if it[0]!='l':continue
            a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
            if abs(w-.6)<.004:thick.append((a,b))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('physical arrow',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(220+4*q[0],170-4*q[1]);T=lambda q:(220+4*q[0],380-4*q[1]);A=lambda q:(480+4*q[0],170-4*q[1]);B=lambda q:(480+10*q[0],330-10*q[1]);counts=[];raster_counts=[]
    S=g['section']
    for fn,rows in ((F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,cut['full']['sharp']+cut['full']['silhouette']),(B,[S['local_section_points']])):
        n=0;nr=0
        for row in rows:
            for a,b in zip(row,row[1:]):
                if math.dist(a,b)<1e-8:continue
                q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour',q,r));n+=1
                if math.dist(q,r)>.15:need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));nr+=1
        counts.append(n);raster_counts.append(nr)
    need(len(S['full_section_loops'])==8,'all eight actual loop sections')
    pts=[q for row in f['sharp']+f['silhouette'] for q in row]
    lo=min(pts,key=lambda q:q[1]);hi=max(pts,key=lambda q:q[1]);p0,p1=F(lo),F(hi)
    bb=g['actual_bbox_mm'];need(abs((hi[1]-lo[1])-(bb[5]-bb[4]))<.01 and round(bb[5]-bb[4],3)==27.573,'actual envelope rounded reference')
    for q,r in [(p1,(87,p1[1])),(p0,(87,p0[1])),((89,p1[1]),(89,p0[1]))]:need(exact(q,r,.30),'envelope dimension and extension')
    arr((89,p1[1]),(0,-1));arr((89,p0[1]),(0,1))
    # Section line physically in the plane shown edge-on in front.
    c=S['center'];n=S['normal'];need(abs(n[1])<1e-10,'edge-on section plane')
    cx,cy=F((c[0],c[2]));d=(-n[0],n[2]);tg=(n[2],n[0])
    for y in (54,190):
        x=cx+(y-cy)*tg[0]/tg[1];dx,dy=d
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section trace terminal')
        need(exact((x-12*dx,y-12*dy),(x,y),.30),'section shaft');arr((x,y),d,5.5,5.5*math.tan(math.radians(17.5)))
    need(any(eq(r,(470,160,490,180),.03) and abs(w-.30)<.004 for r,w in circles),'physical detail circle on real selected loop')
    for q,r in [((465,330),(465,367)),((495,330),(495,367)),((465,365),(495,365))]:need(exact(q,r,.30),'wire section diameter extension')
    arr((465,365),(-1,0));arr((495,365),(1,0))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('27,573*',85,(p0[1]+p1[1])/2),('А-А',545,51),('Б',480,297),('(10:1)',499,297),('⌀3',480,361)]:
        trace(txt,x,y)
    for (x,y),el,end,l in [((14,0),(253,363),(235,363),'К1'),((0,27),(250,248),(271,248),'К2')]:
        pt=T((x,y));need(exact(pt,el,.30) and exact(el,end,.30),'actual cap centre leader');m=math.dist(pt,el);arr(pt,((pt[0]-el[0])/m,(pt[1]-el[1])/m));trace(l,(el[0]+end[0])/2,el[1]-3)
        need(any(math.dist((x,y),q[:2])<1e-5 for q in g['end_caps']),'actual cap centre')
    rows=[('Параметр','Значение'),('Радиус осевой линии К1, мм','14'),('Радиус осевой линии К2, мм','27'),('Число оборотов','4,25'),('Направление навивки','Правая'),
        ('Шаг средней зоны, мм','6'),('Шаг в начале К1, мм','3,5'),('Шаг в конце К2, мм','4,5'),('Начальный переход, оборотов','0,35'),('Конечный переход, оборотов','0,65'),
        ('Высота осевой линии*, мм','24,575'),('Длина осевой линии*, мм','548,156'),('Диаметр проволоки','Элемент Б')]
    need(abs(g['analytic_length_mm']-548.156)<.0005,'actual reference length')
    for x in (580,748,825):need(exact((x,263),(x,393),.30),'physical table column')
    for i in range(len(rows)+1):need(exact((580,263+10*i),(825,263+10*i),.30),'physical table row')
    for i,row in enumerate(rows):
        for j,txt in enumerate(row):trace(txt,[664,786.5][j],268+10*i)
    for txt in ['1. Виды и разрез — геометрические проекции STEP.','    Не условное изображение по ГОСТ 2.401-68.','2. К1 — начало; К2 — конец осевой линии.','3. Радиус оси навивки меняется линейно.','4. На переходах p=pа+(pб-pа)(3u²-2u³),','    u — доля перехода, от 0 до 1.','5. * Размеры для справок.','6. Материал, допуски, рабочие свойства','    и технология не заданы. Не для производства.']:
        need(any(''.join(chr(c[0]) for c in r['chars'])==txt for r in trs),('TT identity',txt))
    # Physically printed hatch at an interior station of every true removed loop,
    # away from contour, external marker and nearby void.
    hc=0
    for loop in S['full_section_loops']:
        center=np.mean(np.array(loop[:-1]),axis=0);x,y=A(center);yy=4*round((x+y)/4)-x
        need(black((x,yy)),'hatch of distinct true loop');hc+=1
    for q in ((.5,.4),(-.7,.3),(.4,-.8)):
        x,y=B(q);yy=4*round((x+y)/4)-x;need(black((x,yy)),'local enlarged hatch');hc+=1
    for q in ((2,2),(-2,-2),(2,-2)):
        x,y=B(q);need(not black((x,y)),'local outside wire has no hatch')
    return {'native_contour_segments':counts,'selected_raster_segments':raster_counts,'section_loops':8,'full_cut_actual_rear_contours':True,'actual_envelope_height_ref_mm':27.573,'distinct_table_cells':26,'section_arrows':2,'end_cap_addresses':2,'actual_hatch_regions':hc,'wire_section_diameter_mm':3}
def main():
    step=ROOT/'SPURV-0279.step';pdf=ROOT/'SPURV-0279.pdf';g,f,t,cut=actual(str(step.resolve()),sha(step));p=check_pdf(pdf,g,f,t,cut)
    if '--light' in sys.argv:print(p);return
    rows=[]
    def reject(fn,l):
        try:fn()
        except (AssertionError,ValueError,RuntimeError) as e:rows.append([l,str(e)[:200]])
        else:raise AssertionError('accepted '+l)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t0=Path(td)
        for label in ('start_radius','end_radius','wire','turns','hand','mid_pitch','start_pitch','end_pitch','start_ramp','end_ramp','inverse','swap_end_ramps','redistributed'):
            b=t0/'bad.step';model(b,label);reject(lambda:check_model(b,cut=False,gap=False),label)
        for label in ('missing_outer_contour','wrong_height','wrong_trace','A_section_only','missing_section_loop','no_hatch','wrong_wire','wrong_end_label','wrong_hand','wrong_turns','swap_end_ramps','wrong_radius','wrong_pitch','wrong_law','invent_force'):
            b=t0/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,g,f,t,cut),label)
        b=t0/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
