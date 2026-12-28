"""Independent CAD/actual PDF witnesses for unequal opposite-face radial slots and conditional thread."""
from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq
import fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,mass_contract,NAME,U,CAP
from form1_layout import verify_form1
from centerlines import check_cross
from pdf_thread_section_witness import audit_thread_diameter
REQSHA='4ba4346d1c993a9082791dcf98a75c78ed3a352fa5f7949846bb2c915aa67d76'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.00006):return abs(a-b)<t
def eq(a,b,t=.00006):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def integral(R,h):return h*math.sqrt(R*R-h*h)+R*R*math.asin(h/R)
def analytic_volume():
    ro,rp=26.,12.25
    outer=2*integral(ro,22)*28
    pilot=math.pi*(26*rp*rp+2*(rp*rp+rp*(rp+1)+(rp+1)**2)/3)
    def slot(w,d):
        h=w/2;n=400
        ramp=sum((1 if j in (0,n) else (4 if j%2 else 2))*(integral(ro,h)-integral(rp+1-j/n,h)) for j in range(n+1))/(3*n)
        return (d-1)*(integral(ro,h)-integral(rp,h))+ramp
    return outer-pilot-slot(6,5)-slot(9,7)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQSHA,'requirement revision'
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,'one solid'
    b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,28,-26,26,-22,22)),'bounds'
    assert len(s.Faces())==15,'face inventory'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        k=f.geomType();b=f.BoundingBox()
        box=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        circs=[(e.radius(),e.arcCenter().x,e.arcCenter().y,e.arcCenter().z) for e in f.Edges() if e.geomType()=='CIRCLE']
        if k in ('CYLINDER','CONE'):
            assert circs and all(near(q[2],0) and near(q[3],0) for q in circs),'coaxial circle witness'
            if k=='CYLINDER':
                r=f._geomAdaptor().Cylinder().Radius()
                assert all(near(q[0],r) for q in circs),'cylinder radius'
                cylinders.append((r,*box))
            else:
                angle=abs(math.degrees(f._geomAdaptor().Cone().SemiAngle()))
                assert near(angle,45) and all(near(q[0],13.25) or near(q[0],12.25) for q in circs),'entry chamfer geometry'
                cones.append((box[0],box[1],angle))
        elif k=='PLANE':planes.append((box,f.Area(),circs))
        else:raise AssertionError('unexpected geometry')
    want=[(26,0,28,math.sqrt(26**2-22**2),26,-22,22),(26,0,28,-26,-math.sqrt(26**2-22**2),-22,22),(12.25,1,27,-12.25,12.25,-12.25,12.25)]
    assert len(cylinders)==3 and all(sum(eq(v,q) for q in cylinders)==1 for v in want),'actual OD and pilot cylinders'
    assert len(cones)==2 and all(sum(eq(v,q) for q in cones)==1 for v in [(0,1,45),(27,28,45)]),'two entry chamfers'
    rr=math.sqrt(26**2-22**2);p3=math.sqrt(12.25**2-3**2);o3=math.sqrt(26**2-3**2);p45=math.sqrt(12.25**2-4.5**2);o45=math.sqrt(26**2-4.5**2)
    wanted=[
        (0,0,-26,o3,-22,22),(28,28,-o45,26,-22,22),
        (0,28,-rr,rr,-22,-22),(0,28,-rr,rr,22,22),
        (0,5,p3,o3,-3,-3),(0,5,p3,o3,3,3),(5,5,p3,26,-3,3),
        (21,28,-o45,-p45,-4.5,-4.5),(21,28,-o45,-p45,4.5,4.5),(21,21,-26,-p45,-4.5,4.5),
    ]
    assert len(planes)==len(wanted) and all(sum(eq(v,box) for box,_,_ in planes)==1 for v in wanted),'actual opposite-flat and unequal slot faces/addresses'
    vol=analytic_volume()
    assert near(s.Volume(),vol,1e-3),'analytic independent volume'
    cut=views(s)[3]
    assert len(closed_loops(cut['section']))==2 and len(cut['section'])==10,'actual axial cut topology'
    return s,{'faces':15,'cylinder_witnesses':cylinders,'cones':cones,'planar_bounds':[p[0] for p in planes],
              'two_slot_width_mm':[6,9],'two_slot_depth_mm':[5,7],'axial_section_edges':10,'analytic_volume_mm3':vol,'volume_mm3':s.Volume()}
