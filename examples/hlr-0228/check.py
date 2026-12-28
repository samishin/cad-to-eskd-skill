"""Reopen STEP and verify physical BRep/HLR/PDF witnesses for a fixed educational sheet."""
from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='6fea8873a711c38827bc4e863b55bb51f2b4c47c5c8bbb431d57c12f25147e1b'
def near(a,b,t=.0004):return abs(a-b)<t
def eq(a,b,t=.0004):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def multiset(actual,expected,t=.0004):
    a=list(actual)
    for row in expected:
        i=next((i for i,q in enumerate(a) if eq(q,row,t)),None)
        assert i is not None,('missing expected face',row)
        a.pop(i)
    assert not a,('unexpected faces',a)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,150,-24,24,-24,24)),'envelope'
    xcy=[];zcy=[];ycy=[];px=[];pz=[]
    for f in s.Faces():
        b=f.BoundingBox();g=f._geomAdaptor()
        if f.geomType()=='CYLINDER':
            c=g.Cylinder();d=c.Axis().Direction();loc=c.Location()
            if abs(d.X())>.999999:
                xcy.append((c.Radius(),b.xmin,b.xmax,loc.Y(),loc.Z()))
            elif abs(d.Z())>.999999:
                zcy.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
            elif abs(d.Y())>.999999:
                ycy.append((c.Radius(),loc.X(),loc.Z(),b.ymin,b.ymax))
            else:raise AssertionError('unexpected cylinder axis')
        elif f.geomType()=='PLANE':
            if near(b.xmin,b.xmax):px.append((b.xmin,))
            elif near(b.zmin,b.zmax):pz.append((b.zmin,))
            else:raise AssertionError('unexpected plane axis')
        else:raise AssertionError('unexpected surface')
    multiset(xcy,[(r,a,b,0,0) for r,a,b in [(18,0,28),(24,28,48),(20,48,64),(17,64,70),(20,70,99),(18,99,124),(14,124,150),(10,0,12),(6,12,138),(8,138,150)]])
    multiset(zcy,[(6,84,0,15,20),(4,84,0,math.sqrt(20),15)])
    multiset(ycy,[(3,111,3,0,18)])
    multiset(px,[(q,) for q in (0,12,28,48,64,70,99,124,138,150)]);multiset(pz,[(15,)])
    # Independent analytical occupancy oracle; samples avoid exact boundaries.
    def expected(x,y,z):
        rr=math.hypot(y,z)
        if not 0<x<150:return False
        r=next(r for a,b,r in [(0,28,18),(28,48,24),(48,64,20),(64,70,17),(70,99,20),(99,124,18),(124,150,14)] if a<x<b)
        if rr>r:return False
        if rr < (10 if x<12 else 8 if x>138 else 6):return False
        if z>0 and (x-84)**2+y*y<(6 if z>15 else 4)**2:return False
        if y>0 and (x-111)**2+(z-3)**2<9:return False
        return True
    pts=set()
    for x in (2,11.7,12.3,27.7,28.3,47.7,48.3,63.7,64.3,69.7,70.3,77.7,78.3,79.7,80.3,83.8,87.7,88.3,89.7,90.3,98.7,99.3,107.7,108.3,110.8,113.7,114.3,123.7,124.3,137.7,138.3,149.7):
        outer=next(r for a,b,r in [(0,28,18),(28,48,24),(48,64,20),(64,70,17),(70,99,20),(99,124,18),(124,150,14)] if a<x<b)
        inner=10 if x<12 else 8 if x>138 else 6
        for rr in (inner-.3,inner+.3,outer-.3,outer+.3):
            for ang in (.11,1.52,3.04,4.62):pts.add((x,rr*math.cos(ang),rr*math.sin(ang)))
    # Close-boundary port probes and interior connectivity witnesses.
    for x in (80.2,83.8,87.8,108.2,110.8,113.8):
        for y in (.2,2.7,3.3,5.7,6.3,7.3,13.1,17.6):
            for z in (.2,2.7,3.3,5.7,6.3,7.3,14.7,15.3,19.6):pts.add((x,y,z))
    for p in pts:
        x,y,z=p
        # skip points exactly on mathematical surfaces
        rr=math.hypot(y,z)
        if min(abs(rr-r) for r in (6,8,10,14,17,18,20,24))<1e-5:continue
        if min(abs((x-84)**2+y*y-r*r) for r in (4,6))<1e-4 or abs((x-111)**2+(z-3)**2-9)<1e-4:continue
        assert s.isInside(cq.Vector(*p),1e-7)==expected(*p),('material witness',p)
    v=views(s);assert len(closed_loops(v[2]['section']))==3 and len(closed_loops(v[3]['section']))==1,'true section loops'
    return s,{'faces':len(s.Faces()),'analytic_cylinders':len(xcy)+len(ycy)+len(zcy),'material_witnesses':len(pts),'section_loops':[3,1],'volume_mm3':s.Volume(),'manufacturing_release_allowed':False}

