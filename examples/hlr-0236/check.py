from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='e66d95c260b65cc2acdd8d36957b072ac9647ab1b21fd1050d39cff07e01531e'
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def overlap(t):
    x=math.sqrt(144-(t/2)**2)
    I=lambda a:a*math.sqrt(max(0,144-a*a))+144*math.asin(a/12)
    return t*(x-9)+I(12)-I(x)
def check_model(path):
    need(sha(ROOT/'requirements.json')==REQHASH,'authority')
    shapes=cq.importers.importStep(str(path)).vals();need(len(shapes)==1,'one STEP root')
    s=shapes[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==22,'one solid 22 faces')
    ri=13.835/2;k=1.5
    L=(19*17-25*(1-math.pi/4));Q=(25*21-49*(1-math.pi/4)-math.pi*9/2)
    bore=math.pi*ri**2*(18-2*k)+2*math.pi*k/3*(ri**2+ri*(ri+k)+(ri+k)**2)
    vol=math.pi*144*18+L*10+Q*14-14*(overlap(10)+overlap(14))-bore
    need(abs(vol-s.Volume())<1e-5,'analytic volume')
    cy=[];co=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();z=v.Axis().Direction();cy.append((bounds,v.Radius(),abs(z.Y()),abs(z.Z()),f.Area()))
        elif f.geomType()=='CONE':
            v=q.Cone();co.append((bounds,abs(v.SemiAngle()),f.Area()))
        elif f.geomType()=='PLANE':pl.append((bounds,f.Area()))
        else:raise AssertionError('unexpected surface')
    hubarea=2*math.pi*12*18-2*(math.asin(5/12)+math.asin(7/12))*12*14
    want=[((-12,12,-12,12,0,18),12,0,1,hubarea),((-ri,ri,-ri,ri,1.5,16.5),ri,0,1,2*math.pi*ri*15),((-28,-23,-5,5,16,21),5,1,0,math.pi*.5*5*10),((27,34,-7,7,18,25),7,1,0,math.pi*.5*7*14),((17,23,-7,7,22,25),3,1,0,math.pi*3*14)]
    need(len(cy)==5 and all(sum(eq(q,w) and eq((a,b,c,z),(r,n,m,area)) for q,a,b,c,z in cy)==1 for w,r,n,m,area in want),'5 cylindrical surfaces: address radius axis area')
    re=ri+k;conearea=math.pi*(ri+re)*k*math.sqrt(2)
    need(len(co)==2 and all(sum(eq(b,(-re,re,-re,re,z,z+k)) and abs(a-math.pi/4)<1e-6 and abs(c-conearea)<1e-5 for b,a,c in co)==1 for z in (0,16.5)),'actual two cone chamfers')
    xl=math.sqrt(144-25);xr=math.sqrt(144-49);ringarea=math.pi*(144-re**2)
    pp=[((-12,12,-12,12,0,0),ringarea),
        ((-xl,xr,-12,12,18,18),ringarea-overlap(10)-overlap(14)),
        ((-28,-xl,-5,5,4,4),19*10-overlap(10)),
        ((xr,34,-7,7,4,4),25*14-overlap(14)),
        ((-28,-28,-5,5,4,16),120),
        ((34,34,-7,7,4,18),196),
        ((-9,-9,-5,5,18,21),30),
        ((9,9,-7,7,18,25),98),
        ((-23,-9,-5,5,21,21),140),
        ((9,17,-7,7,25,25),112),
        ((23,27,-7,7,25,25),56)]
    for y in (-5,5):pp.append(((-28,-9,y,y,4,21),L-(xl-9)*14))
    for y in (-7,7):pp.append(((9,34,y,y,4,25),Q-(xr-9)*14))
    need(len(pl)==15 and all(sum(eq(b,w) and abs(a-area)<1e-5 for b,a in pl)==1 for w,area in pp),'15 independently addressed planar surfaces')
    probes=[]
    def add(x,y,z,solid):probes.append((x,y,z,solid))
    for z in (2,9,16):
        for a in range(0,360,45):
            t=math.radians(a)
            for radius,inside in ((ri-.2,False),(ri+.2,True)):
                add(radius*math.cos(t),radius*math.sin(t),z,inside)
    for z in (.3,17.7):
        for a in range(0,360,45):
            t=math.radians(a)
            for radius,inside in ((re-.4,False),(re-.2,True)):
                add(radius*math.cos(t),radius*math.sin(t),z,inside)
    for x,z,w in ((-20,8,5),(-15,19,5),(18,8,7),(27,20,7)):
        for y in (-w+.2,0,w-.2):add(x,y,z,True)
        for y in (-w-.2,w+.2):add(x,y,z,False)
        add(x,0,3.8,False)
    for y in (-6.5,0,6.5):
        for x,z,inside in [(20,24,False),(20,21.8,True),(16.8,24,True),(23.2,24,True)]:add(x,y,z,inside)
    for y in (-4.5,0,4.5):
        add(-20,y,20.5,True)
        for r,inside in ((4.8,True),(5.2,False)):
            add(-23-r/math.sqrt(2),y,16+r/math.sqrt(2),inside)
    for y in (-6.5,0,6.5):
        for r,inside in ((6.8,True),(7.2,False)):add(27+r/math.sqrt(2),y,18+r/math.sqrt(2),inside)
    need(all(s.isInside(V(x,y,z),1e-6)==inside for x,y,z,inside in probes),'material/void stations')
    return s,{'faces':22,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'cylinders':5,'cones':2,'planes':15,'material_void_probes':len(probes)}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one upright page')
    verify_form1(p,page_format='А3',designation='СПУРВ.0236',name='Гайка-барашек асимметричная',scale='1:1',material='',revision='01')
    # Independent Form1 additional-field placement from bottom frame (Annex B, Form1).
    # Upper 24/25 starts 287 mm above lower frame y=292; lower block reaches y292.
    rects=[tuple(v/U for v in it[1]) for dr in p.get_drawings() for it in dr['items'] if it[0]=='re']
    wanted=[(8,5,20,65),(8,65,20,125),(8,147,20,182),(8,182,20,207),(8,207,20,232),(8,232,20,267),(8,267,20,292)]
    actual=[r for r in rects if abs(r[0]-8)<.03 and abs(r[2]-20)<.03]
    need(len(actual)==7 and all(any(eq(r,w,.03) for r in actual) for w in wanted),'PDF_FORM1 auxiliary fields overlap/placement')
    lines=[];arrows=[];curves=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
        if dr['type']=='f' and pts:arrows.append(pts)
        if any(it[0]=='c' for it in dr['items']):curves.append((width,dr['items']))
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d))
    f,pv,a=gs;F=lambda p:(110+p[0],91-p[1]);P=lambda p:(110+p[0],170-p[1]);A=lambda p:(282+p[0],91-p[1])
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    def black(q):
        x,y=(round(v*U*5) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<90
    counts=[];suppressed=0
    for fn,g in [(F,f),(P,pv),(A,a['full'])]:
        c=0
        for line in g['sharp']+g['silhouette']:
            obsolete=fn is P and len(line)>4 and all(abs(math.hypot(*q)-8.4175)<1e-4 for q in line)
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)<1e-8:continue
                q,r=fn(z),fn(k)
                if obsolete:need(not exact(q,r,.6),'ordinary entry rim erroneously visible');suppressed+=1
                else:
                    need(exact(q,r,.6),('native contour',q,r))
                    need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));c+=1
        counts.append(c)
    need(suppressed>100,'actual entry rim suppressed')
    # One physical thin incomplete arc with actual diameter and angular length (not just layer count).
    need(len(curves)==1 and abs(curves[0][0]-.22)<.004,'thread thin arc weight/count')
    pts=[]
    for it in curves[0][1]:
        need(it[0]=='c','arc path')
        q=[np.array(tuple(v/U for v in pt)) for pt in it[1:]]
        for k in range(21):
            t=k/20
            pts.append((1-t)**3*q[0]+3*t*(1-t)**2*q[1]+3*t*t*(1-t)*q[2]+t**3*q[3])
    need(all(abs(math.dist(q,(110,170))-8)<.025 and black(q) for q in pts),'major thread radius/visibility')
    angles=np.unwrap([math.atan2(q[1]-170,q[0]-110) for q in pts])
    need(abs(abs(angles[-1]-angles[0])-1.5*math.pi)<.01,'3/4 thread arc')
    for deg in (15,340):
        t=math.radians(deg);need(not black((110+8*math.cos(t),170-8*math.sin(t))),'thread gap ink')
    need(.8<=8-6.9175<=2,'paper major-minor gap')
    zz=1.5-(8-6.9175)
    for x in (-8,8):need(exact(A((x,zz)),A((x,18-zz)),.22),'thread longitudinal major line')
    # Explicit dimension spans and arrows attached to actual extremal locations.
    spans=[((82,108),(110,108)),((110,108),(144,108)),((55,70),(55,91)),((168,66),(168,91)),((101,44),(119,44)),((101,33),(110,33)),((110,22),(130,22)),((66,165),(66,175)),((160,163),(160,177)),((236,73),(236,91)),((270,112),(294,112))]
    for q,r in spans:
        need(exact(q,r,.22),'dimension span');m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for x in (69,154):
        need(exact((x,82),(x,96),.22),'short shoulder dimension line');arr((x,87),(0,1));arr((x,91),(0,-1))
    need(exact((269,43),(295,43),.22),'thread diameter dimension short');arr((274,43),(1,0));arr((290,43),(-1,0))
    for x in (274,290):need(exact((x,91-(18-zz)),(x,41),.22),'thread extension major line address')
    t=math.sqrt(.5)
    leads=[(F((-23-5*t,16+5*t)),F((-23-14*t,16+14*t))),
        (F((27+7*t,18+7*t)),F((27+13*t,18+13*t))),
        (F((20-3*t,25-3*t)),F((20+13*t,25+13*t))),
        (A((7.6675,.75)),(319,107))]
    for tip,el in leads:
        need(exact(tip,el,.22),'radius/chamfer lead address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m))
    for x in (74,150):
        need(exact((x-2.5,170),(x+2.5,170),.6),'section stroke');arr((x,170),(0,-1))
    need(check_cross(p,(110,170)) and check_raster_cross(p,(110,170)),'thread center cross')
    traces=p.get_texttrace()
    def traced(t,xy,baseline=False):
        rr=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==t]
        matches=[r for r in rr if eq((r['chars'][0][2][0]/U,r['chars'][0][2][1]/U) if baseline else ((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.28)]
        need(len(matches)==1,('addressed text',t,xy))
        x0,y0,x1,y1=[round(q*5) for q in matches[0]['bbox']]
        need((im[y0:y1+1,x0:x1+1]<100).sum()>10,('visible glyph',t))
        return matches[0]
    targets=[('28',(96,105.5)),('34',(127,105.5)),('21',(52.3,80.5)),('25',(165.3,78.5)),('4',(66.3,95)),('4',(151.3,95)),('18',(115,41.5)),('9',(105.5,30.5)),('20',(120,19.5)),('R5',(68.55,62.7)),('R7',(154.6,61.4)),('R3',(148.6,54.4)),('10',(63.3,170)),('14',(157.3,170)),('А',(74,186.1)),('А',(150,186.1)),('А-А',(282,24.1)),('M16-6H',(282,40.1)),('18',(233.3,82)),('⌀24',(282,109.5)),('2 фаски 1,5×45°',(348,104.6))]
    for txt,xy in targets:traced(txt,xy)
    def rough_check(tip,el,val):
        need(exact(tip,el,.22),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m))
        x,y=el
        for a,b in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(a,b,.3),'Ra physical symbol')
        traced('Ra '+val,(x+5,y-2.7),True)
    for tip,el,val in [(P((-19,-5)),(91,196),'3,2'),(P((25,7)),(140,153),'1,6'),(A((-10,0)),(258,123),'1,6'),(A((20,22)),(314,55),'3,2')]:rough_check(tip,el,val)
    # Real taught hatch: sample inside material, including region between major/minor lines.
    hc=0;vc=0
    for x in (-22,-15,-7.5,7.5,15,24):
        for z in (6,10,14):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;z=91-yy
            need(s.isInside(V(x,0,z),1e-6),'material hatch witness')
            need(black((xx,yy)),('hatch visibility',xx,yy));hc+=1
    for x in (-6.2,-4,4,6.2):
        for z in (5,10,14):
            xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;z=91-yy
            need(not s.isInside(V(x,0,z),1e-6) and not black((xx,yy)),'bore cavity hatch stop');vc+=1
    notes=['1. Резьба правая, сквозная, изображена условно.','2. Боковые плоскости каждого ушка симметричны','    относительно плоскости А-А; Ra — обе плоскости.','3. Ra торца ступицы — для обоих торцов.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
    for i,txt in enumerate(notes):
        r=traced(txt,(233,187+7*i),True);need(r['bbox'][2]/U<415 and r['bbox'][3]/U<237,'TT above stamp')
    return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'suppressed_ordinary_entry_segments':suppressed,'thread_arc_sample_points':len(pts),'thread_gap_mm':8-6.9175,'hatch_material_witnesses':hc,'void_witnesses':vc,'addressed_Ra':4,'dimension_text_count':len(targets)}
