"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,Side,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,70,0,40)),'bounds'
    assert len(s.Faces())==16,'face count'
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    cylinder=[];planes=[];cf={}
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax);pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            origin=(l.X() if axis[0]<.5 else 0,l.Y() if axis[1]<.5 else 0,l.Z() if axis[2]<.5 else 0)
            cylinder.append((c.Radius(),*origin,*axis,*bb,area));cf[round(c.Radius(),5)]=f
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        else:raise AssertionError('unexpected face type')
    from scipy.integrate import quad
    # Analytic independent area integrals for true trimmed cylinder surfaces.
    # X direction pocket: at each angle, vertical pocket removes axial length if z>=16.
    a=math.acos(-.5)
    removed_h=10*quad(lambda th:2*math.sqrt(196-(10*math.sin(th))**2),-a,a,epsabs=1e-8)[0]
    # Z direction pocket: side pocket removes height where |dy|<=10.
    q=math.asin(10/14)
    def overlap_z(dy):
        l=math.sqrt(max(0,100-dy*dy));return max(0,21+l-max(16,21-l))
    removed_v=14*2*quad(lambda th:overlap_z(14*math.sin(th)),-q,q,epsabs=1e-8,points=[-math.asin(math.sqrt(75)/14),math.asin(math.sqrt(75)/14)])[0]
    half=math.sqrt(192);seg=16**2*math.acos(8/16)-8*half;floorseg=14**2*math.acos(math.sqrt(75)/14)-math.sqrt(75)*math.sqrt(196-75)
    expected=[(10,0,35,21,1,0,0,0,52,25,45,11,31,2*math.pi*10*52-removed_h),(16,75,0,48,0,1,0,75-half,75+half,0,70,32,40,16*2*math.acos(8/16)*70),(6,12,12,0,0,0,1,6,18,6,18,34,40,2*math.pi*6*6),(14,30,35,0,0,0,1,16,44,21,49,16,40,2*math.pi*14*24-removed_v),(4,12,12,0,0,0,1,8,16,8,16,0,34,2*math.pi*4*34)]
    assert len(cylinder)==5 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),('trimmed cylinders',cylinder,expected)
    expected_p=[(0,0,0,70,0,40,2800-math.pi*100),(0,100,0,0,0,40,4000-seg),(0,75-half,0,70,40,40,(75-half)*70-math.pi*(196+36)),(0,100,0,70,0,0,7000-math.pi*16),(0,100,70,70,0,40,4000-seg),(100,100,0,70,0,40,2800),(75+half,100,0,70,40,40,(25-half)*70),(19,41,35+math.sqrt(75),49,16,16,floorseg),(19,41,21,35-math.sqrt(75),16,16,floorseg),(52,52,25,45,11,31,math.pi*100),(6,18,6,18,34,34,math.pi*(36-16))]
    assert len(planes)==11 and all(any(eq(a,b,t=.0004) for a in planes) for b in expected_p),'planes: split blind floor and independent stepped hole'
    common=[e for e in cf[10].Edges() if any(e.isSame(k) for k in cf[14].Edges())]
    assert len(common)==4 and all(e.geomType()=='BSPLINE' for e in common),'four real common intersection curves'
    curves=[]
    for e in common:
        # Numerical independent analytic surface residuals along actual intersection edge.
        pp=[e.positionAt(i/20) for i in range(21)]
        res=max(max(abs((q.y-35)**2+(q.z-21)**2-100),abs((q.x-30)**2+(q.y-35)**2-196)) for q in pp)
        assert res<.0005,('intersection curve deviates from either cylinder',res)
        curves.append({'length_mm':e.Length(),'max_squared_radius_residual':res})
    witnesses=[((30,35,39),False),((30,35,10.9),True),((30,35,11.1),False),((30,48,16.1),False),((30,48,15.9),True),((52.1,35,21),True),((51.9,35,21),False),((10,45.1,21),True),((10,44.9,21),False),((21,35,30),False),((45,35,30),False),((45,35,32),True),((75,35,32.1),False),((75,35,31.9),True),((61.4,.1,39.9),False),((61,.1,39.9),True),((75,69.9,33),False),((12,12,.1),False),((17,12,34.1),False),((17,12,33.9),True),((18.1,12,39),True),((16.1,12,.1),True),((30,35,.1),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=100*70*40
    vi=quad(lambda dy:2*math.sqrt(196-dy*dy)*overlap_z(dy),-10,10,epsabs=1e-8,points=[-math.sqrt(75),math.sqrt(75)])[0]
    volume=bare-math.pi*(14**2*24+10**2*52)+vi-seg*70-math.pi*(4**2*34+6**2*6)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':16,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'intersection_volume_mm3':vi,'common_intersection_curves':curves,'split_floor_area_each_mm2':floorseg,'saddle_opening_width_ref_mm':2*half}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Корпус с седлом',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('100±0,2',(165.002,17.498)),('40±0,1',(42.298,74.997)),('70±0,2',(27.298,214.998)),('С R16±0,1',(178.001,27.323)),('8±0,1',(225.502,24.098)),('К1 ⌀28±0,1',(172.023,187.361)),('1',(117.5,248.598)),('К2 ⌀20±0,1',(452.024,46.557)),('21±0,1',(484.298,93.999)),('Ra 3,2',(462.764,99.398)),('52±0,1',(392.001,224.498)),('24±0,1',(385.298,266.997)),('Ra 1,6',(435.518,235.398)),('Ra 3,2',(523.764,136.398)),('⌀12±0,1',(89.0,293.498)),('⌀8±0,1',(89.002,389.498)),('6±0,1',(45.298,310.999)),('Центры, мм',(505.707,42.098)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[497,519,552,585];ys=[48,59,70,81,92,103]
        rows=[('Элем.','X±0,1','Y±0,1'),('К1','30','35'),('К2','—','см. К1'),('С','75','—'),('1','12','12')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+6.176)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',330),('    линейных ±0,2 мм, углов ±1°.',335),('2. X вправо, Y вверх от левого нижнего угла вида сверху.',340),('3. Оси карманов К1 и К2 в плоскости А-А.',345),('4. Седло С сквозное вдоль Y. Отв. 1 сквозное.',350),('5. Заусенцы удалить. Не для производства.',355)]
        textnorm=check_text_norm(p,[('А-А',(440,135)),('Б-Б',(467,237)),('В-В',(165,300)),('А',(45,232)),('А',(282,232)),('Б',(140,141)),('Б',(140,293)),('В',(45,278)),('В',(282,278))],('100±0,2',(165.002,18.4)),TT)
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
        for x,y,k,w,shelf in [(452,103,1,.22,True),(425,239,1,.22,True),(513,140,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'
        for t,d in [((45,215),(0,-1)),((282,215),(0,-1)),((125,139),(-1,0)),((125,291),(-1,0)),((45,261),(0,-1)),((282,261),(0,-1))]:arrow_at(t,d)
        for l,r in [((65,20),(265,20)),((340,227),(444,227)),((77,296),(101,296)),((81,392),(97,392))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((45,35),(45,115)),((30,145),(30,285)),((215,35),(215,51)),((487,73),(487,115)),((388,243),(388,291)),((48,305),(48,317))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        assert exact((382,243),(390,243),thin),'actual upper reference vertical pocket floor'
        q=math.radians(-40);tip=front((75+16*math.sin(q),48-16*math.cos(q)));bend=front((75+7*math.sin(q),48-7*math.cos(q)))
        for tip,bend in [(tip,bend),(top((30+14*math.cos(math.radians(35)),35+14*math.sin(math.radians(35)))),top((30+22*math.cos(math.radians(35)),35+22*math.sin(math.radians(35))))),(top((12+6/math.sqrt(2),12+6/math.sqrt(2))),(107,251)),(Side((-35+10/math.sqrt(2),21+10/math.sqrt(2))),Side((-35+17/math.sqrt(2),21+17/math.sqrt(2)))),(Side((-35+10/math.sqrt(2),21-10/math.sqrt(2))),(443,103)),(B((49,30)),(416,239)),(A((75+16*math.sin(math.radians(35)),48-16*math.cos(math.radians(35)))),(504,140))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x in cols:assert exact((x,48),(x,103),thin),'table column'
        for y in ys:assert exact((497,y),(585,y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [top((30,35)),top((12,12)),Side((-35,21)),(400,179),(410,281)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,side,a,b,c=views(s);grid={}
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
        pts=[sampled(f,front),sampled(t,top),sampled(side,Side),sampled(a['full'],A),sampled(b['full'],B),sampled(c['full'],C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(459,199,476,215),'A_intersection_void':(390,168,396,176),'A_horizontal_void':(352,178.5+3,365,190),'A_saddle_void':(485,144,495,150),'B_material':(360,255,372,270),'B_intersection_void':(412,268,418,276),'C_material':(130,345,145,360),'C_hole_void':(83,345,86,360),'C_cb_void':(79,308,83,314)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_intersection_void','A_horizontal_void','A_saddle_void','B_intersection_void','C_hole_void','C_cb_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':10,'addressed_texts':len(addresses),'table_cells':15,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':5,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0151.step';pdf=ROOT/'SPURV-0151.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('length','width','height','v_x','v_y','v_d','v_depth','h_y','h_z','h_d','h_depth','no_intersection','saddle_x','saddle_r','saddle_depth','mount_x','mount_y','mount_d','cb_d','cb_depth','cb_side','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','small_labels','wrong_height','wrong_saddle_r','wrong_saddle_depth','wrong_v_d','wrong_h_d','wrong_h_z','wrong_h_ra','reverse_A','wrong_h_depth','wrong_v_depth','wrong_v_ra','wrong_saddle_ra','wrong_cb_d','wrong_mount_d','wrong_cb_depth','wrong_saddle_x','wrong_mount_y','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (359.9,254.9,372.1,270.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
