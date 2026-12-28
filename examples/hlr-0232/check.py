from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='e0a8ad1a446d03dffdade7ad9d7c7f876dcde29a99e5b5b1c6732f1f0705dfba'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority')
    rows=[(42,0,10,10,True),(42,120,10,12,True),(42,240,10,14,True),(39,45,8,9,False),(39,200,8,13,False)]
    shapes=cq.importers.importStep(str(path)).vals();need(len(shapes)==1,'one STEP root')
    s=shapes[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==23,'one valid body 23 faces')
    outer=math.pi*(56**2*34+2*(55**2+55*56+56**2)/3)
    volume=outer-(28*18-4*2*2/2)*36-sum(math.pi*(d/2)**2*h for r,a,d,h,f in rows)
    need(abs(volume-s.Volume())<1e-5,'analytic volume')
    cy=[];planes=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();x=v.Location();axis=v.Axis().Direction()
            need(abs(axis.Z())>1-1e-8,'cylinder direction')
            cy.append((x.X(),x.Y(),v.Radius(),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='CONE':
            v=q.Cone();cones.append((b.zmin,b.zmax,abs(v.SemiAngle()),f.Area()))
        elif f.geomType()=='PLANE':
            planes.append((f.Center().toTuple(),f.Area(),f.normalAt().toTuple()))
        else:raise AssertionError('unexpected surface')
    wanted=[(0,0,56,1,35,math.pi*112*34)]
    floors=[]
    probes=[]
    for r,a,d,h,front in rows:
        t=math.radians(a);x,y=r*math.cos(t),r*math.sin(t)
        z0,z1=(36-h,36) if front else (0,h)
        wanted.append((x,y,d/2,z0,z1,math.pi*d*h))
        floor=z0 if front else z1
        floors.append(((x,y,floor),math.pi*(d/2)**2))
        for dx,dy in [(0,0),(d*.25,0),(-d*.25,0),(0,d*.25),(0,-d*.25)]:
            probes.extend([(x+dx,y+dy,36-.2 if front else .2,False),(x+dx,y+dy,(z0+z1)/2,False),(x+dx,y+dy,floor+(.2 if front else -.2),False),(x+dx,y+dy,floor+(-.2 if front else .2),True)])
        for k in range(8):
            t=2*math.pi*k/8
            probes.append((x+(d/2+.3)*math.cos(t),y+(d/2+.3)*math.sin(t),(z0+z1)/2,True))
    need(len(cy)==6 and all(sum(eq(v,w) for v in cy)==1 for w in wanted),'cylinder centers, depths, areas, direction')
    need(len(cones)==2 and all(sum(eq(v,w) for v in cones)==1 for w in ((0,1,math.pi/4,math.pi*111*math.sqrt(2)),(35,36,math.pi/4,math.pi*111*math.sqrt(2)))),'two actual chamfers')
    need(len(planes)==15 and all(sum(eq(p,c) and abs(a-area)<1e-5 and abs(n[2])>1-1e-8 for p,a,n in planes)==1 for c,area in floors),'five independent flat floors')
    # 8 passage walls by center, area, orientation; separate end-face area.
    walls=[((8,-13,18),24*36),((8,5,18),24*36),((-6,-4,18),14*36),((22,-4,18),14*36)]
    walls += [((x,y,18),2*math.sqrt(2)*36) for x in (-5,21) for y in (-12,4)]
    need(all(sum(eq(p,c) and abs(a-area)<1e-5 and abs(n[2])<1e-8 for p,a,n in planes)==1 for c,area in walls),'eight planar passage walls')
    for z,area in [(0,math.pi*55**2-496-2*math.pi*4**2),(36,math.pi*55**2-496-3*math.pi*5**2)]:
        need(sum(abs(p[2]-z)<1e-5 and abs(a-area)<1e-5 and abs(n[2])>1-1e-8 for p,a,n in planes)==1,'end area')
    for z in (.1,18,35.9):
        for x,y,inside in [(8,-4,False),(-5,0,False),(21,0,False),(0,4,False),(-7,0,True),(23,0,True),(8,-14,True),(8,6,True),(-5.8,-12.8,True),(21.8,4.8,True)]:
            probes.append((x,y,z,inside))
    need(all(s.isInside(V(x,y,z),1e-6)==inside for x,y,z,inside in probes),'material/void station')
    return s,{'faces':23,'analytic_volume_mm3':volume,'imported_volume_mm3':s.Volume(),'cylinders':6,'planes':15,'cones':2,'material_void_probes':len(probes)}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one upright page')
    verify_form1(p,page_format='А2',designation='СПУРВ.0232',name='Переходник измерительной оснастки',scale='1:1',material='',revision='01')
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
    ends,side,cuts=gs
    cc=[(100,217),(280,217),(465,217),(100,291),(280,291)];ec=[(103,85),(500,85)]
    fs=[lambda q:(103+q[0],85-q[1]),lambda q:(500+q[0],85-q[1]),lambda q:(270+q[0],85-q[1])]+[lambda q,c=c:(c[0]+q[0],c[1]-q[1]) for c in cc]
    geoms=ends+[side]+[q['full'] for q in cuts]
    pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q):
        x,y=(round(v*U*4) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<90
    counts=[];witness=0
    for fn,g in zip(fs,geoms):
        n=0
        for line in g['sharp']+g['silhouette']:
            for a,b in zip(line,line[1:]):
                if math.dist(a,b)>1e-8:
                    aa,bb=fn(a),fn(b);need(exact(aa,bb,.6),('native contour',aa,bb))
                    need(black(((aa[0]+bb[0])/2,(aa[1]+bb[1])/2)),('visible native contour',aa,bb))
                    n+=1
        counts.append(n)
    traces=p.get_texttrace()
    def traced(t,xy,baseline=False):
        rr=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==t]
        matches=[r for r in rr if eq((r['chars'][0][2][0]/U,r['chars'][0][2][1]/U) if baseline else ((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.27)]
        need(len(matches)==1,('addressed text',t,xy))
        x0,y0,x1,y1=[round(q*4) for q in matches[0]['bbox']]
        need((im[y0:y1+1,x0:x1+1]<100).sum()>10,('visible glyph',t))
        return matches[0]
    for t,xy in [('36',(288,17.5)),('⌀112',(244.3,85)),('18',(99,65.5)),('28',(125.3,93)),('2 фаски 1×45°',(341,21.6)),('4 фаски 2×45°',(200,25.6)),('Торец 1',(68,155.1)),('Торец 2',(527,155.1))]:traced(t,xy)
    for a,b in [((270,20),(306,20)),((247,29),(247,141)),((90,68),(108,68)),((128,79),(128,107))]:
        need(exact(a,b,.22),'dimension line');m=math.dist(a,b);v=((a[0]-b[0])/m,(a[1]-b[1])/m);arr(a,v);arr(b,(-v[0],-v[1]))
    for tip,el in [((305.5,29.5),(323,24)),((107,80),(180,28))]:
        need(exact(tip,el,.22),'chamfer address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m))
    rows=[(42,0,10,10,True,'А','1,6'),(42,120,10,12,True,'Б','0,8'),(42,240,10,14,True,'В','1,6'),(39,45,8,9,False,'Г','1,6'),(39,200,8,13,False,'Д','3,2')]
    def end(j,x,y):return (ec[j][0]+(y if j==0 else -y),85+x)
    def rough_check(tip,el,val):
        need(exact(tip,el,.22),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m))
        x,y=el
        for a,b in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(a,b,.3),'Ra physical symbol')
        traced('Ra '+val,(x+5,y-2.7),True)
    hatches=0
    for i,(r,a,diam,dep,front,letter,ra) in enumerate(rows):
        j=0 if front else 1;t=math.radians(a);x,y=math.cos(t),math.sin(t);nx,ny=math.sin(t),-math.cos(t)
        hole=end(j,r*x,r*y);traced(str(i+1),(hole[0]+10,hole[1]+2.1))
        need(check_cross(p,hole) and check_raster_cross(p,hole),'physical hole center cross')
        v=(-ny,-nx) if j==0 else (ny,-nx)
        for sign in (-1,1):
            aa=end(j,sign*x*59,sign*y*59);bb=end(j,sign*x*64,sign*y*64);tip=end(j,sign*x*61.5,sign*y*61.5)
            need(exact(aa,bb,.6),'section mark physical');arr(tip,v)
            lab=end(j,sign*x*69,sign*y*69);traced(letter,(lab[0],lab[1]+.06))
        cx,cy=cc[i];traced(letter+'-'+letter,(cx,cy-49.9))
        z0,z1=(36-dep,36) if front else (0,dep);p0,p1=cy-z1,cy-z0;xpos=cx+63;xa=cx+r+diam/2
        need(exact((xpos,p0),(xpos,p1),.22) and exact((xa,p0),(xpos+2,p0),.22) and exact((xa,p1),(xpos+2,p1),.22),'addressed blind depth witness')
        arr((xpos,p0),(0,-1));arr((xpos,p1),(0,1));traced('h',(xpos-2.7,(p0+p1)/2))
        rough_check((cx+r-diam/2,(p0+p1)/2),(cx+r+1,p0-5 if front else p1+12),ra)
        vals=[str(i+1),'1' if front else '2',str(r),str(a)+'°',str(diam),str(dep),letter+'-'+letter]
        xs=[405,423,447,473,496,518,551,586]
        for k,vv in enumerate(vals):traced(vv,((xs[k]+xs[k+1])/2,259.6+9*i))
        # Sample hatch at physical line centers well inside left material; use actual model to prove it is material.
        for z in (5,12,20,28,32):
            yy=cy-z;xx=4*round((cx-38+yy)/4)-yy
            gx=(xx-cx)*math.cos(t);gy=(xx-cx)*math.sin(t)
            need(s.isInside(V(gx,gy,z),1e-6),'hatch witness not material')
            need(black((xx,yy)),('hatch visibility',letter,xx,yy));hatches+=1
        # actual blind cavity clear point away from centerline and wall, test genuine unhatched area
        yy=(p0+p1)/2;xx=cx+r+diam*.22;need(not black((xx,yy)),('void has ink',letter));witness+=1
    rough_check((94,199),(101,230),'3,2')
    xs=[405,423,447,473,496,518,551,586]
    for k,t in enumerate(['Отв.','Торец','R','α','⌀','h±0,1','Разрез']):traced(t,((xs[k]+xs[k+1])/2,250.6))
    notes=['1. R и α — полярные координаты центров;','    α от +X к +Y в общей системе обоих торцов.','2. Центр прохода: X = +8 мм, Y = -4 мм.','3. h — от торца до плоского дна.','    Ra 3,2 — дно отверстий и все стенки прохода.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал и технология не заданы. Не для производства.']
    for i,t in enumerate(notes):
        r=traced(t,(407,306+7*i),True);need(r['bbox'][2]/U<589 and r['bbox'][3]/U<360,'TT above stamp')
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'hatch_material_witnesses':hatches,'void_witnesses':witness,'table_cells':35,'addressed_Ra':6,'section_traces':5}
def main():
    step=ROOT/'SPURV-0232.step';pdf=ROOT/'SPURV-0232.pdf'
    solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    if '--light' in sys.argv:print(m,p);return
    modes=['diameter','thickness','chamfer','pass_x','pass_y','pass_width','pass_height','pass_corner','P2_angle','Q1_radius','P1_depth','Q2_depth','P3_diameter','Q1_through','swap_depth','wrong_side','missing_Q2']
    pm=['wrong_cut_direction','missing_cut_mark','missing_hatch','wrong_depth_address','wrong_pass_ra','swap_table_depth','wrong_angle','wrong_side_table','swap_table_ra','wrong_section_ref','wrong_coordinate_note','wrong_number','wrong_pass_width','wrong_chamfer_leader','wrong_section_label','missing_ra','wrong_tolerance']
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
        f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(395*U,250*U,586*U,299*U),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
        try:check_pdf(f,solid,gs)
        except AssertionError as e:negatives['white_mask_table']=str(e)
        else:raise AssertionError('accepted white mask')
        f=tmp/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'PDF exact repeat')
    report={'status':'pass','designation':'СПУРВ.0232','step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'geometry':m,'pdf':p,'negative_cases':len(negatives),'negatives':negatives,'pdf_exact_repeat':True}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
