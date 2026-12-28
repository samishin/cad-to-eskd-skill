from geometry import *
from drawing import render,T,G,D,A,B,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from scipy.integrate import quad
from fontTools.ttLib import TTFont
REQHASH='ebdf0754f9554534cb6d7d99d6937da3a00f81141f3de4ff2d60e2bc15ca12e0'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-30,36,-30,38,0,64),1e-5),'bounds'
    v=math.pi*(22**2-10**2)*48+math.pi*(30**2-10**2)*16
    for end,ro,rc,dc,rb,dep in [(36,9,6,4,4,12),(38,8,5,3,3,14)]:
        v+=quad(lambda t:2*math.sqrt(ro*ro-t*t)*(end-math.sqrt(22*22-t*t)),-ro,ro,epsabs=1e-7)[0]-math.pi*(rb*rb*dep+(rc*rc-rb*rb)*dc)
    assert abs(s.Volume()-v)<.02,'analytic volume'
    cylinders=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            c=f._geomAdaptor().Cylinder();n=c.Axis().Direction();loc=c.Location();b=f.BoundingBox()
            cylinders.append((c.Radius(),(n.X(),n.Y(),n.Z()),(loc.X(),loc.Y(),loc.Z()),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
    for axis,z,od,end,rc,dc,rb,dep in [(0,22,9,36,6,4,4,12),(1,42,8,38,5,3,3,14)]:
        for radius,lo,hi in [(od,None,end),(rc,end-dc,end),(rb,end-dep,end-dc)]:
            found=[q for q in cylinders if abs(q[0]-radius)<1e-6 and abs(q[1][axis])>.999999 and abs(q[2][2]-z)<1e-6 and (lo is None or abs(q[3][2*axis]-lo)<1e-6) and abs(q[3][2*axis+1]-hi)<1e-6 and abs(q[2][1-axis])<1e-6]
            assert len(found)==1,('true independently addressed radial cylinder',axis,radius,lo,hi)
    probes=0
    for axis,z,end,ro,rc,dc,rb,dep in [(0,22,36,9,6,4,4,12),(1,42,38,8,5,3,3,14)]:
        def pt(r,t,z0):return V(r,t,z0) if axis==0 else V(t,r,z0)
        for u,rad in [(end-1,rc),(end-dc-1,rb),(end-dep-.1,0)]:
            for a in range(0,360,45):
                th=math.radians(a)
                if rad:
                    assert not s.isInside(pt(u,(rad-.05)*math.cos(th),z+(rad-.05)*math.sin(th)),1e-7) and s.isInside(pt(u,(rad+.05)*math.cos(th),z+(rad+.05)*math.sin(th)),1e-7),'radial wall probes';probes+=1
                else:
                    assert s.isInside(pt(u,rb*.8*math.cos(th),z+rb*.8*math.sin(th)),1e-7) and not s.isInside(pt(u+.2,rb*.8*math.cos(th),z+rb*.8*math.sin(th)),1e-7),'blind floor probes';probes+=1
        for u in (10.1,14,18,22,23.9):assert s.isInside(pt(u,0,z),1e-7),'remaining solid between floor and central bore';probes+=1
        assert not s.isInside(pt(9.9,0,z),1e-7)
    for z in (1,8.1,22,42,55.9,63):
        for th in range(0,360,45):
            t=math.radians(th);assert not s.isInside(V(9.9*math.cos(t),9.9*math.sin(t),z),1e-7) and s.isInside(V(10.1*math.cos(t),10.1*math.sin(t),z),1e-7),'true axial bore';probes+=1
    g=views(s)
    for cut,z,end,dc,dep,rc,rb in [(g[3],22,36,4,12,6,4),(g[4],42,38,3,14,5,3)]:
        lp=closed_loops(cut['section']);assert len(lp)==2
        points=[x for l in lp for x in l]
        for x,y in [(10,0),(10,64),(end,z-rc),(end,z+rc),(end-dc,z-rc),(end-dc,z+rc),(end-dc,z-rb),(end-dc,z+rb),(end-dep,z-rb),(end-dep,z+rb)]:assert any(eq(q,(x,y),1e-5) for q in points),'true stepped blind cut vertex'
    return s,g,{'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(s.Faces()),'cylinders':len(cylinders),'physical_probe_pairs':probes,'wall_along_radial_axis_mm':[14,14],'true_cut_loops':[2,2]}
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
        for fn,view in zip((T,G,D,A,B),(gs[0],gs[1],gs[2],gs[3]['full'],gs[4]['full'])):
            k=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);k+=1
            count.append(k)
        def mark(c,t,d,lab):
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and arrow line'
            arrow(c,d);x,y=add(c,d,-19);txt(lab,x,y+3)
        for x in (74,225):mark((x,142),(1,0),(0,-1),'А')
        for y in (58,213):mark((145,y),(0,1),(-1,0),'Б')
        for tip,tail,lab in [((238,142),(254,142),'В'),((145,45),(145,27),'Г')]:
            assert exact(tail,tip,.22);arrow(tip,sub(tip,tail));txt(lab,tail[0]+(8 if tail[0]!=tip[0] else 0),tail[1]-5)
        for t,x,y in [('В',355,66),('Г',640,66),('А-А',180,276),('Б-Б',465,276)]:txt(t,x,y)
        for fn,z,rads,places,labels in [(G,22,(18,12,8),[(137,(320,128),(280,128)),(220,(304,186),(268,186)),(55,(387,134),(427,134))],('⌀18±0,1','⌀12±0,1','⌀8±0,05')),(D,42,(16,10,6),[(140,(600,85),(560,85)),(230,(592,146),(552,146)),(30,(675,112),(717,112))],('⌀16±0,1','⌀10±0,1','⌀6±0,05'))]:
            c=fn((0,z))
            for r,(th,el,end),lab in zip(rads,places,labels):
                tip=pol(c,r,th);assert exact(tip,el,.22) and exact(el,end,.22),'actual bore leader';arrow(tip,sub(tip,el));hcheck(txt(lab,(el[0]+end[0])/2,el[1]-1.5))
        for a,b,y,ya,yb,t in [(120,240,290,310,310,'⌀60±0,1'),(136,224,459,422,422,'⌀44±0,1'),(160,200,448,438,438,'⌀20±0,05'),(145,217,232,218,160,'36±0,1'),(228,252,350,386,382,'12±0,1'),(465,541,457,446,370,'38±0,1'),(513,541,294,348,344,'14±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(95,310,438,120,120,'64±0,1'),(110,310,326,120,120,'8±0,1'),(110,422,438,120,120,'8±0,1'),(320,394,438,252,240,'22±0,1'),(610,354,438,541,525,'42±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        for a,b,y,ya,ye,start,end,x,t in [(244,252,362,382,360,237,278,267,'4±0,1'),(535,541,311,344,309,528,564,555,'3±0,1')]:
            assert exact((a,ya),(a,ye),.22) and exact((b,ya),(b,ye),.22) and exact((start,y),(end,y),.22);arrow((a,y),(1,0));arrow((b,y),(-1,0));hcheck(txt(t,x,y-1.5))
        assert any(abs(w-.22)<.008 and eq(q[0][0],pol((145,142),41,0)) and eq(q[-1][-1],pol((145,142),41,90)) for q,w in curves),'actual azimuth arc'
        arrow((186,142),(0,1));arrow((145,101),(-1,0))
        q=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])=='90°±0,5°'];assert len(q)==1 and eq(q[0]['dir'],(math.sqrt(.5),math.sqrt(.5)),.001);hcheck(q[0])
        for tip,el,val in [(B((10,20)),(447,485),'Ra 1,6'),(A((28,18)),(274,415),'Ra 3,2'),(B((30,39)),(562,390),'Ra 3,2')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Расточки бобышек глухие,','    не сообщаются с осевым отверстием.','2. Дно расточек плоское по модели STEP.','3. От дна каждой расточки до осевого','    отверстия по оси расточки 14*.','    * Размер для справок.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(459+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        hatch=[]
        for fn,az,zc,end,ro,rc,dc,rb,dep in [(A,0,22,36,9,6,4,4,12),(B,1,42,38,8,5,3,3,14)]:
            hit=[0,0];cnt=[0,0]
            for x in np.arange(-29,38,1.3):
                for z in np.arange(1,63,1.4):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
                    if min(abs(abs(x)-v) for v in (10,22,30,end,end-dc,end-dep))<.6 or min(abs(z-v) for v in (0,8,56,64,zc-ro,zc+ro,zc-rc,zc+rc,zc-rb,zc+rb))<.6:continue
                    body=10<abs(x)<(30 if z<8 or z>56 else 22)
                    boss=22<x<end and abs(z-zc)<ro and not (end-dep<x and abs(z-zc)<(rc if x>end-dc else rb))
                    i=int(body or boss)
                    if i==0 and abs(x)>10 and not(22<x<end and abs(z-zc)<ro):continue
                    cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for fn,z,rads in [(G,22,(18,12,8)),(D,42,(16,10,6))]:
            assert all(black(pol(fn((0,z)),r,t)) for r in rads for t in (15,70,130,200,275,330)),'visible concentric circle raster'
    out={'native_contour_segments':count,'hatch':hatch,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0270.step';p=ROOT/'SPURV-0270.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('body','bore','swap_z','azimuth','same_od','open_bore','missing_step','depth_swap','end_shift'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','swap_views','swap_cuts','wrong_note'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_circle',(357,160,361,165)),('masked_TT',(653,452,720,460))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
