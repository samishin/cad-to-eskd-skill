"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,Right,A,D,E,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
from pdf_thread_section_witness import audit_fixed_thread_arc
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,56,-16,20,-9,9)),'bounds'
    assert len(s.Faces())==16,'face count'
    cylinder=[];planes=[];cones=[];tori=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),l.Y(),l.Z(),*axis,*bb,f.Area()))
        elif f.geomType()=='PLANE':planes.append(bb)
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();cones.append((c.RefRadius(),l.X(),l.Y(),l.Z(),abs(c.SemiAngle()),*bb,f.Area()))
        elif f.geomType()=='TORUS':
            c=q.Torus();l=c.Axis().Location();d=c.Axis().Direction();tori.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),abs(d.X()),*bb,f.Area()))
        else:raise AssertionError('unexpected face type')
    expected=[(9,11,0,1,0,0,0,10,11,20,-9,9,math.pi*9*10),(7,0,0,1,0,0,11.5,28,-7,7,-7,7,2*math.pi*7*16.5),(5,0,0,1,0,0,28,31,-5,5,-5,5,2*math.pi*5*3),(6,0,0,1,0,0,31,55,-6,6,-6,6,2*math.pi*6*24)]
    assert len(cylinder)==4 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinder centers / arc extent / axial addresses'
    assert len(cones)==1 and eq(cones[0],(6,55,0,0,math.pi/4,55,56,-6,6,-6,6,11*math.pi*math.sqrt(2))),'tip chamfer position, angle, depth'
    assert len(tori)==1 and eq(tori[0],(8.5,1.5,11.5,0,0,1,10,11.5,-8.5,8.5,-8.5,8.5,2*math.pi*1.5*(8.5*math.pi/2-1.5))),'root toroidal radius/center/quarter extent'
    expected_p=[(0,10,-16,-14,-9,-7),(0,10,-16,-16,-7,7),(0,10,-14,11,-9,-9),(0,0,-16,20,-9,9),(10,10,-16,20,-9,9),(0,10,-16,-14,7,9),(0,10,-14,11,9,9),(28,28,-7,7,-7,7),(31,31,-6,6,-6,6),(56,56,-5,5,-5,5)]
    assert len(planes)==10 and all(any(eq(a,b) for a in planes) for b in expected_p),'head bevel planes and axial stations'
    witnesses=[((5,-15.8,8.8),False),((5,-15,7.7),True),((5,-15,8.3),False),((5,19.8,0),True),((5,20.1,0),False),((5,-16.1,0),False),((5,18,8),False),((5,18,5),True),((10.1,0,7.9),True),((10.1,0,8.3),False),((11.4,0,7.1),False),((11.4,0,6.9),True),((27.9,0,6.9),True),((28.1,0,6.9),False),((29,0,4.9),True),((29,0,5.1),False),((31.1,0,5.9),True),((55.5,0,5.4),True),((55.5,0,5.6),False),((55.9,0,5.05),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    from scipy.integrate import quad
    head=(27*18+math.pi*9**2/2-2*2)*10
    root=math.pi*quad(lambda x:(8.5-math.sqrt(1.5**2-(x-11.5)**2))**2,10,11.5)[0]
    turned=math.pi*(7**2*16.5+5**2*3+6**2*24+(6**2+6*5+5**2)/3)
    volume=head+root+turned
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':16,'cylinders':cylinder,'planes':planes,'cones':cones,'tori':tori,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'head_arc_angle_deg':180,'thread_envelope_only':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Болт с головкой фасонной',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('10±0,1',(200.001,62.498)),('18±0,1',(228.001,62.498)),('25±0,2',(277.001,62.498)),('56*',(245.999,148.498)),('M12×1,5',(275.298,132.0)),('1×45°',(330.0,110.598)),('⌀14±0,05',(231.298,219.999)),('Ra 1,6',(272.518,173.398)),('Ra 3,2',(255.764,282.398)),('16±0,1',(405.0,24.498)),('20±0,1',(495.003,24.498)),('18±0,1',(563.298,109.999)),('2 фаски 2×45°',(376.001,167.598)),('R9*',(535.5,55.636)),('(5:1)',(430.998,46.098)),('(10:1)',(129.999,297.098)),('R1,5±0,1',(156.645,338.305)),('(5:1)',(363.998,181.098)),('3±0,1',(350.0,192.498)),('⌀10±0,1',(347.298,237.0)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',310),('   линейных ±0,2 мм, углов ±1°.',316),('2. Резьба правая, изображение условное.',322),('   Поле допуска резьбы не назначено.',328),('3. * Размер для справок.',334),('4. Масса по условной оболочке резьбы.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(408,47)),('А',(215,176)),('А',(215,266)),('Б',(231,74)),('Б',(116,298)),('В',(275,79)),('В',(350,182))],('10±0,1',(200.001,63.4)),TT)
        arc=audit_fixed_thread_arc(p,(108,110),10.8,expected_start_deg=35)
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
        for x,y,k,w,shelf in [(262,177,1,.22,True),(245,286,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'
        for t,d in [((200,174),(-1,0)),((200,264),(-1,0))]:arrow_at(t,d)
        for l,r in [((190,65),(210,65)),((210,65),(246,65)),((252,65),(302,65)),((190,151),(302,151)),((365,27),(445,27)),((445,27),(545,27)),((342.5,195),(357.5,195))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((278,98),(278,122)),((234,206),(234,234)),((566,65),(566,155)),((350,212),(350,262))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        pp=D((11.5+1.5*math.cos(5*math.pi/4),8.5+1.5*math.sin(5*math.pi/4)));qq=(pp[0]+14/math.sqrt(2),pp[1]-14/math.sqrt(2))
        ang=math.radians(60);pt=(11+9*math.cos(ang),9*math.sin(ang));qt=(11+12*math.cos(ang),12*math.sin(ang))
        for tip,bend in [(front((55.5,5.5)),(310,113)),(top((19,7)),(253,177)),(top((10,-12)),(236,286)),(A((-15,-8)),(350,170)),(A(pt),A(qt)),(pp,qq)]:
            assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for fn,z in [(front,5.4),(top,5.4)]:
            for p0 in (-z,z):assert exact(fn((31,p0)),fn((55.6,p0)),thin),'main thread line starts at full profile and ends on actual bevel'
        for z in (-5.76,5.76):assert exact(E((31,z)),E((35,z)),thin),'magnified thread lines'
        assert .8<=12-10.8<=1.5,'printed thread gap'
        assert not any(all(abs(math.dist(q,(108,110))-10)<.07 for q in (a,b)) for a,b in thick),'ordinary end chamfer incorrectly drawn in end view'
        crosses=[check_cross(p,xy) for xy in [(108,110),(445,110)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,r,a=views(s);grid={}
        right={'sharp':[row for row in r['sharp'] if max(abs(math.hypot(*p)-5) for p in row)>=.005],'silhouette':[row for row in r['silhouette'] if max(abs(math.hypot(*p)-5) for p in row)>=.005]}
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
        detail1=[q for q in sampled(f,D) if 71.1<q[0]<170.9 and 315.1<q[1]<374.9]
        detail2=[q for q in sampled(f,E) if 322.6<q[0]<377.4 and 192.1<q[1]<281.9]
        pts=[sampled(f,front),sampled(t,top),sampled(right,Right),sampled(a['full'],A),detail1,detail2]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        for deg in (60,90,120,150,180,210,240,270,300):
            assert ink((108+10.8*math.cos(math.radians(deg)),110-10.8*math.sin(math.radians(deg))),2),'thread arc masked'
        for fn in (front,top):
            for z in (-5.4,5.4):assert all(ink(fn((x,z))) for x in (34,38,44,51)),'thread line invisible'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={'A_material':darkness((392,76,405,88)),'A_outside':darkness((366,66,369,69))}
        assert dark['A_material']>.025 and dark['A_outside']<.02,('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':11,'addressed_texts':len(addresses),'crosses':2,'actual_text_layout':textnorm,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'thread_minor_arc':arc,'ordinary_chamfer_end_circle_suppressed':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0146.step';pdf=ROOT/'SPURV-0146.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('head_length','head_left','head_right','head_height','head_chamfer','shank_d','shank_length','root_radius','groove_d','groove_length','thread_d','thread_length','tip_chamfer','mirror','head_rotation','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_thread_gap','missing_thread_lines','short_thread_line','show_chamfer_circle','no_thread_arc','full_thread_arc','no_A_hatch','small_labels','wrong_shank_length','wrong_thread_length','reverse_A','wrong_pitch','wrong_tip_chamfer','wrong_shank_d','wrong_shank_ra','wrong_head_left','wrong_head_right','wrong_head_height','wrong_head_chamfer','missing_root_detail','wrong_root','missing_groove_detail','wrong_groove_length','wrong_groove_d','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-A.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (391.9,75.9,405.1,88.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'A hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
