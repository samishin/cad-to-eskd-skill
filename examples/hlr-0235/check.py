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
REQHASH='e847a1061a4f59d3ebf7b6f232ebb954abd580301dfc81df709f374ca7b46e7a'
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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,160,-24,24,-24,24)),'envelope'
    xcy=[];cone=[];px=[];pz=[]
    for f in s.Faces():
        b=f.BoundingBox();g=f._geomAdaptor()
        if f.geomType()=='CYLINDER':
            c=g.Cylinder();d=c.Axis().Direction();loc=c.Location()
            assert abs(d.X())>.999999,'cylinder axis'
            xcy.append((c.Radius(),b.xmin,b.xmax,loc.Y(),loc.Z()))
        elif f.geomType()=='CONE':
            c=g.Cone();d=c.Axis().Direction();loc=c.Location()
            assert abs(d.X())>.999999 and near(loc.Y(),0) and near(loc.Z(),0),'cone axis'
            cone.append((b.xmin,b.xmax,b.ymax,abs(math.tan(c.SemiAngle()))))
        elif f.geomType()=='PLANE':
            if near(b.xmin,b.xmax):px.append((b.xmin,))
            elif near(b.zmin,b.zmax):pz.append((b.zmin,b.xmin,b.xmax))
            else:raise AssertionError('unexpected plane axis')
        else:raise AssertionError('unexpected surface')
    bands=[(0,28,22),(28,34,19),(34,39,16),(39,52,19),(52,88,24),(88,101,19),(101,107,15),(107,132,19),(132,160,21)]
    multiset(xcy,[(r,a,b,0,0) for a,b,r in bands]+[(6,40,70,0,0),(9,70,76,0,0),(6,76,112,0,0)])
    multiset(cone,[(0,40,16,.25),(112,160,14,1/6)])
    multiset(px,[(q,) for q in (0,28,34,39,52,58,70,76,84,88,101,107,132,160)]);multiset(pz,[(20,58,84)])
    def inner(x):return 16-x/4 if x<40 else 14-(160-x)/6 if x>112 else 9 if 70<x<76 else 6
    def expected(x,y,z):
        rr=math.hypot(y,z)
        if not 0<x<160:return False
        r=next(r for a,b,r in bands if a<x<b)
        return inner(x)<rr<r and not (58<x<84 and z>20)
    pts=set()
    for x in (0.3,5,15,27.7,28.3,33.7,34.3,38.7,39.3,39.7,40.3,51.7,52.3,57.7,58.3,64,69.7,70.3,73,75.7,76.3,83.7,84.3,87.7,88.3,100.7,101.3,106.7,107.3,111.7,112.3,120,131.7,132.3,145,159.7):
        r=next(r for a,b,r in bands if a<x<b)
        for rr in (inner(x)-.3,inner(x)+.3,r-.3,r+.3):
            for ang in (.11,1.52,3.04,4.62):pts.add((x,rr*math.cos(ang),rr*math.sin(ang)))
        for y in (0,5,12,14):
            for z in (19.7,20.3,-19.7,-20.3):pts.add((x,y,z))
    for p in pts:
        x,y,z=p;rr=math.hypot(y,z)
        if min(abs(rr-r) for r in [inner(x)]+[v[2] for v in bands])<1e-5:continue
        assert s.isInside(cq.Vector(*p),1e-7)==expected(*p),('material witness',p)
    v=views(s);assert len(closed_loops(v[2]['section']))==2 and len(closed_loops(v[3]['section']))==2,'true section loops'
    return s,{'faces':len(s.Faces()),'analytic_cylinders':len(xcy),'analytic_cones':len(cone),'cone_tapers':[.5,1/3],'material_witnesses':len(pts),'section_loops':[2,2],'volume_mm3':s.Volume(),'manufacturing_release_allowed':False}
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
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0235',name='Шпиндель конусный',material='Сталь 45 ГОСТ 1050-2013',scale='2:1',revision='01')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans']]
        def txt(x0,y0,x1,y1,t):
            hits=[q for q in spans if x0<q['origin'][0]/U<x1 and y0<q['origin'][1]/U<y1]
            assert len(hits)==1 and hits[0]['text'].strip()==t,('addressed text',t,[(x['text'],x['origin']) for x in hits])
            return hits[0]
        labels=[]
        expected=[
          (91.4,157.03,'⌀44±0,1'),(127.4,156.96,'⌀38±0,1'),(138.5,156.85,'⌀32±0,1'),(175.4,157.03,'⌀48±0,1'),(271.4,156.86,'⌀30±0,1'),(351.4,156.93,'⌀42±0,1'),
          (87.54,85.4,'28±0,1'),(111.58,72.4,'52±0,1'),(147.43,59.4,'88±0,1'),(190.87,46.4,'132±0,1'),(218.56,33.4,'160±0,2'),
          (117.47,468.4,'58±0,1'),(201.59,451.4,'26±0,1'),(93.51,283.4,'34±0,1'),(160.17,270.4,'101±0,1'),(152.61,426.4,'5±0,1'),(288.61,426.4,'6±0,1'),
          (620.4,49,'А–А'),(449.2,136.85,'⌀32±0,1'),(804.2,136.93,'⌀28±0,1'),(566.4,136.55,'⌀12±0,1'),(502.54,207.4,'40±0,1'),(734.44,207.4,'48±0,1'),(532.62,250.4,'70±0,1'),(631.61,231.4,'6±0,1'),
          (523.22,60.5,'1:2*'),(748.19,60.5,'1:3*'),(526,188.3,'Ra 1,6'),(719,188.3,'Ra 3,2'),
          (49.3,372,'А'),(395.3,372,'А'),(223.54,98,'Б'),(223.54,208,'Б'),(522.89,286,'Б–Б'),(528.4,351.65,'⌀18±0,1'),(596.2,330.36,'20±0,1'),(767.5,25.95,'Ra 6,3')]
        for x,y,t in expected:labels.append(txt(x-.3,y-.3,x+.3,y+.3,t))
        notes=['1. X — от левого торца, Z — от оси шпинделя.','2. Размер Ø38 относится ко всем четырём пояскам Ø38.','3. Ø12 — осевой канал и малые основания обоих конусов.','4. Ra 1,6 — левый внутренний конус.','Ra 3,2 — правый внутренний конус.','5. Остальные поверхности — по общему Ra.','6. * Размеры для справок.','7. Учебный лист. Не для производства.']
        for i,q in enumerate(notes):labels.append(txt(439.8,446.6+i*8,440.2,447.4+i*8,q))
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
        for x,r,c in [(93,22,150),(129,19,150),(141,16,150),(177,24,150),(273,15,150),(353,21,150),(568,6,130),(530,9,345)]:
            assert hasline((x,c-2*r),(x,c+2*r)),('diameter line',x)
            arrow(x,c-2*r,0,-1);arrow(x,c+2*r,0,1)
        for x,a,b in [(451,98,162),(806,102,158),(598,305,345)]:
            assert hasline((x,a),(x,b)),('vertical dimension',x)
            arrow(x,a,0,-1);arrow(x,b,0,1)
        for x1,x2,y in [(65,121,87),(65,169,74),(65,241,61),(65,329,48),(65,385,35),(65,181,470),(181,233,453),(65,133,285),(65,267,272),(468,548,209),(692,788,209),(468,608,252)]:
            assert hasline((x1,y),(x2,y)),('linear dimension',x1,x2,y)
            arrow(x1,y,-1,0);arrow(x2,y,1,0)
        for x,w,y in [(133,10,428),(267,12,428),(608,12,233)]:
            assert hasline((x-5,y),(x+w+(26 if x!=608 else 26),y))
            arrow(x,y,1,0);arrow(x+w,y,-1,0)
        for x in (52,398):arrow(x,355,0,-1)
        for y in (95,205):arrow(211,y,-1,0)
        assert hasline((521,191),A((24,-10))) and hasline((714,191),A((136,-10))),'roughness addresses'
        assert hasline((525.5,183.2),(545,183.2)) and 548-545>=3,'left Ra shelf clear of X40 extension'
        assert hasline((500,62),A((13,12.75))) and hasline((723,62),A((149,12.1666666667))),'cone callout addresses'
        for a,b in [((501,56),(509,58)),((509,58),(501,60)),((501,60),(501,56)),((732,56),(724,58)),((724,58),(732,60)),((732,60),(732,56))]:
            assert hasline(a,b),('reference cone symbol direction',a,b)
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
            if (64.5<x<385.5 and 101.5<y<198.5 or 64.5<x<385.5 and 306.5<y<403.5 or
                467.5<x<788.5 and 81.5<y<178.5 or 481.5<x<578.5 and 304.5<y<393.5):
                assert modelnear(q),('extraneous thick contour',q)
        hatched=[A(q) for q in [(5,19),(24,17),(45,13),(55,18),(64,14),(73,16),(82,14),(94,14),(105,12),(130,14),(151,18),(5,-19),(35,-14),(73,-16),(100,-13),(145,-17)]]
        hatched += [B(q) for q in [(-15,0),(0,15),(0,-15),(15,-8),(-12,10),(-12,-10),(13,12)]]
        blank=[A(q) for q in [(9,7),(20,6),(35,4),(73,4),(104,3),(130,6),(151,8)]]+[B(q) for q in [(-3,3),(3,-3),(4,4)]]
        for x,y in hatched:assert ratio(x,y,2.2)>.015,('missing hatch',x,y)
        for x,y in blank:assert ratio(x,y,1.1)<.07,('ink in void',x,y)
        if physical_spacing:
            pairs=[('overall-to-132',[65,35,385,35],[65,48,329,48]),('132-to-88',[65,48,329,48],[65,61,241,61]),('88-to-52',[65,61,241,61],[65,74,169,74]),('52-to-28',[65,74,169,74],[65,87,121,87]),('outer-groove-starts',[65,272,267,272],[65,285,133,285])]
            q=spacing_inspect(p,[{'id':i,'against':'dimension','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(r['state']=='selected_pair_ok' for r in q),q
        else:q=[]
        return {'form1_checked':True,'vector_raster_samples':counts,'addressed_dimensions':24,'hatch_required_probes':len(hatched),'hatch_forbidden_probes':len(blank),'addressed_roughness':2,'cut_trace_addresses':4,'paper_spacing':q,'manufacturing_release_allowed':False}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def step_negative(task):
    label,out=task
    model(out,label)
    return reject(lambda:check_model(out),'STEP:'+label)
def main():
    step=ROOT/'SPURV-0235.step';pdf=ROOT/'SPURV-0235.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing
        labels=('length','x28','x52','x88','x132','d44','d48','d42','d38_l','d38_r','g1_x','g1_width','g1_d','g2_x','g2_width','g2_d','g3_x','g3_width','g3_d','g3_omitted','bore_d','left_length','left_d','right_length','right_d','swapped_cones','flat_x','flat_width','flat_z','flat_mirrored')
        tasks=[(label,qq/(label+'.step')) for label in labels]
        with ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context("spawn")) as pool:
            for result in pool.map(step_negative,tasks):
                neg.append(result);print(result["case"],file=sys.stderr,flush=True)
        vv=views(s)
        for label in ('A_section_only','A_unhatched','B_full_cut','B_unhatched','wrong_outer_d','wrong_length','wrong_flat_x','wrong_flat_l','wrong_g1_x','wrong_g2_x','wrong_g_width','wrong_A_label','wrong_left_d','wrong_right_d','wrong_bore','wrong_left_l','wrong_right_l','wrong_g3_x','wrong_g3_w','wrong_left_ratio','wrong_right_ratio','reverse_left_taper','reverse_right_taper','wrong_left_ra','wrong_right_ra','reverse_A','wrong_g3_d','wrong_flat_h','wrong_scope','missing_general','old_glyph_diameter','old_glyph_ra'):
            out=qq/(label+'.pdf');render(step,out,label,view_data=vv);neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:'+label));print('PDF:'+label,file=sys.stderr,flush=True)
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (620,85,655,148))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,False,view_data=vv),'PDF:masked_cut'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
