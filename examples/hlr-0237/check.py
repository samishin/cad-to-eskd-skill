from geometry import *
from drawing import render,F,P,A,B,C,D,U,pol
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='724c1857697045d64ae7e1ee540ea7076c5659d341529afc8ac44be51e2f4d38'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def ring_volume(upper,lower):
    # Independent Pappus/Green integral for exact line and circle meridians:
    # V=|π ∮ r² dz|, each integral evaluated analytically.
    def p(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    def l(a,b):return (b[1]-a[1])*(a[0]**2+a[0]*b[0]+b[0]**2)/3
    def q(c,r,a,b):
        cr=c[0]
        def F(t):
            t=math.radians(t);z=math.sin(t)
            return cr**2*r*z+2*cr*r*r*(t/2+math.sin(2*t)/4)+r**3*(z-z**3/3)
        return F(b)-F(a)
    def calc(data):
        return sum(l(*v[1:]) if v[0]=='L' else q(*v[1:]) for v in data)
    return abs(math.pi*(calc(upper)-calc(lower)+l(upper[-1][2],lower[-1][2])+l(lower[0][1],upper[0][1])))
def analytic():
    # Nominal independent coordinates, not imported from the generator.
    c1,c2=(10,7.5),(32,7.5);c3=(14.75,4.75)
    def p(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    def closed(r1,r2,z):
        return [('L',(0,z),(10,z)),('C',c1,r1,90,60),('L',p(c1,r1,60),p(c2,r2,-120)),('C',c2,r2,-120,-90),('L',(32,z-11),(33.5,z-11))]
    def collar(r,z):
        return [('L',(14.75-r,9),(14.75-r,4.75)),('C',c3,r,180,270),('L',(14.75,z),(16.5,z))]
    v=156*100*1.5-math.pi*(33.5**2+16.5**2)*1.5
    v+=ring_volume(closed(5,6,12.5),closed(3.5,7.5,11))
    v+=ring_volume(collar(3.25,1.5),collar(4.75,0))
    return v
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==19,'one valid body 19 faces'
    vol=analytic();assert abs(s.Volume()-vol)<1e-5,('independent exact meridian integral',s.Volume(),vol)
    tor=[];cone=[];cy=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='TORUS':
            t=q.Torus();p=t.Location();n=t.Axis().Direction();assert abs(n.Z())>.999999,'torus true axis'
            tor.append((p.X(),p.Y(),p.Z(),t.MajorRadius(),t.MinorRadius(),f.Area()))
        elif f.geomType()=='CONE':
            t=q.Cone();p=t.Axis().Location();n=t.Axis().Direction()
            assert abs(n.Z())>.999999,'cone axis'
            cone.append((p.X(),p.Y(),abs(math.degrees(t.SemiAngle())),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='CYLINDER':
            t=q.Cylinder();p=t.Axis().Location()
            cy.append((p.X(),p.Y(),t.Radius(),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='PLANE':pl.append(((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),f.Area()))
        else:raise AssertionError('unexpected surface')
    def area(R,r,a,b):
        a,b=math.radians(a),math.radians(b);return 2*math.pi*r*abs(R*(b-a)+r*(math.sin(b)-math.sin(a)))
    want=[(x,y,z,R,r,area(R,r,a,b)) for x,y,z,R,r,a,b in [
        (-38,8,7.5,10,5,60,90),(-38,8,7.5,10,3.5,60,90),(-38,8,7.5,32,6,-120,-90),(-38,8,7.5,32,7.5,-120,-90),(40,-12,4.75,14.75,3.25,180,270),(40,-12,4.75,14.75,4.75,180,270)]]
    assert len(tor)==6 and all(sum(eq(v,x,.0001) for v in tor)==1 for x in want),'6 exact toroidal offsets, locations and areas'
    want=[(-38,8,60,7.5-6*math.sqrt(.75),7.5+5*math.sqrt(.75),math.pi*(12.5+29)*11*math.sqrt(3)),(-38,8,60,7.5-7.5*math.sqrt(.75),7.5+3.5*math.sqrt(.75),math.pi*(11.75+28.25)*11*math.sqrt(3))]
    assert len(cone)==2 and all(sum(eq(v,x,.0001) for v in cone)==1 for x in want),'2 actual conical normal offsets and true slope'
    want=[(40,-12,r,4.75,9,2*math.pi*r*4.25) for r in (10,11.5)]
    assert len(cy)==2 and all(sum(eq(v,x,.0001) for v in cy)==1 for x in want),'true collar cylindrical offsets'
    a=156*100-math.pi*(32**2+14.75**2)
    want=[((-78,78,-50,50,z,z),a) for z in (0,1.5)]+[((-48,-28,-2,18,z,z),math.pi*100) for z in (11,12.5)]
    want += [((x,x,-50,50,0,1.5),150) for x in (-78,78)]+[((-78,78,y,y,0,1.5),234) for y in (-50,50)]
    want += [((28.5,51.5,-23.5,-.5,9,9),math.pi*(11.5**2-10**2))]
    assert len(pl)==9 and all(sum(eq(v,x,.0001) and abs(ar-z)<.0001 for v,ar in pl)==1 for x,z in want),'9 true planes and exact areas'
    normal=check_normal(s)
    return s,{'faces':19,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'tori':6,'cones':2,'cylinders':2,'planes':9,**normal}
def check_normal(s):
    # Sample actual two face points along normals. These are geometric measurements on
    # imported BRep, not merely two heights or a generated offset declaration.
    groups={}
    def station(group,ax,ay,r,z,nr,nz,theta):
        ang=math.radians(theta);rad=(math.cos(ang),math.sin(ang))
        def vec(d):return V(ax+(r+d*nr)*rad[0],ay+(r+d*nr)*rad[1],z+d*nz)
        def boundary(d):
            p=vec(d);v=cq.Vertex.makeVertex(*p.toTuple());return min(v.distance(f) for f in s.Faces())
        gaps=[boundary(-.75),boundary(.75)]
        assert max(gaps)<2e-6,'true normal offset boundary'
        assert all(s.isInside(vec(d),1e-6) for d in (-.70,0,.70)),'material normal segment'
        assert all(not s.isInside(vec(d),1e-6) for d in (-.80,.80)),'outside both normal boundaries'
        groups.setdefault(group,[]).append(max(gaps))
    for theta in range(0,360,45):
        for r in (3,7):station('plateau',-38,8,r,11.75,0,1,theta)
        for t in (64,70,78,86):
            a=math.radians(t);station('convex torus',-38,8,10+4.25*math.cos(a),7.5+4.25*math.sin(a),math.cos(a),math.sin(a),theta)
        for q in (.1,.3,.5,.7,.9):
            station('cone',-38,8,12.125+16.5*q,7.5+4.25*math.sqrt(.75)-11*math.sqrt(3)*q*.5,.5,math.sqrt(.75),theta)
        for t in (-116,-110,-102,-94):
            a=math.radians(t);station('concave torus',-38,8,32+6.75*math.cos(a),7.5+6.75*math.sin(a),-math.cos(a),-math.sin(a),theta)
        for t in (190,210,235,260):
            a=math.radians(t);station('collar torus',40,-12,14.75+4*math.cos(a),4.75+4*math.sin(a),-math.cos(a),-math.sin(a),theta)
        for z in (5.5,6.5,8):station('collar cylinder',40,-12,10.75,z,1,0,theta)
        station('flat',-38,8,34,.75,0,1,theta)
    return {'normal_station_counts':{k:len(v) for k,v in groups.items()},'normal_station_count':sum(len(v) for v in groups.values()),'maximum_boundary_deviation_mm':max(max(v) for v in groups.values())}

def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];assert len(d)==1 and not p.rotation
    verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    lines=[];arrows=[];cub=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
            elif it[0]=='c':cub.append((tuple(tuple(v/U for v in x) for x in it[1:]),width))
        if dr['type']=='f' and pts:arrows.append(pts)
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d)
    f,pv,a,b=gs;counts=[]
    for fn,seq in [(F,f['sharp']+f['silhouette']),(P,pv['sharp']+pv['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette'])]:
        c=0
        for line in seq:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    detail_counts=[]
    for fn,g,center,radius in ((C,a,(470,425),70),(D,b,(670,425),32.5)):
        n=0
        for line in g['section']:
            for z,k in zip(line,line[1:]):
                q,w=fn(z),fn(k)
                if math.dist(q,w)>1e-8 and max(math.dist(q,center),math.dist(w,center))<radius-.4:
                    assert exact(q,w,.6),('enlarged actual section segment at 5:1',fn.__name__,q,w);n+=1
        assert n>40,'nontrivial local actual geometry'
        detail_counts.append(n)
    spans=[((59,87),(371,87)),((40,225),(40,425)),((59,113),(139,113)),((59,100),(295,100)),((53,309),(53,425)),((391,349),(391,425)),((546,117),(586,117)),((675,140),(675,162)),((554,246),(594,246)),((675,267),(675,285))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((139,131),(139,111)),((295,138),(295,98)),((73,309),(51,309)),((327,349),(393,349)),((450,162),(424,162)),((450,165),(424,165)),((426,152),(426,188))]:
        assert exact(a0,b0,.22),'physical witness'
    arr((426,162),(0,1));arr((426,165),(0,-1))
    for x,n in ((139,-1),(295,1)):
        for y in (215,435):assert exact((x,y-3),(x,y+3),.6),'section mark';arr((x,y),(n,0))
    for xy in ((139,309),(295,349)):assert check_cross(p,xy) and check_raster_cross(p,xy),'true feature center'
    t=math.sqrt(.75);r0=12.5-(12.5-(7.5+5*t))/math.tan(math.pi/6);r1=29+(7.5-6*t-1.5)/math.tan(math.pi/6)
    for r in (r0,r1):
        cs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(v,(139,309))-2*r)<.04 for v in (q[0],q[-1]))]
        assert len(cs)==4,'conditional smooth intersection circle, thin not false sharp edge'
    # Details: both real closed source circles, leaders and designation shelves.
    for source,r,bend,end in [(A((29,6.5)),28,(633,121),(648,121)),(B((24,4.75)),13,(621,253),(638,253))]:
        th=math.degrees(math.atan2(-(bend[1]-source[1]),bend[0]-source[0]));tip=pol(source,r,th)
        assert exact(tip,bend,.22) and exact(bend,end,.22),'detail source shelf'
        cs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(v,source)-r)<.04 for v in (q[0],q[-1]))]
        assert len(cs)==4,'closed detail source circle'
    for c,r,th,convex in [(C((18,7.5)),25,75,True),(C((40,7.5)),30,-105,False),(D((26.75,4.75)),16.25,225,False)]:
        tip=pol(c,r,th);an=math.radians(th);n=(math.cos(an),-math.sin(an))
        el=(tip[0]+20*n[0],tip[1]+20*n[1]) if convex else (c[0]-14*n[0],c[1]-14*n[1])
        assert exact(tip,el,.22),'radius line truly radial at enlarged scale';arr(tip,(-n[0],-n[1]) if convex else n)
    o=C((8+r0,12.5));arcs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(v,o)-40)<.05 for v in (q[0],q[-1]))]
    assert arcs and eq(arcs[0][0],pol(o,40,-30),.04) and eq(arcs[-1][-1],pol(o,40,0),.04),'true slope angular arc'
    for th,sgn in ((-30,-1),(0,1)):
        an=math.radians(th);arr(pol(o,40,th),(-sgn*math.sin(an),-sgn*math.cos(an)))
    assert exact(o,pol(o,47,0),.22) and exact(o,C((20.5,7.5+5*t)),.22),'only actual slope extension, no overlapping thick contour'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    # Physical angle glyphs, below horizontal centreline on concave side, §5.28.
    ft=TTFont(io.BytesIO(d.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]))
    order=ft.getGlyphOrder();r=trace("30°±30'");assert len(r)==1,'slope angle label'
    tr=r[0];axis=tr['dir'];up=(axis[1],-axis[0]);f=tr['size']/U/ft['head'].unitsPerEm
    points=[]
    for ch in tr['chars']:
        gl=ft['glyf'][order[ch[1]]];x,y=(v/U for v in ch[2])
        for a0 in (gl.xMin,gl.xMax):
            for b0 in (gl.yMin,gl.yMax):points.append((x+f*(axis[0]*a0+up[0]*b0),y+f*(axis[1]*a0+up[1]*b0)))
    gap=40-max(math.dist(q,o) for q in points)-.11
    assert gap>.6,'angular glyphs overlap or are outside concave side'
    targets=[('А-А',(550,94.2)),('Б-Б',(550,223.2)),('156',(215,84.5)),('100',(37.3,325)),('40',(99,110.5)),('118',(177,97.5)),('58',(50.3,367)),('38',(388.3,387)),('⌀20',(566,114.5)),('11',(672.3,151)),('1,5±0,1',(423.3,178)),('⌀20',(574,243.5)),('9',(672.3,276)),('В',(640.5,117.6)),('Г',(629.5,249.6)),('В (5:1)',(469.99,340.2)),('Г (5:1)',(669.99,373.2)),('R5',(413.15,374.03)),('R6',(543.62,403.98)),("30°±30'",(457.53,404.6)),('R3,25',(708.65,412.6))]
    for txt,xy in targets:assert sum(eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.27) for r in trace(txt))==1,('addressed text',txt,xy)
    for tip,el,val in [(A((3,12.5)),(553,130),'Ra 3,2'),(B((2,7)),(565,258),'Ra 6,3')]:
        x,y=el;assert exact(tip,el,.22),'Ra leader actual address'
        dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke'
        assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in trace(val))==1,'Ra address text'
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Толщина на всех участках задана по нормали.', '3. Тонкие окружности — условные линии','    плавных переходов на виде сверху.', '4. Материал, технология и развёртка не заданы.', '5. Остальные поверхности не нормированы.', '6. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('TT',t)
        box=tuple(v/U for v in r[0]['bbox']);assert box[0]>=651 and box[2]<=836 and box[3]<534 and abs(r[0]['chars'][0][2][1]/U-(464+8*j))<.08,'TT within stamp width'
    # Raster witnesses along actual patterned hatch; independent analytic vertical envelopes.
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*5),round(y*U*5);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<170
    def closed_z(r,d):
        r1=4.25+d;r2=6.75-d;a=10+r1/2;b=32-r2/2
        if r<10:return 11.75+d
        if r<a:return 7.5+math.sqrt(max(0,r1*r1-(r-10)**2))
        if r<b:return 7.5+r1*math.sqrt(.75)-(r-a)/math.sqrt(3)
        if r<32:return 7.5-math.sqrt(max(0,r2*r2-(r-32)**2))
        return .75+d
    def inside(u,z,k):
        if abs(u)>=50:return False
        if k in ('A','C'):
            r=abs(u-8);return closed_z(r,-.75)<z<closed_z(r,.75)
        r=abs(u-12)
        if not 0<z<9:return False
        if z>4.75:return 10<r<11.5
        ri=14.75-math.sqrt(max(0,4.75**2-(z-4.75)**2))
        if z<1.5:return r>ri
        ro=14.75-math.sqrt(max(0,3.25**2-(z-4.75)**2))
        return ri<r<ro
    hatch={}
    for k,fn,umin,umax,zmin,zmax,center,rad in [('A',A,-49,49,-2,15,None,0),('B',B,-49,49,-2,12,None,0),('C',C,15,43,-5,18,(470,425),70),('D',D,17,31,-1,11,(670,425),32.5)]:
        hit=[0,0];count=[0,0]
        scale=2 if k in ('A','B') else 5
        for u in np.arange(umin,umax,.65):
            for z in np.arange(zmin,zmax,1.8 if scale==2 else .75):
                x,y=fn((u,z));y=round((x+y)/4)*4-x;z=(fn((0,0))[1]-y)/scale
                if center and math.dist((x,y),center)>rad-3:continue
                n={inside(u+dx,z+dz,k) for dx in (-.20,0,.20) for dz in (-.20,0,.20)}
                if len(n)!=1:continue
                j=int(n.pop());count[j]+=1;hit[j]+=black(x,y)
        ratio=[hit[i]/count[i] for i in (0,1)]
        assert ratio[1]>.95 and ratio[0]<.16,('actual material/void hatch',k,count,ratio)
        hatch[k]={'samples_void_material':count,'black_ratios':ratio}
    return {'native_HLR_segment_counts':counts,'detail_actual_visible_segments':detail_counts,'addressed_texts':len(targets),'hatch_sample_results':hatch,'angular_glyph_clearance_mm':gap,'local_detail_scales':['5:1','5:1'],'release_allowed':False}
def main():
    step=ROOT/'SPURV-0237.step';pdf=ROOT/'SPURV-0237.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','width','thickness','form_x','form_y','form_height','form_angle','form_plateau','form_R1','form_R2','bad_form_normal','collar_x','collar_y','collar_dia','collar_height','collar_R','bad_collar_normal']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('bad_form_normal','bad_collar_normal'):
            q=tmp/'neg.step';make_model(q,m);broken=cq.importers.importStep(str(q)).val()
            assert broken.isValid(),'normal negative must be real valid solid'
            try:check_normal(broken)
            except Exception as e:cases.append({'case':'direct normal STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('normal-only accepted '+m)
        for m in ('no_hatch_A','no_hatch_B','no_hatch_C','no_hatch_D','wrong_detail_scale','missing_cut_mark','wrong_cut_dir','missing_conditional','thick_conditional','wrong_form_height','wrong_t','wrong_collar_dia','wrong_ra','missing_detail_shelf','wrong_R1','wrong_R2','wrong_angle','old_angle_overlap','wrong_collar_R','wrong_tt','old_tt'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
