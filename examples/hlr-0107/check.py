"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,96,0,60,0,60)),'bounds'
    assert len(s.Faces())==16,'face count'
    cylinder=[];planes=[];N=cq.Vector(-5/13,0,12/13);UAX=cq.Vector(12/13,0,5/13);origin=cq.Vector(0,0,20)
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();a=cq.Vector(l.X(),l.Y(),l.Z());n=cq.Vector(d.X(),d.Y(),d.Z())
            assert abs(abs(n.dot(N))-1)<1e-8,'hole axis normal to incline'
            entry=a+n*((origin-a).dot(N)/n.dot(N));uv=((entry-origin).dot(UAX),entry.y)
            cylinder.append((c.Radius(),*uv,*bb))
        elif f.geomType()=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    # Radius/axis/normal local coordinates and actual exit or blind floor envelopes.
    expected=[(5,26,14,19.3846153846,33.2307692308,9,19,17,31.9230769231),(4,71.5,42,62.3076923077,90.125,38,46,0,49.0384615385)]
    assert len(cylinder)==2 and all(any(eq(a,b) for a in cylinder) for b in expected),'normal holes: size, address and blind/through bounds'
    z38=20+38*5/12
    expected_p=[(0,96,0,60,0,0),(0,96,0,0,0,60),(0,0,0,60,0,20),(68,68,0,32,0,6),(0,96,60,60,0,60),(68,96,32,32,0,6),(96,96,0,60,0,60),(38,54,37,37,0,42.5),(38,38,23,37,0,z38),(54,54,23,37,0,42.5),(38,54,23,23,0,42.5),(0,96,0,60,20,60),(68,96,0,32,6,6),(24,33.2307692308,9,19,17,20.8461538462)]
    assert len(planes)==14 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes: incline, step, window or blind hole floor'
    # Plane normal/area and center of the flat-bottom blind hole independently measured.
    floors=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Area()-math.pi*25)<.001]
    assert len(floors)==1,'blind floor area'
    floor=floors[0];p=floor.Center();assert abs((p-origin).dot(N)+12)<1e-6 and abs((p-origin).dot(UAX)-26)<1e-6 and abs(p.y-14)<1e-6,'blind floor depth/address'
    assert abs(abs(floor.normalAt().dot(N))-1)<1e-8,'blind floor normal'
    def at(u,y,t):return (origin+UAX*u+cq.Vector(0,y,0)-N*t).toTuple()
    witnesses=[(at(26,14,6),False),(at(26,14,13),True),(at(26,20,6),True),(at(71.5,42,20),False),(at(71.5,42,49),False),(at(71.5,47,20),True),((45,30,1),False),((45,30,35),False),((45,22,10),True),((37,30,10),True),((55,30,10),True),((45,38,10),True),((82,16,3),False),((82,16,7),True),((82,34,3),True),((67,16,3),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=96*60*(20+60)/2
    win=16*14*(20+46*5/12);step=28*32*6
    blind=math.pi*25*12;through=math.pi*16*((20+71.5*5/13)/(12/13))
    volume=bare-win-step-blind-through
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume analytic',volume,props.Mass())
    return s,{'faces':16,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass(),'blind_floor_area_mm2':floor.Area()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Опора клиновая',scale='1:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('96±0,2',(103.001,108.498)),('20±0,1',(35.298,89.997)),('60±0,1',(171.298,69.998)),('60±0,1',(29.298,164.998)),('38±0,1',(74.001,208.498)),('16±0,1',(101,220.498)),('23±0,1',(183.298,183.499)),('14±0,1',(171.298,164.999)),('1',(248,89.47)),('2',(411,35.469)),('Координаты центров от левого и переднего рёбер наклонной грани',(334.982,152.098)),('Глубина по нормали к наклонной поверхности.',(278.122,194.098)),('u — вдоль уклона, v — по ширине.',(267.152,200.098)),('32±0,1',(499.001,157.498)),('1',(142.5,286.598)),('2',(396.5,193.598)),('Ra 3,2',(198.764,256.398)),('0,04',(365.502,326.5)),('Ra 6,3',(545.825,16.398)),('28±0,1',(219.003,403.498)),('6±0,1',(264.298,378.999)),('Ra 1,6',(123.518,398.398)),('Ra 3,2',(238.764,380.398)),('(2:1)',(170,247.098)),('(2:1)',(493,179.098)),('(2:1)',(537,27.098)),('(2:1)',(339,17.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',322),('   линейных ±0,2 мм, углов ±1°.',328),('2. Отверстия 1 и 2 перпендикулярны наклонной грани.',334),('3. Поверхности отверстий 1 и 2: Ra 1,6.',340),('4. Окно сквозное; дно отверстия 1 плоское.',346),('5. Заусенцы удалить. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(151,248)),('Б-Б',(474,180)),('Г-Г',(518,28)),('В',(327,18)),('В',(64,49)),('А',(47,198)),('А',(159,198)),('Б',(47,136)),('Б',(159,136)),('Г',(152,31)),('Г',(152,122))],('96±0,2',(103,109.4)),TT)
        import re
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        rows=[('Поз.','u±0,1','v±0,1','Диаметр','Глубина'),('1','26','14','⌀10H7(+0,015)','12±0,1'),('2','71,5','42','⌀8H7(+0,015)','сквозное')]
        xs=[235,255,293,331,379,435];ys=[157,167,177,187]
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
        for t,d in [((47,181),(0,-1)),((159,181),(0,-1)),((47,153),(0,1)),((159,153),(0,1)),((137,29),(-1,0)),((137,120),(-1,0))]:arrow_at(t,d)
        horizontal=[((55,111),(151,111)),((55,211),(93,211)),((93,223),(109,223)),((191,406),(247,406)),((467,160),(531,160))]
        vertical=[((38,80),(38,100)),((174,40),(174,100)),((32,135),(32,195)),((186,172),(186,195)),((174,158),(174,172)),((267,373),(267,385))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        tip=(74,66);tail=(74-14*5/13,66-14*12/13);head=5.5;ux,uy=5/13,12/13;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
        expected=[tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)]
        assert exact(tail,tip,thin) and any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),'additional view arrow physical size and direction'
        tips=[]
        for u,v,r,angle,bend in [(26,14,10,140,(255,92)),(71.5,42,8,34,(401,38))]:
            cx,cy=D((100/13+u,v));ang=math.radians(angle);tips.append(((cx+r*math.cos(ang),cy-r*math.sin(ang)),bend))
        for q,fn,bend,sgn in [(31,A,(136,289),1),(75.5,B,(388,196),-1)]:
            tips.append((fn((sgn*12*q/13,20+5*q/13)),bend))
        tips += [(A((13,0)),(104,402)),(A((54,20+54*5/12)),(179,260)),(A((76,6)),(219,384)),(B((-65,0)),(381,325.5))]
        for tip,bend in tips:assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,D((100/13+u,v))) for u,v in [(26,14),(71.5,42)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,d,a,b,c=views(s);grid={}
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
        pts=[sampled(f,front),sampled(t,top),sampled(d,D),sampled(a['full'],A),sampled(b['full'],B),sampled(c['full'],C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(160,350,175,365),'A_blind_void':(105,334,110,339),'A_step_void':(216,375,220,378),'B_material':(430,270,445,290),'B_through_void':(362,259,367,267),'C_material':(487,80,500,100),'C_step_void':(470,136,500,142),'C_through_void':(548,119,554,132)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_blind_void','A_step_void','B_through_void','C_step_void','C_through_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':11,'addressed_texts':len(addresses),'table_cells':15,'crosses':2,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0107.step';pdf=ROOT/'SPURV-0107.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('height','width','length','hole1_u','hole1_v','hole1_d','hole1_depth','hole2_u','hole2_v','hole2_d','swap_holes','window_x','window_y','window_width','step_x','step_y','step_depth','hole2_vertical'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('missing_D','no_A_hatch','no_B_hatch','no_C_hatch','wrong_caption','wrong_right_height','small_view_arrow','reverse_A','wrong_window_len','wrong_window_width','wrong_depth','wrong_hole_u','wrong_hole_v','wrong_through','wrong_fit','wrong_step_len','wrong_step_depth','wrong_step_width','wrong_base_ra','wrong_incline_ra','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-C.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (486.9,79.9,500.1,100.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'C hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
