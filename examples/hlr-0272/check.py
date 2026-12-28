from geometry import *
from drawing import render,F,T,Rv,E,NA,SA,H,NB,SB,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io,itertools
from fontTools.ttLib import TTFont
REQHASH='3d3a411d00e0d8dbe6b25a1088280625f10923881ca77082bd7f0b2b9356cb66'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def distance(p,q,d):return (p-q).cross(d).Length
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,80,0,60,0,50),1e-6),'bounds'
    a0,a1,b0,b1=[V(*q) for q in [(20,0,14),(30,28,50),(80,20,15),(52,60,25)]]
    da=(a1-a0).normalized();db=(b1-b0).normalized();cross=da.cross(db);sep=abs((b0-a0).dot(cross))/cross.Length
    assert cross.Length>.5 and sep>9,'true skew separated axis geometry'
    v=80*60*50-math.pi*16*(a1-a0).Length-math.pi*25*(b1-b0).Length
    assert abs(s.Volume()-v)<1e-4,'independent integral volume'
    faces={};cyl=[]
    for f in s.Faces():
        if f.geomType()=='PLANE':
            b=f.BoundingBox();dims=(b.xlen,b.ylen,b.zlen);axis=int(np.argmin(dims));centre=f.Center();pos=centre.toTuple()[axis];faces[(axis,round(pos))]=f
        elif f.geomType()=='CYLINDER':
            c=f._geomAdaptor().Cylinder();n=c.Axis().Direction();loc=c.Location()
            cyl.append((c.Radius(),V(n.X(),n.Y(),n.Z()),V(loc.X(),loc.Y(),loc.Z())))
        else:raise AssertionError('unexpected face geometry')
    assert len(faces)==6 and len(cyl)==2
    ell=[]
    for p,q,d,r,e1,e2 in [(a0,a1,da,4,(1,0),(2,50)),(b0,b1,db,5,(0,80),(1,60))]:
        assert sum(abs(rad-r)<1e-6 and abs(abs(n.dot(d))-1)<1e-7 and distance(loc,p,d)<1e-6 for rad,n,loc in cyl)==1,'actual cylinder axis/address'
        for pt,k in ((p,e1),(q,e2)):
            f=faces[k];ee=[e for e in f.Edges() if e.geomType()=='ELLIPSE'];assert len(ee)==1,'physical four face ellipses'
            el=ee[0]._geomAdaptor().Ellipse();cc=el.Location();rad=r/abs(d.toTuple()[k[0]])
            assert eq((cc.X(),cc.Y(),cc.Z()),pt.toTuple(),1e-6) and abs(el.MinorRadius()-r)<1e-6 and abs(el.MajorRadius()-rad)<1e-6,'true ellipse centre and major/minor'
            ell.append({'face_axis_position':k,'center':pt.toTuple(),'major_d_mm':2*rad,'minor_d_mm':2*r})
    probes=0
    for p,q,r in [(a0,a1,4),(b0,b1,5)]:
        d=(q-p).normalized();x=d.cross(V(0,0,1)).normalized();y=d.cross(x)
        for t in (.15,.25,.5,.75,.85):
            c=p+(q-p)*t
            for ang in range(0,360,45):
                n=x*math.cos(math.radians(ang))+y*math.sin(math.radians(ang))
                assert not s.isInside(c+n*(r-.05),1e-7) and s.isInside(c+n*(r+.05),1e-7),'true continuous full bore/radial material';probes+=1
            assert not s.isInside(c,1e-7)
    # Closest axis midpoint lies inside block; physical material there proves no connecting hidden cavity.
    u,vv=da.toTuple(),db.toTuple();M=np.array([u,tuple(-v for v in vv)]).T;tau=np.linalg.lstsq(M,np.array((b0-a0).toTuple()),rcond=None)[0];c1=a0+da*tau[0];c2=b0+db*tau[1]
    between=[]
    for t in (.2,.35,.5,.65,.8):
        p=c1+(c2-c1)*t
        if all(.1<v<lim-.1 for v,lim in zip(p.toTuple(),(80,60,50))) and distance(p,a0,da)>4.1 and distance(p,b0,db)>5.1:
            assert s.isInside(p,1e-7),'actual separating solid';between.append(p.toTuple())
    assert len(between)>=1,'physical material witness inside'
    g=views(s);sections=[]
    for i,p,q,r,other,od,orr in [(5,a0,a1,4,b0,db,5),(8,b0,b1,5,a0,da,4)]:
        cut=g[i];N,X,Y=basis(cut['normal'],cut['xdir']);mid=(p+q)*.5;assert abs(abs(N.dot((q-p).normalized()))-1)<1e-8 and eq(cut['midpoint'],mid.toTuple(),1e-8)
        loops=closed_loops(cut['section']);assert len(loops)==(2 if i==5 else 3)
        c=(mid.dot(X),mid.dot(Y));circle=[l for l in loops if max(abs(math.dist(pt,c)-r) for pt in l)<1e-5];assert len(circle)==1,'true normal circular cross section'
        # Every section edge must be the actual box boundary or one of the two cylinders, not a projected oval.
        counts=[0,0,0]
        for l in loops:
            for x,y in l:
                pp=X*x+Y*y+N*mid.dot(N)
                err=[min(abs(v-k) for v,k in zip(pp.toTuple(),(0,0,0))) ,abs(distance(pp,p,(q-p).normalized())-r),abs(distance(pp,other,od)-orr)]
                err[0]=min(abs(v-z) for v,lim in zip(pp.toTuple(),(80,60,50)) for z in (0,lim));j=int(np.argmin(err));assert err[j]<1e-4,'actual cross section contour on BREP class';counts[j]+=1
        assert min(counts)>0,'other bore present in true section as notch or separate ellipse'
        sections.append({'loops':len(loops),'point_classes_box_circle_other_bore':counts})
    return s,g,{'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_axes_distance_mm':sep,'axis_angle_deg':math.degrees(math.acos(da.dot(db))),'face_ellipses':ell,'physical_bore_probe_pairs':probes,'separating_solid_witnesses':between,'sections':sections}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='1:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
        lines=[];tris=[];circles=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[];cc=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
                elif it[0]=='c':cc.append(it)
            if dr['type']=='f' and cc:circles.append(tuple(v/U for v in dr['rect']))
            if dr['type']=='f' and pts:tris.append(pts)
        bins={}
        for i,(a,b,w) in enumerate(lines):
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w,i))
        def exact(a,b,w):
            k,l=round(a[0]*10),round(a[1]*10)
            return [i for di in (-1,0,1) for dj in (-1,0,1) for x,y,v,i in bins.get((k+di,l+dj),[]) if abs(v-w)<.008 and eq(a,x) and eq(b,y)]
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
        for fn,view in zip((F,T,Rv,E,NA,SA,H,NB,SB),gs):
            k=0;used=set()
            for l in view.get('section',view.get('sharp',[])+view.get('silhouette',[])):
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    ids=exact(fn(a),fn(b),.6);assert ids,('native CAD contour',fn.__name__,a,b);used.update(ids);k+=1
            if fn in (SA,SB):
                box=(143,337,385,546) if fn==SA else (410,605,416,523)
                loc={i for i,(a,b,w) in enumerate(lines) if abs(w-.6)<.008 and all(box[0]<x<box[1] and box[2]<y<box[3] for x,y in (a,b))}
                assert used==loc,'removed section no projected background'
            count.append(k)
        for xx,y,lab in [(372,88,'В'),(385,233,'Г'),(630,78,'Д'),(640,222,'Е'),(240,354,'А-А (2:1)'),(510,389,'Б-Б (2:1)')]:txt(lab,xx,y)
        for a,b,y,ya,yb,t in [(150,230,191,172,172,'80±0,1'),(52,112,191,172,172,'60±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        x,a,b=245,122,172
        assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv('50±0,1',x-1.8,(a+b)/2))
        for y in (a,b):assert exact((230,y),(247,y),.22)
        def vm(tip,tail,lab):
            assert exact(tail,tip,.22);arrow(tip,sub(tip,tail));txt(lab,tail[0]+(-8 if lab=='Д' else 3),tail[1]+(3 if lab=='Д' else -5))
        for p0,q0,tip,lab in [(A0,A1,(245,301),'В'),(B0,B1,(245,230),'Г')]:
            d,h0,n=axes(p0,q0);direction=(-n.x,n.y);vm(tip,add(tip,direction,-16),lab)
        for p0,q0,fn,scale,lab,lab2 in [(A0,A1,E,65,'А','Д'),(B0,B1,H,42,'Б','Е')]:
            d,h0,n=axes(p0,q0);mid=(p0+q0)*.5;u=fn((mid.dot(h0),mid.z));dire=(math.hypot(d.x,d.y),-d.z);tang=(-dire[1],dire[0])
            assert abs(sum(x*y for x,y in zip(dire,tang)))<1e-8
            for sign in (-1,1):
                c=add(u,tang,scale*sign);assert exact(add(c,tang,-3),add(c,tang,3),.8) and exact(add(c,dire,-10),c,.22),'real cut plane/address';arrow(c,dire);x,y=add(c,dire,-19);txt(lab,x,y+3)
            start=fn((p0.dot(h0),p0.z));vm(add(start,dire,-14),add(start,dire,-30),lab2)
        d,h0,n=axes(B0,B1)
        for tip,el,end,lab in [(F((20,14)),(137,108),(113,108),'А1'),(T((30,28)),(205,213),(230,213),'А2'),(Rv((20,15)),(78,110),(103,110),'Б1'),(H((B1.dot(h0),B1.z)),(419,242),(449,242),'Б2')]:
            assert exact(tip,el,.22) and exact(el,end,.22) and sum(eq(q,(tip[0]-.58,tip[1]-.58,tip[0]+.58,tip[1]+.58)) for q in circles)==1,'real coordinate entry/exit leader';txt(lab,(el[0]+end[0])/2,el[1]-1.5)
        for p0,q0,fn,rad,lab,angle,el,end,ra,el2 in [(A0,A1,SA,8,'⌀8±0,05',145,(133,368),(91,368),'Ra 1,6',(335,362)),(B0,B1,SB,10,'⌀10±0,05',45,(618,405),(646,405),'Ra 3,2',(621,535))]:
            d,h0,n=axes(p0,q0);N,X,Y=basis((-d).toTuple(),n.toTuple());mid=(p0+q0)*.5;c=fn((mid.dot(X),mid.dot(Y)));tip=pol(c,rad,angle)
            assert exact(tip,el,.22) and exact(el,end,.22),'correct true circular diameter leader';arrow(tip,sub(tip,el));hcheck(txt(lab,(el[0]+end[0])/2,el[1]-1.5))
            tip=pol(c,rad,20 if fn==SA else 300);assert exact(tip,el2,.22);arrow(tip,sub(tip,el2));x,y=el2
            assert exact((x-2.5,y-4),el2,.22) and exact(el2,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==ra and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1
        # Independently addressed table values, every row+cell; identical text multiset permutation rejected.
        xx=[651,674,695,742,788,836];yy=[354,364,374,384,394,404]
        for x in xx[1:-1]:assert exact((x,yy[0]),(x,yy[-1]),.22)
        for y in yy[1:-1]:assert exact((xx[0],y),(xx[-1],y),.22)
        rows=[['Отв.','Точка','X','Y','Z'],['А','А1','20','0','14'],['А','А2','30','28','50'],['Б','Б1','80','20','15'],['Б','Б2','52','60','25']]
        for j,row in enumerate(rows):
            for i,k in enumerate(row):txt(k,(xx[i]+xx[i+1])/2,yy[j]+7)
        txt('Координаты осей, мм',742,346)
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Начало координат — левый передний','    нижний угол блока.','2. Координаты центров на гранях —','    по таблице. 0 и габарит задают грань.','    Остальные координаты ±0,1.','3. Сечения А-А и Б-Б выполнены через','    середины осей отверстий.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(450+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        hatch=[];a0,a1,b0,b1=A0,A1,B0,B1;da=(a1-a0).normalized();db=(b1-b0).normalized()
        for fn,idx,p0,q0 in [(SA,5,a0,a1),(SB,8,b0,b1)]:
            cut=gs[idx];N,X,Y=basis(cut['normal'],cut['xdir']);mid=(p0+q0)*.5;allpts=[q for l in cut['section'] for q in l]
            hit=[0,0];cnt=[0,0]
            for x in np.arange(min(q[0] for q in allpts)+.5,max(q[0] for q in allpts)-.5,1.2):
                for y in np.arange(min(q[1] for q in allpts)+.5,max(q[1] for q in allpts)-.5,1.2):
                    xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
                    pp=X*x+Y*y+N*mid.dot(N)
                    if any(not .5<v<lim-.5 for v,lim in zip(pp.toTuple(),(80,60,50))):continue
                    a=distance(pp,a0,da);b=distance(pp,b0,db)
                    if abs(a-4)<.6 or abs(b-5)<.6:continue
                    i=int(a>4 and b>5);cnt[i]+=1;hit[i]+=black((xx,yy))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for p0,q0,fn,r in [(A0,A1,NA,4),(B0,B1,NB,5),(A0,A1,SA,8),(B0,B1,SB,10)]:
            d,h0,n=axes(p0,q0);N,X,Y=basis((-d).toTuple(),n.toTuple());mid=(p0+q0)*.5;c=fn((mid.dot(X),mid.dot(Y)))
            assert all(black(pol(c,r,t)) for t in (15,70,130,200,275,330)),'visible true circular view/section raster'
    out={'native_contour_segments':count,'hatch':hatch,'auxiliary':aux,'table_cells':25}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0272.step';p=ROOT/'SPURV-0272.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('length','mirrorA','shiftA','shiftB','wrong_exit','intersect','diameter','blind'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','wrong_normal','swap_sections','wrong_table','swap_table','wrong_note'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_circle',(629,127,633,131)),('masked_table',(699,373,725,382))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