X=lambda x:242+2*x
Y=lambda y:113-2*y
Z=lambda y:252-2*y
A=lambda q:(X(q[0]),Z(q[1]))
from terminal_tick import audit_pdf
def check_pdf(path,s,geo):
    audit_pdf(path,"0114")
    with fitz.open(path) as d:
        p,=d
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert not p.rotation and p.cropbox==p.mediabox
        paths=p.get_drawings();lines=[];arrows=[];curves=[]
        for v in paths:
            w=(v.get('width') or 0)/U
            if v['type']=='f' and len(v['items'])==3 and all(k[0]=='l' for k in v['items']):
                arrows.append(tuple(c/U for c in v['items'][0][1]))
            if all(k[0]=='c' for k in v['items']):curves.append(v)
            for k in v['items']:
                if k[0]=='l':lines.append((tuple(c/U for c in k[1]),tuple(c/U for c in k[2]),w))
        def has(a,b,w):
            return any(abs(z-w)<.035 and ((eq(a,u,.04) and eq(b,v,.04)) or (eq(a,v,.04) and eq(b,u,.04))) for u,v,z in lines)
        def arrow(a):return sum(eq(v,a,.045) for v in arrows)
        tr=p.get_texttrace()
        def t(q):return ''.join(chr(c[0]) for c in q['chars'])
        def at(txt,box,height=None):
            m=[v for v in tr if t(v)==txt and box[0]-.05<=v['chars'][0][2][0]/U<=box[2]+.05 and box[1]-.05<=v['chars'][0][2][1]/U<=box[3]+.05]
            assert len(m)==1,('addressed annotation',txt,box,len(m))
            z=m[0]
            if height:assert near(z['size']/U*CAP,height,.12),('physical cap',txt)
            rec=fitz.Rect(z['bbox']);pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=rec,colorspace=fitz.csGRAY)
            assert sum(v<130 for v in pix.samples_mv)>15,('visible annotation',txt)
            return z
        for txt,box in [('Вид справа',(81,171,88,176)),('Вид слева',(412,171,419,176)),('28±0,1',(262,36,268,40)),
            ('⌀52±0,15',(267,119,270,123)),('9±0,1',(30,115,33,119)),('6±0,1',(344,115,348,119)),('44±0,1',(497,116,501,121)),
            ('Ra 3,2',(112,64,115,69)),('M26×1,5-6H',(462,59,463,60)),('5±0,1',(241,186,246,190)),('7±0,1',(285,318,290,322)),
            ('⌀24,5',(228,329,233,334)),('+0,1',(240,328,244,332)),('2 фаски 1±0,1×45°±1°',(333,213,340,219)),
            ('Ra 1,6',(211,290,215,296)),('Ra 3,2',(218,187,223,192)),('Ra 6,3',(537,11,542,16))]:at(txt,box)
        for txt,box in [('А–А',(260,181,265,186)),('А',(360,97,365,101)),('А',(480,97,485,101))]:
            z=at(txt,box,7);c=z['chars'][0]
            rec=fitz.Rect(c[3][0],c[2][1]-7.4*U,c[3][2],c[2][1]+.3*U)
            pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=rec,colorspace=fitz.csGRAY)
            rr=[i for i in range(pix.height) if min(pix.samples_mv[i*pix.stride:i*pix.stride+pix.width],default=255)<145]
            assert rr and 6.7<=(max(rr)-min(rr)+1)/(8*U)<=7.3,('rendered cap',txt)
        # Exact material cut from the true B-Rep, independent of the painter’s dimensions.
        cut=views(s)[3]
        for row in cut['section']:
            a,b=row[0],row[-1]
            assert has((X(a[0]),Z(a[1])),(X(b[0]),Z(b[1])),.6),('axial cut edge',a,b)
        assert has((X(5),Y(26)),(X(28),Y(26)),.6) and has((X(0),Y(-26)),(X(21),Y(-26)),.6),'front asymmetric slot silhouettes'
        # Both views’ flat boundaries and actual unequal slot walls.
        rr=2*math.sqrt(26**2-22**2)
        for cx,h in ((95,4.5),(425,3)):
            for yy in (69,157):assert has((cx-rr,yy),(cx+rr,yy),.6),'true flat edges'
            for sign in (-1,1):
                y=113+2*sign*h
                assert has((cx-2*math.sqrt(26**2-h*h),y),(cx-2*math.sqrt(13.25**2-h*h),y),.6),'slot wall outer'
                assert has((cx-2*math.sqrt(13.25**2-h*h),y),(cx-2*math.sqrt(12.25**2-h*h),y),.6),'slot wall inlet'
            arc=[v for v in curves if abs((v.get('width') or 0)/U-.22)<.03 and len(v['items'])==3 and
                 all(near(math.hypot(k.x/U-cx,k.y/U-113),26,.06) for item in v['items'] for k in (item[1],item[-1]))]
            assert len(arc)==1,'internal thread 270° nominal arc'
            # No complete ordinary entry-chamfer circle; every visible thick curve is actual HLR.
            assert not any(len(v['items'])==4 and eq(tuple(q/U for q in v['rect']),(cx-26.5,86.5,cx+26.5,139.5),.05) for v in curves),'ordinary thread chamfer not shown'
            assert not any(abs(w-.6)<.035 and abs(math.hypot(u[0]-cx,u[1]-113)-26.5)<.04 and abs(math.hypot(v[0]-cx,v[1]-113)-26.5)<.04 for u,v,w in lines),'suppressed entry chamfer arc'
            check_cross(p,(cx,113))
        for x,y0,y1 in ((33,104,122),(348,107,119),(501,69,157),(270,61,165),(272,227.5,276.5)):
            assert has((x,y0),(x,y1),.22) and arrow((x,y0)) and arrow((x,y1)),('actual diameter/slot width witness',x,y0,y1)
        for x0,x1,y in ((242,298,40),(252,242,190),(284,298,322)):
            if y!=190:assert has((x0,y),(x1,y),.22),('actual axial dimension',x0,x1,y)
            assert arrow((x0,y)) and arrow((x1,y)),('axial dimension arrow',x0,x1,y)
        assert has(A((5,13)),A((27.75,13)),.22) and has(A((.25,-13)),A((21,-13)),.22),'nominal thread line truncated by slots'
        thread_diameter=audit_thread_diameter(p,(438,113-13*math.sqrt(3)),(412,113+13*math.sqrt(3)),bend=(455,113-30*math.sqrt(3)),shelf_end=(490,113-30*math.sqrt(3)),label='M26×1,5-6H',label_box=(462,59,463,60))
        assert arrow(A((27.5,12.75))),'chamfer actual leader'
        assert arrow(A((0,-20))) and arrow(A((5,20))),'local roughness target'
        for xx in (365,485):
            matches=[v for v in paths if v['type']=='f' and len(v['items'])==3 and eq(tuple(c/U for c in v['items'][0][1]),(xx,113),.04)]
            assert len(matches)==1 and all(k[1].y/U<113 for k in matches[0]['items'][1:]),'cut arrow orientation'
        def darkness(box):
            pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csGRAY)
            return sum(q<160 for q in pix.samples_mv)/(pix.width*pix.height)
        assert darkness((277,203,289,207))>.02 and darkness((250,295,258,300))>.02,'two disjoint material areas hatched'
        assert darkness((245,204,249,208))<.005 and darkness((289,296,295,300))<.005,'both actual slot voids white'
        assert darkness((260,244,267,248))<.005,'through bore white'
        for j in range(1,8):
            assert any(t(v).startswith(str(j)+'. ') and 405<v['chars'][0][2][0]/U<408 and 260<v['chars'][0][2][1]/U<352 for v in tr),'TT address'
        txt=p.get_text()
        assert '⌀24,5 — отверстие под резьбу в STEP.' in txt and 'Не для производства.' in txt,'pilot representation/release guard'
        assert all(q in txt for q in ('Смещение середины каждого паза от А–А не более 0,10 мм.','Смещение средней плоскости лысок от оси отверстия не более 0,05 мм.','Ra обеих лысок и дна каждого паза — 3,2 мкм; торцов — 1,6 мкм.')),'position and roughness TT'
    return {'pdf_sha256':sha(path),'true_section_edges':10,'material_loops':2,'physical_labels_checked':3,'slot_addresses_verified':2,'thread_diameter':thread_diameter,'thread_representation':'two conventional 270-degree arcs and two truncated axial nominal-major lines; no inferred thread','manufacturing_release_allowed':False}
