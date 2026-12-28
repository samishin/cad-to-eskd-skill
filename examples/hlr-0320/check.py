"""Independent imported-solid and physical PDF audit; educational only."""
from pathlib import Path
import math,json,tempfile,hashlib
import cadquery as cq,fitz,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review
REQHASH='4042dfc18797b1a99f9085958c56ca6df95e4acf7875761d64262778b5776f50'
def need(q,msg):
    if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def nrm(a):return (-a[1],a[0])
def pol(c,r,a):return (c[0]+r*math.cos(a),c[1]+r*math.sin(a))
# Independent analytical fillets constructed from specified theoretical station intersections.
# Do not call source geometry midcurve, offset_arc, length, or station.
def analytic():
    k=[(24,0),(35,0),(48,7),(76,15),(95,0),(106,0)]
    bends=[];segments=[];last=k[0]
    for i,pt in enumerate(k[1:-1],1):
        p,q=k[i-1],k[i+1];a=math.atan2(pt[1]-p[1],pt[0]-p[0]);b=math.atan2(q[1]-pt[1],q[0]-pt[0]);turn=b-a
        u=(math.cos(a),math.sin(a));v=(math.cos(b),math.sin(b));d=4*math.tan(abs(turn)/2)
        start=plus(pt,u,-d);end=plus(pt,v,d);sign=1 if turn>0 else -1;center=plus(start,nrm(u),4*sign)
        alpha=math.atan2(start[1]-center[1],start[0]-center[0])
        need(eq(pol(center,4,alpha+turn),end),'analytical tangent agreement')
        segments.append((last,start,a));bends.append((center,alpha,turn,start,end,sign));last=end
    segments.append((last,k[-1],0))
    total=sum(math.dist(a,b) for a,b,_ in segments)+sum(4*abs(t) for _,_,t,*_ in bends)
    return segments,bends,total
