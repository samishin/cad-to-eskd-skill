"""Profile-specific STEP/PDF checks. Not production certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,top,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-45,45,-34,34,0,18)),'bounds'
    assert len(s.Faces())==16,'face count'
    cylinder=[];planes=[];spheres=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),l.X(),l.Y(),*axis,*bb,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        elif f.geomType()=='SPHERE':
            c=q.Sphere();l=c.Location();spheres.append((c.Radius(),l.X(),l.Y(),l.Z(),*bb,area))
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction()
            cones.append((c.RefRadius(),abs(c.SemiAngle()),l.X(),l.Y(),l.Z(),abs(d.X()),abs(d.Y()),abs(d.Z()),*bb,area))
        else:raise AssertionError('unexpected face type')
    ex_c=[(22,-8,0,0,0,1,-30,14,-22,22,14,18,2*math.pi*22*4)];ex_n=[];removed=0;derived=[]
    nominal=[(30,-23,3,7,math.pi/4),(28,17,4,9,math.pi/4),(-33,-23,2.5,5.5,math.pi/3)]
    for x,y,r,rr,a in nominal:
        h=(rr-r)/math.tan(a);z=18-h
        ex_c.append((r,x,y,0,0,1,x-r,x+r,y-r,y+r,0,z,2*math.pi*r*z))
        ex_n.append((r,a,x,y,z,0,0,1,x-rr,x+rr,y-rr,y+rr,z,18,math.pi*(r+rr)*math.hypot(rr-r,h)))
        removed+=math.pi*r*r*z+math.pi*h*(r*r+r*rr+rr*rr)/3
        derived.append({'center_xy':[x,y],'depth_mm':h,'included_angle_deg':2*math.degrees(a)})
    assert len(cylinder)==4 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in ex_c),'actual independent through bores and step cylinder addresses'
    assert len(cones)==3 and all(any(eq(a,b,t=.0004) for a in cones) for b in ex_n),'actual countersinks: axes/centers, true cone angles, shoulder depths and areas'
    mouth=math.sqrt(2*18*5-25)
    assert len(spheres)==1 and eq(spheres[0],(18,-8,0,27,-8-mouth,-8+mouth,-mouth,mouth,9,14,2*math.pi*18*5),t=.0004),'actual spherical seat center/radius, extent and area'
    base=90*68-12*12/2
    ex_p=[(-45,45,-34,-34,0,18,90*18),(-45,-45,-34,34,0,18,68*18),(45,45,-34,22,0,18,56*18),(-45,33,34,34,0,18,78*18),(33,45,22,34,0,18,12*math.sqrt(2)*18),(-45,45,-34,34,0,0,base-math.pi*(3**2+4**2+2.5**2)),(-45,45,-34,34,18,18,base-math.pi*(22**2+7**2+9**2+5.5**2)),(-30,14,-22,22,14,14,math.pi*(22**2-mouth**2))]
    assert len(planes)==8 and all(any(eq(a,b,t=.0004) for a in planes) for b in ex_p),'actual plate corner/step planes and areas'
    # Actual cut corner vertices at intermediate thickness; not only bbox/area.
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,5),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
    vv=[(v.Center().x,v.Center().y) for v in cq.Shape.cast(op.Shape()).Vertices()]
    assert all(any(eq(a,b,t=.0004) for a in vv) for b in [(-45,-34),(45,-34),(45,22),(33,34),(-45,34)]),'actual clipped corner'
    witnesses=[((-8,0,8.9),True),((-8,0,9.1),False),((10,0,13.9),True),((10,0,14.1),False),((14.1,0,17),True),((13.9,0,17),False),((44,22,10),True),((44,24,10),False)]
    for u in (-10,-7,0,7,10):
        z=27-math.sqrt(18**2-u*u)
        witnesses.extend([((-8+u,0,z-.05),True),((-8+u,0,z+.05),False)])
    for x,y,r,rr,a in nominal:
        h=(rr-r)/math.tan(a);z=18-h/2;rad=(r+rr)/2
        witnesses.extend([((x+r-.05,y,.1),False),((x+r+.05,y,.1),True),((x+rad-.05,y,z),False),((x+rad+.05,y,z),True)])
    for p,w in witnesses:assert bool(s.isInside(cq.Vector(*p),1e-6))==w,('material witness',p)
    volume=base*18-math.pi*22**2*4-math.pi*5**2*(18-5/3)-removed
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('analytical volume',volume,props.Mass())
    return s,{'faces':16,'cylinders':cylinder,'planes':planes,'spheres':spheres,'cones':cones,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'sphere_mouth_d_derived_mm':2*mouth,'cone_depths_derived':derived,'section_vertices':vv}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Пластина присоединительная',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))




        addresses=[('90±0,2',(150,20.498)),('18±0,2',(35.298,61)),('68±0,2',(35.298,160)),('12×45°',(280.501,92.598)),('К1',(266,182.598)),('К2',(264,110.598)),('К3',(86,247.598)),('⌀44±0,1',(439,52.498)),('5±0,1',(459,68.098)),('4±0,1',(567,75.098)),('Сфера R18±0,1',(518,60.599)),('Ra 1,6',(376.518,59.398)),('Ra 3,2',(376.764,78.398)),('К1',(525,161.098)),('К3',(379,161.098)),('К2',(409,246.098)),('Координаты и размеры отверстий, мм',(65.215,319.098)),('Центр ступени и сферы: X=37±0,1; Y=0±0,1',(69.01,385.098)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[30,62,107,152,197,245,299,350];ys=[325,337,349,361,373]
        rows=[('Элем.','X±0,1','Y±0,1','⌀ скв.','⌀ зенк.','Угол','Разрез'),('К1','75','-23','6±0,1','14±0,1','90°±1°','Б-Б'),('К2','73','17','8±0,1','18±0,1','90°±1°','В-В'),('К3','12','-23','5±0,1','11±0,1','120°±1°','Б-Б')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+7.15)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. X вправо от левого края на виде сверху.',322),('   Y вверх от осевой линии А-А.',328),('3. Глубина сферы от плоскости дна ступени.',334),('4. Зенковки со стороны ступени.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(455,44)),('Б-Б',(455,151)),('В-В',(455,236)),('А',(52,177)),('А',(248,177)),('Б',(52,223)),('Б',(248,223)),('В',(52,109)),('В',(248,109))],('90±0,2',(150,21.4)),TT)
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



        for x,y,k,w,shelf in [(366,63,1,.22,True),(366,82,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 3,2']/rough_fonts['Ra 1,6']-1)<.01,'roughness font ratio'
        for t,d in [((52,160),(0,-1)),((248,160),(0,-1)),((52,206),(0,-1)),((248,206),(0,-1)),((52,126),(0,1)),((248,126),(0,1))]:arrow_at(t,d)
        for l,r,yy in [(60,240,23),(395,483,55)]:
            assert exact((l,yy),(r,yy),thin);arrow_at((l,yy),(-1,0));arrow_at((r,yy),(1,0))
        for x,y1,y2 in [(38,43,79),(38,92,228)]:
            assert exact((x,y1),(x,y2),thin);arrow_at((x,y1),(0,-1));arrow_at((x,y2),(0,1))
        for x,y1,y2 in [(449,92,102),(556,84,92)]:
            arrow_at((x,y1),(0,1));arrow_at((x,y2),(0,-1))
        assert exact((410,92),(451,92),thin) and exact((439,102),(451,102),thin),'sphere depth measured from annular floor and actual lowest point'
        assert exact((483,92),(558,92),thin) and exact((545,84),(558,84),thin),'step depth addresses'
        for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin),'table column'
        for y in ys:assert exact((cols[0],y),(cols[-1],y),thin),'table row'
        for tip,bend in [(top((39,28)),(265,95)),(top((30+7/math.sqrt(2),-23+7/math.sqrt(2))),(252,185)),(top((28+9/math.sqrt(2),17+9/math.sqrt(2))),(250,113)),(top((-33-5.5/math.sqrt(2),-23-5.5/math.sqrt(2))),(72,250)),(A((2,27-math.sqrt(18**2-10**2))),(499,63)),(A((-14,27-math.sqrt(18**2-6**2))),(396,63)),(A((-26,14)),(396,82))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [top((-8,0)),top((30,-23)),top((28,17)),top((-33,-23))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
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
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)




        dark={k:darkness(v) for k,v in {'A_material':(450,108,470,116),'A_sphere_void':(432,95,436,99),'A_step_void':(405,85,410,88),'B_material':(430,180,480,195),'B_K1_void':(511,183,514,200),'B_K3_void':(391,183,393,200),'C_material':(520,270,535,284),'C_K2_void':(401,267,404,285),'C_step_void':(455,256,480,260)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_sphere_void','A_step_void','B_K1_void','B_K3_void','C_K2_void','C_step_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':6,'addressed_texts':len(addresses),'table_cells':28,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':4,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0176.step';pdf=ROOT/'SPURV-0176.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)




        for label in ('length','width','height','corner_chamfer','step_d','step_depth','sphere_r','sphere_depth_from_step','seat_x','seat_y','sphere_cone','h1_through_d','h1_sink_d','h1_included_angle','h1_x','h1_y','h2_through_d','h2_sink_d','h2_included_angle','h2_x','h2_y','h3_through_d','h3_sink_d','h3_included_angle','h3_x','h3_y','h3_cyl_sink','swap_holes','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','small_labels','wrong_corner','wrong_h1_id','reverse_A','wrong_step_d','wrong_sphere_depth','wrong_step_depth','wrong_sphere_r','wrong_sphere_ra','wrong_step_ra','wrong_h1_d','wrong_h2_sink','wrong_h3_angle','wrong_h1_x','wrong_h2_y','wrong_seat_x','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (430,180,480,195)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
