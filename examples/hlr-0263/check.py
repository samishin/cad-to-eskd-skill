from geometry import *
from drawing import render,T,A,B,C,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='f344dae0477dde05117adc9c6984fe11b0d05874ad676aa41c972b58c4f0a571'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def roof(x,y):
    r=math.hypot(x,y)
    if r<12 or r>40:return 0
    if not 22<r<36:return 8
    t=math.atan2(y,x);d=t-round(t/(math.pi/4))*math.pi/4
    return 8+5*(1-abs(math.tan(d))/math.tan(math.pi/8))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1,'one body'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-40,40,-40,40,0,13),1e-6),'bounds'
    v=math.pi*(40**2-12**2)*8+8*(36**2-22**2)*5*(math.pi/8+math.log(math.cos(math.pi/8))/math.tan(math.pi/8))
    assert abs(s.Volume()-v)<.0001,'analytical volume'
    probes=0;void=0
    for radius in (13,21.8,22.2,25,30,35.8,36.2,39):
        for i in range(8):
            for d in (-22.4,-15,-7,0,7,15,22.4):
                th=math.radians(i*45+d);x,y=radius*math.cos(th),radius*math.sin(th);z=roof(x,y)
                assert s.isInside(V(x,y,z-.025),1e-7) and not s.isInside(V(x,y,z+.025),1e-7),'radial roof physical witness';probes+=1
                assert not s.isInside(V(11*math.cos(th),11*math.sin(th),4),1e-7),'central through-bore';void+=1
    gs=views(s);a,b,c=gs[1:]
    for p,w in [(a,13),(b,8)]:
        loops=closed_loops(p['section']);assert len(loops)==2
        for sign in (-1,1):
            points=[q for loop in loops for q in loop];assert any(eq(q,(sign*30,w),.3) for q in points),'crest valley section heights'
    lp=closed_loops(c['section']);assert len(lp)==1
    ex=(math.sqrt(40**2-30**2),math.sqrt(36**2-30**2),30*math.tan(math.pi/8))
    for k in (-1,1):
        for y,z in [(k*ex[0],0),(k*ex[0],8),(k*ex[1],roof(30,ex[1]-.00001)),(k*ex[2],8),(0,13)]:
            assert any(eq(q,(y,z),.0002) for q in lp[0]),('true tangential section',y,z)
    return s,gs,{'analytical_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(s.Faces()),'physical_roof_probe_pairs':probes,'central_bore_void_probes':void,'true_crest_valley_heights':[13,8],'true_section_loops':[2,2,1],'tangent_section_extrema_mm':ex}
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
            if dr['type']=='s' and cc:curves.append((cc,w,tuple(v/U for v in dr['rect'])))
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
        # Analytical top geometry against actual HLR points; no synthetic unrelated profile.
        dist=[];centre=(190,175)
        for l in gs[0]['sharp']+gs[0]['silhouette']:
            for x,y in l:
                r=math.hypot(x,y);th=math.atan2(y,x);d=min(abs(r-j) for j in (12,22,36,40))
                if 22-.0001<=r<=36+.0001:d=min(d,r*abs(math.sin(th-round(th/(math.pi/8))*math.pi/8)))
                dist.append(d)
        assert max(dist)<.0001,'analytical top contours agree with native CAD'
        for r in (24,44,72,80):
            q=[cr for cr,w,b in curves if abs(w-.6)<.008 and eq(b,(190-r,175-r,190+r,175+r))]
            assert len(q)==1 and len(q[0])==4,'exact true circle'
            for bez in q[0]:
                for t in (.2,.5,.8):
                    pt=sum((np.array(p)*z for p,z in zip(bez,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))),np.zeros(2));assert abs(math.dist(pt,centre)-r)<.04
        assert all(exact(pol(centre,44,i*22.5),pol(centre,72,i*22.5),.6) for i in range(16)),'addressed radial lines'
        count=[]
        for fn,view in [(A,gs[1]['full']['sharp']+gs[1]['full']['silhouette']),(B,gs[2]['full']['sharp']+gs[2]['full']['silhouette']),(C,gs[3]['section'])]:
            k=0;used=set()
            for l in view:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    indices=exact(fn(a),fn(b),.6);assert indices,('native CAD contour',fn.__name__,a,b);used.update(indices);k+=1
            if fn==C:
                allC={i for i,(a,b,w) in enumerate(lines) if abs(w-.6)<.008 and all(465<x<745 and 245<y<325 for x,y in (a,b))}
                assert used==allC,'removed section no projected background'
            count.append(k)
        def mark(c,t,d,lab):
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and arrow line'
            arrow(c,d);x,y=add(c,d,-19);txt(lab,x,y+3)
        for x in (94,286):mark((x,175),(1,0),(0,-1),'А')
        t=math.radians(22.5);tang=(math.cos(t),-math.sin(t));d=(-math.sin(t),-math.cos(t))
        for sign in (-1,1):mark(add(centre,tang,96*sign),tang,d,'Б')
        for y in (110,240):mark((250,y),(0,1),(-1,0),'В')
        txt('А-А',190,278);txt('Б-Б',190,408);txt('В-В (5:1)',605,220)
        for a,b,y,ya,yb,t in [(110,270,367,337,337,'⌀80±0,1'),(166,214,350,337,337,'⌀24±0,05'),(146,234,300,311,311,'⌀44±0,1'),(118,262,292,311,311,'⌀72±0,1'),(190,250,265,261,240,'30*')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(95,321,337,110,110,'8±0,1'),(287,311,337,262,270,'13±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        for t,n in ((45,-1),(90,1)):
            assert exact(pol(centre,72,t),pol(centre,108,t),.22);z=math.radians(t);arrow(pol(centre,101,t),(-n*math.sin(z),-n*math.cos(z)))
        assert any(abs(w-.22)<.008 and eq(q[0][0],pol(centre,101,45)) and eq(q[-1][-1],pol(centre,101,90)) for q,w,_ in curves),'actual angular arc'
        q=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])=='45°±0,2°'];assert len(q)==1 and eq(q[0]['dir'],(math.cos(math.pi/8),math.sin(math.pi/8)),.001);hcheck(q[0])
        tip=pol(centre,59,135);assert exact(tip,(102,71),.22) and exact((102,71),(65,71),.22);arrow(tip,sub(tip,(102,71)));txt('8 гребней',83.5,69.5)
        for tip,el,val in [(B((-25,0)),(170,492),'Ra 1,6'),(B((12,4)),(149,422),'Ra 3,2')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Восемь гребней расположены равномерно.','    Впадины — посередине углового шага.','2. Скаты прямолинейны в сечениях,','    перпендикулярных радиусу гребня.','    Геометрия скатов задана моделью STEP.','3. Материал, технология не заданы.','4. * Размер для справок.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(459+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        for r in (24,44,72,80):assert all(black(pol(centre,r,k*22.5+3)) for k in range(16)),'visible circle raster'
        for k in range(16):assert black(pol(centre,59,k*22.5)),'visible radial line raster'
        hatch=[]
        for fn,which in [(A,0),(B,1),(C,2)]:
            hit=[0,0];cnt=[0,0]
            for x in np.arange(-39 if which<2 else -28,39 if which<2 else 28,1.1):
                for z in np.arange(1,14,1.1):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/(2 if which<2 else 5)
                    r=abs(x) if which<2 else math.hypot(30,x)
                    if min(abs(r-v) for v in (12,22,36,40))<.8:continue
                    ztop=roof(x,0) if which==0 else roof(x*math.cos(math.pi/8),x*math.sin(math.pi/8)) if which==1 else roof(30,x)
                    if not .6<z<14 or abs(z-ztop)<.6:continue
                    if which<2 and z>ztop and r>12:continue # visible rear contours are not hatch
                    i=int(ztop>z);cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',which,cnt,ratios);hatch.append((cnt,ratios))
    out={'native_top_samples':len(dist),'native_top_max_error_mm':max(dist),'actual_cut_segments':count,'hatch':hatch,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0263.step';p=ROOT/'SPURV-0263.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('od','bore','height','band','bandinner','pitch','missing'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','false_valley','full_tangent','missing_radial','shift_radial','wrong_note'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_radial',(230,131,234,135)),('masked_TT',(653,452,720,460))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
