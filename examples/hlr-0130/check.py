"""Independent formed-cup wall/meridian geometry and printed addresses."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,right,A,B,D,E,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();ymax=math.sqrt(42**2-5**2);assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-42,36,-42,ymax,0,32)),'asymmetric flange bounds'
    assert len(s.Faces())==20,'face count'
    cylinder=[];planes=[];tori=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999 and abs(l.X())<1e-6 and abs(l.Y())<1e-6,'cylinders concentric'
            cylinder.append((c.Radius(),b.zmin,b.zmax,f.Area(),*bb))
        elif g=='TORUS':
            c=q.Torus();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999 and abs(l.X())<1e-6 and abs(l.Y())<1e-6,'torus axes concentric'
            tori.append((c.MajorRadius(),c.MinorRadius(),l.Z(),f.Area(),*bb))
        elif g=='PLANE':planes.append(f)
        else:raise AssertionError('unexpected face type')
    expected=[(r,6,28,2*math.pi*r*22-r*2*math.asin(3/r)*6,-r,r,-r,r,6,28) for r in (30,28)]
    assert len(cylinder)==4 and all(any(eq(a,b) for a in cylinder) for b in expected),'outer/inner actual wall, slot and height'
    flange=[a for a in cylinder if abs(a[0]-42)<1e-6]
    assert len(flange)==2 and all(eq(a[1:3],(30,32)) for a in flange),'real split asymmetric flange cylinder'
    arcarea=2*42*(2*math.pi-2*math.acos(36/42)-2*math.asin(5/42))
    assert abs(sum(a[3] for a in flange)-arcarea)<.001,'actual chord/notch split outer arc area'
    expected_t=[]
    for R0,r0,z,sign,rr,zmin,zmax in [(24,6,6,1,30,0,6),(24,4,6,1,28,2,6),(32,2,28,-1,32,28,30),(32,4,28,-1,32,28,32)]:
        area=2*math.pi*r0*(R0*math.pi/2+sign*r0)
        expected_t.append((R0,r0,z,area,-rr,rr,-rr,rr,zmin,zmax))
    assert len(tori)==4 and all(any(eq(a,b) for a in tori) for b in expected_t),'actual concentric quarter torus radii or stations'
    bb=lambda f:(f.BoundingBox().xmin,f.BoundingBox().xmax,f.BoundingBox().ymin,f.BoundingBox().ymax,f.BoundingBox().zmin,f.BoundingBox().zmax)
    q=math.sqrt(42**2-36**2);x0=math.sqrt(28**2-3**2);x1=math.sqrt(30**2-3**2)
    expected_p=[(-24,24,-24,24,0,0),(-24,24,-24,24,2,2),(-42,36,-42,ymax,30,30),(-42,36,-42,ymax,32,32),(36,36,-q,q,30,32),(5,5,36,ymax,30,32),(-5,-5,36,ymax,30,32),(-5,5,36,36,30,32),(x0,30,-3,3,12,12),(x0,30,-3,3,18,18),(x0,x1,3,3,12,18),(x0,x1,-3,-3,12,18)]
    assert len(planes)==12 and all(any(eq(bb(f),b) for f in planes) for b in expected_p),'bottom/flange planes, chord/notch and side slot addresses'
    # Independent planar sector/slot areas and thickness witnesses.
    cap=42**2*math.acos(36/42)-36*math.sqrt(42**2-36**2)
    notch=quad(lambda x:math.sqrt(42**2-x*x)-36,-5,5)[0]
    flange_area=math.pi*(42**2-32**2)-cap-notch
    for z,area in [(0,math.pi*24**2),(2,math.pi*24**2),(30,flange_area),(32,flange_area)]:
        f=[f for f in planes if abs(f.BoundingBox().zmin-z)<1e-7 and abs(f.BoundingBox().zmax-z)<1e-7]
        assert len(f)==1 and abs(f[0].Area()-area)<.002,('actual planar bottom/flange face area',z,[g.Area() for g in f],area)
    bottom_z=sorted(f.BoundingBox().zmin for f in planes if abs(f.BoundingBox().zmax-f.BoundingBox().zmin)<1e-7 and f.BoundingBox().zmin<3)
    flange_z=sorted(f.BoundingBox().zmin for f in planes if abs(f.BoundingBox().zmax-f.BoundingBox().zmin)<1e-7 and f.BoundingBox().zmin>29)
    wall_r=sorted(c[0] for c in cylinder if c[1]<7);lower_r=sorted(c[1] for c in tori if c[2]<10);upper_r=sorted(c[1] for c in tori if c[2]>20)
    groups={k:round(p[1]-p[0],8) for k,p in [('bottom',bottom_z),('cylindrical_wall',wall_r),('flange',flange_z),('bottom_bend',lower_r),('flange_bend',upper_r)]};assert all(abs(x-2)<1e-6 for x in groups.values())
    def at(c,z,r,a):a=math.radians(a);return (0,-(c+r*math.cos(a)),z+r*math.sin(a))
    witnesses=[((0,0,1),True),((0,0,2.1),False),((0,0,-.1),False),((0,-29,15),True),((0,-27.9,15),False),((0,-30.1,15),False),((29,0,15),False),((-29,0,15),True),((29,0,10),True),((29,0,20),True),((29,4,15),True),((0,-37,31),True),((0,-37,29.8),False),((0,-37,32.2),False),((37,0,31),False),((35.5,0,31),True),((0,38,31),False),((6,38,31),True),((0,35,31),True),((0,0,20),False),(at(24,6,5,-45),True),(at(24,6,3.9,-45),False),(at(24,6,6.1,-45),False),(at(32,28,3,135),True),(at(32,28,1.9,135),False),(at(32,28,4.1,135),False)]
    for p,w in witnesses:assert bool(s.isInside(cq.Vector(*p),1e-6))==w,('local thickness/material/cavity witness',p)
    outer=lambda z:24+math.sqrt(36-(z-6)**2)
    inner=lambda z:24+math.sqrt(16-(z-6)**2)
    top_in=lambda z:32-math.sqrt(16-(z-28)**2)
    top_out=lambda z:32-math.sqrt(4-(z-28)**2)
    raw=math.pi*(quad(lambda z:outer(z)**2,0,2)[0]+quad(lambda z:outer(z)**2-inner(z)**2,2,6)[0]+22*(30**2-28**2)+quad(lambda z:top_out(z)**2-top_in(z)**2,28,30)[0]+quad(lambda z:42**2-top_in(z)**2,30,32)[0])
    slot=6*quad(lambda y:math.sqrt(30**2-y*y)-math.sqrt(28**2-y*y),-3,3)[0]
    vol=raw-2*(cap+notch)-slot
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(vol-props.Mass())<.005,('analytical formed volume',vol,props.Mass())
    return s,{'faces':20,'cylinders':cylinder,'tori':tori,'planes':12,'actual_thickness_mm_by_area':groups,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':vol,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass(),'forming_process_confirmed':False}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Чашка вытяжная',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('32±0,1',(24.298,67.999)),('⌀60±0,1',(125.001,112.498)),('36±0,1',(161,129.498)),('10±0,1',(125.001,165.498)),('36±0,1',(213.298,194)),('R42±0,2',(40.733,301.137)),('6±0,1',(500.001,168.498)),('6±0,1',(522.299,189.999)),('12±0,1',(537.298,207.999)),('⌀56*',(364.999,36.498)),('2±0,1',(225.298,379.998)),('R4±0,2',(238.966,345.527)),('R6*',(297.971,386.539)),('R2±0,2',(391.744,381.084)),('R4*',(340.273,347.142)),('Ra 6,3',(545.825,16.398)),('(5:1)',(282.998,332.098)),('(5:1)',(379.998,332.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Толщина постоянная по профилю; см. Г.',328),('3. Размеры со * справочные.',334),('4. Вырез симметричен X=0; прорезь — Y=0.',340),('5. Внутренняя цилиндрическая стенка: Ra 3,2.',346),('6. Заусенцы удалить. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(280,35)),('Б-Б',(320,165)),('В',(500,145)),('В',(228,109)),('Г',(270,333)),('Д',(367,333)),('Г',(447,132.5)),('Д',(458,36.5)),('Б',(31,53)),('Б',(210,53)),('А',(33,247)),('А',(230,247))],('⌀60±0,1',(125,113.4)),TT)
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
        for t,d0 in [((31,70),(0,1)),((210,70),(0,1)),((33,230),(0,-1)),((230,230),(0,-1))]:arrow_at(t,d0)
        horizontal=[((65,115),(185,115)),((125,132),(197,132)),((115,168),(135,168)),((494,171),(506,171)),((309,39),(421,39))]
        vertical=[((27,36),(27,100)),((216,158),(216,230)),((525,184),(525,196)),((540,196),(540,220)),((228,375),(228,385))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        tip=(207,115);tail=(222,115);head=5.5;ux,uy=-1,0;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
        expected=[tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)]
        assert exact(tail,tip,thin) and any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),'displaced view arrow physical size and direction'
        tips=[]
        for c,r,a,off in [(top((0,0)),84,-135,104),(D((24,6)),20,-45,-10),(D((24,6)),30,-45,48),(E((32,28)),10,135,-12),(E((32,28)),20,135,36)]:
            a=math.radians(a);dx,dy=math.cos(a),-math.sin(a);tips.append(((c[0]+r*dx,c[1]+r*dy),(c[0]+off*dx,c[1]+off*dy)))
        for tip,bend in tips:assert exact(tip,bend,thin),('leader/radius address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for center,r,angle,bend in [(A((27,3)),14,45,(439,134)),(A((30.5,30)),13,-45,(450,38))]:
            cx,cy=center;a=math.radians(angle);tip=(cx+r*math.cos(a),cy+r*math.sin(a))
            assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail source circle'
            assert exact(tip,bend,thin) and not any(any(math.dist(tip,v)<.065 for v in vv) for vv in arrows),'detail source leader without arrow'
        crosses=[check_cross(p,xy) for xy in [(125,230),(320,235)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,r,a,b=views(s);grid={}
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
        pts=[sampled(f,front),sampled(t,top),sampled(r,right),sampled(a['full'],A),sampled({'sharp':b['section'],'silhouette':[]},B),[q for q in sampled(a['full'],D) if 250.5<q[0]<289.5 and 345.5<q[1]<389.5],[q for q in sampled(a['full'],E) if 350.5<q[0]<384.5 and 350.5<q[1]<384.5]]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_bottom':(350,117,360,119),'A_cavity':(355,90,360,105),'A_slot_void':(422,86,424,92),'A_wall':(306,86,308,92),'B_wall':(261,226,263,231),'B_slot_void':(378,231,379,233),'B_cavity':(335,210,345,215),'D_lower_bend':(270,373,273,376),'E_upper_bend':(361,363,365,369)}.items()}
        assert all(dark[k]>.025 for k in ('A_bottom','A_wall','B_wall','D_lower_bend','E_upper_bend')) and all(dark[k]<.02 for k in ('A_cavity','A_slot_void','B_slot_void','B_cavity')),('section hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':10,'addressed_texts':len(addresses),'crosses':2,'actual_text_layout':textnorm,'actual_radius_leaders':5,'reference_inner_diameter_and_paired_radii':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0130.step';pdf=ROOT/'SPURV-0130.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('thickness','diameter','height','bottom_radius','top_radius','flange_radius','chord_x','notch_width','notch_root','notch_shift','slot_width','slot_height','slot_bottom','slot_shift','slot_side','bottom_thick','wall_thick'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('detail_missing','missing_right','no_A_hatch','no_B_hatch','wrong_caption','wrong_diameter','small_view_arrow','reverse_B','reverse_A','wrong_chord','wrong_notch_width','wrong_notch_root','wrong_flange_r','wrong_slot_width','wrong_slot_height','wrong_slot_z','wrong_ref_d','wrong_thickness','bad_radius_arrow','wrong_bottom_r','wrong_ref_bottom','wrong_top_r','wrong_ref_top','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (260.9,225.9,263.1,231.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B wall hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