def pointdist(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];m=dx*dx+dy*dy
    t=0 if m==0 else max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/m))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def grid_for(ss):
    grid={}
    for l,r in ss:
        for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
            for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
    def near_(q):
        i,j=math.floor(q[0]/5),math.floor(q[1]/5)
        return any(pointdist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near_
def check_pdf(path,s,geometry,physical_spacing=True,*,view_data=None):
    with fitz.open(path) as d:
        assert len(d)==1 and eq((d[0].rect.width/U,d[0].rect.height/U),(841,594),.035),'one A1'
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0228',name='Шпиндель измерительный',material='Сталь 45 ГОСТ 1050-2013',scale='2:1',revision='01')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans']]
        def txt(x0,y0,x1,y1,t):
            hits=[q for q in spans if x0<q['origin'][0]/U<x1 and y0<q['origin'][1]/U<y1]
            assert len(hits)==1 and hits[0]['text'].strip()==t,('addressed text',t,[(x['text'],x['origin']) for x in hits])
            return hits[0]
        labels=[]
        for x,t in [(93,'⌀36±0,1'),(141,'⌀48±0,1'),(175,'⌀40±0,1'),(199,'⌀34±0,1'),(301,'⌀36±0,1'),(343,'⌀28±0,1')]:
            labels.append(txt(x-2,x*0+153,x-1,160,t))
        for x,t in [(480,'⌀20±0,1'),(576,'⌀12±0,1'),(756,'⌀16±0,1')]:
            labels.append(txt(x-2,133,x-1,140,t))
        for x,y,t in [(93,85.4,'28±0,1'),(113,72.4,'48±0,1'),(164,59.4,'99±0,1'),(189,46.4,'124±0,1'),(215,33.4,'150±0,2'),(129,233.4,'64±0,1'),(218,216.4,'6±0,1'),(480,203.4,'12±0,1'),(756,203.4,'12±0,1')]:
            labels.append(txt(x-20,y-.3,x+1,y+.3,t))
        labels += [txt(600,48,630,50,'А–А'),txt(515,285,541,287,'Б–Б'),txt(260,418,290,419,'О1'),txt(597,319,619,320,'О2'),txt(650,67,677,68,'О1'),txt(575-.2,221,590,222,'Ra 0,8'),txt(188,89,204,90,'Ra 1,6'),txt(766,25,790,27,'Ra 6,3')]
        cols=(430,461,505,547,595,650,702,754,812)
        rows=[('Поз.','X, мм','Смещение','⌀, мм','Расточка','Дно','Вход','Выход'),('О1','84±0,1','Y=0','8±0,1','⌀12±0,1','Z=15±0,1','+Z','Осевое'),('О2','111±0,1','Z=3±0,1','6±0,1','—','—','+Y','Осевое')]
        for i,row in enumerate(rows):
            for j,q in enumerate(row):labels.append(txt(cols[j],415.5+10*i,cols[j+1],416.5+10*i,q))
        notes=['1. X — от левого торца, Y и Z — от оси шпинделя.','На плане +Y вверх, на главном виде +Z вверх.','2. Дно расточки О1 — плоскость Z из таблицы.','3. О1 и О2 сообщаются с осевым каналом.','4. Ra 1,6 — оба цилиндрических пояска Ø40.','Ra 0,8 — стенка осевого канала Ø12.','5. Остальные поверхности — по общему Ra.','6. Учебный лист. Не для производства.']
        for i,q in enumerate(notes):labels.append(txt(651.8,472.6+i*8,653,473.4+i*8,q))
        paths=p.get_drawings()
        def pt(q):return (q.x/U,q.y/U)
        thick=[(pt(item[1]),pt(item[2])) for a in paths if a['type']=='s' and a['width']/U>=.55 for item in a['items'] if item[0]=='l']
        thin=[(pt(item[1]),pt(item[2])) for a in paths if a['type']=='s' and .14<a['width']/U<.35 for item in a['items'] if item[0]=='l']
        def hasline(a,b,seq=thin):
            return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(b,l)<.055 and math.dist(a,r)<.055) for l,r in seq)
        # Actual arrowheads and direction, not a count alone.
        arrows=[]
        for a in paths:
            items=a['items']
            if a['type']!='f' or len(items)!=3 or any(q[0]!='l' for q in items):continue
            u,v,w=[pt(q[1]) for q in items];m=((v[0]+w[0])/2,(v[1]+w[1])/2)
            if near(math.dist(v,w),1.1,.07) and near(math.dist(u,m),2.7,.07):arrows.append((u,(u[0]-m[0],u[1]-m[1])))
        def arrow(x,y,dx,dy):
            assert sum(math.dist((x,y),a)<.08 and (dx*b[0]+dy*b[1])>2.5 for a,b in arrows)==1,('arrow address',x,y,dx,dy)
        for x,r,c in [(93,18,150),(141,24,150),(175,20,150),(199,17,150),(301,18,150),(343,14,150),(480,10,130),(576,6,130),(756,8,130)]:
            assert hasline((x,c-2*r),(x,c+2*r)),('diameter line',x)
            arrow(x,c-2*r,0,-1);arrow(x,c+2*r,0,1)
        for x1,x2,y in [(65,121,87),(65,161,74),(65,263,61),(65,313,48),(65,365,35),(65,193,235),(468,492,205),(744,768,205)]:
            assert hasline((x1,y),(x2,y)),('linear dimension',x1,x2,y)
            arrow(x1,y,-1,0);arrow(x2,y,1,0)
        assert hasline((188,218),(226,218));arrow(193,218,1,0);arrow(205,218,-1,0)
        for x in (52,378):arrow(x,355,0,-1)
        for y in (96,204):arrow(287,y,-1,0)
        assert hasline((184,92),(171,110)) and hasline((570,224),(578,142)),'roughness addresses'
        assert hasline((628,100),(644,69)) and hasline((555,333),(590,321)),'port address'
        assert any(abs(a[1]-339)<.04 and abs(b[1]-339)<.04 and max(a[0],b[0])>560 for a,b in thin),'eccentric port axis'
        pix=p.get_pixmap(matrix=fitz.Matrix(2.5,2.5),colorspace=fitz.csGRAY,alpha=False);buf=memoryview(pix.samples);scale=2.5*U
        def ink(x,y,r=.29):
            a=max(0,round((x-r)*scale));b=min(pix.width,round((x+r)*scale)+1);c=max(0,round((y-r)*scale));e=min(pix.height,round((y+r)*scale)+1)
            return any(min(buf[j*pix.width+a:j*pix.width+b],default=255)<120 for j in range(c,e))
        def ratio(x,y,r):
            a=max(0,round((x-r)*scale));b=min(pix.width,round((x+r)*scale)+1);c=max(0,round((y-r)*scale));e=min(pix.height,round((y+r)*scale)+1)
            return sum(sum(q<120 for q in buf[j*pix.width+a:j*pix.width+b]) for j in range(c,e))/((b-a)*(e-c))
        for q in labels:
            x,y,a,b=[v/U for v in q['bbox']]
            assert ratio((x+a)/2,(y+b)/2,min((a-x)/2,(b-y)/2,.9))>.005 or any(ink(x+(a-x)*i/10,y+(b-y)*j/8,.35) for i in range(1,10) for j in range(1,8)),('masked label',q['text'])
        # Reciprocal thick contours + raster visibility in each actual view.
        vv=views(s) if view_data is None else view_data;near_=grid_for(thick);expected=[];counts=[]
        for i,(v,fn) in enumerate(zip(vv,(F,T,A,B))):
            rows=v['section'] if i==3 else v.get('full',v)['sharp']+v.get('full',v)['silhouette']
            pts=[]
            for row in rows:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);expected.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.8))
                    pts.extend((a[0]+(b[0]-a[0])*(j+.5)/n,a[1]+(b[1]-a[1])*(j+.5)/n) for j in range(n))
            assert all(near_(q) for q in pts),'missing/moved HLR or section contour'
            assert sum(ink(*q) for q in pts)/len(pts)>.98,'occluded HLR/section contour'
            counts.append(len(pts))
        modelnear=grid_for(expected)
        for a,b in thick:
            q=((a[0]+b[0])/2,(a[1]+b[1])/2);x,y=q
            if (64.5<x<365.5 and 101.5<y<198.5 or 64.5<x<365.5 and 306.5<y<403.5 or
                467.5<x<768.5 and 81.5<y<178.5 or 493.5<x<566.5 and 308.5<y<381.5):
                assert modelnear(q),('extraneous thick contour',q)
        # Hatch/void physical probes in A-A and B-B, away from contours/labels.
        hatched=[A(q) for q in [(5,14),(20,14),(35,18),(53,15),(67,12),(77,13),(94,14),(105,12),(130,11),(145,11),(4,-14),(35,-17),(70,-12),(100,-13),(145,-11)]]
        hatched += [B(q) for q in [(-12,0),(0,13),(0,-13),(11,-8),(-8,8),(-8,-8),(9,9)]]
        blank=[A(q) for q in [(9,3),(20,3),(35,3),(70,3),(84,10),(84,17),(116,3),(145,3)]]+[B(q) for q in [(-2,2),(3,-2),(10,1.5),(14,4.5)]]
        for x,y in hatched:assert ratio(x,y,2.2)>.015,('missing hatch',x,y)
        for x,y in blank:assert ratio(x,y,1.1)<.07,('ink in void',x,y)
        if physical_spacing:
            pairs=[('overall-to-124',[65,35,365,35],[65,48,313,48],'dimension'),('124-to-99',[65,48,313,48],[65,61,263,61],'dimension'),('99-to-48',[65,61,263,61],[65,74,161,74],'dimension'),('48-to-28',[65,74,161,74],[65,87,121,87],'dimension'),('groove-width-to-start',[188,218,226,218],[65,235,193,235],'dimension')]
            q=spacing_inspect(p,[{'id':i,'against':k,'dimension':a,'reference':b} for i,a,b,k in pairs])
            assert all(r['state']=='selected_pair_ok' for r in q),q
        else:q=[]
        return {'form1_checked':True,'vector_raster_samples':counts,'addressed_dimensions':18,'coordinate_table_cells':24,'hatch_required_probes':len(hatched),'hatch_forbidden_probes':len(blank),'addressed_roughness':2,'cut_trace_addresses':4,'paper_spacing':q,'manufacturing_release_allowed':False}

