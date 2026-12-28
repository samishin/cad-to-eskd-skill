"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-28,40,-28,28,0,3)),'bounds'
    assert len(s.Faces())==13,'face count'
    cylinder=[];planes=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),l.X(),l.Y(),*axis,*bb,f.Area()))
        elif f.geomType()=='PLANE':planes.append(bb)
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();cones.append((c.RefRadius(),l.X(),l.Y(),l.Z(),abs(c.SemiAngle()),*bb,f.Area()))
        else:raise AssertionError('unexpected face type')
    x1=math.sqrt(28**2-13**2);x2=math.sqrt(28**2-15**2);xi=math.sqrt(20**2-3**2)
    expected=[(6,34,-9,0,0,1,34,40,-15,-3,0,3,math.pi*6*3),(20,0,0,0,0,1,-20,xi,-20,20,0,3,20*3*(2*math.pi-2*math.asin(3/20))),(2.5,33,-9,0,0,1,30.5,35.5,-11.5,-6.5,0,3,2*math.pi*2.5*3),
    (28,0,0,0,0,1,-28,x1,-28,28,0,3,28*3*(2*math.pi-math.asin(13/28)-math.asin(15/28))),(5,34,8,0,0,1,34,39,3,13,0,3,math.pi*5*3),(2,34,8,0,0,1,32,36,6,10,0,2,2*math.pi*2*2)]
    assert len(cylinder)==6 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinder centers / arc extent / axial addresses'
    assert len(cones)==1 and eq(cones[0],(2,34,8,2,math.pi/4,31,37,5,11,2,3,5*math.pi*math.sqrt(2))),'upper hole chamfer position, angle, depth'
    expected_p=[(xi,34,-3,-3,0,3),(-28,40,-28,28,0,0),(-28,40,-28,28,3,3),(x2,34,-15,-15,0,3),(xi,34,3,3,0,3),(x1,34,13,13,0,3)]
    assert len(planes)==6 and all(any(eq(a,b) for a in planes) for b in expected_p),'tangent planar sides, opening, thickness'
    witnesses=[((24,0,1),False),((24,2.9,1),False),((24,3.1,1),True),((24,-3.1,1),True),((0,0,1),False),((-25,0,1),True),((-19.9,0,1),False),((-20.1,0,1),True),((38.9,8,1),True),((39.1,8,1),False),((39.9,-9,1),True),((40.1,-9,1),False),((34,8,1),False),((36.1,8,1),True),((36.1,8,2.7),False),((37.1,8,2.9),True),((33,-9,1),False),((35.6,-9,2.9),True),((25,13.1,1),False),((24,-15.1,1),False)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    from scipy.integrate import quad
    annulus=math.pi*(28**2-20**2)
    gap=quad(lambda y:math.sqrt(28**2-y*y)-math.sqrt(20**2-y*y),-3,3)[0]
    ears=sum(quad(lambda y:34-math.sqrt(28**2-y*y),a,b)[0]+math.pi*r*r/2 for a,b,r in [(3,13,5),(-15,-3,6)])
    holes=math.pi*(2**2+2.5**2)*3
    chamfer=math.pi*(2**2+2*3+3**2)/3-math.pi*2**2
    volume=(annulus-gap+ears)*3-holes-chamfer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':13,'cylinders':cylinder,'planes':planes,'cones':cones,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'ear_arc_angles_deg':[180,180],'nominal_reference_gap_mm':6,'hole_addresses':[[34,8],[33,-9]]}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Кольцо разрезное',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('R28±0,1',(57.133,53.858)),('R20±0,1',(63.789,150.025)),('3±0,05',(222.298,177.999)),('Ra 3,2',(98.764,176.398)),('6*',(472.298,130.0)),('1',(470.5,75.598)),('2',(477.5,203.598)),('⌀4+0,1',(200.001,252.098)),('⌀5+0,1',(65.999,301.098)),('(5:1)',(408.998,39.098)),('(10:1)',(369.999,230.098)),('1×45°',(426.5,227.598)),('Координаты от центра кольца, мм',(56.672,323.098)),('Ra 6,3',(545.825,16.398))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[25,45,89,127,169,209,249];ys=[329,339,349,359]
        rows=[('Ушко','X дуги±0,1','Y дуги±0,1','R±0,1','X отв.±0,1','Y отв.±0,1'),('1','34','8','5','34','8'),('2','34','-9','6','33','-9')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+6.176)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. Торцы ушек – полуокружности;',322),('   прямые стороны касательны к ним.',328),('3. X вправо, Y вверх на главном виде.',334),('4. Ra 3,2 на двух плоских сторонах.',340),('5. * Размер для справок.',346),('6. Заусенцы удалить. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(132,219)),('Б-Б',(132,270)),('В',(396,40)),('А',(55,111)),('А',(233,111)),('Б',(42,111)),('Б',(250,111)),('В',(250,53)),('Г',(235,220)),('Г',(357,231))],('R28±0,1',(57.133,54.76)),TT)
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
        for t,d in [((55,94),(0,-1)),((233,94),(0,-1)),((42,128),(0,1)),((250,128),(0,1))]:arrow_at(t,d)
        assert exact((225,176),(225,201),thin),'short thickness dimension'
        arrow_at((225,188),(0,1));arrow_at((225,194),(0,-1))
        assert exact((475,115),(475,145),thin),'gap reference dimension'
        arrow_at((475,115),(0,-1));arrow_at((475,145),(0,1))
        for a,b,y in [(196,204,255),(61,71,304)]:
            assert exact((a-5,y),(b+5,y),thin),('short diameter',a,b,y)
            arrow_at((a,y),(1,0));arrow_at((b,y),(-1,0))
        def E(p):return (357+10*(p[0]-34),270-10*p[1])
        for r,deg in [(28,135),(20,225)]:
            ang=math.radians(deg);tip=front((r*math.cos(ang),r*math.sin(ang)));bend=front(((r+10)*math.cos(ang),(r+10)*math.sin(ang)))
            assert exact(tip,bend,thin),('radial address',r);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for tip,bend in [(D((39,8)),(461,78)),(D((40,-9)),(469,206)),(E((36.5,2.5)),(397,230)),(top((-10,3)),(79,180))]:
            assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x in cols:assert exact((x,329),(x,359),thin),'table column'
        for y in ys:assert exact((25,y),(249,y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [front((0,0)),front((34,8)),front((33,-9)),D((34,8)),D((33,-9))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,a,b=views(s);grid={}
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
        detail1=[q for q in sampled(f,D) if 358.1<q[0]<457.9 and 30.1<q[1]<229.9]
        detail2=[q for q in sampled(a['full'],E) if 307.1<q[0]<411.9 and 230.1<q[1]<279.9]
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),detail1,detail2]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(80,233,93,237),'A_void':(111,233,121,237),'B_material':(80,285,91,289),'B_void':(111,285,121,289),'E_material':(312,245,323,259),'E_void':(345,254,352,265)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','E_material')) and all(dark[k]<.02 for k in ('A_void','B_void','E_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':4,'addressed_texts':len(addresses),'table_cells':18,'crosses':5,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0142.step';pdf=ROOT/'SPURV-0142.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('outer','inner','thickness','gap','ear1_x','ear2_x','ear1_r','ear2_r','hole1_x','hole2_x','hole2_y','hole1_d','hole2_d','chamfer','chamfer_side','mirror','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','wrong_scale','reverse_A','wrong_radius','wrong_thickness','wrong_face_ra','detail_missing','wrong_gap','wrong_hole1','wrong_hole2','detail_chamfer_missing','wrong_chamfer','wrong_r1','wrong_hole_center','small_labels','wrong_note','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-E.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (311.9,244.9,323.1,259.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'E hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