def main():
    step=ROOT/'SPURV-0236.step';pdf=ROOT/'SPURV-0236.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
    from glyph_audit import review_layer_pair
    glyph=review_layer_pair(pdf,pdf);need(glyph['all_text_runs']==60 and not glyph['overlap_cases'],'physical source-separated glyph collisions')
    if '--light' in sys.argv:print(m,p,glyph);return
    modes=['hub_diameter','hub_height','left_reach','right_reach','left_height','right_height','left_width','right_width','left_radius','right_radius','left_inner','right_inner','left_z_lower','left_y_shift','swapped_ears','missing_notch','notch_wrong_side','notch_center','notch_radius','notch_blind','bore','chamfer','mirror']
    pm=['wrong_left_reach','wrong_left_height','wrong_notch_center','swap_external_radii','wrong_notch_radius','missing_thread_arc','wrong_thread_arc_radius','full_thread_arc','wrong_thread_thickness','show_entry_circle','swap_widths','missing_section_mark','wrong_cut_direction','wrong_left_ra','wrong_right_ra','missing_hatch','missing_thread_line','wrong_thread_anchor','wrong_thread_class','wrong_chamfer_value','wrong_hub_ra','wrong_notch_ra','wrong_symmetry_note']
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
        f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(274*U,36*U,291*U,42.9*U),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
        try:check_pdf(f,solid,gs)
        except AssertionError as e:negatives['white_mask_thread']=str(e)
        else:raise AssertionError('accepted white mask')
        for mode in ('old_section_labels','old_aux_left_position'):
            f=tmp/(mode+'.pdf');render(step,f,mode)
            try:check_pdf(f,solid,gs)
            except AssertionError:pass
            else:raise AssertionError('legacy layout accepted '+mode)
            bad=review_layer_pair(f,f);need(bad['all_text_runs']==60 and bool(bad['overlap_cases']),('physical defect negative escaped',mode))
            negatives[mode]=bad['overlap_cases']
        f=tmp/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'PDF exact repeat')
    report={'status':'pass','designation':'СПУРВ.0236','step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'geometry':m,'pdf':p,'negative_cases':len(negatives),'negatives':negatives,'pdf_exact_repeat':True,'glyph_audit':glyph}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
