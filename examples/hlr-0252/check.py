from geometry import *
from drawing import render,F,G,Vv,A,B,U
from form1_layout import verify_form1
from auxiliary_contract import verify as verify_auxiliary
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io,itertools
from fontTools.ttLib import TTFont
REQHASH='3971eeb3583a87f3d3b32d76364fbdf56bbc196f45da4c05a09f14adce96bed7'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def pol(c,r,a):a=math.radians(a);return (c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'requirements authority'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==8,'one solid eight analytic faces, no physical mask'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-40,30,-40,40,0,16),1e-6),'bounds actual flat/torus faces'
    cap=1600*math.acos(.75)-30*math.sqrt(700);base=math.pi*1600-cap
    v=16*base-16*math.pi*64-3*math.pi*(169-64)-math.pi*.5*(8*.5+.25/3)
    assert abs(s.Volume()-v)<1e-6,'analytic volume'
    planes=[];cyl=[];cone=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();a=f.Area()
        if f.geomType()=='PLANE':planes.append((tuple(v for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)),a))
        elif f.geomType()=='CYLINDER':
            y=q.Cylinder();n=y.Axis().Direction();loc=y.Location();assert abs(n.Z())>.99999999 and abs(loc.X())<1e-6 and abs(loc.Y())<1e-6,'actual cylinder axis'
            cyl.append((y.Radius(),b.zmin,b.zmax,a))
        elif f.geomType()=='CONE':
            y=q.Cone();n=y.Axis().Direction();loc=y.Apex();assert abs(n.Z())>.99999999 and abs(loc.X())<1e-6 and abs(loc.Y())<1e-6
            cone.append((abs(math.degrees(y.SemiAngle())),loc.Z(),b.zmin,b.zmax,a))
        else:raise AssertionError('unexpected geometry')
    want=[((-40,30,-40,40,16,16),base-math.pi*8.5**2),((30,30,-math.sqrt(700),math.sqrt(700),0,16),2*math.sqrt(700)*16),((-40,30,-40,40,0,0),base-math.pi*13**2),((-13,13,-13,13,3,3),math.pi*(169-64))]
    assert len(planes)==4 and all(sum(eq(q,u,1e-5) and abs(a-b)<1e-5 for q,a in planes)==1 for u,b in want),'actual face addresses/areas'
    cw=[(40,0,16,40*(2*math.pi-2*math.acos(.75))*16),(13,0,3,2*math.pi*13*3),(8,3,15.5,2*math.pi*8*12.5)]
    assert len(cyl)==3 and all(sum(eq(q,u,1e-5) for q in cyl)==1 for u in cw),'actual cylindrical axial addresses'
    assert len(cone)==1 and eq(cone[0],(45,7.5,15.5,16,math.pi*16.5*math.sqrt(.5)),1e-5),'actual front chamfer'
    for z in (1,8,15):assert s.isInside(V(29.9,0,z),1e-7) and not s.isInside(V(30.1,0,z),1e-7),'flat physical probe'
    assert not s.isInside(V(12,0,2.9),1e-7) and s.isInside(V(12,0,3.1),1e-7),'counterbore floor'
    assert not s.isInside(V(8.25,0,15.9),1e-7) and s.isInside(V(8.25,0,15.6),1e-7),'front cone probe'
    fpts=[(r*math.cos(math.radians(t)),r*math.sin(math.radians(t))) for r in (14.2,22,30.8) for t in (40.2,80,150,240,319.8)]
    bpts=[(x,y) for x in (-26.8,-23,-21,-19,-15.2) for y in (-11.8,-4,2,8,15.8)]
    for x,y in fpts:assert s.isInside(V(x,y,15.9),1e-7) and not s.isInside(V(x,y,16.1),1e-7),'front coating address on actual substrate'
    for x,y in bpts:assert s.isInside(V(x,y,.1),1e-7) and not s.isInside(V(x,y,-.1),1e-7),'rear coating and mask actual intact plane'
    g=views(s);cut=g[-1];assert len(closed_loops(cut['section']))==2,'true axial section two material loops'
    pts=[q for loop in closed_loops(cut['section']) for q in loop]
    for q in [(-40,0),(-40,16),(-13,0),(-13,3),(-8,3),(-8,15.5),(-8.5,16),(30,0),(30,16),(13,0),(13,3),(8,3),(8,15.5),(8.5,16)]:assert any(eq(q,t,.0001) for t in pts),('actual section exact vertex',q)
    return s,g,{'one_valid_solid':True,'analytical_volume_mm3':v,'actual_volume_mm3':s.Volume(),'planes':4,'cylinders':3,'cones':1,'zone_A_area_mm2':280/360*math.pi*(31**2-14**2),'zone_B_area_mm2':12*28-9*math.pi,'substrate_address_probe_pairs':[len(fpts),len(bpts)],'coating_geometry_representation':'before coating; virtual requirements only'}
