"""Independent STEP + actual PDF checks for one educational symmetric gauge support."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,D,segments
from sheet_style import U
from form1_layout import verify_form1
from centerlines import center_segments
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='3f14f0cc530eeeece6f7709ce0799dca71e9123ddee23a932eac13e309293e25'
def eq(a,b,e=.00025):return len(a)==len(b) and all(abs(x-y)<e for x,y in zip(a,b))
def matches(a,b):
    b=list(b)
    for row in a:
        i=next((i for i,q in enumerate(b) if eq(row,q)),None)
        if i is None:return False
        b.pop(i)
    return not b
def dist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def sample_line(a,b,step=1):
    n=max(1,math.ceil(math.dist(a,b)/step));return [(a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n)]
def grid_for(lines,cell=5):
    grid={}
    for l,r in lines:
        for i in range(math.floor(min(l[0],r[0])/cell),math.floor(max(l[0],r[0])/cell)+1):
            for j in range(math.floor(min(l[1],r[1])/cell),math.floor(max(l[1],r[1])/cell)+1):grid.setdefault((i,j),[]).append((l,r))
    def near(q,t=.06):
        i,j=math.floor(q[0]/cell),math.floor(q[1]/cell)
        return any(dist(q,a,b)<t for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near
def symmetry_guard(s):
    v=s.Volume();dv=[]
    for plane in ('YZ','XZ'):
        delta=abs(v-s.intersect(s.mirror(plane)).Volume());dv.append(delta)
        assert delta<1e-5,('BRep mirror asymmetry',plane,delta)
    f,g,t,b=views(s);count=[]
    for pic in (f,g['full']):
        ss=list(segments(pic));near=grid_for(ss);n=0
        for a,b in ss:
            assert not(abs(a[0])<1e-5 and abs(b[0])<1e-5 and abs(a[1]-b[1])>.1),'axis coincides with projected physical edge; wave boundary/manual route'
            for x,y in sample_line(a,b,.5):
                assert near((-x,y),.04),'projected figure not symmetric';n+=1
        count.append(n)
    return {'mirror_volume_delta_mm3':dv,'reflection_samples':count,'axis_physical_edge':False}
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revised'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    sym=symmetry_guard(s);bb=s.BoundingBox()
    assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-45,45,-45,45,0,50)),'envelope'
    pi=math.pi;area=14*18-(4-pi)*9
    hp=[];vp=[];cy=[];co=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':
            n=a.Axis().Direction()
            if abs(n.Z())>.999999:hp.append(rec)
            else:assert abs(n.Z())<1e-8;vp.append(rec)
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location();assert abs(d.Z())>.999999
            cy.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,q))
        elif kind=='CONE':
            c=a.Cone();assert abs(c.Axis().Direction().Z())>.999999 and abs(abs(c.SemiAngle())-pi/4)<1e-7
            co.append(rec)
        else:raise AssertionError(kind)
    e_h=[(-44,44,-44,44,0,0,pi*(44**2-16**2)-2*area),(-16,16,-16,16,6,6,pi*(16**2-10**2)),(-44,44,-44,44,12,12,pi*(44**2-24**2)),(-14,14,-14,14,40,40,pi*(14**2-10**2)),(-22,22,-22,22,50,50,pi*(22**2-15**2))]
    e_v=[];e_c=[(r,0,0,z0,z1,2*pi*r*(z1-z0)) for r,z0,z1 in ((45,1,11),(24,12,48),(10,6,40),(16,0,6),(14,40,49))]
    for x in (-34,34):
        e_h.append((x-7,x+7,-9,9,5,5,area))
        for a in (x-7,x+7):e_v.append((a,a,-6,6,0,5,12*5))
        for y in (-9,9):e_v.append((x-4,x+4,y,y,0,5,8*5))
        for a in (x-4,x+4):
            for y in (-6,6):e_c.append((3,a,y,0,5,pi*3*5/2))
    e_co=[(-r,r,-r,r,z0,z1,pi*(a+b)*math.hypot(a-b,z1-z0)) for r,a,b,z0,z1 in ((45,44,45,0,1),(45,45,44,11,12),(24,24,22,48,50),(15,14,15,49,50))]
    assert matches(hp,e_h),'horizontal planes';assert matches(vp,e_v),'pocket wall addresses';assert matches(cy,e_c),'cylinder addresses/areas';assert matches(co,e_co),'true four cones/45°'
    def fr(a,b,h):return pi*h*(a*a+a*b+b*b)/3
    expected=fr(44,45,1)+pi*45**2*10+fr(45,44,1)+pi*24**2*36+fr(24,22,2)-pi*(16**2*6+10**2*34+14**2*9)-fr(14,15,1)-2*area*5
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    for z,r0,r1 in ((.5,16,44.5),(1.5,16,45),(6.1,10,45),(11.5,10,44.5),(12.1,10,24),(39.9,10,24),(40.1,14,24),(49.5,14.5,22.5)):
        for t in (30,60,120,150,210,240,300,330):
            for rad,m in ((r0-.1,False),(r0+.1,True),(r1-.1,True),(r1+.1,False)):
                a=math.radians(t);probe(rad*math.cos(a),rad*math.sin(a),z,m)
    for x in (-34,34):
        for i in (-1,1):
            for j in (-1,1):
                for th in (15,35,55,75):
                    for r,m in ((2.9,False),(3.1,True)):
                        t=math.radians(th);probe(x+i*(4+r*math.cos(t)),j*(6+r*math.sin(t)),2,m)
        for y in (-5,0,5):
            probe(x,y,4.9,False);probe(x,y,5.1,True)
    return s,{'symmetry':sym,'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'conical_chamfers':len(co),'pocket_quarter_cylinders':8}

def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А2',designation='СПУРВ.0216',name='Опора измерительная',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
        def txt(r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*(v*U for v in r))))
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.215,.225);center=lines(.195,.205)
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
        f,gc,t,b=views(s);near=grid_for(thick);counts=[]
        actual=[]
        for v,fn,lo,hi in ((f,F,-1e9,0),(gc['full'],F,0,1e9),(t,T,-1e9,1e9),(b,D,22,1e9)):
            ss=[(fn(a),fn(q)) for a,q in segments(v,lo,hi)]
            points=[q for a,b in ss for q in sample_line(a,b,.7)]
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour'
            counts.append(len(points));actual+=ss
        n=grid_for(actual)
        for a,b in thick:
            x,y=((a[0]+b[0])/2,(a[1]+b[1])/2)
            if (69<x<251 and 67<y<169) or (70<x<251 and 219<y<401) or (403.8<x<451 and 76<y<236):
                assert n((x,y)),('extraneous thick contour',x,y)
        for a,b in center_segments((160,60),(160,176),anchors=[(160,168),(160,68)]):
            assert exact(a,b,center),'true dash-dot axis divider'
        assert not any(abs(a[0]-160)<.05 and abs(b[0]-160)<.05 and abs(a[1]-b[1])>1 for a,b in thick),'solid axis divider'
        # Actual hatching only on right material; blank left-view and void.
        for q in ((196,102),(185,135),(243,151),(206,149)):assert dark(q,2)>5,('missing hatch',q)
        for q in ((130,100),(140,140),(171,104),(169,73),(171,153),(224,162)):assert dark(q,1)<4,('unexpected hatch in view or void',q)
        # Exact chamfer shown diagonals and witness lines, size labels and external arrows.
        for a,b,ya,yb,yy,start,end,box,w,shared in [
          (112,116,72,68,49,85,121,(85,41,108,49),'2×45°',True),
          (188,190,70,68,53,162,195,(162,45,186,53),'1×45°',False),
          (248,250,144,146,126,243,309,(254,118,307,126),'2фаски1×45°',False)]:
            assert exact((a,ya),(b,yb),thick),'actual chamfer cut-edge'
            assert exact((a,ya),(a,35 if shared else yy-2),thin),'chamfer first extension'
            assert exact((b,yb),(b,yy-2),thin),'chamfer second extension'
            assert exact((start,yy),(end,yy),thin),'chamfer short dimension'
            arrow_at((a,yy),(1,0));arrow_at((b,yy),(-1,0));assert txt(box)==w,('chamfer label',w,txt(box))
        for x,y,box,w in [(188,85,(160,77,187,86),'⌀28±0,1'),(180,123,(159,114,181,123),'⌀20±0,05'),(192,164,(163,155,192,165),'⌀32±0,1')]:
            assert exact((153,y),(x,y),thin),'diameter exceeds symmetry axis by 7 mm'
            arrow_at((x,y),(1,0));assert txt(box)==w,('diameter text',w,txt(box))
        dims=[((112,37),(208,37),(147,29,174,37),'⌀48±0,2'),((43,68),(43,168),(36,106,44,130),'50±0,2'),((58,144),(58,168),(51,145,59,167),'12±0,2'),((70,205),(250,205),(143,197,177,205),'⌀90±0,2'),((160,188),(228,188),(180,180,207,188),'34±0,1'),((233,68),(233,88),(226,67,234,90),'10±0,1'),((414,150),(442,150),(414,141,442,150),'14±0,1'),((476,138),(476,174),(469,143,477,170),'18±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('size',w,txt(box))
        for x,a,b,xa,xb,w in [(204,156,168,192,192,'6±0,1'),(273,158,168,242,242,'5±0,1')]:
            assert exact((x,a-5),(x,b+5),thin),'depth line';arrow_at((x,a),(0,1));arrow_at((x,b),(0,-1))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+2,y),thin),'depth extension'
            assert txt((x-8,a-5,x+1,b+5))==w,('depth text',w,txt((x-8,a-5,x+1,b+5)))
        # Gap in hatching is rendered, not an overpaint of CAD contours.
        for q in ((198,158),(199,157),(203,161)):assert not ink(*q,rad=0),('hatch over lower depth text',q)
        # Local view from bottom at the correct arrow; local boundary is thin wavy, not thick.
        assert exact((244,194),(244,175),thick),'view arrow stem';arrow_at((244,175),(0,-1));assert txt((249,186,263,197))=='А'
        assert txt((420,45,436,55))=='А' and txt((397,231,459,241))=='2одинаковыхкармана'
        wave=[(a,b) for a,b in thin if 403<a[0]<405 and 403<b[0]<405 and 76<a[1]<237 and 76<b[1]<237]
        assert len(wave)>=78 and max(abs(a[0]-404) for a,b in wave)>.7,'local thin wave'
        rtip=D((38+3/math.sqrt(2),6+3/math.sqrt(2)))
        assert exact(rtip,(457,106),thin) and exact((457,106),(495,106),thin)
        arrow_at(rtip,(rtip[0]-457,rtip[1]-106));assert txt((458,98,494,106))=='4R3±0,1'
        for tip,bend,val in [((188,80),(257,47),'3,2'),((180,112),(247,99),'1,6'),((232,158),(292,143),'3,2')]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+val,('Ra address',tip)
        assert txt((518,19,552,29))=='Ra6,3'
        notes=('1. Карманы расположены симметрично','относительно оси, 2 шт.','Глубина от нижнего торца.','2. Отклонения фасок: ±0,1 мм; ±1°.','3. Ra 3,2 — цилиндрическая стенка','нижней расточки.','4. Остальные поверхности — по общему Ra.','5. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT, including uniquely addressed lower Ra'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 404.8<x<a<588 and 280<y<z<352 and abs(sp['origin'][0]/U-405)<.08 and abs(sp['origin'][1]/U-(290+8*i))<.08,'TT above Form 1'
        # Verify the Ø32 glyph bounding box is in the open lower cavity,
        # not on the shoulder line y156 or bore wall x192.
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines',[]):
                for sp in ln['spans']:
                    if sp['text']=='⌀32±0,1':
                        x,y,a,z=[q/U for q in sp['bbox']]
                        assert 160<x<a<192 and 156.5<y<z<168
        report={'form1_checked':True,'vector_raster_samples':counts,'actual_half_axis':True,'local_boundary':True,'chamfer_groups':3,'diameters_broken_beyond_axis':3,'roughness_addresses':4,'dimension_count':len(dims)+2+3+3+1,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-H',[43,68,43,168],[70,146,70,166]),('flange-height',[58,144,58,168],[70,146,70,166]),('OD',[70,205,250,205],[72,168,106,168]),('boss-OD',[112,37,208,37],[116,68,160,68])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0216.step';pdf=ROOT/'SPURV-0216.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('flange_d','boss_d','flange_h','height','flange_chamfer','boss_chamfer','upper_d','lower_d','through_d','upper_depth','lower_depth','bore_chamfer','one_pocket','asym_x','asym_y','off_axis_y','pocket_x','pocket_length','pocket_width','pocket_radius','pocket_depth'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        out=qq/'ridge.step';model(out,'central_ridge');ridge=cq.importers.importStep(str(out)).val()
        case=reject(lambda:symmetry_guard(ridge),'STEP:central_ridge_guard');assert 'axis coincides' in case['reason'],case;neg.append(case)
        for label in ('no_hatch','wrong_left_hatch','wrong_right_view','solid_divider','wave_divider','wrong_height','wrong_pocket_center','wrong_upper_d','wrong_bore','wrong_lower_d','wrong_upper_depth','wrong_lower_depth','wrong_pocket_depth','wrong_chamfer','legacy_chamfer_leader','wrong_bore_ra','wrong_lower_ra','wrong_local_letter','reverse_local_arrow','missing_local','missing_break','wrong_pocket_length','wrong_radius','wrong_tt','missing_general','hatch_over_depth_text'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
