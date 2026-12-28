from geometry import *
from drawing import render,T,A,B,C,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='e0438222cb730e49fecc77925c61b98a1f575dad6d4ab09987543e2f1630e588'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def metrics(poly):
    p=poly+[poly[0]];cross=[a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:])];area=sum(cross)/2;return area,sum((a[0]+b[0])*c for a,b,c in zip(p,p[1:],cross))/6

def clip_u(poly,c,positive):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ia=(a[0]>=c)==positive;ib=(b[0]>=c)==positive
        if ia:out.append(a)
        if ia!=ib:out.append((c,a[1]+(b[1]-a[1])*(c-a[0])/(b[0]-a[0])))
    return out

def local_world(c,ang,u,v,z):
    th=math.radians(ang);return V(c[0]+u*math.cos(th)-v*math.sin(th),c[1]+u*math.sin(th)+v*math.cos(th),z)
def point_in_convex(poly,u,v):
    return all((b[0]-a[0])*(v-a[1])-(b[1]-a[1])*(u-a[0])>1e-6 for a,b in zip(poly,poly[1:]+poly[:1]))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,150,0,100,0,36),1e-6),'bounds'
    specs=[(POL1,(38,32),0,-25,25,7,10,15,4,True),(POL2,(108,68),-30,-20,20,-6,12,10,5,False)]
    v=150*100*36;normals=[];counts=[];step_probes=0;walls=0
    for poly,c,ang,lo,hi,split,base,alpha,dh,pos in specs:
        m=math.tan(math.radians(alpha));area,mu=metrics(poly);steparea,_=metrics(clip_u(poly,split,pos));v-=area*(36-base+lo*m)-m*mu-dh*steparea
        # four actual planes independently identified by actual normal, area and floor intercept.
        theta=math.radians(ang);nn=(-math.sin(math.radians(alpha))*math.cos(theta),-math.sin(math.radians(alpha))*math.sin(theta),math.cos(math.radians(alpha)))
        for side in (False,True):
            pa,pm=metrics(clip_u(poly,split,side));off=dh if side==pos else 0;want=pa/math.cos(math.radians(alpha));found=[]
            for f in s.Faces():
                if f.geomType()!='PLANE' or not eq(f.normalAt().toTuple(),nn,1e-7):continue
                q=f.Center();u=(q.x-c[0])*math.cos(theta)+(q.y-c[1])*math.sin(theta)
                if abs(q.z-(base+(u-lo)*m+off))<1e-6 and abs(f.Area()-want)<1e-6 and (u>split)==side:found.append(f)
            assert len(found)==1,'actual inclined planar floor normal, area, intercept, side';normals.append(nn)
        def floor(u):return base+(u-lo)*m+(dh if (u>split)==pos else 0)
        n=0
        for u in np.linspace(lo+.2,hi-.2,13):
            for vv in np.linspace(min(q[1] for q in poly)+.2,max(q[1] for q in poly)-.2,9):
                if point_in_convex(poly,u,vv):
                    z=floor(u);assert s.isInside(local_world(c,ang,u,vv,z-.05),1e-7) and not s.isInside(local_world(c,ang,u,vv,z+.05),1e-7),'true inclined floor probe';n+=1
        counts.append(n)
        for vv in (-7,-3,0,4,7):
            z=base+(split-lo)*m+dh/2
            assert s.isInside(local_world(c,ang,split+.05,vv,z),1e-7)==pos and s.isInside(local_world(c,ang,split-.05,vv,z),1e-7)!=pos,'true step phase and height';step_probes+=2
        for aa,bb in zip(poly,poly[1:]+poly[:1]):
            dx,dy=bb[0]-aa[0],bb[1]-aa[1];nx,ny=unit((-dy,dx));
            for t in (.15,.5,.85):
                u,vv=add(aa,(dx,dy),t);z=27.8 if ang==0 else 31
                assert not s.isInside(local_world(c,ang,u+.07*nx,vv+.07*ny,z),1e-7) and s.isInside(local_world(c,ang,u-.07*nx,vv-.07*ny,z),1e-7),'true polygon wall address';walls+=1
    v+=50*5*8;assert abs(s.Volume()-v)<1e-5,'independent analytic volume and roof'
    roof=0
    for u in (-24,-18,-8,0,7.1,15,24):
        for vv in (10.1,12,14.8):assert not s.isInside(V(38+u,32+vv,27.95),1e-7) and s.isInside(V(38+u,32+vv,28.05),1e-7),'actual overhang underside';roof+=1
        assert not s.isInside(V(38+u,41.9,35),1e-7) and s.isInside(V(38+u,42.1,35),1e-7),'actual roof front phase';roof+=1
    sep=0
    for x in (65,70,75,80):
        for y in (20,32,50,68,85):
            for z in (5,20,34):assert s.isInside(V(x,y,z),1e-7),'independent pockets separated by material';sep+=1
    g=views(s);loops=[closed_loops(z['section']) for z in g[1:]];assert [len(z) for z in loops]==[1,1,1]
    for k,ws in enumerate([[(13,10),(45,10+32*math.tan(math.radians(15))),(45,14+32*math.tan(math.radians(15))),(63,14+50*math.tan(math.radians(15)))],[(-20,17),(-6,17+14*math.tan(math.radians(10))),(-6,12+14*math.tan(math.radians(10))),(20,12+40*math.tan(math.radians(10)))],[(17,10+25*math.tan(math.radians(15))),(47,10+25*math.tan(math.radians(15))),(47,28),(42,28),(42,36)]]):
        assert all(any(eq(q,p,1e-5) for l in loops[k] for p in l) for q in ws),'actual section address vertex'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(s.Faces()),'actual_floor_normals':normals,'floor_probe_pairs':counts,'step_address_probes':step_probes,'polygon_wall_probe_pairs':walls,'overhang_probe_pairs':roof,'separating_material_probes':sep,'section_loops':[1,1,1]}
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
        index=set()
        for a,b,w in lines:
            index.add(tuple(round(v,3) for v in (*a,*b,w)));index.add(tuple(round(v,3) for v in (*b,*a,w)))
        def exact(a,b,w):
            if tuple(round(v,3) for v in (*a,*b,w)) in index:return True
            return any(abs(v-w)<.008 and ((eq(a,x) and eq(b,y)) or (eq(a,y) and eq(b,x))) for x,y,v in lines)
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
        for fn,view in zip((T,A,B,C),(gs[0],gs[1]['full'],gs[2]['full'],gs[3]['full'])):
            k=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);k+=1
            count.append(k)
        d=(.5,-math.sqrt(3)/2);dd=(math.sqrt(3)/2,.5)
        for c,t,d,lab in [((56,416),(1,0),(0,-1),'А'),((384,416),(1,0),(0,-1),'А'),(add(T((108,68)),dd,-192),dd,d,'Б'),(add(T((108,68)),dd,150),dd,d,'Б'),((146,263),(0,1),(-1,0),'В'),((146,497),(0,1),(-1,0),'В')]:
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and direction';arrow(c,d);x,y=add(c,d,-18);txt(lab,x,y+3)
        for t,x,y in [('А-А',220,43),('Б-Б',640,43),('В-В',570,328)]:txt(t,x,y)
        for c,ang,idx in [(T((38,32)),0,1),(T((108,68)),-30,2)]:
            a=math.radians(ang);u=(math.cos(a),-math.sin(a));v=(-math.sin(a),-math.cos(a))
            for d,lab in ((u,'u'+str(idx)),(v,'v'+str(idx))):
                t=add(c,d,10);assert exact(c,t,.22),'actual local coordinate system origin and direction';arrow(t,d);pt=add(c,d,17);pt=add(add(c,d,12),(1,0),4) if lab[0]=='v' and idx==1 else pt;txt(lab,*pt)
        for a,b,y,ya,yb,t in [(70,370,189,170,170,'150±0,1'),(96,196,76,98,98,'50*'),(640,720,76,98,98,'40*')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(40,280,480,70,70,'100±0,1'),(42,98,170,70,70,'36±0,1'),(547,360,376,554,554,'8*')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        assert exact((549,341),(569,341),.22);arrow((554,341),(1,0));arrow((564,341),(-1,0));hcheck(txt('5*',559,339));assert exact((554,360),(554,339),.22) and exact((564,376),(564,339),.22)
        assert exact((504,351),(564,351),.22);arrow((504,351),(-1,0));arrow((564,351),(1,0));hcheck(txt('30*',534,349.4));assert exact((504,360),(504,349),.22) and exact((564,376),(564,349),.22)
        c2=T((108,68));du=(math.sqrt(3)/2,.5);dv=(.5,-math.sqrt(3)/2);mid=add(c2,du,60);pa=add(mid,dv,-24);pb=add(mid,dv,24)
        assert exact(pa,pb,.22);arrow(pa,tuple(-v for v in dv));arrow(pb,dv)
        for sign in (-1,1):assert exact(add(add(c2,du,32),dv,24*sign),add(add(mid,du,2),dv,24*sign),.22)
        q=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])=='24*' and eq(r['dir'],dv,1e-5)];assert len(q)==1;hcheck(q[0]);f=tuple(v/U for v in q[0]['chars'][0][2]);label=add(mid,du,-1.6);v=sub(f,label);assert abs(sum(a*b for a,b in zip(v,du)))<.03 and -4<sum(a*b for a,b in zip(v,dv))<-2,'actual rotated width text address'
        for tip,el,val in [(A((23,10+10*math.tan(math.radians(15)))),(100,58),'Ra 1,6'),(A((54,10+41*math.tan(math.radians(15))+4)),(209,57),'Ra 1,6'),(B((-14,17+6*math.tan(math.radians(10)))),(608,58),'Ra 3,2'),(B((12,12+32*math.tan(math.radians(10)))),(725,58),'Ra 3,2')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1,'surface-addressed roughness'
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        # Every coordinate cell and actual table border is checked by physical address.
        x=[420,490,545,600,655,710,800];y=208;rh=8
        for q in x:assert exact((q,y),(q,y+9*rh),.22)
        for i in range(10):assert exact((x[0],y+i*rh),(x[-1],y+i*rh),.22)
        rows=[['Вершина','u1, мм','v1, мм','u2, мм','v2, мм','Обход']]
        for i in range(8):
            a=POL1[i] if i<len(POL1) else ('-','-');b=POL2[i];rows.append([str(i+1),*(str(v) for v in a),*(str(v) for v in b),'По порядку' if i==0 else ''])
        tablecells=0
        for j,row in enumerate(rows):
            for i,val in enumerate(row):
                if val:txt(val,(x[i]+x[i+1])/2,y+j*rh+5.8);tablecells+=1
        def lefttxt(t,x,y):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t and eq(tuple(k/U for k in z['chars'][0][2]),(x,y),.08)];assert len(q)==1,('addressed table/TT text',t,x,y);return q[0]
        lefttxt('Учебная таблица координат контуров П1 и П2 (±0,1 мм)',420,198)
        for j,t in enumerate(['П1: начало (38; 32), угол оси u1 к +X 0°±0,5°.','П2: начало (108; 68), угол оси u2 к +X -30°±0,5°.','X вправо, Y вверх; начало — левый нижний угол плиты.','Координаты начал ±0,1 мм. Контуры замкнуты.', 'Полный контур П1 задан под нависающей полкой.']):lefttxt(t,420,288+j*7)
        notes=['1. П1: z=10±0,1 при u1=-25. Наклон','    обеих плоскостей дна 15°±0,5° вдоль +u1.','    Ступень +4±0,1 при u1=7±0,1 по росту u1.','2. П2: z=17±0,1 при u2=-20. Наклон','    обеих плоскостей дна 10°±0,5° вдоль +u2.','    Ступень -5±0,1 при u2=-6±0,1 по росту u2.','3. П1: полка от v1=10±0,1; низ z=28±0,1.','4. z от нижней плоскости плиты; углы к ней.','5. * Размеры для справок.','6. Материал, технология не заданы.','7. Для выпуска пересмотреть размерную схему.', '8. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=lefttxt(t,654,441+j*8);b=tuple(v/U for v in q['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        def dist(q,a,b):
            dx=b[0]-a[0];dy=b[1]-a[1];t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/max(1e-16,dx*dx+dy*dy)));return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        rear=[];hatch=[]
        for fn,cutg in zip((A,B,C),gs[1:]):
            sec=[(a,b) for l in cutg['section'] for a,b in zip(l,l[1:])];rr=[]
            for l in cutg['full']['sharp']+cutg['full']['silhouette']:
                for a,b in zip(l,l[1:]):
                    for t in (.25,.5,.75):
                        q=add(a,sub(b,a),t)
                        if min(dist(q,a,b) for a,b in sec)>.3:rr.append(fn(q))
            assert len(rr)>2 and all(black(q) for q in rr),'actual rear-only full cut contour raster';rear.append(len(rr))
            hit=[0,0];cnt=[0,0];xs=[a[0] for a,b in sec]+[b[0] for a,b in sec]
            for x in np.arange(min(xs)+.7,max(xs)-.7,1.6):
                for z in np.arange(.8,35.6,1.6):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
                    if min(dist((x,z),a,b) for a,b in sec)<.7 or not 0<z<36:continue
                    w=V(x,32,z) if fn==A else local_world((108,68),-30,x,0,z) if fn==B else V(38,x,z)
                    i=int(s.isInside(w,1e-7));cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for j,t in enumerate(notes):
            q=next(z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t);b=q['bbox'];x0,y0,x1,y1=[round(v*4) for v in b];n=sum(px.samples_mv[y*px.stride+x]<150 for y in range(y0,y1) for x in range(x0,x1));assert n>30,'actual TT raster visibility'
        assert all(black(T(q)) for q in [(13,32),(63,32),(38,17),(38,42),(45,27),(0,50),(150,50)]),'actual pocket and plate raster'
    out={'native_contour_segments':count,'hatch':hatch,'rear_only_raster_points':rear,'table_cells':tablecells,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out

def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0295.step';p=ROOT/'SPURV-0295.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('plate_length','step_shift_A','step_shift_B','flat_A','flat_B','step_height_A','step_height_B','roof_shift','roof_height','no_roof','shift_A','shift_B','angle_B','swap_slopes'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','removed_only','wrong_cut','swap_cuts','swap_table','swap_floor_text','swap_ra'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_rear_only',(143,113.3,149,114.7)),('masked_TT',(653,435,760,442))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
