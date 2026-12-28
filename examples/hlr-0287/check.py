from geometry import *
from drawing import render,T,A,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='15fb4d0db73187808db2c02d617fbbbb6801748be35eea110b967e28f7f8d09c'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-42,42,-42,42,0,33),1e-6),'bounds'
    v=math.pi*(42**2*24-14**2*8-12*(14**2+14*26+26**2)/3-26**2*4+(42**2-30**2)*(5*60+9*70)/360)
    assert abs(s.Volume()-v)<1e-5,'analytic volume'
    fs=s.Faces();assert len(fs)==14 and sum(f.geomType()=='CONE' for f in fs)==1
    c=next(f for f in fs if f.geomType()=='CONE');assert abs(c.Area()-math.pi*(14+26)*math.hypot(12,12))<1e-6,'true cone area/angle'
    bb=c.BoundingBox();assert eq((bb.zmin,bb.zmax),(8,20),1e-6)
    for a,h,area in [(0,29,math.pi*(42**2-30**2)*60/360),(180,33,math.pi*(42**2-30**2)*70/360)]:
        q=[f for f in fs if f.geomType()=='PLANE' and abs(f.Center().z-h)<1e-6 and abs(f.Area()-area)<1e-6 and f.Center().x*math.cos(math.radians(a))>30 and eq(f.normalAt().toTuple(),(0,0,1),1e-7)];assert len(q)==1,'distinct planar axial support address'
    def inside(r,a,z):a=math.radians(a);return s.isInside(V(r*math.cos(a),r*math.sin(a),z),1e-7)
    n=0
    for z in (0.5,4,7.9,8.1,10,14,18,19.9,20.1,22,23.9):
        r=14+min(12,max(0,z-8))
        for a in range(0,360,30):assert not inside(r-.05,a,z) and inside(r+.05,a,z),'true bore radial section';n+=1
    m=0
    for lo,hi,h in [(-30,30,29),(145,215,33)]:
        for a in (lo+.1,lo+1,(lo+hi)/2,hi-1,hi-.1):
            for r in (30.1,32,36,41.9):assert inside(r,a,h-.05) and not inside(r,a,h+.05) and not inside(29.95,a,25),'seat height and inner radius';m+=1
        for a in (lo-.1,lo+.1,hi-.1,hi+.1):
            for z in (24.1,26,28.9):assert inside(36,a,z)==(lo<a<hi),'seat angular endpoint';m+=1
    for a in (45,60,90,120,135,225,250,270,300):assert not inside(36,a,24.1) and inside(36,a,23.9),'disjoint sectors'
    g=views(s);lp=closed_loops(g[1]['section']);assert len(lp)==2,'two independent axial material islands'
    for x,z in [(-42,0),(-42,33),(-30,33),(-30,24),(-26,24),(-26,20),(-14,8),(-14,0),(14,0),(14,8),(26,20),(26,24),(30,24),(30,29),(42,29),(42,0)]:assert any(eq((x,z),p,1e-5) for l in lp for p in l),'true axial section vertex'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(fs),'actual_cone_included_angle_deg':90,'bore_probe_pairs':n,'seat_address_probes':m,'section_loops':len(lp),'remaining_half_volume_mm3':g[1]['remaining_volume_mm3']}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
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
        for fn,view in zip((T,A),(gs[0],gs[1]['full'])):
            k=0
            for l in view['sharp']+view['silhouette']:
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);k+=1
            count.append(k)
        for x in (109,371):
            assert exact((x-3,285),(x+3,285),.8) and exact((x,295),(x,285),.22);arrow((x,285),(0,-1));txt('А',x,306)
        txt('А-А',240,48)
        for a,b,y,ya,yb,t in [(156,324,180,156,156,'Ø84±0,1'),(212,268,168,156,156,'Ø28±0,1'),(180,300,65,90,98,'Ø60±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        assert exact((188,115),(292,115),.22);arrow((188,115),(-1,0));arrow((292,115),(1,0));hcheck(txt('Ø52±0,1',240,113.4))
        for x,a,b,xa,xb,t in [(355,108,156,324,324,'24±0,1'),(365,98,108,324,324,'5±0,1'),(130,90,108,156,156,'9±0,1'),(139,140,156,212,212,'8±0,1'),(117,116,140,188,212,'12±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        c=(240,285);r=103
        for st,en,lab,at in [(-30,30,'60°±0,5°',(355,261)),(145,215,'70°±0,5°',(124,261))]:
            q=[q for q,w in curves if abs(w-.22)<.008 and eq(q[0][0],pol(c,r,st)) and eq(q[-1][-1],pol(c,r,en))];assert len(q)==1,'actual sector angle arc'
            for th,n in ((st,-1),(en,1)):
                z=math.radians(th);arrow(pol(c,r,th),(-n*math.sin(z),-n*math.cos(z)));assert exact(pol(c,84,th),pol(c,r+2,th),.22)
            hcheck(txt(lab,*at))
        for tip,el,val in [((170,90),(102,74),'Ra 3,2'),((310,98),(341,75),'Ra 1,6')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1,'surface-addressed roughness'
        for c,k in (((518,29),1.5),((574,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',531.325,24.95,.5)
        notes=['1. Внутренний проход: конус 90°*.', '2. Биссектрисы секторов в плоскости', '    А-А, направлены противоположно.', '3. * Размер для справок.', '4. Ø60 относится к двум секторам.', '5. Материал, технология не заданы.', '6. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 404<=b[0] and b[2]<=589 and b[3]<360 and abs(q[0]['chars'][0][2][1]/U-(284+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        def dist(q,a,b):
            a=np.array(a);b=np.array(b);d=b-a;qq=np.array(q);t=np.clip(np.dot(qq-a,d)/max(1e-16,np.dot(d,d)),0,1);return np.linalg.norm(qq-a-t*d)
        sec=[(a,b) for l in gs[1]['section'] for a,b in zip(l,l[1:])];rear=[]
        for l in gs[1]['full']['sharp']+gs[1]['full']['silhouette']:
            for a,b in zip(l,l[1:]):
                for t in (0.25,.5,.75):
                    q=add(a,sub(b,a),t)
                    if min(dist(q,a,b) for a,b in sec)>.3:rear.append(A(q))
        assert len(rear)>5 and all(black(q) for q in rear),'actual rear-only full cut contour raster'
        hit=[0,0];cnt=[0,0]
        for x in np.arange(-41,42,1.7):
            for z in np.arange(.8,32.5,1.4):
                X,Y=A((x,z));Y=round((X+Y)/4)*4-X;z=(156-Y)/2;r=abs(x);bore=14+min(12,max(0,z-8));hi=33 if x<0 else 29
                if min(abs(r-bore),abs(r-30),abs(r-42),abs(z-24),abs(z-hi),abs(z),abs(z-8),abs(z-20))<.65:continue
                if z<0 or z>33 or r>42:continue
                i=int((z<24 and r>bore) or (24<z<hi and r>30));cnt[i]+=1;hit[i]+=black((X,Y))
        ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',cnt,ratios)
        for j,t in enumerate(notes):
            q=next(z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t);b=q['bbox'];x0,y0,x1,y1=[round(v*4) for v in b];n=sum(px.samples_mv[y*px.stride+x]<150 for y in range(y0,y1) for x in range(x0,x1));assert n>30,'actual TT raster visibility'
        assert all(black(T(pol((0,0),42,a))) for a in (0,90,180,270)),'outer top raster'
    out={'native_contour_segments':count,'hatch':(cnt,ratios),'rear_only_raster_points':len(rear),'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out

def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0287.step';p=ROOT/'SPURV-0287.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('outer','body','bore_small','bore_large','cone_start','cone_end','swap_heights','rotate_right','rotate_left','angle_right','angle_left','seat_radius'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','removed_only','wrong_cut','swap_heights_text','swap_angles','swap_ra'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_rear_only',(282,107.3,288,108.7)),('masked_TT',(404,278,500,285))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
