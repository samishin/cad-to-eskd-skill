"""Reopen STEP and actual PDF; fixed civilian eye screw, no functional thread proof."""
from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,E
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='7df048db23d7b9f9d5cc97ba3a81785338f79b92f592b4f8f3c21d8a09ede797'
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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,130,-12,14,-20,20)),'envelope'
    xcy=[];ycy=[];px=[];py=[];tangent_planes=[];cones=[]
    for f in s.Faces():
        b=f.BoundingBox();g=f._geomAdaptor()
        if f.geomType()=='CYLINDER':
            c=g.Cylinder();d=c.Axis().Direction();loc=c.Location()
            if abs(d.X())>.999999:xcy.append((c.Radius(),b.xmin,b.xmax,loc.Y(),loc.Z()))
            elif abs(d.Y())>.999999:ycy.append((c.Radius(),loc.X(),loc.Z(),b.ymin,b.ymax,b.xmin,b.xmax))
            else:raise AssertionError('unexpected cylinder axis')
        elif f.geomType()=='CONE':
            c=g.Cone();d=c.Axis().Direction();loc=c.Location()
            cones.append((abs(math.degrees(c.SemiAngle())),abs(d.X()),b.xmin,b.xmax,loc.Y(),loc.Z(),b.ymin,b.ymax))
        elif f.geomType()=='PLANE':
            if near(b.xmin,b.xmax):px.append((b.xmin,))
            elif near(b.ymin,b.ymax):py.append((b.ymin,))
            else:
                plane=g.Pln();n=plane.Axis().Direction();q=plane.Location()
                assert abs(n.Y())<1e-6,'eye transition plane perpendicular to XZ outline'
                z=8 if (b.zmin+b.zmax)>0 else -8
                assert abs((80-q.X())*n.X()+(z-q.Z())*n.Z())<.0004,'neck endpoint'
                dist=abs((110-q.X())*n.X()-q.Z()*n.Z())
                assert near(dist,20),'true plane tangent to R20'
                tangent_planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected surface')
    multiset(xcy,[(r,a,b,0,0) for r,a,b in [(10,1,42),(8,42,46),(10,46,59),(8.5,59,63),(10,63,72),(12,72,80)]])
    # Independent analytical tangent point from dot-product/perpendicular radius.
    vx,vz=-30,8;d2=vx*vx+vz*vz;root=math.sqrt(d2-400)
    qx=110+400*vx/d2+20*root*vz/d2;qz=400*vz/d2-20*root*vx/d2
    multiset(ycy,[(20,110,0,-8,8,qx,130),(15,110,0,8,14,95,125),(9,110,0,-8,14,101,119)])
    multiset(px,[(q,) for q in (0,42,46,59,63,72,80)]);multiset(py,[(-8,),(8,),(14,)])
    multiset(tangent_planes,[(80,qx,-8,8,8,qz),(80,qx,-8,8,-qz,-8)])
    multiset(cones,[(45,1,0,1,0,0,-10,10)])
    # Actual chamfer end rim is radius 9, perpendicular to shaft.
    circles=[]
    for e in s.Edges():
        if e.geomType()!='CIRCLE':continue
        c=e._geomAdaptor().Circle();b=e.BoundingBox()
        if near(b.xmin,0) and near(b.xmax,0):circles.append((c.Radius(),))
    multiset(circles,[(9,)])
    # Independent nominal analytical material membership. All sampling points are away from exact boundaries.
    def expected(x,y,z):
        rr=math.hypot(y,z)
        if x<0 or x>130:return False
        if x<80:
            rad=9+x if x<1 else next(r for a,b,r in [(1,42,10),(42,46,8),(46,59,10),(59,63,8.5),(63,72,10),(72,80,12)] if a<x<b)
            return rr<rad
        r=math.hypot(x-110,z)
        if r<9:return False
        h=8+(x-80)*(qz-8)/(qx-80) if x<qx else math.sqrt(max(0,400-(x-110)**2))
        return (abs(y)<8 and abs(z)<h) or (8<y<14 and r<15)
    pts=set()
    for x in (.25,.75,1.3,18.3,41.7,42.3,45.7,46.3,58.7,59.3,62.7,63.3,71.7,72.3,79.7):
        r=9+x if x<1 else next(r for a,b,r in [(1,42,10),(42,46,8),(46,59,10),(59,63,8.5),(63,72,10),(72,80,12)] if a<x<b)
        for rr in (r-.25,r+.25):
            for ang in (.15,1.3,2.7,4.4):pts.add((x,rr*math.cos(ang),rr*math.sin(ang)))
    for x in (80.3,87.7,94.7,95.3,100.7,101.3,105.4,109.7,114.2,118.7,119.3,124.7,125.3,129.7):
        h=8+(x-80)*(qz-8)/(qx-80) if x<qx else math.sqrt(max(0,400-(x-110)**2))
        for y in (-8.3,-7.7,.3,7.7,8.3,13.7,14.3):
            for z in (-h-.3,-h+.3,-3.3,3.3,h-.3,h+.3):pts.add((x,y,z))
    for p in pts:assert s.isInside(cq.Vector(*p),1e-7)==expected(*p),('material witness',p)
    v=views(s);assert len(closed_loops(v[2]['section']))==2,'true disconnected cutting loops'
    return s,{'faces':len(s.Faces()),'analytic_cylinders':len(xcy)+len(ycy),'actual_chamfer_cones':len(cones),'tangent_planes':len(tangent_planes),'material_witnesses':len(pts),'section_loops':2,'volume_mm3':s.Volume(),'thread_authority':'symbolic external envelope only, pitch/6g/hand from author requirements','manufacturing_release_allowed':False}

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
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0231',name='Винт с проушиной',material='Сталь 45 ГОСТ 1050-2013',scale='2:1',revision='01')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans']]
        def txt(x0,y0,x1,y1,t):
            hits=[q for q in spans if x0<q['origin'][0]/U<x1 and y0<q['origin'][1]/U<y1]
            assert len(hits)==1 and hits[0]['text'].strip()==t,('addressed text',t,[(x['text'],x['origin']) for x in hits])
            return hits[0]
        labels=[]
        for x,y,t in [(111.27,105.4,'42±0,2'),(128.5,92.4,'59±0,1'),(141.62,79.4,'72±0,1'),(149.54,66.4,'80±0,1'),(179.17,53.4,'110±0,1'),(201.15,40.4,'130*'),(109.4,180.04,'M20×1,5-6g'),(116,127.3,'Ra 3,2'),(164.2,176.61,'⌀16±0,1'),(178.4,176.83,'⌀20±0,1'),(198.2,176.57,'⌀17±0,1'),(223.4,361.93,'⌀24±0,1'),(216.2,175.14,'16±0,1'),(175.57,208.4,'4±0,1'),(209.57,227.4,'4±0,1'),(56.15,207.4,'1×45°'),(185,307.3,'Ra 1,6'),(293.4,176.65,'⌀18±0,1'),(345.406,230.854,'R20±0,1'),(268,217.3,'Ra 1,6'),(683.15,115.4,'⌀30±0,1'),(753.2,175.14,'16±0,1'),(776.2,152.39,'6±0,1'),(767.5,25.95,'Ra 6,3')]:
            labels.append(txt(x-3,y-3,x+3,y+3,t))
        for x,y,t in [(60.3,153,'А'),(344.3,153,'А'),(45.49,137,'В'),(592.4,82,'А–А'),(527.49,295,'В')]:labels.append(txt(x-3,y-.5,x+3,y+.5,t))
        notes=['1. * Размер для справок.','2. Боковые прямые шейки касательны к R20; центр на оси.','3. Указанный размер Ø20 с отклонением — для обоих поясков.','4. Фаска: линейное отклонение ±0,1 мм; угловое ±1°.','5. Ra 1,6 — два гладких пояска Ø20 и стенка Ø18.','6. Остальные поверхности — по общему Ra.','7. Резьба в STEP условная, полного профиля нет.','8. Учебный лист. Не для производства.']
        for i,q in enumerate(notes):labels.append(txt(651.8,472.6+i*8,653,473.4+i*8,q))
        paths=p.get_drawings()
        def pt(q):return (q.x/U,q.y/U)
        thick=[(pt(item[1]),pt(item[2])) for a in paths if a['type']=='s' and a['width']/U>=.55 for item in a['items'] if item[0]=='l']
        thin=[(pt(item[1]),pt(item[2])) for a in paths if a['type']=='s' and .14<a['width']/U<.35 for item in a['items'] if item[0]=='l']
        def hasline(a,b,seq=thin):
            return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(b,l)<.055 and math.dist(a,r)<.055) for l,r in seq)
        arrows=[]
        for a in paths:
            items=a['items']
            if a['type']!='f' or len(items)!=3 or any(q[0]!='l' for q in items):continue
            u,v,w=[pt(q[1]) for q in items];m=((v[0]+w[0])/2,(v[1]+w[1])/2)
            if near(math.dist(v,w),1.1,.07) and near(math.dist(u,m),2.7,.07):arrows.append((u,(u[0]-m[0],u[1]-m[1])))
        def arrow(x,y,dx,dy):
            assert sum(math.dist((x,y),a)<.08 and (dx*b[0]+dy*b[1])>2.5 for a,b in arrows)==1,('arrow address',x,y,dx,dy)
        for x,r,c in [(111,10,170),(165.8,8,170),(180,10,170),(199.8,8.5,170),(225,12,355),(295,9,170)]:
            assert hasline((x,c-2*r),(x,c+2*r)),('diameter line',x)
            arrow(x,c-2*r,0,-1);arrow(x,c+2*r,0,1)
        for x1,x2,y in [(75,159,107),(75,193,94),(75,219,81),(75,235,68),(75,295,55),(75,335,42),(660,720,117)]:
            assert hasline((x1,y),(x2,y)),('linear dimension',x1,x2,y)
            arrow(x1,y,-1,0);arrow(x2,y,1,0)
        for x,y1,y2 in [(218,154,186),(755,154,186),(778,142,154)]:
            assert hasline((x,y1),(x,y2)),('thickness line',x);arrow(x,y1,0,-1);arrow(x,y2,0,1)
        for a,b,y in [(159,167,210),(193,201,229)]:
            assert hasline((a-5,y),(b+25,y));arrow(a,y,1,0);arrow(b,y,-1,0)
        assert hasline((75,188),(75,211)) and hasline((77,190),(77,211)) and hasline((49,209),(83,209)),'chamfer dimension addresses'
        arrow(75,209,1,0);arrow(77,209,-1,0)
        for x in (63,347):arrow(x,170,0,1)
        arrow(58,142,1,0)
        assert hasline((315,170+20*math.sqrt(3)),(331,170+36*math.sqrt(3))),'radius leader address'
        assert hasline((111,150),(111,130)) and hasline((108.5,126),(111,130)) and hasline((111,130),(115.5,122.2)) and hasline((115.5,122.2),(135,122.2)),'Ra on thread dimension continuation'
        assert hasline((179,335),(180,310)),'plain-land roughness'
        assert hasline((295-18/math.sqrt(2),170+18/math.sqrt(2)),(263,220)),'bore roughness'
        # Actual conditional external threads at every longitudinal representation.
        for fn in (F,T,A):
            for sign in (-1,1):
                assert hasline(fn((.4,sign*9.4)),fn((42,sign*9.4))),'thread gap/chamfer intersection/extent'
        # Actual thick boundary from the major contour through the symbolic
        # minor-line endpoint on all three longitudinal representations.
        thicknear=grid_for(thick)
        for fn in (F,T,A):
            for sign in (-1,1):
                for r in (9.4,9.7,9.95):
                    assert thicknear(fn((42,sign*r))),'full external thread boundary'
        assert hasline((756.25,24),(760,30)) and hasline((760,30),(766.75,18.3)) and hasline((766.75,18.3),(796,18.3)),'general Ra symbol'
        assert hasline((814.5,22),(817,26)) and hasline((817,26),(821.5,18.2)),'general Ra bracket symbol'
        cx,cy=E((0,0))
        cands=[dr for dr in paths if dr['type']=='s' and any(x[0]=='c' for x in dr['items']) and abs(dr['width']/U-.22)<.003]
        assert len(cands)==1 and len(cands[0]['items'])==3,'actual 3/4 end arc'
        pts=[]
        for item in cands[0]['items']:
            assert item[0]=='c'
            a,b,c,e=[pt(q) for q in item[1:]]
            for j in range(17):
                t=j/16;m=1-t;pts.append(tuple(m**3*a[k]+3*m*m*t*b[k]+3*m*t*t*c[k]+t**3*e[k] for k in (0,1)))
        assert max(abs(math.hypot(x-cx,y-cy)-18.8) for x,y in pts)<.015,'physical minor arc radius / gap'
        arr=[]
        for x,y in pts:
            v=math.atan2(cy-y,x-cx)
            if arr:
                while v<arr[-1]-1e-5:v+=2*math.pi
            arr.append(v)
        assert near(math.degrees(arr[0]),30,.03) and near(math.degrees(arr[-1]-arr[0]),270,.03),'arc extent/gap'
        assert not any(abs(math.dist(a,(cx,cy))-18)<.02 and abs(math.dist(b,(cx,cy))-18)<.02 for a,b in thick),'chamfer rim wrongly drawn'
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
        assert sum(ink(*q) for q in pts)/len(pts)>.98,'end arc occluded'
        vv=views(s) if view_data is None else view_data;near_=grid_for(thick);expected=[];counts=[]
        for i,(v,fn) in enumerate(zip(vv,(F,T,A,E))):
            h=v.get('full',v);rows=h['sharp']+h['silhouette'];qpts=[]
            for row in rows:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);expected.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.8))
                    qpts.extend((a[0]+(b[0]-a[0])*(j+.5)/n,a[1]+(b[1]-a[1])*(j+.5)/n) for j in range(n))
            assert all(near_(q) for q in qpts),'missing/moved HLR contour'
            assert sum(ink(*q) for q in qpts)/len(qpts)>.98,'occluded HLR contour';counts.append(len(qpts))
        modelnear=grid_for(expected)
        for a,b in thick:
            q=((a[0]+b[0])/2,(a[1]+b[1])/2);x,y=q
            if (74.5<x<335.5 and 129.5<y<210.5 or 74.5<x<335.5 and 326.5<y<387.5 or
                469.5<x<730.5 and 141.5<y<194.5 or 501.5<x<554.5 and 314.5<y<395.5):
                assert modelnear(q),('extraneous thick contour',q)
        # Raster hatch reaches the real major diameter, through the graphical minor-to-major band.
        band=[(521.4,150.6),(522.6,189.4)]
        assert all(ink(x,y,.18) for x,y in band),'hatching must reach major diameter, not symbolic root'
        hatched=[A(q) for q in [(8,4),(25,-4),(44,4),(52,-4),(61,4),(68,-4),(76,8),(87,-4),(98,10),(98,-4),(122,10),(125,-4)]]
        blank=[A(q) for q in [(105,5),(110,5),(115,5),(105,-5),(110,-5),(115,-5)]]
        for x,y in hatched:assert ratio(x,y,2.2)>.015,('missing hatch',x,y)
        for x,y in blank:assert ratio(x,y,1.1)<.06,('ink in through-hole',x,y)
        if physical_spacing:
            pairs=[('overall-to-hole',[75,42,335,42],[75,55,295,55]),('hole-to-neck',[75,55,295,55],[75,68,235,68]),('neck-to-shoulder',[75,68,235,68],[75,81,219,81]),('shoulder-to-groove',[75,81,219,81],[75,94,193,94]),('groove-to-thread',[75,94,193,94],[75,107,159,107])]
            q=spacing_inspect(p,[{'id':i,'against':'dimension','dimension':a,'reference':b} for i,a,b in pairs]);assert all(r['state']=='selected_pair_ok' for r in q),q
        else:q=[]
        return {'form1_checked':True,'vector_raster_samples':counts,'addressed_dimensions':20,'external_thread_3_views':True,'thread_end_arc_deg':270,'thread_paper_gap_mm':1.2,'true_chamfer_dimension':True,'thread_Ra_continuation':True,'physical_thread_boundary_witnesses':18,'hatch_to_major_witnesses':2,'hatch_required_probes':len(hatched),'hatch_forbidden_probes':len(blank),'paper_spacing':q,'manufacturing_release_allowed':False}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def step_negative(task):
    label,out=task;model(out,label);return reject(lambda:check_model(out),'STEP:'+label)
