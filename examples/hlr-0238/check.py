"""Independent analytic STEP/physical PDF audit, finite profile only."""
from geometry import *
from drawing import render,F,T,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from scipy.integrate import quad
import numpy as np,fitz,tempfile
REQHASH='2ec70d30c4d82e2fa25b6043622c257500f39b26f3a1233be3dd93f462891cff'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
# Independent analytic model from circles, not the CAD builder.
def hf(x):
    for l,r,z,cx,cz,rad,sign in [(-44,-30,18,0,0,0,0),(-30,-24,0,-30,28,10,-1),(-24,-18,0,-18,12,10,1),(-18,14,22,0,0,0,0),(14,20,0,14,29.5,7.5,-1),(20,26,0,26,20.5,7.5,1),(26,44,28,0,0,0,0)]:
        if l-1e-8<=x<=r+1e-8:
            if rad:
                q=math.sqrt(rad**2-(x-cx)**2);return cz+sign*q,-sign*(x-cx)/q
            return z,0.
    raise ValueError(x)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==17,'one solid 17 faces'
    def bounds(f):
        b=f.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
    assert eq(bounds(s),(-50,48,-50,50,0,28)),'body envelope, phase flat'
    vol=8*(math.pi*(50**2-12**2)-(50**2*math.acos(48/50)-48*math.sqrt(50**2-48**2)))
    def area(x):
        return 2*(math.sqrt(max(0,44**2-x*x))-math.sqrt(max(0,22**2-x*x)))*(hf(x)[0]-8)
    breaks=[-44,-30,-24,-22,-18,14,20,22,26,44]
    vol+=sum(quad(area,a,b,epsabs=1e-7)[0] for a,b in zip(breaks,breaks[1:]))
    assert abs(s.Volume(1e-8)-vol)<.01,('independent volume',s.Volume(1e-8),vol)
    xs=[];zs=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor()
        if f.geomType()=='PLANE':pl.append(f)
        elif f.geomType()=='CYLINDER':
            v=q.Cylinder();c=v.Location();a=v.Axis().Direction()
            rec=(v.Radius(),c.X(),c.Z(),bounds(f))
            if abs(a.Y())>1-1e-6:xs.append(rec)
            elif abs(a.Z())>1-1e-6:zs.append((v.Radius(),c.X(),c.Y()))
            else:raise AssertionError('unexpected cylinder axis')
        else:raise AssertionError('nonanalytic surface')
    assert len(pl)==8 and len(xs)==5 and len(zs)==4,('surface classes',len(pl),len(xs),len(zs))
    for rad,cx,cz,x0,x1,count in [(10,-30,28,-30,-24,1),(10,-18,12,-24,-18,1),(7.5,14,29.5,14,20,2),(7.5,26,20.5,20,26,1)]:
        assert sum(eq((r,c,z,b[0],b[1]),(rad,cx,cz,x0,x1)) for r,c,z,b in xs)==count,'actual circular transitions and addresses'
    assert all(sum(eq(t,(r,0,0)) for t in zs)==1 for r in (12,22,44,50)),'four concentric vertical cylinders'
    assert sum(eq(bounds(f),(48,48,-14,14,0,8)) and abs(f.Area()-224)<1e-6 for f in pl)==1,'phase flat area and location'
    # Actual STEP boundary witness; independently check point and normal over
    # 3 radial stations and each transition seam on a continuous physical section.
    tol=3e-5
    def at(x,y):
        z,dz=hf(x);vec=V(x,y,z);point=cq.Vertex.makeVertex(*vec.toTuple())
        fs=[f for f in s.Faces() if f.distance(point)<tol]
        assert fs,('point on published surface',x,y,z)
        n=V(-dz,0,1).normalized()
        assert all(abs(n.dot(f.normalAt(vec))-1)<1e-5 for f in fs),('normal/G1',x,y,z)
        assert s.isInside(V(x,y,z-.02),1e-6) and not s.isInside(V(x,y,z+.02),1e-6),'material and void'
    witnesses=0
    for radius in (24,34,42):
        for phi in range(0,360,15):
            a=math.radians(phi);at(radius*math.cos(a),radius*math.sin(a));witnesses+=1
    for x in (-30,-24,-18,14,20,26):
        for offset in (-.001,0,.001):
            at(x+offset,24);witnesses+=1
    for row in R['station_table_reference']:
        a=math.radians(row['phi_deg']);x=34*math.cos(a);y=34*math.sin(a)
        assert abs(hf(x)[0]-row['z_height_mm'])<.000051,'station authority'
        at(x,y);witnesses+=1
    return s,views(s)

