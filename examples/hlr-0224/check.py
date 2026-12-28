"""Reopened actual CAD and PDF: disconnected cut loops and directional rib hatching."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,C,D
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='3b15016a922de0a58c820e6d514bf274bd44ab2e21ec37589dd9355509935c13'
def eq(a,b,e=.0003):return len(a)==len(b) and all(abs(x-y)<e for x,y in zip(a,b))
def matches(a,b):
    b=list(b)
    for row in a:
        i=next((i for i,q in enumerate(b) if eq(row,q)),None)
        if i is None:return False
        b.pop(i)
    return not b
def area_loop(row):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(row,row[1:]+row[:1])))/2
def has_line(rows,a,b):
    return any(len(row)==2 and ((math.dist(a,row[0])<1e-5 and math.dist(b,row[1])<1e-5) or (math.dist(a,row[1])<1e-5 and math.dist(b,row[0])<1e-5)) for row in rows)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,82,0,30)),'envelope'
    pi=math.pi;area=120*82-92*52;pa=[];cy=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':pa.append(rec)
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location()
            assert abs(d.Z())>.999999
            cy.append((c.Radius(),loc.X(),loc.Y(),*rec))
        else:raise AssertionError(kind)
    e_p=[(0,0,0,82,0,12,984),(120,120,0,82,0,12,984),(0,120,0,0,0,12,1440),(0,120,82,82,0,12,1440),
         (0,120,0,82,0,0,area-32*pi),(0,120,0,82,12,12,area-280-420-52*pi),
         (14,14,14,66,0,12,624),(106,106,14,66,0,12,624),(14,106,14,14,0,12,1104),(14,106,66,66,0,12,1104),
         (22,40,5,9,12,30,4*math.hypot(18,18)),(68,92,5,9,12,30,4*math.hypot(24,18)),(40,68,5,9,30,30,112),
         (22,92,5,5,12,30,882),(22,92,9,9,12,30,882),
         (30,48,71,77,12,24,6*math.hypot(18,12)),(80,100,71,77,12,24,6*math.hypot(20,12)),(48,80,71,77,24,24,192),
         (30,100,71,71,12,24,612),(30,100,77,77,12,24,612),
         (107,119,46,58,8,8,pi*(36-16))]
    e_c=[(4,7,28,3,11,24,32,0,12,2*pi*4*12),(4,113,52,109,117,48,56,0,8,2*pi*4*8),(6,113,52,107,119,46,58,8,12,2*pi*6*4)]
    assert matches(pa,e_p),'plane bounds and analytical areas including both actual ribs and bridges';assert matches(cy,e_c),'true independently addressed hole cylinders'
    expected=area*12+882*4+612*6-32*pi*12-20*pi*4
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    for x in (3,10,15,25,60,95,105,110,117):
        for y in (2,12,15,35,60,65,68,80):
            if (x-7)**2+(y-28)**2<25 or (x-113)**2+(y-52)**2<49:continue
            probe(x,y,6,not (14<x<106 and 14<y<66))
    for x0,x1,x2,x3,q,w,h in ((22,40,68,92,7,4,18),(30,48,80,100,74,6,12)):
        for x in (x0+.2,(x0+x1)/2,x1+.2,(x1+x2)/2,x2-.2,(x2+x3)/2,x3-.2):
            z=12+h*(min(1,(x-x0)/(x1-x0),(x3-x)/(x3-x2)))
            probe(x,q,z-.05,True);probe(x,q,z+.05,False)
            for y in (q-w/2,q+w/2):
                k=1 if y<q else -1
                probe(x,y+k*.05,12+(z-12)/2,True);probe(x,y-k*.05,12+(z-12)/2,False)
    for x,y,r0,zvals in ((7,28,4,(.5,6,11.5)),(113,52,4,(.5,4,7.8)),(113,52,6,(8.2,10,11.8))):
        for z in zvals:
            for t in (15,60,105,150,195,240,285,330):
                a=math.radians(t)
                for r,m in ((r0-.05,False),(r0+.05,True)):probe(x+r*math.cos(a),y+r*math.sin(a),z,m)
    for x in (20,40,60,80,100):
        probe(x,52,6,False);probe(x,75,6,True)
    for y in (20,35,50,62):
        probe(60,y,6,False);probe(110,y,6,True) if abs(y-52)>5 else None
    # True section loops vs full cut. Behind-plane bridge lines MUST be present
    # in the actual retained solid HLR, and absent from disconnected plane section.
    a,b,c,d=views(s)[2:]
    sections=[]
    for name,g,areas in [('A',a,[2322]),('B',b,[240,264]),('C',c,[2052]),('D',d,[28,28,168])]:
        vals=sorted(area_loop(row) for row in closed_loops(g['section']))
        assert eq(vals,areas,.0002),('cut loop areas',name,vals)
        assert g['remaining_solids']==1,('retained bridge connectivity',name)
        sections.append({'section':name,'independent_parts':len(vals),'areas_mm2':vals,'retained_solids':g['remaining_solids']})
    for g,lines in ((b,[((-14,0),(-66,0)),((-14,12),(-66,12))]),(d,[((14,0),(106,0)),((14,12),(106,12))])):
        for l,r in lines:
            assert has_line(g['full']['sharp'],l,r),'missing real rear bridge in retained solid'
            assert not has_line(g['section'],l,r),'bridge falsely part of cutting plane'
    # Actual longitudinal profile has no physical root line across continuous rib;
    # added line is conventional border of different hatch semantics, not fictitious CAD edge.
    assert not has_line(a['full']['sharp'],(-92,12),(-22,12))
    assert not has_line(c['full']['sharp'],(30,12),(100,12))
    return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'planes':len(pa),'cylinders':len(cy),'cut_planes':sections,'actual_behind_bridge_segments':4,'longitudinal_rib_root_lines_conventional':2}

def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0224',name='Рамка измерительная',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
        def txt(r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*(v*U for v in r))))
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.215,.225);bold=lines(.79,.81);center=lines(.195,.205)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in dr['items'] if it[0]=='l']
                if pts:arrows.append([q for pair in pts for q in pair])
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            pp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('arrow address',t,d)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        def dark(q,r=1.5):
            x,y=q;l,t,rr,bb=[round(v*U*2) for v in (x-r,y-r,x+r,y+r)]
            return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        # Proof of section role: actual four rear bridge lines visible in vector
        # and raster, not just text. Separate disconnected section alone fails.
        behind=[((418,431),(522,431)),((418,455),(522,455)),((93,531),(277,531)),((93,555),(277,555))]
        for a,b in behind:
            assert exact(a,b,thick),'full cut required (rear bridge missing, §7.10)'
            assert all(ink(a[0]+(b[0]-a[0])*t,a[1]) for t in (.15,.35,.55,.75,.9)),'rear bridge raster occluded'
        for a,b in [((596,152),(736,152)),((600,331),(740,331))]:
            assert exact(a,b,thick),'longitudinal rib conventional root border missing'
        # Physical distinction longitudinal vs transverse and behind-plane blank area.
        hatched=((620,166),(620,345),(536,411),(402,419),(540,443),(398,442),(77,543),(280,549),(302,549))
        blank=((662,135),(682,140),(660,320),(688,321),(466,442),(489,441),(150,543),(230,545),(170,521),(291,545))
        for q in hatched:assert dark(q,2)>5,('required material hatch missing',q)
        for q in blank:assert dark(q,1)<5,('longitudinal rib or rear bridge incorrectly hatched',q)
        for x in (52,318):
            for y,letter,dr in ((416,'А',1),(282,'В',-1),(326,'Г',-1)):
                assert exact((x-3,y),(x+3,y),bold) and exact((x,y-dr*9),(x,y),thin)
                arrow_at((x,y),(0,dr))
                yy=y-dr*17;assert txt((x-6,yy-8,x+6,yy+3))==letter
        for y in (254,439):
            assert exact((185,y-3),(185,y+3),bold) and exact((176,y),(185,y),thin)
            arrow_at((185,y),(1,0));assert txt((163,y-6,177,y+5))=='Б'
        for x,y,w in ((660,41,'А–А'),(468,368,'Б–Б'),(660,232,'В–В'),(185,492,'Г–Г')):
            assert txt((x-15,y-9,x+15,y+2))==w,('section label',w)
        dims=[((65,202),(305,202),(170,194,200,203),'120±0,2'),((43,151),(43,175),(36,149,44,177),'12±0,2'),((38,266),(38,430),(31,335,39,362),'82±0,2'),((65,449),(93,449),(66,441,92,450),'14±0,1'),((277,449),(305,449),(278,441,304,450),'14±0,1'),((805,116),(805,152),(798,120,806,149),'18±0,1'),((805,307),(805,331),(798,305,806,333),'12±0,1'),((386,475),(418,475),(388,467,416,476),'16±0,1'),((522,475),(550,475),(523,467,549,476),'14±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension line',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('dimension text',w,txt(box))
        assert exact((780,152),(780,66),thin) and exact((540,331),(540,257),thin),'actual shared origins'
        for x,y0,y,w in [(736,152,95,'22±0,1'),(700,116,86,'40±0,1'),(644,116,77,'68±0,1'),(596,152,68,'92±0,1')]:
            assert exact((x,y0),(x,y-2),thin) and exact((x,y),(780,y),thin)
            arrow_at((x,y),(-1,0));arrow_at((780,y),(1,0));assert txt(((x+780)/2-12,y-8,(x+780)/2+12,y+.5))==w
        for x,y0,y,w in [(600,331,286,'30±0,1'),(636,307,277,'48±0,1'),(700,307,268,'80±0,1'),(740,331,259,'100±0,1')]:
            assert exact((x,y0),(x,y-2),thin) and exact((540,y),(x,y),thin)
            arrow_at((540,y),(-1,0));arrow_at((x,y),(1,0));assert txt(((540+x)/2-12,y-8,(540+x)/2+12,y+.5))==w
        for a,b,y0,yy,start,end,box,w in [(396,408,407,390,391,413,(391,382,413,391),'6±0,1'),(532,540,395,379,507,545,(508,371,531,380),'4±0,1')]:
            assert exact((a,y0),(a,yy-2),thin) and exact((b,y0),(b,yy-2),thin)
            assert exact((start,yy),(end,yy),thin);arrow_at((a,yy),(1,0));arrow_at((b,yy),(-1,0));assert txt(box)==w
        q=8/math.sqrt(2);q2=12/math.sqrt(2)
        for tip,bend,end,box,w in [((79+q,374-q),(108,345),(131,345),(109,337,130,346),'О1'),((291-q2,326-q2),(258,294),(235,294),(236,286,257,295),'О2')]:
            assert exact(tip,bend,thin) and exact(bend,end,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(box)==w
        cols=(350,380,420,460,505,555,610);rows=[('Поз.','X,мм','Y,мм','⌀,мм','Расточка','Глубина'),('О1','7±0,1','28±0,1','8±0,1','—','—'),('О2','113±0,1','52±0,1','8±0,1','⌀12±0,1','4±0,1')]
        for i,row in enumerate(rows):
            for j,w in enumerate(row):assert txt((cols[j]+.5,510+10*i+.5,cols[j+1]-.5,519+10*i+.5))==w,('hole table cell',i,j,w)
        for tip,bend,v in [((155,175),(160,194),'3,2'),((760,152),(755,130),'1,6'),((281,539),(312,570),'1,6')]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('Ra address',tip)
        assert txt((766,20,799,29))=='Ra6,3'
        notes=('1. Координаты отверстий от левого и переднего торцов плана.','2. Р1 и Р2 по серединам своих продольных полок.','3. О1, О2 сквозные. Глубина расточки от верхнего торца.','4. Ra 1,6 — вся верхняя плоскость основания.','Ra 3,2 — цилиндрические стенки Ø8 О1 и О2.','5. Остальные поверхности — по общему Ra.','6. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT clauses'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 651.8<x<a<835 and 465<y<z<529 and abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(473+8*i))<.08,'TT above Form 1'
        # Actual complete HLR outlines; reciprocal test also rejects fabricated thick lines.
        def grid_for(ss):
            grid={}
            for l,r in ss:
                for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
                    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
            def near(q):
                i,j=math.floor(q[0]/5),math.floor(q[1]/5)
                return any(pointdist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
            return near
        near=grid_for(thick);counts=[];expected=[]
        for view,fn in zip(views(s),(F,T,A,B,C,D)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);expected.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.8))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        expected+= [((596,152),(736,152)),((600,331),(740,331))]
        modelnear=grid_for(expected)
        for a,b in thick:
            q=((a[0]+b[0])/2,(a[1]+b[1])/2);x,y=q
            if ((64.5<x<305.5 and 114.5<y<175.5) or (64.5<x<305.5 and 265.5<y<430.5) or
                (539.5<x<780.5 and 115.5<y<176.5) or (539.5<x<780.5 and 306.5<y<355.5) or
                (385.5<x<550.5 and 394.5<y<455.5) or (64.5<x<305.5 and 506.5<y<555.5)):
                assert modelnear(q),('extraneous thick contour in view/section',q)
        report={'form1_checked':True,'vector_raster_samples':counts,'full_cut_bridge_vector_raster_segments':4,'longitudinal_rib_conventional_root_lines':2,'hatch_required_probes':len(hatched),'hatch_forbidden_probes':len(blank),'dimension_lines':len(dims)+8+2,'coordinate_table_cells':18,'roughness_symbol_addresses':3,'cut_trace_addresses':8,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[65,202,305,202],[65,175,305,175]),('overall-W',[38,266,38,430],[65,266,65,430]),('base-H',[43,151,43,175],[65,151,65,175]),('far-rail',[386,475,418,475],[386,455,418,455]),('near-rail',[522,475,550,475],[522,455,550,455])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0224.step';pdf=ROOT/'SPURV-0224.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','base_h','left_bridge','right_bridge','near_rail','far_rail','r1_start','r1_rise','r1_fall','r1_end','r1_shift','r1_width','r1_height','r2_start','r2_rise','r2_fall','r2_end','r2_shift','r2_width','r2_height','missing_r1','missing_r2','hole1_d','hole1_x','hole1_y','hole2_d','hole2_x','hole2_y','cb_d','cb_depth','no_rear_bridge'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('long_hatched_A','long_hatched_C','unhatched_base_A','missing_root_A','missing_root_C','unhatched_transverse_ribs','section_only_B','section_only_D','hatch_bridge_B','hatch_bridge_D','wrong_section_label','reverse_A','wrong_length','wrong_bottom_ra','wrong_r1_end','wrong_r1_height','wrong_r2_end','wrong_r2_height','wrong_r1_width','wrong_r2_width','swap_hole_id','wrong_cb_ra','wrong_cb_depth','wrong_hole_ra','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (418,429,522,457))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_rear_bridge'))
        out=qq/'fake-rib.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_line((450*U,431*U),(495*U,455*U),width=.6*U,color=(0,0,0),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:fake_bridge_material_edge'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
