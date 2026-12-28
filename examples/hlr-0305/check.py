from geometry import *
from drawing import render,T,G,A,B,C,U,Sheet
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='2231ddc581d8f5123ed44b0a05db33f5ba49af9d2543ba73d3d662ecd1e8c9dc'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def profile_points(n,phase,offset,rads):
 return [(r*math.cos(math.radians(phase+j*360/n+a)),r*math.sin(math.radians(phase+j*360/n+a))) for j in range(n) for a,r in zip(offset,rads)]
PA=profile_points(6,5,(-14,-7,7,14),(23,18,18,23));PB=profile_points(8,22,(-12,0,12),(24,17.5,24))
def area(n,offset,rad):
    ds=[b-a for a,b in zip(offset,offset[1:])]+[360/n+offset[0]-offset[-1]]
    return .5*n*sum(a*b*math.sin(math.radians(d)) for a,b,d in zip(rad,rad[1:]+rad[:1],ds))
def point_in_poly(poly,x,y):
    n=0
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[1]>y)!=(b[1]>y):n+=a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])>x
    return n%2==1

def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-44,39,-44,44,0,56),1e-6),'bounds'
    outer=math.pi*44**2-(44**2*math.acos(39/44)-39*math.sqrt(44**2-39**2));va=area(6,[-14,-7,7,14],[23,18,18,23]);vb=area(8,[-12,0,12],[24,17.5,24]);v=outer*56-va*20-vb*26-math.pi*26**2*10
    assert abs(s.Volume()-v)<1e-4,'independent polar polygon and clipped-cylinder volume'
    fs=s.Faces();assert len(fs)==55;found=[];probes=[]
    for poly,z0,z1 in [(PA,0,20),(PB,30,56)]:
        n=0
        for a,b in zip(poly,poly[1:]+poly[:1]):
            d=sub(b,a);L=math.hypot(*d);nn=unit((-d[1],d[0]));mid=add(a,d,.5);cent=(mid[0],mid[1],(z0+z1)/2)
            q=[f for f in fs if f.geomType()=='PLANE' and abs(f.Area()-L*(z1-z0))<1e-6 and eq(f.Center().toTuple(),cent,1e-6) and eq(f.normalAt().toTuple(),(*nn,0),1e-7)]
            assert len(q)==1,'actual planar facet area/normal/phase/station';found.append(q[0].Center().toTuple())
            for z in (z0+.5,(z0+z1)/2,z1-.5):
                for t in (.15,.5,.85):
                    p=add(a,d,t);q=add(p,nn,.05);r=add(p,nn,-.05);assert not s.isInside(V(*q,z),1e-7) and s.isInside(V(*r,z),1e-7),'actual nonconjugate polygon wall';n+=1
        probes.append(n)
    assert len(set(tuple(round(v,6) for v in x) for x in found))==48
    rr=[f for f in fs if f.geomType()=='CYLINDER' and abs(f.Area()-2*math.pi*26*10)<1e-6];assert len(rr)==1 and eq((rr[0].BoundingBox().zmin,rr[0].BoundingBox().zmax),(20,30),1e-6),'actual annular relief cylinder'
    rp=0
    for z in (20.1,22,25,28,29.9):
        for th in range(0,360,15):
            a=math.radians(th);assert not s.isInside(V(25.95*math.cos(a),25.95*math.sin(a),z),1e-7) and s.isInside(V(26.05*math.cos(a),26.05*math.sin(a),z),1e-7),'relief radial boundary';rp+=1
    for z in (19.9,30.1):
        for th in range(0,360,30):a=math.radians(th);assert s.isInside(V(25.95*math.cos(a),25.95*math.sin(a),z),1e-7),'relief independent axial address'
    flat=0
    for z in (1,10,25,43,55):
        for y in (-15,-7,0,7,15):assert s.isInside(V(38.95,y,z),1e-7) and not s.isInside(V(39.05,y,z),1e-7),'true outer flat phase reference';flat+=1
    g=views(s);loops=[closed_loops(q['section']) for q in g[2:]];assert [len(q) for q in loops]==[2,2,2]
    for lp,poly in zip(loops[1:],(PA,PB)):
        assert all(any(eq(a,b,1e-6) for l in lp for b in l) for a in poly),'actual profile vertices in true transverse section'
        assert any(len(l)>100 for l in lp),'true outer annular boundary'
    for x,z in [(-26,20),(-26,30),(26,20),(26,30),(-44,0),(-44,56),(39,0),(39,56)]:assert any(eq((x,z),p,1e-6) for l in loops[0] for p in l),'true longitudinal relief vertices'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(fs),'actual_planar_profile_facets':len(found),'wall_probe_pairs':probes,'relief_probe_pairs':rp,'flat_probe_pairs':flat,'phase_deg':[5,22],'section_loops':[2,2,2],'transverse_material_connected':True}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
        lines=[];tris=[];curves=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[];cc=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
                elif it[0]=='c':cc.append([tuple(v/U for v in q) for q in it[1:]])
            if dr['type']=='s' and cc:curves.append((cc,w))
            if dr['type']=='f' and pts:tris.append(pts)
        index=set();buckets={}
        for a,b,w in lines:
            index.add(tuple(round(v,3) for v in (*a,*b,w)));index.add(tuple(round(v,3) for v in (*b,*a,w)))
            for x,y in ((a,b),(b,a)):buckets.setdefault((math.floor(x[0]*10),math.floor(x[1]*10)),[]).append((x,y,w))
        def exact(a,b,w):
            if tuple(round(v,3) for v in (*a,*b,w)) in index:return True
            i,j=math.floor(a[0]*10),math.floor(a[1]*10);return any(abs(v-w)<.008 and eq(a,x) and eq(b,y) for ii in (-1,0,1) for jj in (-1,0,1) for x,y,v in buckets.get((i+ii,j+jj),[]))
        def arrow(t,d):
            n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
            assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow',t,d)
        tr=p.get_texttrace();font=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
        def txt(t,x,y,tol=.08):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq(((r['bbox'][0]+r['bbox'][2])/2/U,r['chars'][0][2][1]/U),(x,y),tol)]
            assert len(q)==1,('addressed text',t,x,y);return q[0]
        def txtv(t,x,y):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq((r['chars'][0][2][0]/U,(r['bbox'][1]+r['bbox'][3])/2/U),(x,y),.13)]
            assert len(q)==1,('vertical text',t,x,y);return q[0]
        def hcheck(r):
            for c in r['chars']:
                if chr(c[0]).isdigit():
                    gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*r['size']/U/font['head'].unitsPerEm-3.5)<.12,'actual dimensional glyph height'
        count=[]
        for fn,view in zip((T,G,A,B,C),(gs[0],gs[1],gs[2]['full'],{'sharp':gs[3]['section'],'silhouette':[]},{'sharp':gs[4]['section'],'silhouette':[]})):
            k=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);k+=1
            count.append(k)
        for c,t,d,lab in [((74,365),(1,0),(0,-1),'А'),((285,365),(1,0),(0,-1),'А'),*((((x,y),(1,0),(0,1),lab) for y,lab in ((180,'Б'),(114,'В')) for x in (35,282)))]:
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and direction';arrow(c,d);x,y=add(c,d,-18);txt(lab,x,y+3)
        txt('А-А',180,45);txt('Г',390,271);txt('Г',180,235)
        for x,t in ((425,'Б-Б'),(680,'В-В')):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t and abs(z['chars'][0][2][1]/U-24)<.1];assert len(q)==1 and (q[0]['bbox'][0]+q[0]['bbox'][2])/2/U<x
            ss=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])=='(2,5:1)' and abs(z['chars'][0][2][1]/U-24)<.1 and x<z['chars'][0][2][0]/U<x+30];assert len(ss)==1,'actual scale label';hcheck(ss[0]);
            from sheet_style import CAP;assert abs(q[0]['size']*CAP/U-7)<.05,'actual section heading height'
        assert exact((180,224),(180,207),.22);arrow((180,207),(0,-1))
        for x,a,b,xa,xb,t in [(55,88,200,92,92,'56±0,1'),(70,140,200,128,92,'30±0,1'),(80,160,200,128,92,'20±0,1'),(60,277,453,180,180,'Ø88±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        assert exact((128,158),(232,158),.22);arrow((128,158),(-1,0));arrow((232,158),(1,0));hcheck(txt('Ø52±0,1',180,156.4))
        assert exact((180,465),(258,465),.22);arrow((180,465),(-1,0));arrow((258,465),(1,0));hcheck(txt('39±0,1',219,463.4));assert exact((180,453),(180,467),.22);assert not exact((258,365+2*math.sqrt(44**2-39**2)),(258,467),.22),'shared flat extension must not be duplicated'
        assert exact((92,480),(258,480),.22);arrow((92,480),(-1,0));arrow((258,480),(1,0));hcheck(txt('83*',175,478.4));assert exact((92,365),(92,482),.22) and exact((258,365+2*math.sqrt(44**2-39**2)),(258,482),.22)
        phase_witnesses=[]
        for fn,phi,lbl,at in [(B,5,'5°±0,5°',(548,126)),(C,22,'22°±0,5°',(807,101))]:
            c=fn((0,0));r=115;d=math.radians(phi);target=pol(c,97.5/math.cos(d),phi)
            q=[q for q,w in curves if abs(w-.22)<.008 and eq(q[0][0],pol(c,r,0)) and eq(q[-1][-1],pol(c,r,phi))];assert len(q)==1,'actual phase angle arc'
            assert exact(fn((39,0)),pol(c,r+2,0),.22) and exact(target,pol(c,r+2,phi),.22)
            for th,n in ((0,-1),(phi,1)):
                z=math.radians(th);arrow(pol(c,r,th),(-n*math.sin(z),-n*math.cos(z)))
            hcheck(txt(lbl,*at));phase_witnesses.extend(pol(c,r,phi*t) for t in (.15,.35,.5,.75,.9));dr=unit(sub(target,c));perp=(-dr[1],dr[0]);n=sum(abs(w-.2)<.01 and all(abs(sum(a*b for a,b in zip(sub(q,c),perp)))<.03 and -.1<sum(a*b for a,b in zip(sub(q,c),dr))<math.dist(c,target)+.2 for q in (u,v)) for u,v,w in lines);assert n>=3,'physically visible phase radial centerline'
        # Four true surface leaders, no process authority inferred. Exact geometric shelf primitives + actual ink below.
        t1=B(add(PA[1],sub(PA[2],PA[1]),.5));t2=C(add(PB[18],sub(PB[19],PB[18]),.5))
        marks=[((128,147),145,150.2,178,'left','Ra 1,25'),((258,95),270,68,301,'left','Ra 3,2'),(t1,429,123,456,'right','Ra 2,5'),(t2,683,170,710,'right','Ra 1,6')];arrow_witnesses=[];refspec=[]
        for tip,l,y,r,side,val in marks:
            start=(l,y);end=(r,y);el=start if side=='left' else end;c=(l+4,y);short=(c[0]-3.5*math.sqrt(3)/3,y-3.5);long=(c[0]+8.75*math.sqrt(3)/3,y-8.75);pieces=[(start,end,.22),(el,tip,.22),(short,c,.3),(c,long,.3),(long,(r-1,long[1]),.3)]
            assert all(exact(a,b,w) for a,b,w in pieces),'actual lower shelf/V/upper shelf/shaft';arrow(tip,sub(tip,el));tx=long[0]+1;ty=long[1]+4.2
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==val and eq(tuple(k/U for k in z['chars'][0][2]),(tx,ty),.06)];assert len(q)==1 and q[0]['bbox'][2]/U<r-1-.05,'roughness text address/shelf';hcheck(q[0]);d=unit(sub(tip,el));n=(-d[1],d[0]);arrow_witnesses.extend([add(add(tip,d,-2),n,off) for off in (-.28,.28)]+[tip]);refspec.append((pieces,tip,d,tx,ty,val,(l-.35,y-9.15,r+.35,y+.35)))
        x=[540,590,635,685,730,780,833];y=295;rh=10
        for xx in x:assert exact((xx,y),(xx,y+5*rh),.22)
        for i in range(6):assert exact((x[0],y+i*rh),(x[-1],y+i*rh),.22)
        rows=[['Вершина','А: r','А: φ','Б: r','Б: φ','Ед.'],['1','23','-14°','24','-12°','мм; °'],['2','18','-7°','17,5','0°','мм; °'],['3','18','+7°','24','+12°','мм; °'],['4','23','+14°','-','-','мм; °']]
        table_runs=[]
        for j,row in enumerate(rows):
            for i,val in enumerate(row):table_runs.append(txt(val,(x[i]+x[i+1])/2,y+j*rh+6.6))
        def lefttxt(t,x,y):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t and eq(tuple(k/U for k in z['chars'][0][2]),(x,y),.08)];assert len(q)==1,('addressed table/TT text',t,x,y);return q[0]
        lefttxt('Учебные полярные координаты вершин (от оси)',540,285)
        for j,t in enumerate(['Профиль А: 6 повторов, шаг 60°.','Профиль Б: 8 повторов, шаг 45°.','r — расстояние от оси до вершины, ±0,1 мм.','φ — угол от биссектрисы первого зуба, ±0,5°.','Вершины соединять прямыми по порядку.','Положительный обход — против часовой стрелки','при наблюдении с торца +Z (сечения Б-Б и В-В).']):lefttxt(t,540,354+j*8)
        notes=['1. А — пояс от нижнего торца до z=20;', '    Б — от z=30 до верхнего торца.', '2. +X от общей оси в сторону лыски;', '    фазы заданы на Б-Б и В-В.', '3. Ra 2,5 — все грани А; Ra 1,6 — все грани Б.', '4. Авторские полигональные профили;', '    нормативное зацепление не установлено.', '5. Для выпуска пересмотреть размерную схему.', '6. 83* — размер для справок.', '7. Материал, технология не заданы.', '8. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=lefttxt(t,654,445+j*8);b=tuple(v/U for v in q['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        # Independent local annotation reference, crop must contain exactly these ink pixels.
        with tempfile.TemporaryDirectory() as td:
            rp=Path(td)/'ref.pdf';ss=Sheet(rp)
            for pieces,tip,d,tx,ty,val,box in refspec:
                for a,b,w in pieces:ss.line(a,b,w)
                ss.arrow(*tip,*d);ss.text(tx,ty,val,3.5,False)
            ss.finish()
            with fitz.open(rp) as rd:
                for pieces,tip,d,tx,ty,val,box in refspec:
                    rec=fitz.Rect(*[v*U for v in box]);z=p.get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);q=rd[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);assert (z.x,z.y,z.width,z.height)==(q.x,q.y,q.width,q.height) and z.samples==q.samples,('actual local roughness crop collision or missing ink',val)
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        def dist(q,a,b):
            dx=b[0]-a[0];dy=b[1]-a[1];t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/max(1e-16,dx*dx+dy*dy)));return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        assert all(black(q) for q in arrow_witnesses),'actual arrow/contact visible'
        assert all(black(q) for q in phase_witnesses),'actual phase arc raster'
        for q in table_runs:
            for ci in q['chars']:
                if chr(ci[0]).isspace():continue
                x0,y0,x1,y1=[round(v*4) for v in ci[3]];assert sum(px.samples_mv[y*px.stride+x]<150 for y in range(y0,y1) for x in range(x0,x1))>2,'actual table glyph raster visibility'
        rear=[];hatch=[];sec=[(a,b) for l in gs[2]['section'] for a,b in zip(l,l[1:])];rr=[]
        for l in gs[2]['full']['sharp']+gs[2]['full']['silhouette']:
            for a,b in zip(l,l[1:]):
                for t in (.25,.5,.75):
                    q=add(a,sub(b,a),t)
                    if min(dist(q,a,b) for a,b in sec)>.3:rr.append(A(q))
        assert len(rr)>5 and all(black(q) for q in rr),'actual rear-only full cut contour raster';rear.append(len(rr))
        for fn,poly,z0 in ((A,None,None),(B,PA,10),(C,PB,43)):
            hit=[0,0];cnt=[0,0]
            for x in np.arange(-43.2,38.5,1.5):
                for y in np.arange(.8,55.5,1.5) if fn==A else np.arange(-43.2,43.2,1.5):
                    X,Y=fn((x,y));Y=round((X+Y)/4)*4-X;y=(fn((0,0))[1]-Y)/(2 if fn==A else 2.5)
                    if fn==A:
                        if not 0<y<56 or min(dist((x,y),a,b) for a,b in sec)<.7:continue
                        i=int(s.isInside(V(x,0,y),1e-7))
                    else:
                        if math.hypot(x,y)>43.3 or x>38.3 or min(dist((x,y),a,b) for a,b in zip(poly,poly[1:]+poly[:1]))<.7:continue
                        i=int(not point_in_poly(poly,x,y))
                    cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for j,t in enumerate(notes):
            q=next(z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t);b=q['bbox'];x0,y0,x1,y1=[round(v*4) for v in b];n=sum(px.samples_mv[y*px.stride+x]<150 for y in range(y0,y1) for x in range(x0,x1));assert n>30,'actual TT raster visibility'
        assert all(black(T(pol((0,0),44,a))) and black(G(pol((0,0),44,a))) for a in (90,180,270)),'outer end raster'
    out={'native_contour_segments':count,'hatch':hatch,'rear_only_raster_points':rear,'local_roughness_crops':4,'arrow_witnesses':len(arrow_witnesses),'phase_arc_raster_witnesses':len(phase_witnesses),'table_cells':30,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out

def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0305.step';p=ROOT/'SPURV-0305.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('outer','flat','length','A_station','B_station','relief_radius','A_count','B_count','A_phase','B_phase','same_phase','swap_phase','A_inner','B_inner','same_form','swap_belts','B_width','A_width'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','removed_only','wrong_cut','wrong_bottom','swap_cuts','swap_phase_text','wrong_phase_geometry','swap_table','swap_ra','wrong_scale_label'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_rear_only',(215.5,87.6,216.8,88.4)),('masked_TT',(653,439,735,446)),('masked_relief_shelf',(170,149.8,171.5,150.6)),('masked_phase_arc',(792.4,122.5,793.4,123.7)),('masked_table',(608,317,617,323))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
