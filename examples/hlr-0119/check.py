"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-50,62,-50,50,0,28)),'bounds'
    assert len(s.Faces())==23,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            if axis[2]>.9999:center=(l.X(),l.Y())
            elif axis[0]>.9999:center=(l.Y(),l.Z())
            else:raise AssertionError('unexpected cylinder direction')
            cylinder.append((c.Radius(),*axis,*center,*bb))
        elif f.geomType()=='PLANE':planes.append(f)
        else:raise AssertionError('unexpected face type')
    expected=[(50,0,0,1,0,0,-50,50,-50,50,0,12),(19,0,0,1,0,0,-19,19,-19,19,12,28),(10,0,0,1,0,0,-10,10,-10,10,4,28),(15,0,0,1,0,0,-15,15,-15,15,0,4),(10,1,0,0,0,12,42,62,-10,10,2,22),(4,1,0,0,0,12,52,62,-4,4,8,16),(3,0,0,1,25,-30,22,28,-33,-27,0,12),(3,0,0,1,-25,30,-28,-22,27,33,0,12)]
    assert len(cylinder)==8 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinder size, direction, axial and radial hole address/depth'
    assert len(planes)==15
    seat=[f for f in planes if abs(f.BoundingBox().zmin)<1e-7 and abs(f.BoundingBox().zmax)<1e-7]
    assert len(seat)==1 and abs(seat[0].Area()-math.pi*(50**2-15**2-2*3**2))<.001,'symmetric seating plane area'
    assert seat[0].Center().Length<1e-6,'seat center symmetry'
    records=[]
    for ang,end,w,z,k in [(30,42,8,16,.4),(145,44,6,14,.375)]:
        u=cq.Vector(math.cos(math.radians(ang)),math.sin(math.radians(ang)),0);v=cq.Vector(-u.y,u.x,0)
        ns=[];side=[];top=[]
        for f in planes:
            g=f.rotate((0,0,0),(0,0,1),-ang);b=g.BoundingBox();n=f.normalAt();p=f.Center()
            if abs(abs(n.dot(u))-1)<1e-7 and abs(b.xmin-end)<.00004 and abs(b.xmax-end)<.00004:
                assert eq((b.ymin,b.ymax,b.zmin,b.zmax),(-w/2,w/2,12,z)),'rib end station/width/height';ns.append(f)
            if abs(abs(n.dot(v))-1)<1e-7 and abs(abs(b.ymin)-w/2)<.00004 and abs(b.ymax-b.ymin)<.00004 and abs(b.xmax-end)<.00004:
                assert abs(b.xmin-math.sqrt(19**2-(w/2)**2))<.0001 and abs(b.zmin-12)<.00004,'rib side joins boss';side.append(f)
            target=(u*k+cq.Vector(0,0,1)).normalized()
            if abs(abs(n.dot(target))-1)<1e-7 and abs(b.xmax-end)<.00004:
                assert abs(p.z+k*p.dot(u)-(z+k*end))<.00004 and eq((b.ymin,b.ymax,b.zmin),(-w/2,w/2,z)),'rib actual top plane slope or end height';top.append(f)
        assert len(ns)==1 and len(side)==2 and len(top)==1,('rib actual end/side/top planes',ang,len(ns),len(side),len(top))
        records.append({'angle_deg':ang,'end_r':end,'width':w,'end_z':z,'slope':k,'actual_planes':4})
    def at(a,r,v,z):
        b=math.radians(a);return (r*math.cos(b)-v*math.sin(b),r*math.sin(b)+v*math.cos(b),z)
    witnesses=[(at(30,30,0,18),True),(at(30,30,0,22),False),(at(30,30,5,18),False),(at(145,32,0,17),True),(at(145,32,0,19.5),False),(at(145,32,4,17),False),((0,40,1),True),((0,0,2),False),((0,0,20),False),((12,0,2),False),((12,0,5),True),((58,0,12),False),((51,0,12),True),((58,5,12),True),((58,0,18),True),((25,-30,6),False),((-25,30,6),False),((25,-26,6),True),((-25,26,6),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    base=math.pi*50**2*12;boss=math.pi*19**2*16
    lug=math.pi*10**2*20-quad(lambda y:(math.sqrt(50**2-y*y)-42)*math.sqrt(10**2-y*y),-10,10)[0]
    ribs=sum(quad(lambda y:(end-math.sqrt(19**2-y*y))*(z-12)+k/2*(end-math.sqrt(19**2-y*y))**2,-w/2,w/2)[0] for end,w,z,k in [(42,8,16,.4),(44,6,14,.375)])
    volume=base+boss+lug+ribs-math.pi*(10**2*28+(15**2-10**2)*4+2*3**2*12+4**2*10)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume analytic',volume,props.Mass())
    return s,{'faces':23,'cylinders':cylinder,'planes':15,'rib_parameters':records,'seat_area_mm2':seat[0].Area(),'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Крышка ребристая',scale='1:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('⌀100±0,2',(100.001,86.498)),('62±0,1',(131.002,19.498)),('28±0,1',(27.298,55.997)),('12±0,1',(39.298,63.999)),('Р1',(156.501,139.598)),('Р2',(37.001,143.598)),('1',(151.5,227.598)),('2',(57,131.598)),('⌀38±0,1',(310.001,10.498)),('⌀20H7',(304.88,22.499)),('(+0,021)',(315.967,20.656)),('⌀30±0,1',(310.001,100.498)),('⌀20±0,1',(443.299,68.998)),('⌀8+0,15',(456.298,68.999)),('12±0,1',(177.298,63.999)),('10±0,1',(424.001,103.498)),('4±0,1',(130.298,320.998)),('Ra 1,6',(261.518,106.398)),('0,05',(249.502,208.5)),('Ra 6,3',(545.825,16.398)),('Сечение на r=32',(499.995,127.098)),('(2:1)',(259,19.098)),('(2:1)',(329,120.098)),('(2:1)',(519,119.098)),('(5:1)',(107.998,282.098)),('Рёбра: угол от +X против часовой стрелки на виде сверху',(389.99,217.098)),('r от оси; b ширина; z от нижней плоскости; уклон наружу Δz:Δr; угол уклона ±1°.',(305.651,259.098)),('Центры от оси: X вправо, Y вверх',(309.991,272.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Поверхность ⌀20H7: Ra 0,8.',328),('3. Цековка ⌀30: Ra 1,6; отверстие ⌀8: Ra 3,2.',334),('4. Отверстия 1 и 2 сквозные; дно ⌀8 плоское.',340),('5. Заусенцы удалить. Параметры литья не заданы.',346),('6. Не для производства.',352)]
        marks=[]
        ang=math.radians(30);u=(math.cos(ang),math.sin(ang))
        for k in (-60,60):marks.append((top((k*u[0],k*u[1])),(-u[1],-u[0]),'Б'))
        ang=math.radians(145);u=(math.cos(ang),math.sin(ang));v=(-u[1],u[0])
        for k in (-43,43):marks.append((top((32*u[0]+k*v[0],32*u[1]+k*v[1])),(-u[0],u[1]),'В'))
        labels=[('А-А',(240,20)),('Б-Б',(310,121)),('В-В',(500,120)),('Г',(96,283)),('Г',(366,108.5)),('А',(28,202)),('А',(172,202))]
        labels.extend((lab,(p0[0]-17*d0[0],p0[1]-17*d0[1]+2)) for p0,d0,lab in marks)
        textnorm=check_text_norm(p,labels,('⌀100±0,2',(100,87.4)),TT)
        import re
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        rows=[('Поз.','Угол±1°','r±0,1','b±0,1','z±0,1','Уклон'),('Р1','30°','42','8','16','2:5'),('Р2','145°','44','6','14','3:8')]
        xs=[230,255,319,381,435,489,550];ys=[222,232,242,252]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1))==v,('rib table cell',j,i,txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1)),v)
        rows=[('Поз.','X±0,1','Y±0,1','Диаметр'),('1','25','-30','⌀6+0,15'),('2','-25','30','⌀6+0,15')]
        xs=[230,254,296,338,389];ys=[277,287,297,307]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1))==v,('hole table cell',j,i,txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1)),v)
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
        for t,d0 in [((28,185),(0,-1)),((172,185),(0,-1))]+[(p0,d0) for p0,d0,_ in marks]:arrow_at(t,d0)
        horizontal=[((50,89),(150,89)),((100,22),(162,22)),((272,13),(348,13)),((290,25),(330,25)),((280,103),(340,103)),((414,106),(434,106))]
        vertical=[((30,42),(30,70)),((42,58),(42,70)),((446,49),(446,89)),((459,61),(459,77)),((180,58),(180,70)),((133,311),(133,331))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        tips=[]
        for ang,end,bd in [(30,42,(146,142)),(145,44,(45,146))]:
            a0=math.radians(ang);tips.append((top((end*math.cos(a0),end*math.sin(a0))),bd))
        for x,y,angle,bd in [(25,-30,-45,(144,230)),(-25,30,140,(64,134))]:
            a0=math.radians(angle);cx,cy=top((x,y));tips.append(((cx+3*math.cos(a0),cy-3*math.sin(a0)),bd))
        tips += [(A((-35,0)),(242,110)),(B((-30,0)),(264,207.5))]
        for tip,bend in tips:assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        cx,cy=A((13,4));r=14;tip=(cx+r/math.sqrt(2),cy+r/math.sqrt(2))
        assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail source circle'
        assert exact(tip,(358,110),thin) and not any(any(math.dist(tip,v)<.065 for v in vv) for vv in arrows),'detail source leader without arrow'
        crosses=[check_cross(p,xy) for xy in [(100,185),(125,215),(75,155)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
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
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),sampled({'sharp':c['section'],'silhouette':[]},C),[q for q in sampled(a['full'],D) if 70.5<q[0]<119.5 and 291.5<q[1]<335.5]]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(235,76,250,87),'A_bore_void':(298,50,305,60),'A_lug_void':(418,64,430,67),'B_long_rib':(360,154,370,162),'B_base':(360,184,373,190),'C_cross_rib':(497,158,503,166),'C_base':(465,180,480,189),'D_material':(110,315,117,328),'D_void':(85,317,95,325)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_base','C_cross_rib','C_base','D_material')) and all(dark[k]<.02 for k in ('A_bore_void','A_lug_void','B_long_rib','D_void')),('hatch or void/longitudinal rib',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':12,'addressed_texts':len(addresses),'table_cells':30,'crosses':3,'actual_text_layout':textnorm,'longitudinal_rib_unhatched':True,'transverse_rib_hatched':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0119.step';pdf=ROOT/'SPURV-0119.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('base_diameter','base_height','boss_diameter','boss_height','bore_diameter','cb_depth','cb_diameter','lug_x','lug_z','lug_diameter','lug_depth','lug_hole_d','rib1_angle','rib2_angle','rib1_width','rib2_width','rib1_end','rib2_end','rib1_slope','rib2_height','hole1_x','hole2_y','hole2_d'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('detail_missing','no_A_hatch','no_B_hatch','no_C_hatch','wrong_rib_hatch','wrong_caption','wrong_lug_x','wrong_base_h','reverse_A','wrong_bore','wrong_lug_d','wrong_lug_hole','wrong_lug_depth','wrong_cb_depth','wrong_base_ra','wrong_r1_angle','wrong_r2_end','wrong_r2_width','wrong_slope','wrong_mount_x','wrong_mount_tol','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-C.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (496.9,157.9,503.1,166.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'C transverse rib hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
