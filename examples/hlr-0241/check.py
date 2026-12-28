from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from OCP.BRepAdaptor import BRepAdaptor_Surface
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='ab240782d5a463d4eddb74e95a93c2e022c2ce482f97d8ecde91a1d4bbb7bea6'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==7,'one solid seven faces')
    vol=math.pi*(45**2*36-14*9*16-17**2*20-6**2*(10-6/3));need(abs(vol-s.Volume())<1e-6,'analytic volume')
    cyl=[];plane=[];sphere=[];ell=[]
    for f in s.Faces():
        a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox();t=f.geomType()
        if t=='CYLINDER':
            c=a.Cylinder();cyl.append((c.Radius(),*c.Location().Coord()[:2],bb.zmin,bb.zmax));need(abs(c.Axis().Direction().Z())>1-1e-8,'cylinder direction')
        elif t=='SPHERE':
            c=a.Sphere();sphere.append((c.Radius(),*c.Location().Coord(),bb.zmin,bb.zmax));need(abs(f.Area()-2*math.pi*10*6)<1e-6,'sphere cap area')
        elif t=='EXTRUSION':
            c=a.BasisCurve().Ellipse();ell.append((c.MajorRadius(),c.MinorRadius(),*c.Location().Coord()[:2],bb.zmin,bb.zmax));need(abs(c.XAxis().Direction().X())>1-1e-8 and abs(a.Direction().Z())>1-1e-8,'ellipse axes and extrusion direction');need(sorted(e.geomType() for e in f.Edges())==['ELLIPSE','ELLIPSE','LINE'],'true analytic ellipse both rims')
        elif t=='PLANE':
            need(abs(a.Plane().Axis().Direction().Z())>1-1e-8,'plane axial');plane.append(bb.zmin)
        else:raise AssertionError(t)
    need(len(cyl)==2 and all(any(eq(r,w) for r in cyl) for w in [(45,0,0,0,36),(17,0,0,16,36)]),'cylinder addresses');need(len(ell)==1 and eq(ell[0],(14,9,0,0,0,16)),'true ellipse address');need(len(sphere)==1 and eq(sphere[0],(10,30,0,40,30,36)),'sphere center and radius');need(eq(sorted(plane),[0,16,36]),'plane stations')
    probes=[]
    for z in [1,8,15.8,16.2,24,29.8,30.2,33,35.8]:
        for theta in range(0,360,15):
            t=math.radians(theta);r=(1/math.sqrt((math.cos(t)/14)**2+(math.sin(t)/9)**2)) if z<16 else 17
            for u,inside in [(r-.12,False),(r+.12,True),(44.8,True),(45.2,False)]:probes.append((u*math.cos(t),u*math.sin(t),z,inside))
    for z in [30.2,32,34,35.8]:
        rho=math.sqrt(100-(z-40)**2)
        for theta in range(0,360,30):
            t=math.radians(theta)
            for r,inside in ((rho-.12,False),(rho+.12,True)):probes.append((30+r*math.cos(t),r*math.sin(t),z,inside))
    need(all(s.isInside(V(x,y,z),1e-6)==inside for x,y,z,inside in probes),'material/void address probes')
    return s,{'faces':7,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'material_void_probes':len(probes),'elliptic_surface_and_two_true_rims':True,'sphere_cap_area_mm2':120*math.pi}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А2',designation='СПУРВ.0241',name='Втулка с двумя профилями канала',scale='2:1',material='',revision='01')
    lines=[];arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
        if dr['type']=='f' and pts:arrows.append(pts)
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q):
        x,y=(round(v*U*5) for v in q);return im[y-2:y+3,x-2:x+3].min()<90
    t,b,a=gs;T=lambda q:(125+2*q[0],135-2*q[1]);B=lambda q:(475+2*q[0],135-2*q[1]);A=lambda q:(262+2*q[0],135-2*q[1]);counts=[]
    for fn,g in ((T,t),(B,b),(A,a['full'])):
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for c in ((125,135),(475,135)):
        need(check_cross(p,c) and check_raster_cross(p,c),'center cross')
    # True section mark lies on actual spherical center/ellipse major plane, arrows point +Y.
    for y in (39,231):
        need(exact((125,y-3),(125,y+3),.6),'section stroke');need(exact((113,y),(125,y),.22),'section shaft');arr((125,y),(1,0))
    spans=[((457,29),(493,29)),((582,107),(582,163)),((262,250),(334,250)),((262,239),(294,239)),((247,45),(247,225)),((91,18),(159,18)),((354,135),(354,195))]
    for q,r in spans:
        need(exact(q,r,.22),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for q,r in [((457,135),(457,27)),((493,135),(493,27)),((475,107),(584,107)),((475,163),(584,163)),((262,225),(262,252)),((334,225),(334,252)),((294,169),(294,241)),((262,45),(245,45)),((262,225),(245,225)),((91,135),(91,16)),((159,135),(159,16)),((334,135),(356,135)),((342,195),(356,195)),((334,225),(334,236)),((342,195),(342,236))]:need(exact(q,r,.22),('dimension extension address',q,r))
    need(exact((329,234),(347,234),.22),'short center offset span');arr((334,234),(1,0));arr((342,234),(-1,0))
    need(exact((322,195),(342,195),.22) and exact((342,195),(364,195),.22) and exact((364,195),(398,195),.22),'sphere radial line true center');arr((322,195),(-1,0))
    traces=p.get_texttrace()
    def traced(tx,xy,baseline=False):
        matches=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
        need(len(matches)==1,('addressed text',tx,xy));return matches[0]
    targets=[('А',(104,38.7)),('А',(104,230.7)),('А-А',(298,23.2)),('18±0,1',(475,26.5)),('28±0,1',(579.3,135)),('36',(298,247.5)),('16',(278,236.5)),('⌀90±0,1',(244.3,135)),('⌀34±0,05',(125,15.5)),('30',(351.3,165)),('4',(348,231.1)),('Сфера R10±0,1',(381,191.1))]
    for tx,xy in targets:traced(tx,xy)
    for tip,el,val in [((493,135),(520,120),'3,2'),((159,135),(170,110),'1,6'),((342-20/math.sqrt(2),195+20/math.sqrt(2)),(368,229),'1,6'),((296,45),(311,15),'3,2')]:
        need(exact(tip,el,.22),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el
        for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.3),'Ra physical sign')
        traced('Ra '+val,(x+5,y-2.7),True)
    for i,tx in enumerate(['1. Большая ось эллипса лежит в плоскости А-А.','2. Центр сферической выемки лежит в плоскости А-А.','3. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','4. Материал, технология не заданы. Не для производства.']):
        r=traced(tx,(405,315+7*i),True);need(r['bbox'][2]/U<589 and r['bbox'][3]/U<360,'TT above Form1')
    # Hatch sampled deep inside actual material; void samples away from annotations/contours.
    hc=vc=0
    for z in (4,8,12,20,24,28,32):
        for x in (-40,-32,-24,24,40):
            xx,yy=A((z,-x));yy=4*round((xx+yy)/4)-xx;actualx=(yy-135)/2
            if s.isInside(V(actualx,0,z),1e-6):need(black((xx,yy)),('material hatch',xx,yy));hc+=1
    for z in (5,10,20,25,30):
        for x in (-8,-4,4,8):
            xx,yy=A((z,-x));yy=4*round((xx+yy)/4)-xx;actualx=(yy-135)/2
            need(not s.isInside(V(actualx,0,z),1e-6) and not black((xx,yy)),'void hatch stop');vc+=1
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'hatch_material_witnesses':hc,'void_witnesses':vc,'addressed_Ra':4,'dimension_and_section_text_count':len(targets)}
def main():
    from glyph_audit import review_layer_pair
    step=ROOT/'SPURV-0241.step';pdf=ROOT/'SPURV-0241.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'] and glyph['all_text_runs']==49,'physical glyph overlaps')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['outer_diameter','length','ellipse_major','ellipse_minor','transition_depth','equal_area_circle','ellipse_rotation','ellipse_shift','round_diameter','round_shift','round_through','sphere_x','sphere_y','sphere_z','sphere_radius','sphere_mirror','sphere_bottom','sphere_missing']
    pm=['no_hatch','wrong_cut_direction','missing_cut_mark','ellipse_wrong_minor','ellipse_wrong_major','length_wrong','depth_wrong','outer_wrong','circle_wrong','sphere_offset_wrong','sphere_height_wrong','sphere_radius_wrong','ellipse_ra_wrong','circle_ra_wrong','sphere_ra_wrong','outer_ra_wrong','orientation_wrong']
    negatives={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=__import__('pathlib').Path(tmp)
        for mode in modes:
            f=tmp/'bad.step';make_model(f,mode)
            try:check_model(f)
            except AssertionError as e:negatives[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        for mode in pm:
            f=tmp/'bad.pdf';render(step,f,mode)
            try:check_pdf(f,solid,gs)
            except AssertionError as e:negatives[mode]=str(e)
            else:raise AssertionError('accepted '+mode)
        f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(367*U,187*U,395*U,194*U),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
        try:review_layer_pair(f,f)
        except AssertionError as e:negatives['white_mask']=str(e)
        else:raise AssertionError('accepted mask')
        f=tmp/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'PDF exact repeat')
    report={'status':'pass','designation':'СПУРВ.0241','step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'geometry':m,'pdf':p,'negative_cases':len(negatives),'negatives':negatives,'pdf_exact_repeat':True,'glyph_audit':glyph}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
