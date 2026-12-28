"""Reopened actual CAD and PDF, independently specified torus/flat dimensions."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,E,L,A
from sheet_style import U
from form1_layout import verify_form1
from centerlines import center_segments
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='ba101de4581c1eccdfb88536344b218aa4f6a516d1b024831589df800d5e9f1d'
def eq(a,b,e=.0003):return len(a)==len(b) and all(abs(x-y)<e for x,y in zip(a,b))
def matches(a,b):
    b=list(b)
    for row in a:
        i=next((i for i,q in enumerate(b) if eq(row,q)),None)
        if i is None:return False
        b.pop(i)
    return not b
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,60,-36,36,-36,36)),'envelope'
    pi=math.pi
    def cap(r,d):return r*r*math.acos(d/r)-d*math.sqrt(r*r-d*d)
    f1,f2,f3=cap(22,17),cap(22,15),cap(24,21);c1,c2,c3=math.sqrt(22**2-17**2),math.sqrt(22**2-15**2),math.sqrt(24**2-21**2)
    lo3,hi3=(21-c3)/math.sqrt(2),(21+c3)/math.sqrt(2)
    pa=[];cy=[];co=[];to=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':
            n=a.Axis().Direction();pa.append((abs(n.X()),abs(n.Y()),abs(n.Z()),*rec))
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location()
            assert abs(d.X())>.999999 and abs(loc.Y())<1e-7 and abs(loc.Z())<1e-7
            cy.append((c.Radius(),*rec))
        elif kind=='CONE':
            c=a.Cone();ax=c.Axis().Direction();assert abs(ax.X())>.999999
            co.append((abs(c.SemiAngle()),*rec))
        elif kind=='TORUS':
            c=a.Torus();ax=c.Axis().Direction();assert abs(ax.X())>.999999
            v=c.Location();to.append((c.MajorRadius(),c.MinorRadius(),v.X(),v.Y(),v.Z(),*rec))
        else:raise AssertionError(kind)
    e_p=[(0,1,0,0,8,17,17,-c1,c1,16*c1),(1,0,0,8,8,17,22,-c1,c1,f1),
         (0,1,0,0,8,-15,-15,-c2,c2,16*c2),(1,0,0,8,8,-22,-15,-c2,c2,f2),
         (1,0,0,0,0,-15,17,-22,22,pi*(22**2-13**2)-f1-f2),
         (1,0,0,5,5,-13,13,-13,13,pi*(13**2-10**2)),
         (1,0,0,24,24,-36,36,-36,36,pi*(36**2-34**2)),
         (1,0,0,30,30,-36,36,-36,36,pi*(36**2-30**2)),
         (1,0,0,60,60,-24,24,-24,24,pi*(24**2-14**2)-f3),
         (0,1/math.sqrt(2),1/math.sqrt(2),54,60,lo3,hi3,lo3,hi3,12*c3),
         (1,0,0,54,54,lo3,hi3,lo3,hi3,f3)]
    def cylinder(r,x0,x1,area=None):return (r,x0,x1,-r,r,-r,r,2*pi*r*(x1-x0) if area is None else area)
    e_c=[cylinder(22,0,10,2*pi*22*10-16*22*(math.acos(17/22)+math.acos(15/22))),cylinder(28,16,18),cylinder(13,0,5),cylinder(10,5,34),
        cylinder(36,24,30),cylinder(14,40,60),cylinder(30,30,44),cylinder(24,52,60,2*pi*24*8-12*24*math.acos(21/24))]
    def cone(r1,r2,x0,x1):
        m=max(r1,r2);return (math.atan(abs(r2-r1)/(x1-x0)),x0,x1,-m,m,-m,m,pi*(r1+r2)*math.hypot(r2-r1,x1-x0))
    e_co=[cone(22,28,10,16),cone(30,24,44,52),cone(10,14,34,40)]
    e_to=[(34,6,18,0,0,18,24,-34,34,-34,34,2*pi*6*(34*pi/2-6))]
    assert matches(pa,e_p),'plane bounds, flat normals and segment areas';assert matches(cy,e_c),'true cylindrical addresses and trimmed area';assert matches(co,e_co),'true three cone angles/axial addresses';assert matches(to,e_to),'true torus major/minor radius, center and quarter area'
    def fr(a,b,h):return h*(a*a+a*b+b*b)/3
    tor=7080-612*pi
    expected=pi*(22**2*10+fr(22,28,6)+28**2*2+tor+36**2*6+30**2*14+fr(30,24,8)+24**2*8-13**2*5-10**2*29-fr(10,14,6)-14**2*20)-8*f1-8*f2-6*f3
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    for x,r0 in ((10.1,22.1),(12,24),(15.9,27.9),(16.5,28),(17.9,28),(18.1,34-math.sqrt(36-.1**2)),(19,34-math.sqrt(35)),(21,34-math.sqrt(27)),(23.9,34-math.sqrt(36-5.9**2)),(24.1,36),(29.9,36),(30.1,30),(43.9,30),(44.1,30-.1*6/8),(51.9,30-7.9*6/8)):
        for t in (15,60,105,150,195,240,285,330):
            a=math.radians(t)
            for r,m in ((r0-.05,True),(r0+.05,False)):probe(x,r*math.cos(a),r*math.sin(a),m)
    for x,r0 in ((.1,13),(4.9,13),(5.1,10),(33.9,10),(34.1,10+.1*4/6),(37,12),(39.9,14-.1*4/6),(40.1,14),(59.9,14)):
        for t in (15,60,105,150,195,240,285,330):
            a=math.radians(t)
            for r,m in ((r0-.05,False),(r0+.05,True)):probe(x,r*math.cos(a),r*math.sin(a),m)
    for x in (.1,4,7.9):
        for z in (-8,0,8):
            probe(x,16.9,z,True);probe(x,17.1,z,False);probe(x,-14.9,z,True);probe(x,-15.1,z,False)
    for z in (-8,0,8):probe(8.1,17.1,z,True);probe(8.1,-15.1,z,True)
    for x in (54.1,57,59.9):
        for t in (-6,0,6):
            for d,m in ((20.9,True),(21.1,False)):probe(x,(d-t)/math.sqrt(2),(d+t)/math.sqrt(2),m)
    probe(53.9,21.1/math.sqrt(2),21.1/math.sqrt(2),True)
    return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'planes':len(pa),'cylinders':len(cy),'cones':len(co),'torus_quarter':True,'torus_major_minor_mm':[34,6],'torus_tangent_cylinder_x':18,'torus_tangent_shoulder_x':24,'flat_normal_offsets_mm':[17,15,21],'flat_normal_angles_deg':[0,180,45]}

def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0222',name='Ролик направляющий',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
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
        grid={}
        for l,r in thick:
            for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
                for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
        def near(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return any(pointdist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
        for q in ((623,153),(648,154),(659,138),(696,149),(724,151),(650,235)):assert dark(q,2)>5,('missing hatch',q)
        for q in ((624,180),(650,203),(671,181),(704,203),(727,178)):assert dark(q,1)<5,('false hatch or glyph collision in void',q)
        for x in (207,353):
            assert exact((x-3,410),(x+3,410),bold) and exact((x,419),(x,410),thin)
            arrow_at((x,410),(0,-1));assert txt((x-6,418,x+6,429))=='А'
        assert txt((655,73,685,84))=='А–А'
        # Baseline axial sizes: one common witness and independent stations.
        assert exact((220,131),(220,41),thin),'shared axial witness'
        stations=[(240,131,88,'10±0,1'),(252,119,79,'16±0,1'),(256,119,70,'18±0,1'),(280,103,61,'30±0,1'),(308,115,52,'44±0,1'),(324,127,43,'52±0,1')]
        for x,y0,y,w in stations:
            assert exact((x,y0),(x,y-2),thin) and exact((220,y),(x,y),thin)
            arrow_at((220,y),(-1,0));arrow_at((x,y),(1,0));assert txt(((220+x)/2-12,y-8,(220+x)/2+12,y+.5))==w,('axial station',w)
        dims=[((220,270),(340,270),(267,262,293,271),'60±0,2'),((589,146),(589,234),(582,176,590,204),'⌀44±0,1'),((616,164),(616,216),(609,175,617,204),'⌀26±0,1'),((634,170),(634,210),(627,175,635,205),'⌀20±0,05'),((644,134),(644,246),(637,175,645,205),'⌀56±0,1'),((664,118),(664,262),(657,175,665,205),'⌀72±0,1'),((686,130),(686,250),(679,175,687,205),'⌀60±0,1'),((721,162),(721,218),(714,175,722,205),'⌀28±0,1'),((753,142),(753,238),(746,175,754,205),'⌀48±0,1'),((610,300),(678,300),(631,292,657,301),'34±0,1'),((690,282),(730,282),(697,274,723,283),'20±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension line',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('dimension text',w,txt(box))
        assert exact((603,282),(627,282),thin) and exact((620,216),(620,284),thin)
        arrow_at((610,282),(1,0));arrow_at((620,282),(-1,0));assert txt((605,274,625,283))=='5±0,1'
        # Real axis strokes on actual final PDF; no physical stroke intersects any diameter glyph bbox.
        for a,b in [(600,609),(617,627),(635,638),(645,658),(665,680),(687,715),(722,740)]:
            for u,v in center_segments((a,190),(b,190)):
                assert exact(u,v,center),'axis interval witness'
        axis_boxes={}
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines',[]):
                for sp in ln['spans']:
                    if not sp['text'].startswith('⌀'):continue
                    x,y,a,z=[q/U for q in sp['bbox']]
                    for l,r in center:
                        if max(l[0],r[0])<x-.14 or min(l[0],r[0])>a+.14 or max(l[1],r[1])<y-.14 or min(l[1],r[1])>z+.14:continue
                        raise AssertionError(('axis intersects exact diameter glyph bbox',sp['text'],l,r))
                    axis_boxes[sp['text']]=[x,y,a,z]
        assert len(axis_boxes)==8,'all eight diameter labels checked'
        r=12/math.sqrt(2);tip=(256+r,107+r)
        assert exact(tip,(282,133),thin) and exact((282,133),(315,133),thin);arrow_at(tip,(tip[0]-282,tip[1]-133))
        assert txt((282,125,315,134))=='R6±0,1'
        # True quarter torus projected contour at the selected analytical radius.
        assert all(near((256+12*math.sin(math.radians(t)),107+12*math.cos(math.radians(t)))) for t in range(0,91,5)),'torus arc contour'
        q=42/math.sqrt(2)
        for tip,bend,end,box,w in [((228,376),(198,351),(178,351),(179,343,197,352),'Л1'),((228,440),(198,465),(178,465),(179,457,197,466),'Л2'),((110+q,175-q),(169,118),(192,118),(170,110,191,119),'Л3')]:
            assert exact(tip,bend,thin) and exact(bend,end,thin) and near(tip),'flat address on actual edge'
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(box)==w,('flat label',w,txt(box))
        cols=(55,90,145,205,272,350);rows=[('Поз.','Торец','Длина,мм','Отоси,мм','Угол нормали'),('Л1','левый','8±0,1','17±0,1','0°*'),('Л2','левый','8±0,1','15±0,1','180°±1°'),('Л3','правый','6±0,1','21±0,1','45°±1°')]
        for i,row in enumerate(rows):
            for j,w in enumerate(row):assert txt((cols[j]+.5,516+10*i+.5,cols[j+1]-.5,525+10*i+.5))==w.replace(' ',''),('flat table cell',i,j,w)
        q=20/math.sqrt(2);q2=28/math.sqrt(2)
        for tip,bend,v in [((256+r,243-r),(280,255),'3,2'),((300,235),(312,255),'0,8'),((460+q,175+q),(531,224),'1,6'),((110+q2,175+q2),(164,242),'1,6')]:
            assert exact(tip,bend,thin) and near(tip);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('Ra address',tip)
        assert txt((766,20,799,29))=='Ra6,3'
        notes=('1. X от левого торца. R6 сопрягает Ø56','с торцевой плоскостью бурта касательно.','2. Нормаль Л1 — +Y. Угол нормали от +Y к +Z.','Длина лысок от указанного торца.','3. * Справочные размеры; углы образующих к оси',"(до 1'): X10–16: 45°; X44–52: 36°52'; X34–40: 33°41'.",'4. Ra 3,2 — все три лыски; остальные','поверхности — по общему Ra.','5. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT clauses'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 651.8<x<a<835 and 447<y<z<529 and abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(455+8*i))<.08,'TT above Form 1'
        counts=[]
        for view,fn in zip(views(s),(F,T,E,L,A)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/.8))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        report={'form1_checked':True,'vector_raster_samples':counts,'axial_baseline_stations':6,'dimension_lines':len(dims)+len(stations)+1,'radius_leaders':1,'flat_addresses':3,'flat_table_cells':20,'roughness_addresses':4,'cut_trace_addresses':2,'diameter_text_axis_bbox_mm':axis_boxes,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[220,270,340,270],[268,247,280,247]),('OD-L',[589,146,589,234],[610,146,610,164]),('OD-R',[753,142,753,238],[730,142,730,162]),('baseline-near',[220,88,240,88],[220,131,240,131])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0222.step';pdf=ROOT/'SPURV-0222.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','left_cone_start','left_cone_end','torus_start','flange_end','right_cone_start','right_cone_end','left_collar_d','land_d','flange_d','rolling_d','right_collar_d','torus_r','straight_torus','left_cb_d','left_cb_depth','bore_d','right_bore_d','inner_cone_start','inner_cone_end','flat1_offset','flat2_offset','flat1_length','flat2_length','flat3_offset','flat3_length','flat3_angle'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch','wrong_section_label','reverse_section','wrong_torus_station','wrong_length','wrong_torus_r','wrong_torus_ra','wrong_rolling_ra','wrong_bore','wrong_flange','wrong_right_bore','wrong_cb_depth','wrong_inner_start','wrong_inner_end','wrong_bore_ra','swap_flat','wrong_flat_offset','wrong_flat_angle','wrong_cone_ref','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (610,118,730,262))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_section'))
        out=qq/'axis-over-text.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_line((627*U,190*U),(635*U,190*U),width=.2*U,color=(0,0,0),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:axis_over_diameter_text'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
