"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,Right,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,80,-26,30,-20,24)),'bounds'
    assert len(s.Faces())==27,'face count'
    cylinder=[];planes=[]
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax);pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            origin=(l.X() if axis[0]<.5 else 0,l.Y() if axis[1]<.5 else 0,l.Z() if axis[2]<.5 else 0)
            cylinder.append((c.Radius(),*origin,*axis,*bb,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        else:raise AssertionError('unexpected face type')
    expected=[(3,0,-12,-8,1,0,0,0,12,-15,-9,-11,-5,2*math.pi*3*12),(4,50,-4,0,0,0,1,46,54,-8,0,-14,18,2*math.pi*4*32),(3.5,32,0,2,0,1,0,28.5,35.5,-20,23,-1.5,5.5,2*math.pi*3.5*43),(6,0,12,-6,1,0,0,76,80,6,18,-12,0,2*math.pi*6*4),(4,0,12,-6,1,0,0,66,76,8,16,-10,-2,2*math.pi*4*10)]
    assert len(cylinder)==5 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),'independent channel and mount cylinder addresses/axis/depth'
    fv=[(-26,-20),(18,-20),(30,-8),(30,14),(14,24),(-16,24),(-26,12)]
    bv=[(-20,-14),(14,-14),(23,-5),(23,10),(10,18),(-11,18),(-20,8)]
    def area(poly):return .5*abs(sum(y*z1-y1*z for (y,z),(y1,z1) in zip(poly,poly[1:]+poly[:1])))
    FA,BA=area(fv),area(bv)
    cap=[(-13.7,15),(14.875,15),(10,18),(-11,18)]
    cap_area=area(cap)
    expected_p=[]
    for i,(p,q) in enumerate(zip(fv,fv[1:]+fv[:1])):
        expected_p.append((0,16,min(p[0],q[0]),max(p[0],q[0]),min(p[1],q[1]),max(p[1],q[1]),16*math.dist(p,q)))
    for i,(p,q) in enumerate(zip(bv,bv[1:]+bv[:1])):
        length=math.dist(p,q);w=64;subtract=0
        if i==0:subtract=math.pi*16
        if i==2 or i==6:subtract=math.pi*3.5**2
        if i==3:w-=20*3/8
        if i==4:w=44;subtract=math.pi*16
        if i==5:w-=20*3/10
        expected_p.append((16,60 if i==4 else 80,min(p[0],q[0]),max(p[0],q[0]),min(p[1],q[1]),max(p[1],q[1]),w*length-subtract))
    expected_p.extend([(0,0,-26,30,-20,24,FA-math.pi*9),(16,16,-26,30,-20,24,FA-BA),(80,80,-20,23,-14,15,BA-cap_area-math.pi*36),(12,12,-15,-9,-11,-5,math.pi*9),(66,66,8,16,-10,-2,math.pi*16),(76,76,6,18,-12,0,math.pi*(36-16)),(60,60,-13.7,14.875,15,18,cap_area),(60,80,-13.7,14.875,15,15,20*(14.875+13.7))])
    assert len(planes)==22 and all(any(eq(a,b,t=.0004) for a in planes) for b in expected_p),'polygon planar addresses, independent side/floor/step areas'
    # Actual polygon vertices on the two section planes, not just bounding box.
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    section_vertices=[]
    for station,nom in [(8,fv),(50,bv)]:
        op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(station,0,0),gp_Dir(1,0,0)),False);op.Build();assert op.IsDone()
        vv=[(v.Center().y,v.Center().z) for v in cq.Shape.cast(op.Shape()).Vertices()]
        assert all(any(eq(q,p,t=.0004) for q in vv) for p in nom),'actual section polygon corners'
        section_vertices.append({'x':station,'addressed_vertices':nom,'observed_vertices':vv})
    witnesses=[((11.9,-12,-8),False),((12.1,-12,-8),True),((0.1,-12,-4.9),True),((66.1,12,-6),False),((65.9,12,-6),True),((76.1,17,-6),False),((75.9,17,-6),True),((80-0.1,18.1,-6),True),((32,-19.9,2),False),((32,22.9,2),False),((32,0,5.4),False),((32,0,5.6),True),((50,-4,17.9),False),((50,-4,-13.9),False),((54.1,-4,0),True),((50,.1,0),True),((40,-4,0),True),((60.1,0,15.1),False),((59.9,0,15.1),True),((60.1,0,14.9),True),((0.1,-25.9,-19.9),True),((16.1,-25,0),False),((16.1,-19.9,0),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    volume=FA*16+BA*64-cap_area*20-math.pi*(3.5**2*43+4**2*32+3**2*12+4**2*10+6**2*4)
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':27,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'flange_area_mm2':FA,'body_area_mm2':BA,'step_cap_area_mm2':cap_area,'section_vertices':section_vertices,'channel_x_gap_mm':46-35.5,'mount_blind_depths_mm':[12,14]}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Адаптер многогранный',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('(1:1)',(120.998,189.098)),('(1:1)',(120.998,274.098)),('80±0,2',(255.003,24.498)),('16±0,1',(191,37.498)),('20±0,1',(315.003,37.498)),('3±0,1',(357,57.098)),('К1 ⌀7±0,1',(271.5,81.598)),('Ra 1,6',(260.518,120.398)),('К2 ⌀8±0,1',(308.503,233.598)),('Ra 3,2',(262.764,273.398)),('2 ⌀12±0,1',(70.001,82.598)),('⌀8±0,1',(70.502,122.598)),('1 ⌀6±0,1',(448.999,151.598)),('12±0,1',(66.001,252.498)),('14±0,1',(67.001,334.498)),('4±0,1',(62.002,345.098)),('Координаты вершин, мм',(522.922,48.15)),('Отклонения координат ±0,1',(525.528,140.15)),('Координаты осей, мм',(44.489,355.098)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        # 14 vertex labels must be near their actual section corners, not a generic column.
        fv=[(-26,-20),(18,-20),(30,-8),(30,14),(14,24),(-16,24),(-26,12)]
        bv=[(-20,-14),(14,-14),(23,-5),(23,10),(10,18),(-11,18),(-20,8)]
        for fn,nom,prefix in [(A,fv,'Ф'),(B,bv,'Т')]:
            for i,(y,z) in enumerate(nom):
                x0,y0=fn((y,z));m=math.hypot(y,z);off=4.5 if prefix=='Ф' and i in (2,3) else 6.5
                xy=(x0+off*y/m,y0-off*z/m+1.5-.824)
                assert any(q==prefix+str(i+1) and math.dist(qxy,xy)<.24 for q,qxy in traces),('vertex label address',prefix,i)
        cols1=[501,515,532,549,566,585];ys1=[54,64,74,84,94,104,114,124,134]
        rows1=[('№','Ф Y','Ф Z','Т Y','Т Z')]+[(str(i+1),str(y),str(z),str(yy),str(zz)) for i,((y,z),(yy,zz)) in enumerate(zip(fv,bv))]
        cols2=[25,49,100,151,202,265,345];ys2=[360,370,380,390,400,410]
        rows2=[('Элем.','X±0,1','Y±0,1','Z±0,1','Направление','Тип'),('К1','32','—','2','Y','Сквозной'),('К2','50','-4','—','Z','Сквозной'),('1','—','-12','-8','от X0','Глухое'),('2','—','12','-6','от X80','Глухое')]
        for cols,ys,rows in [(cols1,ys1,rows1),(cols2,ys2,rows2)]:
            for j,row in enumerate(rows):
                for i,text in enumerate(row):
                    xy=((cols[i]+cols[i+1])/2,ys[j]+6.176)
                    assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. X вправо от левого торца на главном виде.',322),('   Y вправо, Z вверх от пересечения осей А-А и Б-Б.',328),('3. Вершины соединены прямыми по порядку.',334),('4. Каналы К1, К2 независимые, сквозные.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(432,43)),('Б-Б',(432,184)),('В-В',(100,190)),('Г-Г',(100,275)),('А',(206,181)),('А',(206,305)),('Б',(290,64)),('Б',(290,142)),('В',(165,286)),('В',(345,286)),('Г',(165,204)),('Г',(345,204))],('80±0,2',(255.003,25.4)),TT)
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
        for x,y,k,w,shelf in [(250,124,1,.22,True),(252,277,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'
        assert not any(abs(a[1]-275)<.07 and abs(b[1]-275)<.07 and min(a[0],b[0])<401<max(a[0],b[0]) for a,b in thick),'B-B removed section must not contain flange rear contour'
        for t,d in [((191,179),(-1,0)),((191,303),(-1,0)),((275,62),(-1,0)),((275,140),(-1,0)),((165,269),(0,-1)),((345,269),(0,-1)),((165,221),(0,1)),((345,221),(0,1))]:arrow_at(t,d)
        for l,r in [((175,27),(335,27)),((175,40),(207,40)),((295,40),(335,40)),((60,255),(72,255)),((60,337),(74,337))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        assert exact((55,348),(69,348),thin),'short cb depth';arrow_at((60,348),(1,0));arrow_at((64,348),(-1,0))
        assert exact((347,60),(347,81),thin),'short step depth';arrow_at((347,69),(0,1));arrow_at((347,75),(0,-1))
        assert exact((60,322),(60,339),thin),'dimension from actual right end cb edge'
        for tip,bend in [(front((32+3.5/math.sqrt(2),2+3.5/math.sqrt(2))),(257,84)),(front((32-3.5/math.sqrt(2),2-3.5/math.sqrt(2))),(241,124)),(top((50+4/math.sqrt(2),-4+4/math.sqrt(2))),(294,236)),(top((50+4/math.sqrt(2),-4-4/math.sqrt(2))),(282,277)),(Right((12-6/math.sqrt(2),-6+6/math.sqrt(2))),(85,85)),(Right((12-4/math.sqrt(2),-6-4/math.sqrt(2))),(85,125)),(A((-12+3/math.sqrt(2),-8-3/math.sqrt(2))),(429,154))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for cols,ys in [(cols1,ys1),(cols2,ys2)]:
            for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin),'table column'
            for y in ys:assert exact((cols[0],y),(cols[-1],y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [front((32,2)),top((50,-4)),Right((12,-6)),Right((0,0)),A((-12,-8)),A((0,0)),B((0,0))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,right,a,b,c,d=views(s);grid={}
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
        bsection={'sharp':list(__import__('geometry').closed_loops(b['section'])),'silhouette':[]}
        pts=[sampled(f,front),sampled(t,top),sampled(right,Right),sampled(a['full'],A),sampled(bsection,B),sampled(c['full'],C),sampled(d['full'],D)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(440,75,455,90),'A_mount_void':(409,122,411,124),'B_material':(445,243,462,253),'B_channel_void':(420,215,428,225),'C_material':(110,218,122,230),'C_mount_void':(62,234,69,235),'C_cross_void':(91,222,93,224),'D_material':(90,304,100,313),'D_mount_void':(65,317,71,318),'D_cross_void':(107,307,109,309)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material','D_material')) and all(dark[k]<.02 for k in ('A_mount_void','B_channel_void','C_mount_void','D_mount_void','C_cross_void','D_cross_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':7,'addressed_texts':len(addresses),'table_cells':70,'vertex_labels':14,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':7,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0159.step';pdf=ROOT/'SPURV-0159.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('length','flange_length','flange_corner','body_corner','step_x','step_z','channel1_x','channel1_z','channel1_d','channel2_x','channel2_y','channel2_d','channel1_blind','mount1_y','mount1_z','mount1_depth','mount1_d','mount2_y','mount2_depth','mount2_d','cb_d','cb_depth','mirror','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','B_full_cut','no_C_hatch','no_D_hatch','small_labels','wrong_flange_length','wrong_step_x','wrong_step_z','wrong_channel1_d','wrong_channel1_ra','wrong_channel2_d','wrong_channel2_ra','wrong_cb_d','wrong_mount2_d','wrong_mount1_d','reverse_A','wrong_mount1_depth','wrong_mount2_depth','wrong_cb_depth','wrong_flange_vertex','wrong_body_vertex','wrong_channel1_x','wrong_channel2_y','wrong_mount2_y','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (444.9,242.9,462.1,253.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