def main():
    step=ROOT/'SPURV-0231.step';pdf=ROOT/'SPURV-0231.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing
        labels=('thread_major','chamfer','thread_end','relief_w','groove_x','groove_w','shoulder_x','neck_x','plain_d','relief_d','groove_d','shoulder_d','neck_width','plate_thickness','eye_x','eye_radius','not_tangent','boss_d','boss_h','boss_opposite','boss_missing','hole_x','hole_z','hole_d')
        tasks=[(label,qq/(label+'.step')) for label in labels]
        with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
            for result in pool.map(step_negative,tasks):neg.append(result);print(result['case'],file=sys.stderr,flush=True)
        vv=views(s)
        for label in ('A_unhatched','wrong_thread_gap','wrong_thread_extent','missing_thread_line','missing_end_arc','wrong_arc_extent','wrong_arc_gap','raw_end_chamfer','wrong_thread_length','wrong_overall','wrong_pitch','wrong_field','wrong_thread_hand','detached_thread_ra','wrong_thread_ra','wrong_relief_d','wrong_groove_d','wrong_groove_width','wrong_chamfer_arrow','wrong_chamfer','wrong_land_ra','wrong_bore','wrong_radius','wrong_bore_ra','wrong_cut_direction','wrong_A_label','wrong_boss_d','wrong_plate','wrong_boss_h','wrong_scope','missing_general','missing_bracket'):
            out=qq/(label+'.pdf');render(step,out,label,view_data=vv);neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:'+label));print('PDF:'+label,file=sys.stderr,flush=True)
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*(v*U for v in (260,130,335,210))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:masked_eye'))
        out=qq/'mask_arc.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*(v*U for v in (541,339,546,344))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:masked_end_arc'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
