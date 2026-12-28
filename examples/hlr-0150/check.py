"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,Bottom,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,70,0,18)),'bounds'
    assert len(s.Faces())==13,'face count'
    cylinder=[];planes=[];spheres=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),l.X(),l.Y(),*axis,*bb,f.Area()))
        elif f.geomType()=='PLANE':planes.append((*bb,f.Area()))
        elif f.geomType()=='SPHERE':
            c=q.Sphere();l=c.Location();spheres.append((c.Radius(),l.X(),l.Y(),l.Z(),*bb,f.Area()))
        else:raise AssertionError('unexpected face type')
    expected=[(3,12,62,0,0,1,9,15,59,65,0,18,2*math.pi*3*18),(4,85,15,0,0,1,81,89,11,19,0,18,2*math.pi*4*18)]
    assert len(cylinder)==2 and all(any(eq(a,b) for a in cylinder) for b in expected),'independent hole centers, diameter and axis'
    u,v=math.sqrt(115),math.sqrt(203)
    expected_s=[(14,25,25,27,25-u,25+u,25-u,25+u,13,18,2*math.pi*14*5),(18,65,42,29,65-v,65+v,42-v,42+v,11,18,2*math.pi*18*7)]
    assert len(spheres)==2 and all(any(eq(a,b) for a in spheres) for b in expected_s),'true spherical radius, center, cap depth, opening boundary and area'
    expected_p=[(0,0,0,70,0,18,1260),(0,100,0,0,0,18,1800),(0,100,0,70,18,18,7000-math.pi*(115+203+9+16)),(0,100,70,70,0,18,1720),(0,100,0,70,0,0,6500-math.pi*25),(100,100,0,70,0,18,1160),(80,80,45,70,0,4,100),(80,100,45,70,4,4,500),(80,100,45,45,0,4,80)]
    assert len(planes)==9 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes: step and opening boundaries'
    witnesses=[((25,25,12.9),True),((25,25,13.1),False),((35.5,25,17.9),False),((36,25,17.9),True),((25,35.5,17.9),False),((25,36,17.9),True),((65,42,10.9),True),((65,42,11.1),False),((79,42,17.9),False),((79.5,42,17.9),True),((65,56,17.9),False),((65,56.5,17.9),True),((12,62,.1),False),((15.2,62,17.9),True),((85,15,.1),False),((89.2,15,17.9),True),((90,60,3.9),False),((90,60,4.1),True),((79.9,60,2),True),((90,44.9,2),True),((80.1,45.1,2),False),((25,25,.1),True),((65,42,.1),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=100*70*18
    caps=math.pi*(5**2*(14-5/3)+7**2*(18-7/3))
    holes=math.pi*(3**2+4**2)*18
    step=20*25*4
    volume=bare-caps-holes-step
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':13,'cylinders':cylinder,'planes':planes,'spheres':spheres,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'socket_mouth_diameters_mm':[2*u,2*v],'sphere_cap_volume_sum_mm3':caps}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Плита с лунками',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('100±0,2',(165.002,42.498)),('18±0,1',(43.298,91.999)),('70±0,2',(25.298,204.998)),('Л1',(76.5,196.598)),('Л2',(240.0,157.598)),('1',(112.0,160.598)),('2',(257.5,255.598)),('20±0,1',(520.003,178.498)),('25±0,1',(553.299,149.999)),('4±0,1',(287.502,316.098)),('Сфера R14±0,1',(361.499,185.455)),('Сфера R18±0,1',(373.999,243.383)),('5±0,1',(400.5,180.098)),('7±0,1',(420.501,235.098)),('Ra 1,6',(428.519,185.398)),('Ra 3,2',(452.764,238.398)),('Координаты от левого нижнего угла вида сверху, мм',(73.811,346.098)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[25,49,100,151,216,287];ys=[351,361,371,381,391,401]
        rows=[('Элем.','X±0,1','Y±0,1','Размер','Примечание'),('Л1','25','25','см. А-А','Лунка'),('Л2','65','42','см. Б-Б','Лунка'),('1','12','62','⌀6','Сквозное'),('2','85','15','⌀8','Сквозное')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+6.176)
                if i==3 and j in (3,4):xy=(180.64,ys[j]+6.098)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        # One-sided deviation: smaller superscript physically above nominal, no invisible zero entry.
        for j,dx in [(3,186.155),(4,186.201)]:
            xy=(dx,ys[j]+4.256)
            assert any(q=='+0,1' and math.dist(qxy,xy)<.12 for q,qxy in traces),'upper deviation address'
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q=='+0,1':assert 3.3<tr['size']/U<3.5,'superscript font size'
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. X вправо, Y вверх на виде сверху.',322),('3. Оси лунок нормальны к верхней плоскости.',328),('4. Лунки сферические, авторские.',334),('5. Отверстия 1, 2 сквозные.',340),('6. Заусенцы удалить.',346),('7. Не для производства.',352)]
        textnorm=check_text_norm(p,[('В',(440,22)),('А-А',(480,187)),('Б-Б',(520,242)),('Г-Г',(165,293)),('В',(178,124)),('А',(45,242)),('А',(282,242)),('Б',(36,174)),('Б',(292,174)),('Г',(55,168)),('Г',(275,168))],('100±0,2',(165.002,43.4)),TT)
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
        # Actual roughness signs: independent printed dimensions and stroke thickness.
        def rough_line(a,b,width):
            for dr in p.get_drawings():
                if abs((dr.get('width') or 0)/U-width)>.015:continue
                for it in dr['items']:
                    if it[0]!='l':continue
                    aa,bb=tuple((v.x/U,v.y/U) for v in it[1:])
                    if math.dist(a,aa)<.065 and math.dist(b,bb)<.065 or math.dist(a,bb)<.065 and math.dist(b,aa)<.065:return
            raise AssertionError(('roughness sign printed line',a,b,width))
        for x,y,k,w,shelf in [(418,189,1,.22,True),(442,242,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'
        for t,d in [((45,225),(0,-1)),((282,225),(0,-1)),((36,191),(0,1)),((292,191),(0,1)),((55,151),(0,-1)),((275,151),(0,-1))]:arrow_at(t,d)
        h=5.5*math.tan(math.radians(17.5/2));tri=[(165,116),(165-h,121.5),(165+h,121.5)]
        assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in tri) for vv in arrows),'additional view arrow physical geometry'
        assert exact((165,131),(165,116),thin),'additional view arrow shaft'
        for l,r in [((65,45),(265,45)),((500,181),(540,181))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((46,74),(46,110)),((28,135),(28,275)),((556,125),(556,175)),((390,192),(390,202)),((410,247),(410,261))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        assert exact((278,319),(278,341),thin),'short step depth';arrow_at((278,327),(0,1));arrow_at((278,335),(0,-1))
        assert exact((225,335),(280,335),thin),'correct step bottom reference'
        for e,fn,cx,zc in [((14,5),A,25,27),((18,7),B,-65,29)]:
            r,dep=e;ang=math.radians(-30);tip=fn((cx+r*math.sin(ang),zc-r*math.cos(ang)));bend=fn((cx+(r-6)*math.sin(ang),zc-(r-6)*math.cos(ang)))
            assert exact(tip,bend,thin),('sphere radius leader',r);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for fn,x,zc,r,end in [(A,25,27,14,(418,189)),(B,-65,29,18,(442,242))]:
            ang=math.radians(35);tip=fn((x+r*math.sin(ang),zc-r*math.cos(ang)));bend=(end[0]-9,end[1])
            assert exact(tip,bend,thin),('Ra sphere address',r);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x,y,r,deg,bend in [(25,25,math.sqrt(115),150,(84,199)),(65,42,math.sqrt(203),35,(231,160)),(12,62,3,-40,(105,163)),(85,15,4,-35,(251,258))]:
            q=math.radians(deg);tip=top((x+r*math.cos(q),y+r*math.sin(q)))
            assert exact(tip,bend,thin),'plan label address';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for a,b in [((390+2*math.sqrt(115),192),(388,192)),((410+2*math.sqrt(203),247),(408,247))]:assert exact(a,b,thin),'physical upper depth reference'
        for x in cols:assert exact((x,351),(x,401),thin),'table column'
        for y in ys:assert exact((25,y),(287,y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [top((25,25)),top((65,42)),top((12,62)),top((85,15)),Bottom((12,-62)),Bottom((85,-15))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,bot,a,b,c=views(s);grid={}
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
        pts=[sampled(f,front),sampled(t,top),sampled(bot,Bottom),sampled(a['full'],A),sampled(b['full'],B),sampled(c['full'],C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(405,211,422,221),'A_void':(392,194,398,198),'B_material':(429,267,445,278),'B_void':(412,250,419,255),'C_material':(130,311,150,324),'C_hole':(85,309,87,321),'C_step':(235,329,253,333)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_void','B_void','C_hole','C_step')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':8,'addressed_texts':len(addresses),'table_cells':25,'upper_deviations':2,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':6,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0150.step';pdf=ROOT/'SPURV-0150.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('length','width','height','radius1','radius2','depth1','depth2','socket1_x','socket2_y','swap_sockets','hole1_x','hole2_y','hole1_d','hole2_d','step_x','step_y','step_depth','cone_instead','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','small_labels','wrong_thickness','legacy_view_arrow','reverse_A','wrong_step_x','wrong_step_y','wrong_step_depth','wrong_radius1','wrong_radius2','wrong_depth1','wrong_depth2','wrong_ra','wrong_socket2_y','wrong_hole2','wrong_hole_tol','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (428.9,266.9,445.1,278.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
