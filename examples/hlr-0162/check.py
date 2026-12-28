"""Profile-specific checks of actual STEP and PDF. Not production certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,top,Bottom,A,B,C,mass_contract,U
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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,82,-14,14,0,20)),'bounds'
    assert len(s.Faces())==15,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            origin=(l.X(),0,l.Z())
            cylinder.append((c.Radius(),*origin,*axis,*bb,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        else:raise AssertionError('unexpected face type')
    segs=[];expected=[]
    for x,r,z in [(20,9,25),(49,12,26)]:
        t=z-20;ch=math.sqrt(r*r-t*t);theta=math.acos(t/r);seg=r*r*theta-t*ch
        segs.append((ch,seg))
        expected.append((r,x,0,z,0,1,0,x-ch,x+ch,-14,14,z-r,20,2*r*theta*28))
    assert len(cylinder)==2 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),'independent open cylinder segments: radii, centers, depths, full width, arc areas'
    ch1,ar1=segs[0];ch2,ar2=segs[1]
    aa=82*20-ar1-ar2
    expected_p=[(0,0,-14,14,0,20,560),(82,82,-14,14,0,20,560),(0,82,-14,-14,0,20,aa),(0,82,14,14,0,20,aa),(0,82,-14,14,0,0,82*28-70)]
    for x1,x2 in [(0,20-ch1),(20+ch1,49-ch2),(49+ch2,82)]:expected_p.append((x1,x2,-14,14,20,20,28*(x2-x1)))
    # Oblique rectangular pocket floor and side faces derived independently from its signed axes.
    t=math.pi/6;d=(math.cos(t),math.sin(t));n=(-d[1],d[0])
    def P(u,v):return (72+u*d[0]+v*n[0],u*d[1]+v*n[1])
    vv=[P(-7,-2.5),P(7,-2.5),P(7,2.5),P(-7,2.5)]
    for a,b in zip(vv,vv[1:]+vv[:1]):expected_p.append((min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1]),0,4,4*math.dist(a,b)))
    expected_p.append((min(q[0] for q in vv),max(q[0] for q in vv),min(q[1] for q in vv),max(q[1] for q in vv),4,4,70))
    assert len(planes)==13 and all(any(eq(a,b,t=.0004) for a in planes) for b in expected_p),'independent pocket plane addresses, widths/length, signed rotation and depth'
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,2),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
    section_v=[(v.Center().x,v.Center().y) for v in cq.Shape.cast(op.Shape()).Vertices()]
    assert all(any(eq(q,p,t=.0004) for q in section_v) for p in vv),'signed 30 degree pocket witnessed at real section vertices'
    witnesses=[((20,0,15.9),True),((20,0,16.1),False),((49,0,13.9),True),((49,0,14.1),False),((20,13.9,19.5),False),((49,-13.9,19.5),False),((11.9,0,19.9),True),((28.1,0,19.9),True),((38.3,0,19.9),True),((60,0,19.9),True),((72,0,3.9),False),((72,0,4.1),True)]
    for u,v,w in [(6.9,0,False),(7.1,0,True),(-6.9,0,False),(-7.1,0,True),(0,2.4,False),(0,2.6,True),(0,-2.4,False),(0,-2.6,True)]:
        witnesses.append(((*P(u,v),2),w))
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    volume=28*aa-280;props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('analytical volume',volume,props.Mass())
    return s,{'faces':15,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'groove_segment_area_mm2':[ar1,ar2],'slot_actual_section_vertices':section_v,'slot_angle_deg':30,'slot_depth_mm':4}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Планка желобчатая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))

        addresses=[('82±0,2',(170.003,28.498)),('20±0,1',(108,42.498)),('49±0,1',(137,55.498)),('20±0,2',(61.298,90)),('28±0,2',(61.298,177)),('R9±0,1',(437.5,57.598)),('R12±0,1',(501.5,57.598)),('Ra 1,6',(380.519,127.398)),('Ra 3,2',(475.764,127.398)),('4±0,1',(391.5,42.098)),('6±0,1',(449.5,42.098)),('К',(291,276.470)),('4±0,1',(557,269.098)),('Ra 6,3',(535.238,14.597)),('Размеры кармана К, мм',(51.891,319.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[30,71,112,151,192,237,281];ys=[325,338,351]
        rows=[('X±0,1','Y±0,1','Длина','Ширина','Угол к X','Глубина'),('72','0','14±0,1','5±0,1','30°±1°','см. Г-Г')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+7.15)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. X вправо от левого торца, Y от оси вида В.',322),('   Y вниз на виде В; угол от +X к +Y.',328),('3. Желоба сквозные по ширине планки.',334),('4. Карман К прямоугольный с плоским дном.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(446,53)),('Б-Б',(421,145)),('Г-Г',(503,226)),('В',(170,224)),('А',(78,194)),('А',(263,194)),('Б',(143,140)),('Б',(143,218)),('Г',(247,231)),('Г',(247,309)),('В',(247,118))],('82±0,2',(170.003,29.4)),TT)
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
        for x,y,k,w,shelf in [(370,131,1,.22,True),(465,131,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'

        for t,d in [((78,177),(0,-1)),((263,177),(0,-1)),((128,138),(-1,0)),((128,216),(-1,0)),((232,229),(-1,0)),((232,307),(-1,0))]:arrow_at(t,d)
        w=5.5*math.tan(math.radians(17.5/2));assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in [(240,112),(240-w,117.5),(240+w,117.5)]) for vv in arrows),'physical additional view arrow'
        for l,r in [((88,31),(252,31)),((88,45),(128,45)),((88,58),(186,58))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for x,y1,y2 in [(64,70,110),(64,149,205)]:
            assert exact((x,y1),(x,y2),thin);arrow_at((x,y1),(0,-1));arrow_at((x,y2),(0,1))
        for x,y1,y2 in [(404,70,78),(462,70,82),(545,277,285)]:
            arrow_at((x,y1),(0,1));arrow_at((x,y2),(0,-1))
        assert exact((404,45),(404,83),thin) and exact((462,45),(462,87),thin)
        assert exact((503+5/math.cos(math.pi/6),277),(546,277),thin),'actual oblique pocket floor address'
        for tip,bend in [(A((20+9*math.sin(math.radians(33)),25-9*math.cos(math.radians(33)))),(424,60)),(A((49+12*math.sin(math.pi/6),26-12*math.cos(math.pi/6))),(489,60)),(A((20-9*math.sin(.4),25-9*math.cos(.4))),(400,131)),(A((49-12*math.sin(.4),26-12*math.cos(.4))),(456,131)),(Bottom((72-1.25,-2.5*math.cos(math.pi/6))),(277,279))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin),'table column'
        for y in ys:assert exact((cols[0],y),(cols[-1],y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [front((20,25)),front((49,26))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # Removed B-B must omit the rear upper surface at z=20.
        assert not any(abs(a[1]-167)<.07 and abs(b[1]-167)<.07 and min(a[0],b[0])<421<max(a[0],b[0]) for a,b in thick),'B-B rear contour'
        f,t,bt,a,b,c=views(s);grid={}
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

        bsection={'sharp':list(closed_loops(b['section'])),'silhouette':[]}
        pts=[sampled(f,front),sampled(t,top),sampled(bt,Bottom),sampled(a['full'],A),sampled(bsection,B),sampled(c['full'],C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)

        dark={k:darkness(v) for k,v in {'A_material':(430,92,442,103),'A_groove1_void':(407,71.5,410,73.5),'A_pocket_void':(505,104,513,108),'B_material':(410,180,430,197),'C_material':(480,251,492,270),'C_pocket_void':(502,279,505,283)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_groove1_void','A_pocket_void','C_pocket_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':8,'addressed_texts':len(addresses),'table_cells':12,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':2,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0162.step';pdf=ROOT/'SPURV-0162.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)

        for label in ('length','width','height','a_x','a_radius','a_depth','b_x','b_radius','b_depth','swap','slot_length','slot_width','slot_depth','slot_angle_deg','slot_x','slot_y','reverse_slot','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','B_full_cut','no_C_hatch','small_labels','wrong_g1_x','wrong_g2_x','wrong_R1','wrong_R2','wrong_Ra1','wrong_Ra2','wrong_h1','wrong_h2','reverse_A','wrong_slot_id','wrong_slot_angle','wrong_slot_length','wrong_slot_center','wrong_slot_depth','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (410,180,430,197)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
