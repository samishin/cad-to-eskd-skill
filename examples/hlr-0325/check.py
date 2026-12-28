"""Independent actual imported BRep and physical PDF audit; no normative engagement."""
from pathlib import Path
import math,json,tempfile,io
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
import cadquery as cq,fitz,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
from centerlines import center_segments
REQHASH='3ed226e91ea3e3560e6c80f69396fd9e685669c68e7b95ff3e4fa0e364ce604a'
def need(q,msg):
    if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def pol(c,r,a):return (c[0]+r*math.cos(a),c[1]+r*math.sin(a))
def dist(q,a,b):
    v=minus(b,a);L=sum(x*x for x in v);t=max(0,min(1,sum(x*y for x,y in zip(minus(q,a),v))/max(L,1e-16)));return math.dist(q,plus(a,v,t))
def analytic():
    # Independent center construction from six external tangencies, not geometry.nominal_arcs.
    b=7.5+math.sqrt(18**2-(15*math.sin(math.pi/3))**2)
    cv=[pol((0,0),15,i*2*math.pi/3) for i in range(3)]
    cc=[pol((0,0),b,(i+.5)*2*math.pi/3) for i in range(3)]
    def touch(c,d,r):need(abs(math.dist(c,d)-18)<1e-10,'independent tangent centers');return plus(c,norm(minus(d,c)),r)
    arcs=[]
    for i in range(3):
        c,d=cv[i],cc[i];p=touch(c,cc[(i-1)%3],8);q=touch(c,d,8);e=touch(d,cv[(i+1)%3],10)
        for center,a,z,r,sign in ((c,p,q,8,1),(d,q,e,10,-1)):
            t0=math.atan2(a[1]-center[1],a[0]-center[0]);t1=math.atan2(z[1]-center[1],z[0]-center[0])
            delta=(t1-t0)%(2*math.pi) if sign>0 else -((t0-t1)%(2*math.pi))
            need(0<abs(delta)<math.radians(240),'selected true arc extent')
            arcs.append((center,r,sign,t0,delta,a,z))
    for k,i in enumerate(arcs):
        j=arcs[(k+1)%6];need(eq(i[-1],j[-2]),'closed tangent endpoints')
        n1=norm(minus(i[-1],i[0]));n2=norm(minus(j[-2],j[0]))
        need(abs(sum(a*b for a,b in zip(n1,n2))+1)<1e-8,'opposed radial normals at external tangency')
    area=sum((c[0]*(q[1]-p[1])-c[1]*(q[0]-p[0])+r*r*t)/2 for c,r,_,_,t,p,q in arcs)
    cap=8**2*math.acos(6/8)-6*math.sqrt(28);outer=math.pi*35**2-(35**2*math.acos(32/35)-32*math.sqrt(35**2-32**2))
    return arcs,b,area,cap,outer
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
    ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root')
    s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
    arcs,b,area,cap,outer=analytic();volume=outer*50-area*22-(area-cap)*28
    need(abs(volume-s.Volume())<.00014,'independent signed-arc cap and outer segment volume')
    box=s.BoundingBox();need(eq((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(-35,32,-35,35,0,50),.0001),'actual envelope')
    fs=s.Faces();cyl=[];planes=[]
    for f in fs:
        need(f.geomType() in ('PLANE','CYLINDER'),'true analytic arc/flat faces only')
        if f.geomType()=='CYLINDER':
            q=BRepAdaptor_Surface(f.wrapped).Cylinder();c=q.Location().Coord();d=q.Axis().Direction().Coord();need(abs(d[2])>.999999,'actual cylinder axis Z')
            cyl.append((q.Radius(),c[0],c[1],f.Area()))
        else:planes.append(f)
    expected=[(35,0,0,(2*math.pi-2*math.acos(32/35))*35*50)]
    for i,(c,r,sign,alpha,delta,*_) in enumerate(arcs):expected.append((r,*c,r*(abs(delta)*50-(2*math.acos(6/8)*28 if i==0 else 0))))
    need(all(any(eq(q[:3],w[:3],.0001) for w in expected) for q in cyl),'no unknown actual cylinder addresses')
    for w in expected:
        value=sum(q[3] for q in cyl if eq(q[:3],w[:3],.0001));need(abs(value-w[3])<.00015,'actual cylinder radius/center/address area')
    exp=[((1,0,0),(32,0,25),2*math.sqrt(35**2-32**2)*50),
         ((-1,0,0),(21,0,36),2*math.sqrt(28)*28)]
    for n,c,ar in exp:
        need(sum(eq(f.Center().toTuple(),c,.0001) and eq(f.normalAt().toTuple(),n,.0001) and abs(f.Area()-ar)<.00015 for f in planes)==1,'actual outer and inner flat planes')
    for z,n,ar in [(0,(0,0,-1),outer-area),(50,(0,0,1),outer-area+cap),(22,(0,0,-1),cap)]:
        need(sum(abs(f.Center().z-z)<.0001 and eq(f.normalAt().toTuple(),n,.0001) and abs(f.Area()-ar)<.00015 for f in planes)==1,'actual end/step plane and area')
    need(len(planes)==5,'no unknown planar face')
    # Tangent seam lines and actual non-tangent chord intersections, verified from imported edges.
    linear=[]
    for e in s.Edges():
        if e.geomType()!='LINE':continue
        p,q=e.startPoint(),e.endPoint()
        if abs(p.x-q.x)<.0001 and abs(p.y-q.y)<.0001:linear.append((p.x,p.y,min(p.z,q.z),max(p.z,q.z)))
    for arc in arcs:need(any(eq(w,(*arc[-1],0,50),.0001) for w in linear),'actual whole-length tangent seam')
    for y in (-math.sqrt(28),math.sqrt(28)):need(any(eq(w,(21,y,22,50),.0001) for w in linear),'actual upper local chord intersection')
    lower=upper=0
    for i,(c,r,sign,alpha,dt,*_) in enumerate(arcs):
        for f in (.1,.23,.37,.5,.63,.77,.9):
            t=alpha+f*dt;q=pol(c,r,t)
            # Void towards center on convex circle and away from center on concave.
            for z in (4,11,18,24,36,47):
                if z>22 and q[0]>20.7:continue
                for off,inside in ((-.055,False),(.055,True)):
                    p=pol(c,r+sign*off,t);need(s.isInside(V(*p,z),1e-7)==inside,'actual curved boundary and station')
                if z<22:lower+=1
                else:upper+=1
    chord=0
    for z in (22.2,29,36,43,49.8):
        for y in np.linspace(-5.1,5.1,13):
            need(not s.isInside(V(20.95,y,z),1e-7) and s.isInside(V(21.05,y,z),1e-7),'actual upper flat boundary');chord+=1
    step=0
    for x in (21.2,21.5,22,22.4):
        for y in (-1.5,0,1.5):
            need(not s.isInside(V(x,y,21.9),1e-7) and s.isInside(V(x,y,22.1),1e-7),'actual local ledge, not repeated passage');step+=1
    flat=0
    for y in (-10,-5,0,5,10):
        for z in (1,11,22,36,49):
            need(s.isInside(V(31.95,y,z),1e-7) and not s.isInside(V(32.05,y,z),1e-7),'actual external phase reference flat');flat+=1
    g=views(s);areas=[]
    expected_areas=[(54-b)*22+(56-b)*28,outer-area,outer-area+cap]
    for i,q in enumerate(g[2:]):
        loops=closed_loops(q['section']);need(len(loops)==2,'two loops, longitudinal two material islands, transverse nested one connected material')
        vals=[abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops]
        actual=sum(vals) if i==0 else max(vals)-min(vals);need(abs(actual-expected_areas[i])<.15,('actual independent cut area',actual,expected_areas[i]));areas.append({'actual_area_mm2':actual,'analytic_mm2':expected_areas[i],'material_components':2 if i==0 else 1})
    return s,g,{'one_valid_solid':True,'actual_faces':len(fs),'actual_unique_cylinder_addresses':7,'actual_cylinder_face_count':len(cyl),'actual_planar_faces':len(planes),'actual_tangent_seams':6,'actual_chord_edges':2,'lower_curve_normal_pairs':lower,'upper_curve_normal_pairs':upper,'actual_upper_flat_pairs':chord,'local_ledge_pairs':step,'phase_reference_pairs':flat,'analytic_volume_mm3':volume,'imported_volume_mm3':s.Volume(),'actual_section_areas':areas}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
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
            u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=.85 if big else .55
            pts=[t,plus(b,n,w),plus(b,n,-w)]
            need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
        scale_witness=[]
        # Measure actual thick contour envelope in both section regions; expected physical 2:1 widths 134 and heights 140 mm.
        for cx in (200,490):
            points=[q for a,b,w in lines if abs(w-.6)<.006 and all(cx-106<k[0]<cx+98 and 214<k[1]<426 for k in (a,b)) for q in (a,b)]
            need(bool(points),'actual transverse section contour region');width=max(q[0] for q in points)-min(q[0] for q in points);height=max(q[1] for q in points)-min(q[1] for q in points)
            need(abs(width-134)<.06 and abs(height-140)<.06,('actual physical section scale not 2:1',cx,width,height))
            scale_witness.append({'center_mm':[cx,320],'actual_contour_width_mm':width,'actual_contour_height_mm':height,'physical_ratio_width':width/67,'physical_ratio_height':height/70})
        for cx in (200,490):
            for a,b in (((cx-75,320),(cx+69,320)),((cx,245),(cx,395))):
                for x,y in center_segments(a,b,anchors=[(cx,320)]):need(exact(x,y,.30),'actual resized section centreline')
        # Extract actual embedded glyph paint, preserving exact trace identity. Only known flat renderer and opaque rectangular mask ops.
        reader=PdfReader(str(path));writer=PdfWriter(clone_from=reader);wp=writer.pages[0];stream=ContentStream(wp.get_contents(),writer)
        need(all(op in ALLOWED|{b'rg',b'RG',b'f',b'B',b'B*'} for _,op in stream.operations),'unsupported physical text-layer operation')
        stream.operations=[([],b'n') if op in (b'S',b'f*',b'f',b'B',b'B*') else (args,op) for args,op in stream.operations];wp.replace_contents(stream);mem=io.BytesIO();writer.write(mem)
        td=fitz.open(stream=mem.getvalue(),filetype='pdf');tp=td[0]
        def signature(r):return [(z['font'],z['dir'],z['chars']) for z in r]
        need(tp.rect==p.rect and signature(tp.get_texttrace())==signature(tr),'actual embedded text layer identity')
        def check_ink(q,value):
            for char in q['chars']:
                if chr(char[0]).isspace():continue
                box=fitz.Rect(char[3]);q0=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);t0=np.frombuffer(q0.samples,dtype=np.uint8).reshape((q0.height,q0.width));f0=im[q0.y:q0.y+q0.height,q0.x:q0.x+q0.width];expected=t0<128
                need(expected.sum()>3 and f0.shape==t0.shape and not ((expected)&(f0>=128)).any(),('actual embedded glyph ink missing',value,chr(char[0])))
        def text(value,x,y,vert=False):
            hits=[]
            for q in tr:
                if ''.join(chr(c[0]) for c in q['chars'])!=value:continue
                loc=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
                if eq(loc,(x,y),.16):hits.append(q)
            need(len(hits)==1,('addressed text',value,x,y))
            check_ink(hits[0],value)
            return hits[0]
        F=lambda q:(145+2*q[0],150-2*q[1]);T=lambda q:(665+2*q[0],100-2*q[1]);A=lambda q:(390+2*q[0],150-2*q[1]);B=lambda q:(200+2*q[0],320-2*q[1]);C=lambda q:(490+2*q[0],320-2*q[1])
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
        def black(q,r=0):
            x,y=[round(v*U*4) for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<150
        counts=[];dense=0
        for fn,view in zip((F,T,A,B,C),(gs[0],gs[1],gs[2]['full'],{'sharp':gs[3]['section'],'silhouette':[]},{'sharp':gs[4]['section'],'silhouette':[]})):
            n=0;expected=[]
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    aa,bb=fn(a),fn(b);need(exact(aa,bb,.6),'actual addressed HLR/section contour missing');expected.append((aa,bb))
                    ct=max(1,math.ceil(math.dist(aa,bb)/.5))
                    for j in range(ct):need(black(plus(aa,minus(bb,aa),(j+.5)/ct)),'actual dense contour raster');dense+=1
                    n+=1
            if fn in (B,C):
                cx=200 if fn==B else 490
                ebins={}
                for x,y in expected:
                    for p0,q0 in ((x,y),(y,x)):ebins.setdefault((round(p0[0]*10),round(p0[1]*10)),[]).append((p0,q0))
                for a,b,w in lines:
                    if abs(w-.6)<.006 and all(cx-106<q[0]<cx+98 and 214<q[1]<426 for q in (a,b)):
                        h,k=round(a[0]*10),round(a[1]*10);need(any(eq(a,x,.035) and eq(b,y,.035) for dx in (-1,0,1) for dy in (-1,0,1) for x,y in ebins.get((h+dx,k+dy),[])),'foreign rear-only contour in removed connected section')
            counts.append(n)
        for t,d in (((585,100),(0,-1)),((739,100),(0,-1)),((65,128),(0,1)),((220,128),(0,1)),((65,78),(0,1)),((220,78),(0,1))):
            n=(-d[1],d[0]);need(exact(plus(t,n,-4),plus(t,n,4),.8) and exact(plus(t,d,-13),t,.3),'physical section mark direction');arrow(t,d,True)
        for y,lab in ((128,'Б'),(78,'В')):
            for x in (65,220):text(lab,x,y-16)
        texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need(all(v in texts for v in ('А-А','Б-Б','В-В')) and texts.count('(2:1)')==2 and '(3:1)' not in texts,'actual section titles and scales')
        for cx,lab in ((200,'Б-Б'),(490,'В-В')):
            hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in (lab,'(2:1)') and abs(q['chars'][0][2][1]/U-235)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-cx)<30];need(len(hits)==2 and abs((min(q['bbox'][0] for q in hits)+max(q['bbox'][2] for q in hits))/2/U-cx)<1,'addressed section scale caption');[check_ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
        spans=[((45,50),(45,150)),((477,106),(477,150)),((555,30),(555,170)),((665,188),(729,188)),((200,412),(230,412)),((490,412),(532,412))]
        for a,b in spans:need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]))
        for val,x,y,vert in [('50',43.2,100,True),('22',475.2,128,True),('⌀70',553.2,100,True),('32',697,186.4,False),('15',215,410.4,False),('21',511,410.4,False)]:text(val,x,y,vert)
        need(exact((230,316),(230,324),.3) and exact((230,324),(230,414),.3) and exact((200,390),(200,414),.3) and exact((532,320+2*math.sqrt(28)),(532,414),.3) and exact((490,390),(490,414),.3),'actual dimension extension addresses and convex circle centre')
        arcs,bc,area,cap,outer=analytic()
        tip=B(pol((15,0),8,math.radians(30)));el=plus(tip,(-math.cos(math.pi/6),math.sin(math.pi/6)),30);end=(204,el[1])
        tip2=B(pol((-bc,0),10,math.radians(30)));el2=plus(tip2,(math.cos(math.pi/6),-math.sin(math.pi/6)),32/3);end2=(198.5,el2[1])
        for tip,el,end,value in ((tip,el,end,'R8'),(tip2,el2,end2,'R10')):
            need(exact(tip,el,.3) and exact(el,end,.3),'radial line actual arc attachment');arrow(tip,minus(tip,el));text(value,(el[0]+end[0])/2,el[1]-1.5)
        xs=[620,682,731,780,833];rows=[['Пояс','Дуги R8','Дуги R10','Лыска'],['Нижний','3','3','Нет'],['Верхний','4','3','1']]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):text(v,(xs[i]+xs[i+1])/2,252+j*10+6.6)
        need('1. Три повторения через 120°; фаза 0°' in texts,'explicit phase role')
        # Actual longitudinal cut must show rear-only geometry; transverse annuli have no detached material islands.
        sec=[(a,b) for l in gs[2]['section'] for a,b in zip(l,l[1:])];rear=[]
        for l in gs[2]['full']['sharp']+gs[2]['full']['silhouette']:
            for a,b in zip(l,l[1:]):
                for k in (.25,.5,.75):
                    q=plus(a,minus(b,a),k)
                    if min(dist(q,x,y) for x,y in sec)>.4:rear.append(A(q))
        need(len(rear)>4 and all(black(q,1) for q in rear),'actual full cut rear-only geometry')
        hatch=[]
        for i,fn,plane in ((2,A,0),(3,B,11),(4,C,36)):
            sec=[(a,b) for l in gs[i]['section'] for a,b in zip(l,l[1:])];nn=[0,0];ink=[0,0]
            sa=np.array([a for a,b in sec]);sv=np.array([b for a,b in sec])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
            def nearest(xy):
                ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
            for x in np.arange(-33.5,31,2):
                for v in np.arange(1,49,2) if i==2 else np.arange(-33,34,2):
                    X,Y=fn((x,v));Y=round((X+Y)/4)*4-X;v=(fn((0,0))[1]-Y)/2
                    if nearest((x,v))<.7:continue
                    if i==2 and not 0<v<50:continue
                    if i>2 and math.hypot(x,v)>34:continue
                    j=int(s.isInside(V(x,0,v) if i==2 else V(x,v,plane),1e-7));nn[j]+=1;ink[j]+=black((X,Y),0)
            ratio=[ink[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,'actual hatch material/void');hatch.append({'counts':nn,'ratios':ratio})
        td.close()
        out={'actual_section_scale_measurements':scale_witness,'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':len(rear),'hatch':hatch,'scope':'selected dimensions and actual section topology','selected_auxiliary':aux}
    if glyph:
        g=glyph_review(path);need(g['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=g
    return out
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:
        result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
    raise AssertionError('FALSE PASS '+label)
def main():
    step=ROOT/'SPURV-0325.step';pdf=ROOT/'SPURV-0325.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for m,box in [('mask_outer_contour',(319.4,70,320.6,72)),('mask_diameter_label',(548,93,554,107)),('mask_resized_section_contour',(129.4,318,130.6,320)),('mask_section_dimension_partial',(214,406,218,411))]:
            f=t/(m+'.pdf')
            with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
            negative.append(reject(lambda:check_pdf(f,s,g),m))
        for m in ['outer_d','outer_flat','length','convex_radius','concave_radius','center_distance','phase','station','chord_position','chord_missing','chord_both','chord_wrong_lobe','wrong_tangent']:
            f=t/(m+'.step');make_model(f,m);negative.append(reject(lambda:check_model(f),m))
        for m in ['removed_A','missing_hatch','swap_sections','reverse_A','wrong_caption','wrong_length','wrong_station','wrong_outer','wrong_outer_flat','wrong_r8','wrong_r10','wrong_center_distance','wrong_chord','wrong_table','wrong_tt','thin_old','old_section_labels','old_scale_3','label_only_2','old_axis_scale']:
            f=t/(m+'.pdf');render(step,f,m)
            if m=='old_scale_3':need(sha(f)=='35fdb4e43d8d1f7b1c0db94ff7128631d49b27ffe824d0057af26f6c1429f3d7','exact old prohibited scale PDF replay')
            negative.append(reject(lambda:check_pdf(f,s,g),m))
        repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
    report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