def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def step_negative(task):
    label,out=task
    model(out,label)
    return reject(lambda:check_model(out),'STEP:'+label)
def main():
    step=ROOT/'SPURV-0228.step';pdf=ROOT/'SPURV-0228.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing
        labels=('length','x28','x48','x99','x124','d36_left','d48','d40','d36_right','d28','groove_x','groove_width','groove_d','bore_d','left_bore_d','left_depth','right_bore_d','right_depth','port1_x','port1_d','port1_cb_d','port1_floor','port1_disconnected','port2_x','port2_d','port2_z','port2_disconnected')
        tasks=[(label,qq/(label+'.step')) for label in labels]
        with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context("spawn")) as pool:
            for result in pool.map(step_negative,tasks):
                neg.append(result);print(result["case"],file=sys.stderr,flush=True)
        vv=views(s)
        for label in ('A_section_only','A_unhatched','B_full_cut','B_unhatched','wrong_outer_d','wrong_length','wrong_groove_x','wrong_groove_w','wrong_A_label','wrong_axial_bore','wrong_left_depth','wrong_bore_ra','wrong_outer_ra','reverse_A','swap_port','wrong_port_axis','wrong_p1_x','wrong_p1_floor','wrong_p2_z','wrong_ra_scope','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label,view_data=vv);neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:'+label));print('PDF:'+label,file=sys.stderr,flush=True)
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (615,87,655,147))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:masked_port'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