def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];assert len(d)==1 and not p.rotation
    verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    bins={};arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
                for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,width))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d)
    f,t,a,b=gs;counts=[]
    for fn,g in [(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['section'])]:
        c=0
        for line in g:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    # B is a removed section: no extra back-projection contour segments.
    extra=0
    sec=b['section']
    def on_section(x):
        return any(any(math.dist(q,x)<.2 for q in row) for row in sec)
    for row in b['full']['sharp']+b['full']['silhouette']:
        for u,v in zip(row,row[1:]):
            if not on_section(u) and not on_section(v):
                extra+=1;assert not exact(B(u),B(v),.6),'back projection included in removed section'
    assert extra>0,'nonvacuous B distinction'
    for x in (32,258):
        for y in (330,378):
            assert exact((x-3,y),(x+3,y),.8),'cut mark';arr((x,y),(0,-1))
    assert check_cross(p,T((0,0))) and check_raster_cross(p,T((0,0))),'actual centre'
    circle=[dr for dr in p.get_drawings() if eq(tuple(v/U for v in dr['rect']),(77,262,213,398),.002) and abs((dr.get('width') or 0)/U-.22)<.002 and all(it[0]=='c' for it in dr['items'])]
    assert len(circle)==1,'physical reference circle radius 34'
    dash=[float(v)/U for v in circle[0]['dashes'].split('[')[1].split(']')[0].split()]
    assert eq(dash,(8,2,1,2),.002),'control circle physical dash-dot'
    for x0 in (45,150):
        for k in range(10):assert exact((x0,474+8*k),(x0+94,474+8*k),.22),'table rows'
        for x in (x0,x0+36,x0+94):assert exact((x,474),(x,546),.22),'table columns'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    targets=[('А–А',(535,35.2)),('Б–Б',(605,211.2)),('(4:1)',(625.47,212.1)),('⌀100±0,1',(55.51,241.8)),('⌀88±0,1',(219.86,245.68)),('⌀44±0,1',(70.34,360.60)),('⌀24±0,1',(200.18,353.98)),('48±0,1',(193,436.5)),('R34*',(83,205.4)),('24*',(274.3,354)),('8±0,1',(402.3,142)),('30±0,1',(545,402.5)),('18±0,1',(569,386.5)),('14±0,1',(633,386.5)),('26±0,1',(657,402.5)),('18±0,1',(397.3,339)),('22±0,1',(32.3,138)),('28±0,1',(787.3,319)),('R10*',(466.4,249.15)),('R10*',(527.6,259.73)),('R7,5*',(637.2,234.44)),('R7,5*',(700.8,237.44)),('Ra 3,2',(743.76,259.4)),('0°',(218,322.1)),('90°',(151,257.1)),('180°',(64,322.1)),('270°',(151,401.1))]
    for i,row in enumerate(R['station_table_reference']):
        k,j=divmod(i,8);x=45+105*k
        targets += [(str(row['phi_deg']),(x+18,486.9+8*j)),(f"{row['z_height_mm']:.3f}".replace('.',','),(x+65,486.9+8*j))]
    for txt,xy in targets:
        assert sum(eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.25) for r in trace(txt))==1,('addressed text',txt,xy)
    # Diameter leaders and all reference radius endpoints on true arcs.
    for r,theta in ((50,130),(44,55),(22,210),(12,325)):
        pt=T((r*math.cos(math.radians(theta)),r*math.sin(math.radians(theta))));cc=T((0,0));dx,dy=pt[0]-cc[0],pt[1]-cc[1];m=math.hypot(dx,dy);arr(pt,(-dx/m,-dy/m))
    for x,cx,cz,direction,dist in [(-27,-30,28,1,52),(-21,-18,12,-1,28),(17,14,29.5,1,52),(23,26,20.5,-1,28)]:
        pt=B((x,hf(x)[0]));c=B((cx,cz));dx,dy=c[0]-pt[0],c[1]-pt[1];m=math.hypot(dx,dy)
        bend=(pt[0]+direction*dist*dx/m,pt[1]+direction*dist*dy/m);assert exact(pt,bend,.22),'physical radial line'
        arr(pt,(-direction*dx/m,-direction*dy/m))
    spans=[((145,439),(241,439)),((277,330),(277,378)),((405,134),(405,150)),((485,405),(605,405)),((533,389),(605,389)),((605,389),(661,389)),((605,405),(709,405)),((400,303),(400,375)),((35,116),(35,160)),((790,263),(790,375))]
    for a0,b0 in spans:
        n=math.dist(a0,b0);dx=(a0[0]-b0[0])/n;dy=(a0[1]-b0[1])/n;u=-1 if n<25 else 1
        arr(a0,(u*dx,u*dy));arr(b0,(-u*dx,-u*dy))
        if n>=25:assert exact(a0,b0,.22),'physical size line'
    x,y=B((32,28))
    for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
        assert exact(a0,b0,.22),'local roughness strokes'
    # Painted hatch samples: material vs void from independent analytic section.
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*3),round(y*U*3);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<190
    def inside(x,z,w):
        y=0 if w=='A' else 24;r=math.hypot(x,y)
        return 0<z<8 and 12<r<50 and x<48 or 8<z and 22<r<44 and z<hf(x)[0]
    hatch={}
    for w,fn,scale in [('A',A,2),('B',B,4)]:
        hit=[0,0];count=[0,0]
        for x in np.arange(-47,47,1.8):
            for z in np.arange(2,29,1.3):
                px,py=fn((x,z));py=round((px+py)/4)*4-px;z=(fn((0,0))[1]-py)/scale
                if not 1<z<29:continue
                n={inside(x+dx,z+dz,w) for dx in (-.7,0,.7) for dz in (-.7,0,.7)}
                if len(n)!=1:continue
                k=int(n.pop());count[k]+=1;hit[k]+=black(px,py)
        ratios=[hit[i]/count[i] for i in (0,1)]
        assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',w,count,ratios)
        hatch[w]={'samples_void_material':count,'black_ratios':ratios}
    return {'native_HLR_segment_counts':counts,'addressed_texts':len(targets),'hatch_sample_results':hatch,'dimension_arrow_pairs':len(spans),'excluded_back_segments':extra,'release_allowed':False}

def main():
    step=ROOT/'SPURV-0238.step';pdf=ROOT/'SPURV-0238.pdf';s,gs=check_model(step);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['bore','no_flat','flat_shift','flat_rotate','constant','mirror','shift_profile','raise_profile','chord','wrong_curve','outer_ring','inner_ring']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ['wrong_station','wrong_angle','wrong_station_circle','missing_table_grid','wrong_section_label','only_A','full_B','no_hatch_A','no_hatch_B','reverse_A','reverse_B','wrong_dia','wrong_transition','wrong_height','wrong_radius','wrong_ra']:
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact replay'
    report={'status':'pass','geometry':{'faces':17,'volume_mm3':s.Volume(1e-8),'volume_default_mm3':s.Volume(),'volume_analytic_mm3':126474.20206119839,'surface_witnesses':106},'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
