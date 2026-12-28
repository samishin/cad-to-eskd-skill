from geometry import *
from drawing import render,F,P,A,B,D,E,L,U,pol
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='016f21882508a90e2b5b9bf398731e757ede7fa354a2882c9423f5c1afb923d7'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==19,'one valid body 19 faces'
    cap=32**2*math.acos(30/32)-30*math.sqrt(32**2-30**2)
    wa=[(14,9,-60,50),(28,8,65,40)]
    sector=lambda t:math.radians(t)*(26**2-20**2)/2
    vol=math.pi*(32**2*8+26**2*34+28**2*5+(28**2+28*27+27**2)/3-20**2*40)-cap*8-sum(sector(t)*h for z,h,a,t in wa)
    assert abs(s.Volume()-vol)<1e-5,'independent analytic volume'
    cy=[];pl=[];co=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();l=v.Axis().Location();n=v.Axis().Direction()
            assert abs(n.Z())>.999999 and abs(l.X())<1e-6 and abs(l.Y())<1e-6,'true coaxial cylinders'
            cy.append((v.Radius(),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='CONE':
            v=q.Cone();n=v.Axis().Direction();co.append((abs(math.degrees(v.SemiAngle())),abs(n.Z()),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='PLANE':pl.append((b.zmin,b.zmax,f.Area(),f.Center().toTuple()))
        else:raise AssertionError('unexpected geometry')
    want=[(32,0,8,(2*math.pi-2*math.acos(30/32))*32*8),(26,8,42,26*(2*math.pi*34-sum(math.radians(t)*h for z,h,a,t in wa))),(20,8,48,20*(2*math.pi*40-sum(math.radians(t)*h for z,h,a,t in wa))),(28,42,47,2*math.pi*28*5)]
    assert len(cy)==4 and all(sum(eq(v,x,.0001) for v in cy)==1 for x in want),'4 addressed cylinder areas and intervals'
    assert len(co)==1 and eq(co[0],(45,1,47,48,math.pi*(28+27)*math.sqrt(2)),.0001),'true outer bevel'
    remaining=pl.copy()
    for z,area in [(0,math.pi*32**2-cap),(8,math.pi*(32**2-26**2)-cap),(8,math.pi*20**2),(42,math.pi*(28**2-26**2)),(48,math.pi*(27**2-20**2))]:
        found=[f for f in remaining if eq(f[:3],(z,z,area),.0001)];assert len(found)==1,'axial plane area';remaining.remove(found[0])
    found=[f for f in remaining if eq(f[:3],(0,8,16*math.sqrt(32**2-30**2)),.0001) and eq(f[3],(30,0,4),.0001)];assert len(found)==1,'actual indexing flat';remaining.remove(found[0])
    for z,h,a,t in wa:
        for zz in (z,z+h):
            found=[f for f in remaining if eq(f[:3],(zz,zz,sector(t)),.0001)];assert len(found)==1,'actual sector floor or roof';remaining.remove(found[0])
        for th in (a,a+t):
            p=math.radians(th);want=(23*math.cos(p),23*math.sin(p),z+h/2)
            found=[f for f in remaining if eq(f[:3],(z,z+h,6*h),.0001) and eq(f[3],want,.0001)]
            assert len(found)==1,'actual radial plane endpoint';remaining.remove(found[0])
    assert not remaining,'all 14 plane addresses checked'
    witnesses=0
    for z,h,a,t in wa:
        for rr in (20.6,23,25.4):
            for ang in (a-1,a+.5,a+t/2,a+t-.5,a+t+1):
                for zz in (z-.2,z+.2,z+h/2,z+h-.2,z+h+.2):
                    theta=math.radians(ang);actual=s.isInside(V(rr*math.cos(theta),rr*math.sin(theta),zz),1e-6)
                    expect=not(a<ang<a+t and z<zz<z+h)
                    assert actual==expect,'addressed window material/void including both radial ends'
                    witnesses+=1
    return s,{'faces':19,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'coaxial_cylinders':4,'planes':14,'window_radial_plane_witnesses':4,'window_material_void_points':witnesses}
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
    f,pv,a,b,g,h=gs;counts=[]
    for fn,seq in [(F,f['sharp']+f['silhouette']),(P,pv['sharp']+pv['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette']),(D,g['section']),(E,h['section'])]:
        c=0
        for line in seq:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    spans=[((43,89),(43,185)),((229,169),(229,185)),((219,89),(219,101)),((83,112),(187,112)),((79,73),(191,73)),((48,259),(48,387)),((135,409),(195,409)),((279,169),(279,185)),((575,104),(655,104)),((454,139),(454,157)),((476,157),(476,185)),((704,113),(704,129)),((726,129),(726,185))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((135,392),(135,411)),((195,323+2*math.sqrt(32**2-30**2)),(195,411)),((417,139),(456,139)),((417,157),(478,157)),((667,113),(706,113)),((667,129),(728,129))]:
        assert exact(a0,b0,.22),'witness from actual cut endpoint'
    for th in (-35,85):
        t=math.radians(th);u=(math.cos(t),-math.sin(t));n=(-math.sin(t),-math.cos(t))
        for sign in (-1,1):
            q=(135+sign*74*u[0],323+sign*74*u[1]);assert exact((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),.6),'radial cutting trace';arr(q,n)
    for y in (149,121):
        for x in (65,205):assert exact((x-3,y),(x+3,y),.6),'transverse mark';arr((x,y),(0,1))
    for xy in ((135,323),(365,340),(615,340)):assert check_cross(p,xy) and check_raster_cross(p,xy),'true section centre'
    # Arc angle physical endpoint and radius, and independent tangential arrows.
    for c,aa,bb,r in (((365,340),-60,-10,77),((365,340),-60,0,91),((615,340),65,105,77),((615,340),0,65,91)):
        arcs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(k,c)-r)<.08 for k in (q[0],q[-1]))]
        assert arcs and eq(arcs[0][0],pol(c,r,aa),.04) and eq(arcs[-1][-1],pol(c,r,bb),.04),'true angular dimension arc endpoints'
        for q in arcs:
            for t in np.linspace(0,1,21):
                v=(1-t)**3*np.array(q[0])+3*t*(1-t)**2*np.array(q[1])+3*t*t*(1-t)*np.array(q[2])+t**3*np.array(q[3])
                assert abs(math.dist(v,c)-r)<.1,'angular arc radius'
        for th,sgn in ((aa,-1),(bb,1)):
            t=math.radians(th);arr(pol(c,r,th),(-sgn*math.sin(t),-sgn*math.cos(t)))
    for c,aa,bb in (((365,340),-60,-10),((615,340),65,105)):
        for t in (aa,bb):assert exact(pol(c,52,t),pol(c,95,t),.22),'addressed radial endpoint witness'
    source=A((27,47));tip=pol(source,12,45);bend=(source[0]+23,source[1]-19);end=(source[0]+37,source[1]-19)
    assert exact(tip,bend,.22) and exact(bend,end,.22),'detail source leader and designation shelf'
    circle=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(k,source)-12)<.04 for k in (q[0],q[-1]))]
    assert len(circle)==4,'closed detail source circle'
    # Enlarged local bevel true scale: physical axial span is 5mm and actual contour is also 5 by 5.
    assert exact((135,488),(140,493),.6),'local actual chamfer contour'
    assert exact((135,488),(135,458),.22) and exact((140,493),(140,458),.22) and exact((125,460),(175,460),.22),'local dimension witnesses'
    arr((135,460),(1,0));arr((140,460),(-1,0))
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    # ГОСТ 2.307-2011 §5.28, fig.34: upper convex, lower concave side.
    # Check embedded physical glyphs and clearance from the neighboring arc.
    ft=TTFont(io.BytesIO(d.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]))
    order=ft.getGlyphOrder();gaps={}
    for txt,c,r,rmax in (("50°±30'",(365,340),77,91),('60°',(365,340),91,None),("40°±30'",(615,340),77,91),('65°',(615,340),91,None)):
        rows=trace(txt);assert len(rows)==1,'angular label'
        tr=rows[0];axis=tr['dir'];up=(axis[1],-axis[0]);f=tr['size']/U/ft['head'].unitsPerEm
        distances=[]
        for ch in tr['chars']:
            gl=ft['glyf'][order[ch[1]]];x,y=(v/U for v in ch[2])
            for a0 in (gl.xMin,gl.xMax):
                for b0 in (gl.yMin,gl.yMax):distances.append(math.dist((x+f*(axis[0]*a0+up[0]*b0),y+f*(axis[1]*a0+up[1]*b0)),c))
        if c[0]==365:
            gap=r-max(distances)-.11
            assert gap>.6,('lower angular glyph overlaps or is outside concave side',txt,gap)
            floor=52 if r==77 else 77
            assert min(distances)-floor-.11>.6,'lower angular glyph overlaps inner contour or arc'
        else:
            gap=min(distances)-r-.11
            assert gap>.6,('upper angular glyph overlaps or is inside convex side',txt,gap)
            if rmax:assert rmax-max(distances)-.11>.6,'angular glyph overlaps next arc'
        gaps[txt]=gap
    targets=[('А-А',(365,55.2)),('Б-Б',(615,55.2)),('Г-Г',(365,251.2)),('Д-Д',(615,251.2)),('48',(40.3,137)),('8',(226.3,177)),('6',(216.3,95)),('⌀52',(135,109.5)),('⌀56',(135,70.5)),('⌀64',(45.3,323)),('30',(165,406.5)),('8',(276.3,177)),('⌀40H7',(609.64,101.5)),('(+0,025)',(621.07,99.66)),('9±0,1',(451.3,148)),('14',(473.3,171)),('8±0,1',(701.3,121)),('28',(723.3,157)),("50°±30'",(425.70,382.50)),('60°',(440.43,383.55)),("40°±30'",(622.05,259.41)),('65°',(695.88,288.47)),('Е',(449,68.6)),('Е (5:1)',(135,443.2)),('1×45°',(159,457.5))]
    for txt,xy in targets:assert sum(eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.27) for r in trace(txt))==1,('addressed text',txt,xy)
    for tip,el,val in [(A((-20,17)),(338,160),'Ra 1,6'),(A((23,14)),(378,151),'Ra 3,2'),(B((23,28)),(632,122),'Ra 6,3')]:
        x,y=el;assert exact(tip,el,.22),'Ra leader actual address'
        dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke'
        assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in trace(val))==1,'Ra address text'
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. +X направлена к лыске фланца; оси','    сечений Г-Г и Д-Д согласованы с видом сверху.', '3. Материал, сопряжения, технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('TT',t)
        box=tuple(v/U for v in r[0]['bbox']);assert box[0]>=651 and box[2]<=836 and box[3]<534 and abs(r[0]['chars'][0][2][1]/U-(474+8*j))<.08,'TT within stamp width'
    # Independent material masks for longitudinal and removed transverse sections.
    pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*4),round(y*U*4);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<170
    def inside(u,v,kind):
        if kind in ('A','B'):
            if not 0<v<48:return False
            ro=32 if v<8 else 26 if v<42 else 28 if v<47 else 28-(v-47)
            if abs(u)>=ro or v>8 and abs(u)<20:return False
            z0,z1=(14,23) if kind=='A' else (28,36)
            return not(u>0 and z0<v<z1)
        rr=math.hypot(u,v);ang=math.degrees(math.atan2(v,u));a0,a1=(-60,-10) if kind=='D' else (65,105)
        return 20<rr<26 and not a0<ang<a1
    hatch={}
    for kind,fn in [('A',A),('B',B),('D',D),('E',E)]:
        hit=[0,0];count=[0,0]
        for u in np.arange(-31 if kind in ('A','B') else -27,32 if kind in ('A','B') else 28,1.3):
            for v in np.arange(1 if kind in ('A','B') else -27,48 if kind in ('A','B') else 28,1.5):
                x,y=fn((u,v));y=round((x+y)/4)*4-x;v=(fn((0,0))[1]-y)/2
                n={inside(u+dx,v+dz,kind) for dx in (-.6,0,.6) for dz in (-.6,0,.6)}
                if len(n)!=1:continue
                k=int(n.pop());count[k]+=1;hit[k]+=black(x,y)
        ratio=[hit[i]/count[i] for i in (0,1)]
        assert ratio[1]>.95 and ratio[0]<.16,('actual material/void hatch',kind,count,ratio)
        hatch[kind]={'samples_void_material':count,'black_ratios':ratio}
    return {'native_HLR_segment_counts':counts,'addressed_texts':len(targets),'hatch_sample_results':hatch,'angular_glyph_clearance_mm':gaps,'local_detail_scale':'5:1','release_allowed':False}
def main():
    step=ROOT/'SPURV-0233.step';pdf=ROOT/'SPURV-0233.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['outer_dia','flange_dia','height','flange_h','flat','bore_dia','bore_depth','rim_dia','rim_level','chamfer','win0_z','win0_h','win0_phase','win0_span','win1_z','win1_h','win1_phase','win1_span']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('no_hatch_A','no_hatch_B','no_hatch_D','no_hatch_E','wrong_cut_dir','missing_cut_mark','wrong_fit','wrong_height_A','wrong_height_B','swap_ra','wrong_angle_D','wrong_angle_E','old_angle_overlap','missing_detail_shelf','wrong_chamfer','wrong_tt','old_tt'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
