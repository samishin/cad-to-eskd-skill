"""Independent nominal geometry and physical single-sheet audit."""
from geometry import *
from drawing import render,F,T,L,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,tempfile
REQHASH='5b4e989b342ebb024af8637e5f9cf1089863ce56a4441d248ec4a0f18c997f00'

def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==27,'1 solid, 27 faces'
    vol=100*64*20+22*20*13+22*22*14+18*16*4+20*14*6-math.pi*7**2*(12-7/3)
    assert abs(s.Volume()-vol)<1e-5,'analytic volume'
    def bounds(f):
        b=f.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
    assert eq(bounds(s),(0,100,0,64,0,41)),'body envelope'
    sph=[f for f in s.Faces() if f.geomType()=='SPHERE'];pl=[f for f in s.Faces() if f.geomType()=='PLANE']
    assert len(sph)==1 and len(pl)==26,'analytic surface types'
    sf=sph[0];g=sf._geomAdaptor().Sphere();c=g.Location()
    assert eq((c.X(),c.Y(),c.Z(),g.Radius()),(50,25,25,12)),'sphere address, radius'
    r=math.sqrt(119)
    assert eq(bounds(sf),(50-r,50+r,25-r,25+r,13,20)) and abs(sf.Area()-168*math.pi)<1e-5,'sphere rim, blind floor, area'
    def plane(b,n,area):
        assert sum(eq(bounds(f),b) and eq(f.normalAt().toTuple(),n) and abs(f.Area()-area)<1e-5 for f in pl)==1,('addressed plane',b,n)
    n=math.hypot(22,10);m=math.hypot(22,14)
    plane((10,32,8,28,28,38),(-10/n,0,22/n),20*n)
    plane((68,90,36,58,27,41),(0,-14/m,22/m),22*m)
    plane((8,26,40,56,24,24),(0,0,1),288)
    plane((74,94,10,24,26,26),(0,0,1),280)
    plane((0,100,0,64,0,0),(0,0,-1),6400)
    plane((0,100,0,64,20,20),(0,0,1),6400-440-484-288-280-119*math.pi)
    probes=[]
    for x in (11,21,31):
        z=28+(x-10)*10/22;probes.extend((x,18,z+d,d<0) for d in (-.1,.1))
    for y in (37,47,57):
        z=27+(y-36)*14/22;probes.extend((79,y,z+d,d<0) for d in (-.1,.1))
    for x,y,z in [(17,48,24),(84,17,26)]:
        probes.extend((x,y,z+d,d<0) for d in (-.1,.1))
    for x in (42,45,50,55,58):
        z=25-math.sqrt(144-(x-50)**2);probes.extend((x,25,z+d,d<0) for d in (-.1,.1))
    probes += [(50,25,1,True),(50,25,12.9,True),(50,25,13.1,False),(50,13,19,True)]
    assert all(s.isInside(V(x,y,z),1e-6)==inside for x,y,z,inside in probes),'material void probes'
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
    f,t,l,a,b=gs;counts=[]
    for fn,g in [(F,f),(T,t),(L,l),(A,a['full']),(B,b['full'])]:
        c=0
        for line in g['sharp']+g['silhouette']:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    for x in (74,296):assert exact((x-3,335),(x+3,335),.8),'A mark';arr((x,335),(0,-1))
    for y in (252,390):assert exact((245,y-3),(245,y+3),.8),'B mark';arr((245,y),(-1,0))
    assert check_cross(p,T((50,25))) and check_raster_cross(p,T((50,25))),'actual sphere rim centre'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    # Physical text addresses, not OCR-only presence.
    targets=[('А–А',(640,53.2)),('Б–Б',(654,251.2)),('100±0,2',(185,179.5)),('20±0,2',(57.3,140)),('64±0,2',(32.3,321)),
      ('8±0,1',(93,212.1)),('18±0,1',(119,230.5)),('10±0,1',(275,212.1)),('22±0,1',(243,230.5)),('10±0,1',(95,424.1)),('22±0,1',(127,408.5)),('6±0,1',(279,424.1)),('20±0,1',(253,408.5)),
      ('8±0,1',(45.3,377)),('20±0,1',(61.3,349)),('8±0,1',(45.3,265)),('16±0,1',(61.3,289)),('10±0,1',(304.3,375)),('14±0,1',(320.3,351)),('6±0,1',(304.3,263)),('22±0,1',(320.3,291)),('25±0,1',(214.3,360)),
      ('28±0,1',(511.3,132)),('38±0,1',(489.3,122)),('27±0,1',(740.3,333)),('41±0,1',(762.3,319)),('24±0,1',(312.3,136)),('26±0,1',(563.3,334)),('50±0,1',(590,183.5)),('25±0,1',(780.3,135)),('Сфера R12±0,1',(723,65.6)),
      ('Ra 3,2',(175.76,54.4)),('Ra 1,6',(720.52,235.4)),('Ra 1,6',(641.52,128.65)),('А',(74,350.2)),('А',(296,350.2)),('Б',(260,253.2)),('Б',(260,391.2))]
    for txt,xy in targets:
        assert sum(eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.25) for r in trace(txt))==1,('addressed text',txt,xy)
    # Verify actual arrows on both extremities of the dimensions and their drawn lines.
    spans=[((85,182),(285,182)),((60,120),(60,160)),((35,257),(35,385)),((85,215),(101,215)),((101,233),(137,233)),((265,215),(285,215)),((221,233),(265,233)),((85,427),(105,427)),((105,411),(149,411)),((273,427),(285,427)),((233,411),(273,411)),((48,369),(48,385)),((64,329),(64,369)),((48,257),(48,273)),((64,273),(64,305)),((307,365),(307,385)),((323,337),(323,365)),((307,257),(307,269)),((323,269),(323,313)),((217,335),(217,385)),((514,104),(514,160)),((492,84),(492,160)),((743,306),(743,360)),((765,278),(765,360)),((315,112),(315,160)),((566,308),(566,360)),((540,186),(640,186)),((783,110),(783,160))]
    for a0,b0 in spans:
        n=math.dist(a0,b0);dx=(a0[0]-b0[0])/n;dy=(a0[1]-b0[1])/n
        short=n<25;u=-1 if short else 1
        arr(a0,(u*dx,u*dy));arr(b0,(-u*dx,-u*dy))
        if not short:assert exact(a0,b0,.22),('dimension line',a0,b0)
    for tip,el in [(F((25,28+15*10/22)),(165,58)),(B((47,34)),(710,239)),((620.8,124.4),(696,68))]:
        assert exact(tip,el,.22),'addressed leader'
        dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
    x,y=A((45.5,25-math.sqrt(144-4.5**2)))
    for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
        assert exact(a0,b0,.22),'surface finish direct stroke'
    # Actual painted hatch and HLR visibility. Full cut includes rear projected
    # profiles, which must be unhatched; spherical floor is also a void.
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*3),round(y*U*3);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<190
    def inside(x,z,w):
        if w=='A':
            if not (0<x<100 and 0<z<20 or 10<x<32 and 20<z<28+(x-10)*10/22):return False
            return (x-50)**2+(z-25)**2>144
        return 0<x<64 and 0<z<20 or 10<x<24 and 20<z<26 or 36<x<58 and 20<z<27+(x-36)*14/22
    hatch={}
    for w,fn,xmax in [('A',A,100),('B',B,64)]:
        hit=[0,0];count=[0,0]
        for x in np.arange(2,xmax-2,1.7):
            for z in np.arange(2,40,1.6):
                px,py=fn((x,z));py=round((px+py)/4)*4-px;z=(fn((0,0))[1]-py)/2
                n={inside(x+dx,z+dz,w) for dx in (-.6,0,.6) for dz in (-.6,0,.6)}
                if len(n)!=1 or not 1<z<40:continue
                k=int(n.pop());count[k]+=1;hit[k]+=black(px,py)
        ratios=[hit[i]/count[i] for i in (0,1)]
        assert ratios[1]>.95 and ratios[0]<.16,('actual hatch material/void',w,count,ratios)
        hatch[w]={'samples_void_material':count,'black_ratios':ratios}
    return {'native_HLR_segment_counts':counts,'addressed_texts':len(targets),'hatch_sample_results':hatch,'dimension_arrow_pairs':len(spans),'release_allowed':False}

def main():
    step=ROOT/'SPURV-0234.step';pdf=ROOT/'SPURV-0234.pdf'
    s,gs=check_model(step);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['base_length','wedge1_reverse','wedge1_height','wedge1_shift','wedge2_reverse','wedge2_height','wedge2_shift','P3_height','missing_P4','P4_shift','sphere_y','sphere_x','sphere_z','sphere_r','sphere_through','replace_sphere']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ['no_hatch_A','no_hatch_B','section_only_A','section_only_B','wrong_section_label','wrong_length','wrong_wedge1_width','wrong_wedge2_width','wrong_y_center','reverse_A','reverse_B','wrong_top_P1','wrong_top_P2','wrong_P3_height','wrong_x_center','wrong_z_center','wrong_radius','wrong_rough_P1','wrong_rough_P2','wrong_sphere_ra']:
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':{'faces':27,'planes':26,'spheres':1,'volume_mm3':s.Volume()},'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
