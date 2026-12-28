from geometry import *
from drawing import render,T,G,A,B,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='38ea2386aea769d22c3c8a4bf56381493bd4732c54bbe0e359c55d5ba6348030'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,96,0,72,0,46),1e-6),'bounds'
    v=96*72*46-96*14**2-72*15**2/math.sqrt(3);assert abs(s.Volume()-v)<1e-5,'analytic volume'
    faces=[]
    for f in s.Faces():
        assert f.geomType()=='PLANE'
        p=f.Center();n=f.normalAt();bb=f.BoundingBox();faces.append((tuple(p.toTuple()),tuple(n.toTuple()),f.Area(),(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax)))
    assert len(faces)==12
    h=15/math.sqrt(3);d=math.sqrt(.5)
    for n,area,bb in [((0,d,d),96*14*math.sqrt(2),(0,96,16,30,32,46)),((0,-d,d),96*14*math.sqrt(2),(0,96,30,44,32,46)),((math.sqrt(3)/2,0,-.5),72*math.hypot(15,h),(58-h,58,0,72,0,15)),((-math.sqrt(3)/2,0,-.5),72*math.hypot(15,h),(58,58+h,0,72,0,15))]:
        assert sum(eq(n,u[1],1e-7) and abs(area-u[2])<1e-5 and eq(bb,u[3],1e-6) for u in faces)==1,'actual inclined face normal/area/address'
    probes=0
    for x in (4,20,58,75,92):
        for y in (16.2,20,24,29.9,30.1,36,40,43.8):
            z=32+abs(y-30);assert s.isInside(V(x,y,z-.05),1e-7) and not s.isInside(V(x,y,z+.05),1e-7),'true top groove flanks';probes+=1
    for y in (4,17,30,55,68):
        for x in (58-h+.2,51,54,57.9,58.1,62,65,58+h-.2):
            z=15-math.sqrt(3)*abs(x-58);assert s.isInside(V(x,y,z+.05),1e-7) and not s.isInside(V(x,y,z-.05),1e-7),'true bottom groove flanks';probes+=1
    witness=[]
    for x in (57.9,58,58.1):
        for y in (29.9,30,30.1):
            for z in (15.1,19,23.5,28,31.9):
                assert s.isInside(V(x,y,z),1e-7),'actual separating web intact';witness.append((x,y,z))
    g=views(s);want=[[(0,46),(16,46),(30,32),(44,46),(72,46),(72,15),(0,15)],[(0,32),(0,0),(58-h,0),(58,15),(58+h,0),(96,0),(96,32)]]
    for cut,ws in zip(g[2:],want):
        lp=closed_loops(cut['section']);assert len(lp)==1 and len(lp[0])==8 and all(any(eq(a,b,1e-6) for b in lp[0]) for a in ws),'true perpendicular cut actual profile'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_planar_faces':len(faces),'actual_included_angles_deg':[90,60],'physical_flank_probe_pairs':probes,'web_material_witnesses':len(witness),'web_nominal_mm':17,'section_loops':[1,1]}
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
        def exact(a,b,w):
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
        def mark(c,t,d,lab):
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and arrow line'
            arrow(c,d);x,y=add(c,d,-19);txt(lab,x,y+3)
        for y in (98,269):mark((226,y),(0,1),(-1,0),'А')
        for x in (98,315):mark((x,195),(1,0),(0,-1),'Б')
        for t,x,y in [('В',576,86),('А-А',182,316),('Б-Б',566,316),('В',206,493)]:txt(t,x,y)
        assert exact((206,482),(206,464),.22);arrow((206,464),(0,-1))
        for a,b,y,ya,yb,t in [(110,302,291,255,255,'96±0,1'),(480,596,280,255,255,'58±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(75,111,255,110,110,'72±0,1'),(338,195,255,302,302,'30±0,1'),(70,362,454,110,110,'46±0,1'),(92,362,390,110,170,'14±0,1'),(686,424,454,586,662,'15±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        for c,r,st,en,lab,at in [((170,390),19,45,135,'90°±0,5°',(170,367)),((586,424),19,240,300,'60°±0,5°',(586,450))]:
            q=[q for q,w in curves if abs(w-.22)<.008 and eq(q[0][0],pol(c,r,st)) and eq(q[-1][-1],pol(c,r,en))]
            assert len(q)==1,'true included angle dimension arc on actual apex'
            for th,n in ((st,-1),(en,1)):
                z=math.radians(th);arrow(pol(c,r,th),(-n*math.sin(z),-n*math.cos(z)))
            hcheck(txt(lab,*at))
        for tip,el,val in [(A((19,43)),(125,340),'Ra 1,6'),(A((41,43)),(216,340),'Ra 1,6'),(B((54,15-4*math.sqrt(3))),(535,495),'Ra 3,2'),(B((62,15-4*math.sqrt(3))),(628,495),'Ra 3,2')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1,'surface-addressed roughness'
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. V-пазы расположены на разных','    поверхностях одной детали.','2. Расстояние между вершинами','    в месте пересечения проекций 17*.','    * Размер для справок.','3. Материал, технология не заданы.','4. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(468+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        hatch=[]
        for fn,lim,k in [(A,72,0),(B,96,1)]:
            hit=[0,0];cnt=[0,0]
            for x in np.arange(1,lim-1,1.3):
                for z in np.arange(1,45,1.4):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
                    low=15 if k==0 else max(0,15-math.sqrt(3)*abs(x-58));high=min(46,32+abs(x-30)) if k==0 else 32
                    if min(abs(z-v) for v in (0,46,low,high))<.7:continue
                    i=int(low<z<high);cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for fn,pts in [(T,[(20,16),(50,30),(80,44)]),(G,[(58,-30),(58-15/math.sqrt(3),-50),(58+15/math.sqrt(3),-15)])]:
            assert all(black(fn(q)) for q in pts),'visible physical groove line raster'
    out={'native_contour_segments':count,'hatch':hatch,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0274.step';p=ROOT/'SPURV-0274.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('length','shift_top','shift_bottom','mirror_top','depth_top','touch','swap_angles','wrong_angle'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','wrong_bottom','swap_cuts','swap_angle_text','swap_ra','wrong_note'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_groove',(208,192,212,198)),('masked_TT',(653,463,720,471))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