def marks(L):
    n=max(1,round((L-10)/15.3));k=L/(10+n*15.3)
    return [(v*k,w*k) for i in range(n) for v,w in [(15.3*i,15.3*i+10),(15.3*i+12,15.3*i+13.3)]]+[(15.3*n*k,L)]
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
        lines=[];tris=[];circles=[];curves=[];paths=p.get_drawings()
        for dr in paths:
            w=(dr.get('width') or 0)/U;pts=[];cc=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
                elif it[0]=='c':cc.append([tuple(v/U for v in q) for q in it[1:]])
            if dr['type']=='s' and cc:curves.append((cc,w))
            if dr['type']=='f' and cc:circles.append((tuple(v/U for v in dr['rect']),cc))
            if dr['type']=='f' and pts:tris.append(pts)
        bins={}
        for a,b,w in lines:
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
        def exact(a,b,w):
            k,l=round(a[0]*10),round(a[1]*10)
            return any(abs(v-w)<.008 and eq(a,x) and eq(b,y) for i in (-1,0,1) for j in (-1,0,1) for x,y,v in bins.get((k+i,l+j),[]))
        def arrow(t,d):
            n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
            assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow address/direction',t,d)
        tr=p.get_texttrace()
        def txt(t,c):
            q=[x for x in tr if ''.join(chr(v[0]) for v in x['chars'])==t and eq(((x['bbox'][0]+x['bbox'][2])/2/U,(x['bbox'][1]+x['bbox'][3])/2/U),c,.18)]
            assert len(q)==1,('addressed text',t,c);return q[0]
        font=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
        def hcheck(t,h):
            for c in t['chars']:
                if chr(c[0]).isdigit():
                    gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*t['size']/U/font['head'].unitsPerEm-h)<.12,'actual glyph physical height'
        f,g,v=gs;counts=[]
        for fn,view in ((F,f),(G,g),(A,f),(B,g),(Vv,v['full'])):
            c=0
            for line in view['sharp']+view['silhouette']:
                for a,b in zip(line,line[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native HLR actual contour/address',fn.__name__,a,b);c+=1
            counts.append(c)
        for x in (59,211):assert exact((x-3,140),(x+3,140),.8);arrow((x,140),(0,-1));txt('В',(x,158.197))
        # True physical dimensions and short chamfer, all actual tips and extension lines.
        for a,b in [((334,195),(366,195)),((334,209),(334,193)),((366,209),(366,175)),((367,208),(367,175)),((357,177),(422,177)),((324,266),(376,266)),((360,226),(360,246)),((360,246),(397,246))]:assert exact(a,b,.22),('actual dimension line',a,b)
        for t,d in [((334,195),(-1,0)),((366,195),(1,0)),((366,177),(1,0)),((367,177),(-1,0)),((324,266),(-1,0)),((376,266),(1,0)),((360,234),(0,1)),((360,240),(0,-1)),((400,240),(0,-1))]:arrow(t,d)
        for text,at in [('0,5±0,1×45°±1°',(394,174.498)),('3±0,1',(386.5,243.599)),('⌀16±0,05',(350,192.499)),('⌀26±0,1',(350,263.499))]:hcheck(txt(text,at),3.5)
        cA,cB=(610,140),(610,365);cm=(568,369);wanted_curves=[];wanted_lines=[];raster_marks=[];raster_gaps=[]
        def check_dash_arc(c,r,a,b):
            L=r*math.radians(b-a);mm=marks(L)
            for u,v in mm:
                u1,v1=a+math.degrees(u/r),a+math.degrees(v/r);p1,p2=pol(c,r,u1),pol(c,r,v1)
                hits=[i for i,(q,w) in enumerate(curves) if abs(w-.4)<.008 and eq(q[0][0],p1) and eq(q[-1][-1],p2)]
                assert len(hits)==1,('actual virtual curved mark',c,r,u1,v1);wanted_curves.extend(hits)
                for bez in curves[hits[0]][0]:
                    for t in (.2,.5,.8):
                        pt=sum((np.array(p)*z for p,z in zip(bez,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))),np.zeros(2));assert abs(math.dist(pt,c)-r)<.04,'true curved virtual boundary'
                raster_marks.append(pol(c,r,(u1+v1)/2))
            for x,y in zip(mm,mm[1:]):raster_gaps.append(pol(c,r,a+math.degrees((x[1]+y[0])/2/r)))
        def check_dash_line(a,b):
            L=math.dist(a,b);n=unit(sub(b,a));mm=marks(L)
            for u,v in mm:
                x,y=add(a,n,u),add(a,n,v);assert exact(x,y,.4),('actual virtual straight mark',x,y);wanted_lines.append((x,y));raster_marks.append(add(a,n,(u+v)/2))
            for x,y in zip(mm,mm[1:]):raster_gaps.append(add(a,n,(x[1]+y[0])/2))
        for r in (28,62):check_dash_arc(cA,r,40,320)
        for t in (40,320):check_dash_line(pol(cA,28,t),pol(cA,62,t))
        rect=[(556,341),(580,341),(580,397),(556,397)]
        for a,b in zip(rect,rect[1:]+rect[:1]):check_dash_line(a,b)
        check_dash_arc(cm,6,0,180);check_dash_arc(cm,6,180,360)
        assert len(wanted_curves)==sum(abs(w-.4)<.008 for _,w in curves) and len(set(wanted_curves))==len(wanted_curves),'extra/missing virtual coated curve'
        assert len(wanted_lines)==sum(abs(w-.4)<.008 for _,_,w in lines),'extra/missing virtual coated stroke'
        def midpoint_angle(r,a,b,wanted):
            L=r*math.radians(b-a);return min([a+math.degrees((u+v)/2/r) for u,v in marks(L) if v-u>3],key=lambda q:abs(q-wanted))
        for r,wanted,t,c0,er,sl in [(62,125,'R31±0,2',(534.484,68.792),90,-35),(28,240,'R14±0,2',(597.925,180.095),47,16)]:
            th=midpoint_angle(r,40,320,wanted);tip=pol(cA,r,th);el=pol(cA,er,th)
            assert exact(tip,el,.22) and exact(el,(el[0]+sl,el[1]),.22),'addressed zone radial dimension';arrow(tip,sub(tip,el));hcheck(txt(t,c0),3.5)
        for th,n in ((-40,-1),(40,1)):
            assert exact(pol(cA,62,th),pol(cA,98,th),.22),'virtual angular ray';rad=math.radians(th);arrow(pol(cA,90,th),(-n*math.sin(rad),-n*math.cos(rad)))
        assert any(abs(w-.22)<.008 and eq(q[0][0],pol(cA,90,-40)) and eq(q[-1][-1],pol(cA,90,40)) for q,w in curves),'actual angle arc';hcheck(txt('80°±1°',(696.098,140)),3.5)
        th=midpoint_angle(6,0,180,45);tip=pol(cm,6,th);other=pol(cm,6,th+180);n=unit(sub(tip,other));el=add(tip,n,8)
        assert exact(add(other,n,-4),el,.22) and exact(el,(555,el[1]),.22),'mask actual diameter address';arrow(other,n);arrow(tip,tuple(-v for v in n));hcheck(txt('⌀6±0,2',(567.194,358.454)),3.5)
        def dot(t,el,end,lab,at):
            r=(t[0]-.58,t[1]-.58,t[0]+.58,t[1]+.58);assert sum(eq(a,r) for a,_ in circles)==1,'physical coating address dot'
            assert exact(t,el,.22) and exact(el,end,.22),'physical coating leader shelf';txt(lab,at)
        t=pol(cA,47,150);dot(t,(552,90),(532,90),'А',(542,87.212))
        dot((560,350),(538,315),(521,315),'Б',(529.5,312.212));dot(cm,(684,408),(729,408),'Без покрытия',(706.501,405.599))
        for tip,el,val in [(Vv((24,16)),(422,201),'Ra 3,2'),(Vv((-28,0)),(277,263),'Ra 1,6')]:
            assert exact(tip,el,.22),'actual roughness address';arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22) and exact((x+4.5,y-7.8),(x+24,y-7.8),.22),'roughness physical strokes'
            assert sum(''.join(chr(c[0]) for c in q['chars'])==val and eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.06) for q in tr)==1,'roughness text address'
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k),'physical general Ra scale'
            if k==1.5:assert exact(b,(x+24*k,y-7.8*k),.22*k),'general Ra shelf'
        txt('Ra 6,3',(778.325,24.049))
        # Independent physical placement of all position dimensions, not merely tokens.
        for text,at in [('⌀80±0,1',(47.502,45.598)),('30±0,1',(175.001,242.499)),('16±0,1',(252.298,224)),('12±0,2',(568.001,267.499)),('15±0,2',(594.999,267.499)),('12±0,2',(513.298,353)),('28±0,2',(498.298,368.997)),('6±0,2',(562.001,408.099)),('14±0,2',(536.299,354.999))]:hcheck(txt(text,at),3.5)
        tip=pol((145,140),80,135);assert exact(tip,(65,48),.22) and exact((65,48),(30,48),.22);arrow(tip,sub(tip,(65,48)))
        for a,b,y,ya,yb,short in [(145,205,245,226,140+2*math.sqrt(700),False),(556,580,270,341,341,False),(580,610,270,341,279,False),(556,568,411,397,375,True)]:
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22),'addressed dimension extension'
            if short:assert exact((a-5,y),(b+5,y),.22);arrow((a,y),(1,0));arrow((b,y),(-1,0))
            else:assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0))
        for x,a,b,xa,xb in [(255,208,240,270,270),(516,341,365,556,524),(501,341,397,556,556),(539,341,369,556,568)]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22),'addressed vertical extension'
        notes=['1. Покрытие поверхности А — Нб15,','    поверхности Б — Ц9 по ГОСТ 9.306-85.','2. Покрывать только участки схем А и Б.','    Остальные поверхности и зона Ø6','    на схеме Б — без покрытия.','    Клин 80° симметричен оси к лыске.','3. Размеры и шероховатость — до покрытия.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])==t];assert len(q)==1,('coating authority/stage TT',t)
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(458+9*j))<.08,'TT in stamp width'
        zones=[(520,42,711,226),(510,275,737,455),(247,201,414,242)]
        pix=[p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in z]),colorspace=fitz.csGRAY,alpha=False) for z in zones]
        def black(q,index):
            px=pix[index];x=round(q[0]*U*5)-px.x;y=round(q[1]*U*5)-px.y
            return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        def classify(q):return 0 if q[1]<250 else 1
        hits=sum(black(q,classify(q)) for q in raster_marks);gaps=sum(black(q,classify(q)) for q in raster_gaps)
        assert hits==len(raster_marks),'coverage dash physical raster ink';assert gaps/len(raster_gaps)<.35,'coverage gaps unexpectedly full'
        assert all(black(q,classify(q)) for q in (pol(cA,47,150),(560,350),cm)), 'actual coating address dot visible'
        good=[0,0];count=[0,0]
        for x in np.arange(-39,29,1.3):
            for z in np.arange(.7,15.4,1.4):
                X,Y=Vv((x,z));Y=round((X+Y)/4)*4-X;z=(240-Y)/2
                if not .6<z<15.4 or abs(z-3)<.7:continue
                rad=13 if z<3 else 8+(max(0,z-15.5))
                if abs(abs(x)-rad)<.8:continue
                i=int(abs(x)>rad);count[i]+=1;good[i]+=black((X,Y),2)
        ratio=[good[i]/count[i] for i in (0,1)];assert ratio[1]>.95 and ratio[0]<.16,('actual section hatch material/void',count,ratio)
    result={'actual_CAD_contour_segments':counts,'coverage_boundary_arc_marks':len(wanted_curves),'coverage_boundary_straight_marks':len(wanted_lines),'coverage_raster_ink':hits,'coverage_raster_gap_black_ratio':gaps/len(raster_gaps),'section_hatch_samples':count,'section_hatch_black_ratios':ratio,'auxiliary':aux,'manufacturing_release_allowed':False}
    if glyph:result['glyph_ink_audit']=review(path);assert result['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return result
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('accepted defective '+label)
def main():
    s=ROOT/'SPURV-0252.step';p=ROOT/'SPURV-0252.pdf';shape,gs,geo=check_model(s);e=check_pdf(p,shape,gs,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('od','thickness','flat_shift','flat_mirror','bore','counterbore_dia','counterbore_depth','reverse_counterbore','chamfer','false_mask_hole'):
            q=t/(lab+'.step');make_model(q,lab)
            if lab in ('flat_mirror','reverse_counterbore'):assert abs(cq.importers.importStep(str(q)).val().Volume()-shape.Volume())<1e-6
            neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','wrong_rear_scheme','rotate_A','missing_A_arc','thin_zone','solid_zone','A_tip_mask','B_shift','B_mirror','mask_shift','missing_mask','missing_B_edge','B_tip_mask','swap_letters','wrong_mask_dims','swap_codes','wrong_stage','old_text_overlap','old_chamfer_leader'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,gs),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_dot_A',(569,115,571,118)),('masked_mask_dot',(566.8,367.8,569.2,370.2)),('masked_TT',(653,452,720,459))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,gs,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
