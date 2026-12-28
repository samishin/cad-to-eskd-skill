"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,106,-24,24,-24,24)),'bounds'
    assert len(s.Faces())==20,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),*axis,*bb))
        elif f.geomType()=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    expected=[(20,1,0,0,0,32,-20,20,-20,20),(24,1,0,0,32,62,-24,24,-24,24),(17,1,0,0,62,106,-17,17,-17,17),(3,0,1,0,83,89,-13,-5,1,7)]
    assert len(cylinder)==4 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinders axial stations or hole address and depth'
    root=math.sqrt(24**2-5**2);flat2=math.sqrt(17**2-13**2)
    expected_p=[(32,32,-24,24,-24,24),(62,62,-24,24,-24,24),(39,39,-24,-19,-5,5),(39,55,-root,-19,-5,-5),(55,55,-24,-19,-5,5),(39,55,-root,-19,5,5),(39,55,-19,-19,-5,5),(28,28,-12,12,16,20),(4,28,-12,12,16,16),(4,4,-12,12,16,20),(0,0,-20,20,-20,20),(106,106,-17,17,-17,17),(68,68,-17,-13,-flat2,flat2),(68,102,-13,-13,-flat2,flat2),(102,102,-17,-13,-flat2,flat2),(83,89,-5,-5,1,7)]
    assert len(planes)==16 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes: flats, pocket, blind hole floor'
    witnesses=[((16,0,18),False),((16,0,15),True),((16,18,0),True),((2,0,18),True),((30,0,18),True),((80,-15,0),False),((80,-12,0),True),((80,15,0),True),((64,-15,0),True),((104,-15,0),True),((47,-22,0),False),((47,-18,0),True),((47,-22,6),True),((86,-9,4),False),((86,-4,4),True),((86,-9,0),True),((82,-9,4),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=math.pi*(20**2*32+24**2*30+17**2*44)
    seg=lambda r,d:r*r*math.acos(d/r)-d*math.sqrt(r*r-d*d)
    pocket=16*quad(lambda z:math.sqrt(576-z*z)-19,-5,5)[0]
    vol=bare-24*seg(20,16)-34*seg(17,13)-pocket-math.pi*9*8
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(vol-props.Mass())<.005,('volume by independent integration',vol,props.Mass())
    return s,{'faces':20,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':vol,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Вал опорный',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('106±0,2',(160.001,22.499)),('32±0,1',(86.001,36.498)),('30±0,1',(148.001,36.498)),('⌀40h6',(35.298,108.162)),('(-0,016)',(36.206,97.14)),('⌀34h7',(277.298,108.365)),('(-0,025)',(278.206,97.148)),('⌀48±0,1',(146.298,228.997)),('4±0,1',(58.002,301.098)),('24±0,1',(86.003,316.498)),('36±0,05',(411.298,114.999)),('Ra 3,2',(397.764,49.398)),('А',(47,52.598)),('0,05',(316.502,49.5)),('А',(327.5,49.5)),('6±0,1',(184.001,304.098)),('34±0,1',(224.001,316.498)),('13±0,05',(501,163.498)),('Ra 1,6',(440.519,139.398)),('Ra 0,8',(104.845,44.398)),('Ra 1,6',(296.518,170.398)),('7±0,1',(125.001,156.098)),('16±0,1',(148,173.498)),('10±0,1',(176.298,102.999)),('19±0,1',(437.298,265)),('Ra 3,2',(405.764,302.398)),('⌀6+0,1',(253.5,60.599)),('24±0,1',(202.003,184.498)),('4±0,1',(249.298,98.998)),('8±0,1',(561.298,263.998)),('Ra 6,3',(545.825,16.398))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Выборка симметрична относительно осевой плоскости.',328),('3. Отверстие ⌀6 глухое, дно плоское.',334),('4. Лыски расположены под углом 90° друг к другу.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(349,42)),('Б-Б',(514,42)),('В-В',(435,185)),('А',(71,59)),('А',(71,151)),('Б',(241,204)),('Б',(241,284)),('В',(45,78)),('В',(291,78))],('106±0,2',(160,23.4)),TT)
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
        for t,d in [((86,57),(1,0)),((86,149),(1,0)),((226,202),(-1,0)),((226,282),(-1,0)),((45,95),(0,1)),((291,95),(0,1))]:arrow_at(t,d)
        horizontal=[((54,25),(266,25)),((54,39),(118,39)),((118,39),(178,39)),((62,319),(110,319)),((190,319),(258,319)),((488,166),(514,166)),((132,176),(164,176)),((178,187),(226,187))]
        vertical=[((38,63),(38,143)),((280,69),(280,137)),((149,194),(149,290)),((414,79),(414,151)),((179,93),(179,113)),((440,246),(440,284)),((252,95),(252,103)),((564,256),(564,272))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('diameter line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        for a,b,y in [(54,62,304),(178,190,307),(118,132,159)]:
            assert exact((a-5,y),(b+5,y),thin),'short dimension line';arrow_at((a,y),(1,0));arrow_at((b,y),(-1,0))
        for tip,bend in [(A((0,16)),(378,53)),(A((-5,16)),(337,48.5)),(B((-13,-7)),(460,143)),(front((30,20)),(85,48)),(front((104,-17)),(277,174)),(C((46,-19)),(425,306)),((226+6/math.sqrt(2),95-6/math.sqrt(2)),(241,63))]:
            assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [(349,111),(514,111),(226,95)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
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
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),sampled(c['full'],C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(333,113,342,132),'A_removed':(360,74,364,77),'B_material':(526,112,537,126),'B_blind_void':(491,99,500,108),'C_material':(360,256,376,269),'C_pocket_void':(430,287,437,290),'C_hole_void':(498,258,504,270)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_removed','B_blind_void','C_pocket_void','C_hole_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':19,'addressed_texts':len(addresses),'crosses':3,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0104.step';pdf=ROOT/'SPURV-0104.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('fit1_diameter','fit2_diameter','shoulder1','shoulder2','flat1_offset','flat1_floor','flat1_angle','flat2_offset','flat2_floor','pocket_offset','pocket_floor','pocket_width','hole_x','hole_z','hole_diameter','hole_depth'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','wrong_caption','wrong_shoulder','wrong_fit1','wrong_fit2','reverse_A','wrong_flat1_length','wrong_flat1_floor','wrong_flat1_ra','wrong_flat2_floor','wrong_flat2_ra','wrong_pocket_length','wrong_pocket_floor','wrong_hole_diameter','wrong_hole_x','wrong_depth','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (525.9,111.9,537.1,126.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