def dist(q,a,b):
    v=minus(b,a);L=sum(x*x for x in v);t=max(0,min(1,sum(x*y for x,y in zip(minus(q,a),v))/max(L,1e-16)));return math.dist(q,plus(a,v,t))
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
    ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root')
    s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid integral sheet solid')
    segs,bends,L=analytic();volume=(130*80-78*46)*2+18*2*L-2*18*4
    need(abs(volume-s.Volume())<.00015,'analytic normal-thickness integral volume')
    highest=bends[2][0][1]+5
    bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,130,0,80,-1,highest),.0001),'actual envelope')
    fs=s.Faces();cyl=[]
    for f in fs:
        need(f.geomType() in ('PLANE','CYLINDER'),'actual analytic plane/cylinder faces only')
        if f.geomType()=='CYLINDER':
            z=BRepAdaptor_Surface(f.wrapped).Cylinder();c=z.Location().Coord();d=z.Axis().Direction().Coord();bb=f.BoundingBox()
            cyl.append((z.Radius(),c[0],c[2],abs(d[1]),bb.ymin,bb.ymax,f.Area()))
    expected=[]
    for center,_,turn,*_ in bends:
        for radius in (3,5):expected.append((radius,*center,1,31,49,radius*abs(turn)*18))
    need(len(cyl)==8 and all(sum(eq(q,w,.0001) for q in cyl)==1 for w in expected),'eight actual cylindrical bends, distinct addressed radius/axis/area')
    # Interior three straight spans between bends: exact planar faces paired at +/- normal thickness.
    planar_pairs=0
    for a,b,angle in segs[1:-1]:
        n=(-math.sin(angle),math.cos(angle));center=plus(a,minus(b,a),.5)
        for side in (-1,1):
            loc=plus(center,n,side);ar=math.dist(a,b)*18
            found=[f for f in fs if f.geomType()=='PLANE' and abs(f.Area()-ar)<.0001 and eq(f.Center().toTuple(),(loc[0],40,loc[1]),.0001) and eq(f.normalAt().toTuple(),(side*n[0],0,side*n[1]),.0001)]
            need(len(found)==1,'actual addressed parallel straight-face pair');planar_pairs+=1
    # True tangent edge witness independent coordinates from circular radii and straight tangent points.
    seams=[]
    for e in s.Edges():
        if e.geomType()!='LINE':continue
        p,q=e.startPoint(),e.endPoint()
        if abs(abs(q.y-p.y)-18)<.0001 and abs(p.x-q.x)<.0001 and abs(p.z-q.z)<.0001:
            seams.append((p.x,p.z,min(p.y,q.y),max(p.y,q.y)))
    expected_seams=[]
    for center,alpha,turn,*_ in bends:
        for radius in (3,5):
            for a in (alpha,alpha+turn):expected_seams.append((*pol(center,radius,a),31,49))
    need(all(sum(eq(q,w,.0001) for q in seams)==1 for w in expected_seams),'16 actual tangent bridge seam edges')
    # Normal thickness and true material/void on the author's exact straight/curved midline.
    normal=0;connect=0
    for a,b,angle in segs:
        n=(-math.sin(angle),math.cos(angle))
        for t in (.15,.35,.5,.65,.85):
            p=plus(a,minus(b,a),t)
            for y in (31.2,35,40,45,48.8):
                for off,inside in ((-1.08,False),(-.92,True),(0,True),(.92,True),(1.08,False)):
                    q=plus(p,n,off);need(s.isInside(V(q[0],y,q[1]),1e-7)==inside,'actual local straight normal thickness')
                    normal+=1
                connect+=1
    for center,alpha,turn,*_ in bends:
        for t in (.08,.2,.4,.6,.8,.92):
            for y in (31.2,35,40,45,48.8):
                for rad,inside in ((2.92,False),(3.08,True),(4,True),(4.92,True),(5.08,False)):
                    q=pol(center,rad,alpha+t*turn);need(s.isInside(V(q[0],y,q[1]),1e-7)==inside,'actual curved normal thickness')
                    normal+=1
                connect+=1
    windows=[0,0]
    for i,(y0,y1) in enumerate(((20,31),(49,66))):
        for x in (26.2,35,52,64,76,95,103.8):
            for y in (y0+.2,(y0+y1)/2,y1-.2):
                for z in (-.8,0,.8,4,10,14):
                    need(not s.isInside(V(x,y,z),1e-7),'two independently addressed unequal open windows');windows[i]+=1
    under=0
    for x in (50,58,64,70,78):
        for y in np.linspace(20.3,65.7,17):
            for z in (-.5,0,1.5,3):
                need(not s.isInside(V(x,y,z),1e-7),'connected void under raised bridge');under+=1
    # Flat panel margins and connection at both integral tails.
    for x,y in ((1,1),(129,79),(65,10),(65,70),(25,40),(105,40),(26.1,40),(103.9,40)):
        for z,inside in ((-.95,True),(0,True),(.95,True),(-1.05,False),(1.05,False)):
            need(s.isInside(V(x,y,z),1e-7)==inside,'actual flat-tail/base normal thickness')
    sections=views(s);areas=[]
    expected_areas=[2*L+96,68+36/math.cos(math.atan2(8,28))]
    for q,n,expected_area in zip(sections[2:],(1,3),expected_areas):
        loops=closed_loops(q['section']);need(len(loops)==n,'actual section material islands')
        actual=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops)
        need(abs(actual-expected_area)<.12,('analytic true section area',actual,expected_area));areas.append({'islands':n,'actual_area_mm2':actual,'analytic_mm2':expected_area})
    return s,sections,{'faces':len(fs),'one_valid_solid':True,'analytic_volume_mm3':volume,'imported_volume_mm3':s.Volume(),'actual_bend_cylinders':len(cyl),'actual_straight_faces':planar_pairs,'actual_tangent_seams':16,'normal_thickness_witnesses':normal,'continuous_midline_witnesses':connect,'two_unequal_window_void_witnesses':windows,'open_under_bridge_witnesses':under,'actual_section_areas':areas,'height_mm':highest-1}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0]
        verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
        lines=[];arrows=[];bins={};tr=p.get_texttrace()
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in x) for x in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
            if dr['type']=='f' and pts:arrows.append(pts)
        for a,b,w in lines:
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
        def exact(a,b,w):
            x,y=round(a[0]*10),round(a[1]*10)
            return any(abs(v-w)<.006 and eq(a,l,.035) and eq(b,r,.035) for dx in (-1,0,1) for dy in (-1,0,1) for l,r,v in bins.get((x+dx,y+dy),[]))
        def arrow(t,d,big=False):
            u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=nrm(u);w=.85 if big else .55
            pts=[t,plus(b,n,w),plus(b,n,-w)]
            need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
        def text(value,x,y,vertical=False):
            hits=[]
            for r in tr:
                if ''.join(chr(c[0]) for c in r['chars'])!=value:continue
                if vertical:loc=(r['chars'][0][2][0]/U,(r['bbox'][1]+r['bbox'][3])/2/U)
                else:loc=((r['bbox'][0]+r['bbox'][2])/2/U,r['chars'][0][2][1]/U)
                if eq(loc,(x,y),.16):hits.append(r)
            need(len(hits)==1,('addressed text',value,x,y))
            return hits[0]
        # Independent mappings and real HLR/cut segments from reimported STEP.
        F=lambda q:(50+2*q[0],115-2*q[1]);P=lambda q:(50+2*q[0],340-2*q[1]);A=lambda q:(420+2*q[0],145-2*q[1]);B=lambda q:(420+2*q[0],310-2*q[1])
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
        def black(q,r=1):
            x,y=[round(v*U*4) for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<150
        # Actual physically measured local image scales from .6 mm contour ink and imported HLR extent.
        # ROI encloses both old 3× and corrected 2×, independent of title or expected ruler length.
        def scale_witness(view,roi,origin):
            x0,y0,x1,y1=roi
            real=[(a,b) for a,b,w in lines if abs(w-.60)<.006 and all(x0<=q[0]<=x1 and y0<=q[1]<=y1 for q in (a,b))]
            need(real,'actual scale witness: missing contour vectors')
            q=[v for x in real for v in x];m=[v for line in view['sharp']+view['silhouette'] for v in line]
            obs=[min(x[0] for x in q),max(x[0] for x in q),min(x[1] for x in q),max(x[1] for x in q)]
            mb=[min(x[0] for x in m),max(x[0] for x in m),min(x[1] for x in m),max(x[1] for x in m)]
            sx=(obs[1]-obs[0])/(mb[1]-mb[0]);sy=(obs[3]-obs[2])/(mb[3]-mb[2])
            need(abs(sx-2)<.0005 and abs(sy-2)<.0005,('actual section physical scale',sx,sy))
            need(eq(obs,[origin[0]+2*mb[0],origin[0]+2*mb[1],origin[1]-2*mb[3],origin[1]-2*mb[2]],.035),'actual scale origin')
            need(all(black(plus(a,minus(b,a),.5)) for a,b in real),'actual scale contour ink')
            return {'observed_bbox_paper_mm':obs,'actual_model_bbox_mm':mb,'actual_scale_ratio_xy':[sx,sy],'contour_vectors':len(real)}
        scale_evidence={'A':scale_witness(gs[2]['full'],(415,85,825,185),(420,145)),'B':scale_witness(gs[3]['full'],(415,245,825,335),(420,310))}
        for q,r in [((420,143),(420,147)),((680,143),(680,147)),((420,308),(420,312)),((580,308),(580,312)),((482,284.777),(482,288.937)),((518,284.777),(518,288.937))]:
            need(exact(q,r,.6) and black(plus(q,minus(r,q),.5)),'actual scale/thickness or bridge boundary')
        counts=[];contour_raster_witnesses=0
        for fn,view in zip((F,P,A,B),(gs[0],gs[1],gs[2]['full'],gs[3]['full'])):
            cnt=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    aa,bb=fn(a),fn(b);need(exact(aa,bb,.6),'actual addressed HLR contour missing')
                    # Long visible strokes need multiple physical witnesses, otherwise a
                    # local white mask can evade a midpoint-only test.
                    n=max(1,math.ceil(math.dist(aa,bb)/.5))
                    for j in range(n):
                        need(black(plus(aa,minus(bb,aa),(j+.5)/n),0),'actual contour raster missing')
                        contour_raster_witnesses+=1
                    cnt+=1
            counts.append(cnt)
        # Complete cutting marks, no swapped view/section.
        for t,d in (((40,260),(0,-1)),((320,260),(0,-1)),((178,170),(-1,0)),((178,349),(-1,0))):
            n=(-d[1],d[0]);need(exact(plus(t,n,-4),plus(t,n,4),.8) and exact(plus(t,d,-13),t,.3),'physical section mark direction');arrow(t,d,True)
        for val,x,y in [('А',40,283),('А',328,271),('Б',203,173),('Б',203,352)]:text(val,x,y)
        texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr]
        need('А-А' in texts and 'Б-Б' in texts and not any(':' in q and q.startswith('(') for q in texts),'actual section title; same scale as main 2:1')
        # Actual dimension spans, extension starts and arrows.
        spans=[((50,65),(310,65)),((30,180),(30,340)),((50,370),(102,370)),((102,370),(258,370)),((350,300),(350,340)),((350,278),(350,300)),((350,242),(350,278)),((350,208),(350,242))]
        for a,b in spans:need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]))
        for a,b in [((50,113),(50,63)),((310,113),(310,63)),((50,180),(28,180)),((50,340),(28,340)),((50,340),(50,372)),((102,300),(102,372)),((258,300),(258,372)),((310,340),(352,340)),((258,300),(352,300)),((258,278),(352,278)),((258,242),(352,242)),((258,208),(352,208)),((420,143),(393,143)),((420,147),(393,147)),((395,135),(395,157))]:
            need(exact(a,b,.30),'dimension extension origin/unique address')
        arrow((395,143),(0,1));arrow((395,147),(0,-1));text('2',392.8,154,True)
        for val,x,y,vert in [('130',180,63.4,False),('80',28.2,260,True),('26',76,368.4,False),('78',180,368.4,False),('20',348.2,320,True),('11',348.2,289,True),('18',348.2,260,True),('17',348.2,225,True)]:text(val,x,y,vert)
        segs,bends,L=analytic();c,t,turn,*_=bends[2];tip=A(pol(c,3,t+turn/2));el=(tip[0]-12,176);end=(tip[0]-60,176)
        need(exact(tip,el,.30) and exact(el,end,.30),'true convex/concave bend radius leader address');arrow(tip,minus(tip,el));text('R3 (4 места)',(el[0]+end[0])/2,174.5)
        # Actual reference maximum rise endpoints and nominal construction table.
        h=c[1]+5;top=A((c[0],h));low=A((130,1));q=(708,top[1]);r=(708,143);need(exact(top,(710,top[1]),.3) and exact(low,(710,143),.3) and exact(q,r,.3),'actual reference rise dimension');arrow(q,(0,-1));arrow(r,(0,1))
        val=f'{h-1:.2f}'.rstrip('0').rstrip('.').replace('.',',')+'*';text(val,706.2,(top[1]+143)/2,True)
        xs=[420,456,525,594]
        rows=[['№','X, мм','Z, мм'],['1','35','0'],['2','48','7'],['3','76','15'],['4','95','0']]
        table=[]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):table.append(text(v,(xs[i]+xs[i+1])/2,365+j*10+6.6))
        for x in xs:need(exact((x,365),(x,415),.3),'table grid')
        for j in range(6):need(exact((420,365+j*10),(594,365+j*10),.3),'table grid')
        for q in table:
            for ch in q['chars']:
                if chr(ch[0]).isspace():continue
                x0,y0,x1,y1=[round(v*4) for v in ch[3]]
                need(np.sum(im[y0:y1,x0:x1]<140)>3,'actual table glyph masked')
        need('1. Толщина по нормали на всех участках.' in texts and '3. * Размеры для справок.' in texts and '6. Не для производства.' in texts,'explicit authority and scope technical notes')
        # Actual three separated islands B-B need full cut (§7.10); ensure rear-only lines.
        rear=[];hatches=[]
        for i,fn,plane in ((2,A,40),(3,B,64)):
            sec=[(a,b) for l in gs[i]['section'] for a,b in zip(l,l[1:])]
            full=[(a,b) for l in gs[i]['full']['sharp']+gs[i]['full']['silhouette'] for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
            rr=[]
            for a,b in full:
                for t in (.25,.5,.75):
                    q=plus(a,minus(b,a),t)
                    if min(dist(q,x,y) for x,y in sec)>.4:rr.append(fn(q))
            need(len(rr)>4 and all(black(q) for q in rr),'actual full cut rear-only raster');rear.append(len(rr))
            nn=[0,0];ink=[0,0]
            for x in np.arange(1,129,2) if i==2 else np.arange(1,79,2):
                for z in np.arange(-.5,15.7,.5):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
                    if min(dist((x,z),a,b) for a,b in full+sec)<.35:continue
                    j=int(s.isInside(V(x,plane,z) if i==2 else V(plane,x,z),1e-7))
                    nn[j]+=1;ink[j]+=black((X,Y),0)
            ratio=[ink[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.15,('actual hatch material/void',nn,ratio));hatches.append({'sample_counts':nn,'ratios':ratio})
        returncode={'actual_HLR_contour_segments':counts,'actual_contour_raster_witnesses':contour_raster_witnesses,'full_cut_rear_only_raster_points':rear,'actual_hatch_samples':hatches,'physical_angle_reference_only':True,'addressed_dimensions':10,'construction_table_cells':15,'selected_auxiliary':aux,'actual_section_scale':scale_evidence}
    if glyph:
        g=glyph_review(path);need(g['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');returncode['glyph_screen']=g
    return returncode
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('FALSE PASS '+label)
def main():
    step=ROOT/'SPURV-0320.step';pdf=ROOT/'SPURV-0320.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for m in ['length','width','window_x','window_first','window_second','equal_windows','bridge_shift','bridge_width','low_height','high_height','swap_heights','separate_bridge','bend_radius','bridge_thickness','thickness','bridge_missing','window_filled']:
            f=t/(m+'.step');make_model(f,m);negative.append(reject(lambda:check_model(f),m))
        for m in ['removed_B','missing_hatch','reverse_A','wrong_caption','wrong_length','wrong_width','wrong_window_len','wrong_window_a','wrong_window_b','wrong_bridge_width','wrong_t','wrong_radius_address','wrong_r','wrong_rise_ref','wrong_table','wrong_tt','thin_old','old_mark_collision','old_scale_3x','label_only_2x']:
            f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
        for m,box in [('mask_table',(476,385,510,392)),('mask_cut',(440,142.4,460,147.6)),('mask_cut_small',(440.8,142.4,442,143.6))]:
            f=t/(m+'.pdf')
            with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
            negative.append(reject(lambda:check_pdf(f,s,g),m))
        repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
    report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
