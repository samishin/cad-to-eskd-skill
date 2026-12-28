"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,-24,24,-24,24)),'bounds'
    assert len(s.Faces())==19,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),*axis,l.Y(),l.Z(),*bb))
        elif f.geomType()=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    expected=[(24,1,0,0,0,0,0,28,-24,24,-24,24),(20,1,0,0,0,0,28,66,-20,20,-20,20),(17,1,0,0,0,0,66,100,-17,17,-17,17),(6,1,0,0,0,0,22,70,-6,6,-6,6),(10,1,0,0,0,0,70,100,-10,10,-10,10)]
    assert len(cylinder)==5 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinders axial stations / diameter / axis'
    h=24/math.sqrt(3);half=h/2
    expected_p=[(28,28,-24,24,-24,24),(0,0,-24,24,-24,24),(66,66,-20,20,-20,20),(22,22,-h,h,-12,12),(100,100,-17,17,-17,15),(78,100,-8,8,15,15),(78,78,-8,8,15,17),(70,70,-10,10,-10,10),
        (0,22,half,h,0,12),(0,22,-half,half,12,12),(0,22,-h,-half,0,12),(0,22,-h,-half,-12,0),(0,22,-half,half,-12,-12),(0,22,half,h,-12,0)]
    assert len(planes)==14 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes: polygon phase/size/depth, flat or shoulders'
    witnesses=[((10,0,11.9),False),((10,0,12.1),True),((10,13.7,0),False),((10,14,0),True),((10,10,6.5),False),((10,10,8),True),((21.9,0,8),False),((22.1,0,8),True),((21.9,0,0),False),((22.1,0,0),False),((69.9,0,8),True),((70.1,0,8),False),((85,0,15.1),False),((85,0,14.9),True),((77.9,0,16),True),((78.1,0,16),False),((85,0,-16),True),((85,9,15.1),False),((85,9,14),True),((95,0,0),False)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=math.pi*(24**2*28+20**2*38+17**2*34-6**2*48-10**2*30)
    polygon=3*math.sqrt(3)/2*h*h*22
    flat=22*(17**2*math.acos(15/17)-15*8)
    volume=bare-polygon-flat
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':19,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'socket_across_flats_mm':24,'socket_depth_mm':22,'socket_phase_deg':0,'passage_connected':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Шпиндель с гнездом',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('100±0,2',(154.002,25.498)),('28±0,1',(82.003,42.498)),('38±0,1',(148.001,42.498)),('⌀48±0,1',(35.298,109.997)),('32±0,05',(270.298,111.998)),('⌀40±0,05',(179.298,215.997)),('⌀34±0,1',(270.298,215.999)),('22±0,1',(232.003,274.498)),('22±0,1',(351.002,163.498)),('30±0,1',(499.001,163.498)),('⌀12±0,1',(446.299,110.0)),('⌀20±0,05',(551.298,109.997)),('24±0,05',(211.298,339.996)),('Ra 3,2',(54.764,396.398)),('Ra 1,6',(173.518,58.398)),('Ra 6,3',(545.825,16.398)),('(5:1)',(256.998,298.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. Гнездо: правильный шестиугольник.',322),('3. Две грани гнезда параллельны лыске.',328),('4. Гнездо сообщается с каналом ⌀12.',334),('5. Все шесть граней гнезда: Ra 3,2.',340),('6. Заусенцы удалить.',346),('7. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(429,38)),('Б-Б',(332,190)),('В-В',(468,190)),('Г',(245,299)),('А',(45,233)),('А',(262,233)),('Б',(93,59)),('Б',(93,167)),('В',(239,70)),('В',(239,155)),('Г',(394,204))],('100±0,2',(154,26.4)),TT)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7;expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for t,d in [((45,216),(0,-1)),((262,216),(0,-1)),((78,57),(-1,0)),((78,165),(-1,0)),((224,68),(-1,0)),((224,153),(-1,0))]:arrow_at(t,d)
        horizontal=[((54,28),(254,28)),((54,45),(110,45)),((110,45),(186,45)),((210,277),(254,277)),((329,166),(373,166)),((469,166),(529,166))]
        vertical=[((38,62),(38,158)),((273,80),(273,144)),((182,176),(182,256)),((273,182),(273,250)),((449,98),(449,122)),((554,90),(554,130)),((214,280),(214,400))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('diameter line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        for tip,bend in [(D((-24/math.sqrt(3)*.75,-6)),(35,400)),(front((52,20)),(154,62))]:
            assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [(332,244),(468,244),(125,340)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,a,b,c=views(s);grid={}
        for aa,bb in thick:
            for i in range(math.floor(min(aa[0],bb[0])/5),math.floor(max(aa[0],bb[0])/5)+1):
                for j in range(math.floor(min(aa[1],bb[1])/5),math.floor(max(aa[1],bb[1])/5)+1):grid.setdefault((i,j),[]).append((aa,bb))
        def candidates(q):
            i,j=map(lambda k:math.floor(k/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        def sampled(g,fn):
            out=[]
            for row in g['sharp']+g['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);N=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/N,a[1]+(b[1]-a[1])*(k+.39)/N) for k in range(N)]
            return out
        detail={'sharp':[row for row in __import__('geometry').closed_loops(b['section']) if max(math.hypot(*p) for p in row)<16],'silhouette':[]}
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),sampled(c['full'],C),sampled(detail,D)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(341,68,353,77),'A_socket':(343,97,360,104),'A_channel':(412,100,418,107),'A_counterbore':(492,95,504,105),'B_material':(365,252,372,259),'B_socket':(321,250,329,258),'C_material':(479,264,486,270),'C_bore':(483,247,485,250),'D_material':(122,270,130,278),'D_socket':(101,350,112,360)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material','D_material')) and all(dark[k]<.02 for k in ('A_socket','A_channel','A_counterbore','B_socket','C_bore','D_socket')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':13,'addressed_texts':len(addresses),'crosses':3,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0138.step';pdf=ROOT/'SPURV-0138.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('diameter1','diameter2','diameter3','shoulder1','shoulder2','socket_size','socket_depth','socket_phase','socket_center','channel_size','counterbore_size','counterbore_depth','flat_start','flat_floor','gap','flat_side','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','no_D_hatch','wrong_detail_scale','wrong_station','wrong_flat','reverse_A','wrong_flat_length','wrong_socket_depth','wrong_bore_depth','wrong_channel','wrong_counterbore','wrong_AF','wrong_socket_ra','wrong_journal_ra','small_labels','wrong_phase_note','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (364.9,251.9,372.1,259.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
