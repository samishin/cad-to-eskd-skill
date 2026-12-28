"""Analytic STEP and physical paper-mode PDF witnesses; no manufacturing authority."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,views,model,closed_loops
from drawing import render,F,T,A,B,C,polar
from sheet_style import U
from paper_form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_dimension_spacing import inspect as spacing_inspect
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def approx(a,b,t=.0004):return abs(a-b)<t
_VIEW_CACHE=None
def cached_views(s):
    global _VIEW_CACHE
    if _VIEW_CACHE is None or _VIEW_CACHE[0] is not s:_VIEW_CACHE=(s,views(s))
    return _VIEW_CACHE[1]
LANDS=[(26,49,-25,30,8),(30,55,65,118,14),(24,46,192,246,20)]
REQHASH='6171250db1d82060ddb8c3620c0b485195d5418b88c9280c4991066253fa5dc8'
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    vol=math.pi*(60**2-20**2)*12+sum((ro**2-ri**2)*math.radians(b-a)*h/2 for ri,ro,a,b,h in LANDS)-math.pi*(3**2*9+4**2*11)
    assert approx(s.Volume(),vol),'analytic volume'
    bb=s.BoundingBox();assert all(approx(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-60,60,-60,60,0,32))),'extents'
    cylinders=[]
    for f in s.Faces():
        if f.geomType()!='CYLINDER':continue
        c=f._geomAdaptor().Cylinder();p=c.Axis().Location();a=c.Axis().Direction();b=f.BoundingBox()
        assert approx(abs(a.Z()),1),'non-axial cylindrical surface'
        angles=[]
        for q in f.Vertices():
            v=q.Center();angles.append(math.degrees(math.atan2(v.y-p.Y(),v.x-p.X()))%360)
        cylinders.append((c.Radius(),p.X(),p.Y(),b.zmin,b.zmax,f.Area(),angles))
    assert len(cylinders)==10
    expected=[(60,0,0,0,12,2*math.pi*60*12,None),(20,0,0,0,12,2*math.pi*20*12,None)]
    for ri,ro,a,b,h in LANDS:
        for r in (ri,ro):expected.append((r,0,0,12,12+h,r*math.radians(b-a)*h,(a%360,b%360)))
    expected.extend(((3,37,0,11,20,2*math.pi*3*9,None),(4,0,43,15,26,2*math.pi*4*11,None)))
    for *v,ends in expected:
        hits=[i for i,x in enumerate(cylinders) if all(approx(a,b) for a,b in zip(v,x[:6]))]
        assert len(hits)==1,('addressed actual cylinder',v)
        *other,angles=cylinders.pop(hits[0])
        if ends:
            assert all(any(abs(((u-q+180)%360)-180)<.001 for q in angles) for u in ends),'actual sector endpoints'
    probes=0
    def inside(p,z,w):
        nonlocal probes
        assert s.isInside(cq.Vector(*p,z),1e-6)==w,('material/void',p,z,w);probes+=1
    for theta in range(0,360,15):
        for r,w in ((19.8,False),(20.2,True),(59.8,True),(60.2,False)):
            inside(polar(r,theta),5,w)
    for i,(ri,ro,a,b,h) in enumerate(LANDS):
        for theta in (a+.2,a+2,(a+b)/2,b-2,b-.2):
            for r,w in ((ri-.2,False),(ri+.2,True),(ro-.2,True),(ro+.2,False)):inside(polar(r,theta),12+.2,w)
        for theta in (a-.2,b+.2):
            for r in (ri+.2,(ri+ro)/2,ro-.2):inside(polar(r,theta),12+.2,False)
        for theta in (a+1,b-1):
            for r in (ri+.3,ro-.3):
                inside(polar(r,theta),12+h-.2,True);inside(polar(r,theta),12+h+.2,False)
    for p,r,z0,z1 in (((37,0),3,11,20),((0,43),4,15,26)):
        for angle in range(0,360,45):
            for rad in (0,r-.2,r+.2):
                dx,dy=polar(rad,angle);q=(p[0]+dx,p[1]+dy)
                for z,w in ((z0-.2,True),(z0+.2,rad>r),(z1-.2,rad>r)):inside(q,z,w)
    for a in range(193,246,6):
        for r in (25,32,39,45):inside(polar(r,a),31.8,True)
    g=cached_views(s);assert [len(closed_loops(v['section'])) for v in g[2:]]==[2,2,2]
    return s,{'volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'cylinder_addresses':10,'sector_end_angles':6,'material_void_probes':probes,'section_loops':[2,2,2],'manufacturing_release_allowed':False}
def pointdist(q,a,b):
    x,y=q;dx=b[0]-a[0];dy=b[1]-a[1];m=dx*dx+dy*dy
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/m)) if m else 0
    return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)
def grid_for(ss):
    grid={}
    for l,r in ss:
        for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
            for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
    def near(q):
        i,j=math.floor(q[0]/5),math.floor(q[1]/5)
        return any(pointdist(q,a,b)<.07 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0240',name='Фланец измерительный',scale='2:1',material='',revision='01')
        def txt(r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
        dr=p.get_drawings(extended=True);widths={};hatch={}
        for q in dr:
            if q['type'] not in ('s','fs') or q.get('color')!=(0.,0.,0.):continue
            w=round(q['width']/U,3);assert w>=.30,('paper minimum width by declared mode',w)
            widths[w]=widths.get(w,0)+1
            if q['level']>0:
                assert w==.30,'hatch line width';hatch[w]=hatch.get(w,0)+1
        assert hatch.get(.3,0)==1089,'3 actual clip hatch groups'
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for q in dr if lo<=(q.get('width') or 0)/U<=hi and q.get('color')==(0.,0.,0.) for it in q.get('items',[]) if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.295,.305);bold=lines(.79,.81);rough_main=lines(.445,.455)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for q in dr:
            if q['type']=='f' and q.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in q['items'] if it[0]=='l']
                if pts:arrows.append([z for pair in pts for z in pair])
        def triangle(pp):
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('physical arrow/datum triangle',pp)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            triangle([t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)])
        pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*1.5),round(y*U*1.5)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        near=grid_for(thick);counts=[]
        for view,fn in zip(cached_views(s),(F,T,A,B,C)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/.8));points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        def dark(q,r=1.5):
            x,y=q;l,t,rr,bb=[round(v*U*1.5) for v in (x-r,y-r,x+r,y+r)]
            return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        for q in ((380,118),(575,120),(380,258),(575,258),(380,398),(575,398)):assert dark(q)>3,('missing hatch',q)
        for q in ((455,120),(485,260),(455,400),(547.5,99.5),(561,229)):assert dark(q,.5)==0,('hatch in void',q)
        for tip,di in [(q,(0,-1)) for q in ((39,350),(301,350))]+[(q,(-1,0)) for q in ((170,219),(170,481))]+[(q,(1/math.sqrt(2),1/math.sqrt(2))) for q in (T(polar(66,45)),T(polar(66,225)))]:
            x,y=tip;dx,dy=di;assert exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),bold) and exact((x-9*dx,y-9*dy),tip,thin)
            arrow_at(tip,di)
        for a,b in [((50,193),(290,193)),((35,146),(35,170)),((430,152),(510,152)),((608,90),(608,106)),((608,218),(608,246)),((608,346),(608,386))]:
            assert exact(a,b,thin),'dimension physical line'
            arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        w=3.5/math.sqrt(3)
        triangle([(390-w,130),(390+w,130),(390,133.5)]);assert exact((390,133.5),(390,139),thin)
        triangle([(517,152-w),(517,152+w),(520.5,152)]);assert exact((510,152),(517,152),thin) and exact((520.5,152),(528,152),thin)
        rects=[tuple(v/U for v in it[1]) for dr0 in dr if dr0.get('color')==(0.,0.,0.) and .295<=(dr0.get('width') or 0)/U<=.305 for it in dr0['items'] if it[0]=='re']
        for target in ((386.5,139,393.5,146),(528,148.5,535,155.5)):
            assert any(all(abs(a-b)<.05 for a,b in zip(target,q)) for q in rects),'datum frame height 7 mm'
        assert txt((385,139,395,147))=='А' and txt((528,148,536,156))=='Б'
        for q in ((170,350),(244,350),(170,264)):
            for ux,uy in ((1,0),(0,1)):
                hits=[]
                for a,b in thin:
                    if max(abs((v[0]-q[0])*uy-(v[1]-q[1])*ux) for v in (a,b))>.035:continue
                    l,r=sorted(((v[0]-q[0])*ux+(v[1]-q[1])*uy for v in (a,b)))
                    if l<=-.97 and r>=.97:hits.append((l,r))
                assert hits,('paper center cross long stroke',q,ux,uy)
            check_raster_cross(p,q)
        leads=[(T(polar(49,22)),(289,302),(316,302),'П1'),(T(polar(55,100)),(138,208),(113,208),'П2'),(T(polar(46,240)),(109,460),(81,460),'П3'),((244+6/math.sqrt(2),350-6/math.sqrt(2)),(289,326),(320,326),'О1'),((170+8/math.sqrt(2),264-8/math.sqrt(2)),(200,218),(223,218),'О2')]
        for tip,bend,end,label in leads:
            assert near(tip) and exact(tip,bend,thin) and exact(bend,end,thin),'actual feature leader'
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            assert txt((min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+1))==label
        for tip,bend,label in (((560,90),(560,77),'Ra1,6'),((430,118),(412,174),'Ra3,2')):
            assert near(tip) and exact(tip,bend,thin)
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));x,y=bend
            assert exact((x-2.5,y-4),(x,y),thin) and exact((x,y),(x+4.5,y-7.8),thin)
            assert txt((x+4,y-8,x+25,y-1))==label
        assert exact((756.25,24),(760,30),rough_main) and exact((760,30),(766.75,18.3),rough_main)
        assert txt((765,19,792,29))=='Ra6,3'
        for cols,y,rows in [((35,73,125,177,242,307),505,[('Поз.','Rвн.,мм','Rнар.,мм','φнач.','φкон.'),('П1','26±0,1','49±0,1','-25°±0,5°','30°±0,5°'),('П2','30±0,1','55±0,1','65°±0,5°','118°±0,5°'),('П3','24±0,1','46±0,1','192°±0,5°','246°±0,5°')]),((640,677,721,758,794,831),375,[('Поз.','R,мм','φ','⌀,мм','Глуб.,мм'),('О1','37±0,1','0°','6±0,1','9±0,1'),('О2','43±0,1','90°±0,5°','8±0,1','11±0,1')])]:
            for i,row in enumerate(rows):
                for j,label in enumerate(row):assert txt((cols[j]+.4,y+9*i+.4,cols[j+1]-.4,y+9*(i+1)-.4))==label,('polar table cell',i,j,label,txt((cols[j]+.4,y+9*i+.4,cols[j+1]-.4,y+9*(i+1)-.4)))
        whole=p.get_text()
        assert 'Ra 1,6 — верхние торцы П1, П2, П3.' in whole and 'Ra 3,2 — цилиндрические стенки отверстий.' in whole and 'П3 без отверстий.' in whole
        for r,label in [((140,183,200,195),'⌀120±0,2'),((28,145,37,172),'12±0,1'),((445,142,495,154),'⌀40±0,1'),((601,88,610,108),'8±0,1'),((601,217,610,248),'14±0,1'),((601,345,610,388),'20±0,1'),((450,59,490,70),'А–А'),((450,191,490,202),'Б–Б'),((450,319,490,330),'В–В')]:
            assert txt(r)==label,('dimension or section label',label,txt(r))
        notes=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if 446<=sp['origin'][1]/U<=524 and 650<sp['origin'][0]/U<654]
        assert len(notes)==10 and all(sp['bbox'][2]/U<835 for sp in notes),'TT above stamp'
        result={'form1_checked':True,'paper_width_histogram':widths,'hatch_width_mm':.30,'hatch_paths':hatch[.3],'hatch_material_witnesses':6,'hatch_void_witnesses':5,'vector_raster_samples':counts,'section_traces':6,'dimension_lines':6,'actual_feature_leaders':5,'datum_addresses':2,'actual_center_crosses':3,'polar_table_cells':35,'roughness_symbol_addresses':2,'tt_lines':10,'manufacturing_release_allowed':False}
        if physical_spacing:
            rows=[('OD',[50,193,290,193],[50,170,290,170]),('baseT',[35,146,35,170],[50,146,50,170]),('P1height',[608,90,608,106],[568,90,568,106]),('P2height',[608,218,608,246],[580,218,580,246]),('P3height',[608,346,608,386],[562,346,562,386])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in rows])
            assert all(q['state']=='selected_pair_ok' for q in checks),checks
            extensions=[((50,170),(50,195),(50,193)),((290,170),(290,195),(290,193)),((50,146),(33,146),(35,146)),((50,170),(33,170),(35,170)),((430,130),(430,154),(430,152)),((510,130),(510,154),(510,152))]
            for ro,h,y in ((49,8,130),(55,14,270),(46,20,410)):
                yy=y-24;top=yy-2*h;x=470+2*ro
                extensions.extend([((x,top),(610,top),(608,top)),((590,yy),(610,yy),(608,yy))])
            assert all(exact(a,b,thin) and 1<=math.dist(b,c)<=5 for a,b,c in extensions),'extension projection'
            result['paper_spacing']=checks;result['extension_projections_mm']=[math.dist(b,c) for a,b,c in extensions]
        return result
def hatch_raster_widths(path):
    with fitz.open(str(path)) as d:
        p=d[0];scale=1200/72;rows=[]
        for x,y in ((380,120),(575,121),(380,260),(575,257),(380,400),(575,397)):
            q=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=fitz.Rect((x-1)*U,(y-1)*U,(x+1)*U,(y+1)*U),colorspace=fitz.csGRAY,alpha=False);buf=q.samples
            def ink(t):
                xx=round((x+t/math.sqrt(2))*U*scale-q.x);yy=round((y+t/math.sqrt(2))*U*scale-q.y)
                return buf[yy*q.stride+xx]<128
            off=[i*.01 for i in range(-50,51) if ink(i*.01)]
            assert off and not ink(-.8) and not ink(.8)
            width=max(off)-min(off)+.01;assert abs(width-.3)<.055
            rows.append({'point_mm':[x,y],'dpi':1200,'raster_normal_width_mm':round(width,3),'white_gap_both_sides_at_0_8_mm':True})
        return rows
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:280]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0240.step';pdf=ROOT/'SPURV-0240.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('OD','ID','base_t','ri1','ro1','a1','b1','h1','ri2','ro2','a2','b2','h2','ri3','ro3','a3','b3','h3','missing_P3','r1','angle1','d1','depth1','r2','angle2','d2','depth2','missing_O1','missing_O2','extra_O3'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('old_width','no_A_hatch','no_B_hatch','no_C_hatch','wrong_label','wrong_OD','wrong_ID','reverse_C','swap_P1','swap_O1','swap_base','swap_axis_datum','old_datum_size','wrong_h1','wrong_h2','wrong_h3','wrong_land_ra','wrong_P3_end','wrong_O2_depth','wrong_scope','missing_ra'):
            out=qq/(label+'.pdf');render(step,out,label,body=s,view_data=cached_views(s));neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'repeat.pdf';render(step,out,body=s,view_data=cached_views(s));assert sha(out)==sha(pdf),'PDF exact repeat'
    p['hatch_raster_width_witnesses']=hatch_raster_widths(pdf)
    from glyph_audit import review_layer_pair
    glyph=review_layer_pair(pdf,pdf);assert not glyph['overlap_cases'],glyph
    (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');p['glyph_raster']=glyph
    res={'status':'pass','model':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in res.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':main()
