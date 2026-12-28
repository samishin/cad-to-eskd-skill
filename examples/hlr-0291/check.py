from geometry import *
from drawing import render,T,G,A,B,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='0d0c8e3c2a58513d6ab61e319c37fbbf303dd0d250d4cfa96c07351fbb2f4bb4'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-44,44,-44,44,0,31),1e-6),'bounds'
    # Independent integral of removed open notch over y∈[-3,3] inside analytic outer circle.
    notch_area=3*math.sqrt(44**2-3**2)+44**2*math.asin(3/44)-6*33
    v=math.pi*((44**2-20**2)*22-(28**2-24**2)*4+(44**2-31**2)*6*80/360+(44**2-35**2)*9*60/360)-6*notch_area
    assert abs(s.Volume()-v)<1e-5,'analytic volume'
    fs=s.Faces();assert len(fs)==21
    for a,h,area,minimum in [(0,28,math.pi*(44**2-31**2)*80/360-notch_area,31),(180,31,math.pi*(44**2-35**2)*60/360,35)]:
        q=[f for f in fs if f.geomType()=='PLANE' and abs(f.Center().z-h)<1e-6 and abs(f.Area()-area)<1e-6 and f.Center().x*math.cos(math.radians(a))>minimum*.85 and eq(f.normalAt().toTuple(),(0,0,1),1e-7)];assert len(q)==1,'distinct planar axial support address'
    def inside(r,a,z):a=math.radians(a);return s.isInside(V(r*math.cos(a),r*math.sin(a),z),1e-7)
    n=0
    for a in range(0,360,15):
        for r in (20.1,23.9,24.1,25,26,27.9,28.1,29,30):
            groove=24<r<28;assert inside(r,a,.1)!=groove and inside(r,a,3.9)!=groove and inside(r,a,4.1),'independent annular groove true depth and radii';n+=1
        assert not inside(19.9,a,11) and inside(20.1,a,11),'through bore'
        assert inside(26,a,21.9) and not inside(26,a,22.1),'groove independent opposite face'
    m=0
    for lo,hi,h,ri in [(-40,40,28,31),(150,210,31,35)]:
        for a in (lo+.1,lo+1,lo+6,hi-6,hi-1,hi-.1):
            for r in (ri+.1,ri+1,41,43.9):assert inside(r,a,h-.05) and not inside(r,a,h+.05) and not inside(ri-.05,a,22.1),'seat height and radial width';m+=1
        for a in (lo-.1,lo+.1,hi-.1,hi+.1):
            for z in (22.1,24,27.9):assert inside(40,a,z)==(lo<a<hi),'seat angular endpoint';m+=1
    k=0
    for x in (33.1,34,36,38,40,43.8):
        for y in (-3.1,-3.05,-2.95,0,2.95,3.05,3.1):
            if math.hypot(x,y)>43.99:continue
            for z in (22.1,24,27.9):assert s.isInside(V(x,y,z),1e-7)==(abs(y)>3),'actual open notch width/address';k+=1
            assert s.isInside(V(x,y,21.9),1e-7),'notch floor intact'
    for y in (-2.9,0,2.9):
        assert s.isInside(V(32.9,y,25),1e-7) and not s.isInside(V(33.1,y,25),1e-7),'notch root plane'
    for a in (45,60,90,120,135,225,250,270,300):assert not inside(40,a,22.1) and inside(40,a,21.9),'disjoint sectors'
    g=views(s);lp=closed_loops(g[2]['section']);assert len(lp)==2,'two independent axial material islands';lb=closed_loops(g[3]['section']);assert len(lb)==1,'connected transverse section through notch'
    for x,z in [(-44,0),(-44,31),(-35,31),(-35,22),(-20,22),(-20,0),(20,0),(20,22),(31,22),(31,28),(33,28),(33,22),(44,22),(44,0),(-28,0),(-28,4),(-24,4),(-24,0),(24,0),(24,4),(28,4),(28,0)]:assert any(eq((x,z),p,1e-5) for l in lp for p in l),'true axial section vertex'
    for x,z in [(-3,22),(-3,28),(3,22),(3,28)]:assert any(eq((x,z),p,1e-5) for l in lb for p in l),'true transverse notch profile'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(fs),'groove_probes':n,'seat_address_probes':m,'notch_probes':k,'open_notch_removed_mm3':6*notch_area,'section_loops':[2,1],'remaining_volume_mm3':[q['remaining_volume_mm3'] for q in g[2:]]}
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
        for fn,view in zip((T,G,A,B),(gs[0],gs[1],gs[2]['full'],gs[3]['full'])):
            k=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);k+=1
            count.append(k)
        for c,t,d,lab in [((100,370),(1,0),(0,-1),'А'),((360,370),(1,0),(0,-1),'А'),((306,246),(0,1),(-1,0),'Б'),((306,494),(0,1),(-1,0),'Б')]:
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and direction';arrow(c,d);x,y=add(c,d,-18);txt(lab,x,y+3)
        for t,x,y in [('А-А',230,44),('Б-Б',600,82),('В',600,265),('В',600,216)]:txt(t,x,y)
        assert exact((600,205),(600,185),.22);arrow((600,185),(0,-1))
        for a,b,y,ya,yb,t in [(142,318,232,175,175,'Ø88±0,1'),(190,270,188,175,175,'Ø40±0,1'),(182,278,202,175,175,'Ø48±0,1'),(174,286,216,175,175,'Ø56±0,1'),(142,160,91,113,113,'9±0,1'),(292,318,66,119,131,'13±0,1'),(296,318,80,119,131,'11±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(113,131,175,142,142,'22±0,1'),(125,113,131,142,142,'9±0,1'),(345,119,131,318,318,'6±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        assert exact((174,167),(92,167),.22) and exact((174,175),(92,175),.22) and exact((94,161),(94,181),.22);arrow((94,167),(0,1));arrow((94,175),(0,-1));hcheck(txtv('4±0,1',92.2,155))
        assert exact((589,102),(611,102),.22);arrow((594,102),(1,0));arrow((606,102),(-1,0));hcheck(txt('6±0,1',600,100));assert exact((594,119),(594,100),.22) and exact((606,119),(606,100),.22)
        c=(230,370);r=111
        for st,en,lab,at in [(-40,40,'80°±0,5°',(355,341)),(150,210,'60°±0,5°',(104,341))]:
            q=[q for q,w in curves if abs(w-.22)<.008 and eq(q[0][0],pol(c,r,st)) and eq(q[-1][-1],pol(c,r,en))];assert len(q)==1,'actual sector angle arc'
            for th,n in ((st,-1),(en,1)):
                z=math.radians(th);arrow(pol(c,r,th),(-n*math.sin(z),-n*math.cos(z)));assert exact(pol(c,88,th),pol(c,r+2,th),.22)
            hcheck(txt(lab,*at))
        for tip,el,val in [((149,113),(95,73),'Ra 3,2'),((294,119),(365,96),'Ra 1,6')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1,'surface-addressed roughness'
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Биссектрисы секторов в плоскости', '    А-А, направлены противоположно.', '2. Вырез посередине сектора 80°.', '3. Внутренняя кольцевая проточка', '    открыта с противоположного торца.', '4. Материал, технология не заданы.', '5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(467+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        def dist(q,a,b):
            dx=b[0]-a[0];dy=b[1]-a[1];t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/max(1e-16,dx*dx+dy*dy)));return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        rear=[];hatch=[]
        for fn,cutg in zip((A,B),gs[2:]):
            sec=[(a,b) for l in cutg['section'] for a,b in zip(l,l[1:])];rr=[]
            for l in cutg['full']['sharp']+cutg['full']['silhouette']:
                for a,b in zip(l,l[1:]):
                    for t in (0.25,.5,.75):
                        q=add(a,sub(b,a),t)
                        if min(dist(q,a,b) for a,b in sec)>.3:rr.append(fn(q))
            assert len(rr)>5 and all(black(q) for q in rr),'actual rear-only full cut contour raster';rear.append(len(rr))
            hit=[0,0];cnt=[0,0];lim=44 if fn==A else math.sqrt(44**2-38**2)
            for x in np.arange(-lim+.7,lim-.7,1.3):
                for z in np.arange(.8,30.5,1.2):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(175-Y)/2;r=abs(x)
                    if fn==A:
                        if min(abs(r-v) for v in (20,24,28,31,33,35,44))<.6 or min(abs(z-v) for v in (0,4,22,28,31))<.6:continue
                        i=int((0<z<22 and r>20 and not(z<4 and 24<r<28)) or (x<0 and 22<z<31 and r>35) or (x>0 and 22<z<28 and 31<r<33))
                    else:
                        if min(abs(r-v) for v in (3,lim))<.6 or min(abs(z-v) for v in (0,22,28,31))<.6:continue
                        i=int(0<z<22 or (22<z<28 and r>3))
                    cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for j,t in enumerate(notes):
            q=next(z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t);b=q['bbox'];x0,y0,x1,y1=[round(v*4) for v in b];n=sum(px.samples_mv[y*px.stride+x]<150 for y in range(y0,y1) for x in range(x0,x1));assert n>30,'actual TT raster visibility'
        assert all(black(T(pol((0,0),44,a))) for a in (0,90,180,270)) and all(black(G(pol((0,0),r,a))) for r in (20,24,28,44) for a in (45,135,225,315)),'outer and groove raster'
    out={'native_contour_segments':count,'hatch':hatch,'rear_only_raster_points':rear,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out

def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0291.step';p=ROOT/'SPURV-0291.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('outer','body','bore','groove_shift','groove_depth','groove_top','swap_pads','rotate_right','rotate_left','seat_width','seat_angle','notch_start','notch_shift','notch_width','notch_deep','notch_left','no_notch'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','removed_only','wrong_cut','wrong_bottom','swap_cuts','swap_heights_text','swap_widths','swap_angles','swap_ra'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_rear_only',(225,130.3,235,131.7)),('masked_TT',(653,461,735,468))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