def test():
    step=ROOT/'SPURV-0114.step';pdf=ROOT/'SPURV-0114.pdf';s,g=check_model(step)
    result=check_pdf(pdf,s,g)
    steperrs=['diameter','length','flats','offset_flats','bore','chamfer','left_width','right_width','left_depth','right_depth','swap_slots','wrong_slot_side','slot_offset','bore_offset','one_chamfer','one_slot']
    pdferrs=['reverse_cut','missing_arc','arc_minor','full_arc','bevel_ring','no_hatch','wrong_section_label','small_heading','wrong_dia_label','swap_width_labels','wrong_flats_label','wrong_ra','wrong_thread_extent','wrong_pitch','swap_depth_labels','wrong_pilot_deviation','tt_left','false_thread_model','thread_old_leader','thread_minor_target','thread_missing_opposite_arrow']
    evidence=[]
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        for m in steperrs:
            x=w/(m+'.step');make_model(x,m)
            try:check_model(x)
            except (AssertionError,ValueError) as e:evidence.append({'format':'STEP','mutation':m,'rejection':str(e)})
            else:raise AssertionError('accepted wrong STEP '+m)
            print('PASS STEP',m,flush=True)
        for m in pdferrs:
            x=w/(m+'.pdf');render(step,x,m)
            try:check_pdf(x,s,g)
            except (AssertionError,ValueError) as e:evidence.append({'format':'PDF','mutation':m,'rejection':str(e)})
            else:raise AssertionError('accepted wrong PDF '+m)
            print('PASS PDF',m,flush=True)
        for txt in ('А–А','M26×1,5-6H'):
            x=w/('mask'+str(len(evidence))+'.pdf')
            with fitz.open(pdf) as d:
                p=d[0];hit=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==txt]
                assert len(hit)==1;rect=fitz.Rect(hit[0]['bbox'])+(-.8,-.8,.8,.8)
                p.draw_rect(rect,color=None,fill=(1,1,1),overlay=True);d.save(x)
            try:check_pdf(x,s,g)
            except (AssertionError,ValueError) as e:evidence.append({'format':'PDF','mutation':'masked '+txt,'rejection':str(e)})
            else:raise AssertionError('accepted masked PDF '+txt)
            print('PASS PDF mask',txt,flush=True)
        x=w/'repeat.pdf';render(step,x);assert x.read_bytes()==pdf.read_bytes(),'repeat PDF'
    result.update(step_sha256=sha(step),requirements_sha256=sha(ROOT/'requirements.json'),geometry=g,negative_cases=evidence,repeat_pdf_exact=True)
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'negatives':len(evidence),'pdf_sha256':sha(pdf),'step_sha256':sha(step)},ensure_ascii=False))
if __name__=='__main__':test()
