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
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,79,0,60,-1,30)),'bounds'
    assert len(s.Faces())==20,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            if axis[1]>.9999:
                center=(l.X(),l.Z())
                assert abs(f.Area()-math.pi/2*c.Radius()*60)<.001,'actual bend cylinder quarter-angle'
            elif axis[2]>.9999:center=(l.X(),l.Y())
            elif axis[0]>.9999:center=(l.Y(),l.Z())
            else:raise AssertionError('unexpected cylinder direction')
            cylinder.append((c.Radius(),*axis,*center,*bb))
        elif f.geomType()=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    expected=[(3,0,1,0,40,4,40,43,0,60,1,4),(5,0,1,0,40,4,40,45,0,60,-1,4),(4,0,1,0,49,24,45,49,0,60,24,28),(6,0,1,0,49,24,43,49,0,60,24,30),(2,0,1,0,75,26,75,77,0,60,26,28),(4,0,1,0,75,26,75,79,0,60,26,30),(4,0,0,1,17,18,13,21,14,22,-1,1),(3,1,0,0,42,14,43,45,39,45,11,17)]
    assert len(cylinder)==8 and all(any(eq(a,b) for a in cylinder) for b in expected),'bend radii/angle/axis/center, hole address and direction'
    expected_p=[(0,40,0,60,1,1),(0,0,0,60,-1,1),(0,79,0,0,-1,30),(0,79,60,60,-1,30),(0,40,0,60,-1,-1),(43,43,0,60,4,24),(49,75,0,60,30,30),(79,79,0,60,12,26),(77,79,0,60,12,12),(77,77,0,60,12,26),(49,75,0,60,28,28),(45,45,0,60,4,24)]
    assert len(planes)==12 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes: four lengths, thickness, width'
    def at(cx,cz,r,deg):a=math.radians(deg);return (cx+r*math.cos(a),30,cz+r*math.sin(a))
    witnesses=[((15,30,0),True),((15,30,1.3),False),((44,30,14),True),((42.7,30,14),False),((55,30,29),True),((55,30,27.7),False),((78,30,20),True),((76.7,30,20),False),(at(40,4,4,-45),True),(at(40,4,2.8,-45),False),(at(40,4,5.2,-45),False),(at(49,24,5,135),True),(at(49,24,3.8,135),False),(at(49,24,6.2,135),False),(at(75,26,3,45),True),(at(75,26,1.8,45),False),(at(75,26,4.2,45),False),((17,18,0),False),((17,25,0),True),((44,42,14),False),((44,48,14),True),((78,42,14),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    # Exact formed cross-section area, not flat pattern or bend allowance.
    area=2*(40+20+26+14)+math.pi/4*((5**2-3**2)+(6**2-4**2)+(4**2-2**2))
    volume=area*60-math.pi*(4**2+3**2)*2
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume analytic',volume,props.Mass())
    return s,{'faces':20,'cylinders':cylinder,'planes':planes,'material_witnesses':len(witnesses),'analytic_formed_volume_mm3':volume,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass(),'flat_pattern_confirmed':False}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Крышка листовая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('40±0,1',(90.003,118.498)),('26±0,1',(174.002,31.498)),('14±0,1',(219.298,71.999)),('2±0,1',(30.298,122.998)),('R3±0,2',(111.697,88.992)),('R4±0,2',(165.245,68.084)),('R2±0,2',(182.138,68.326)),('17±0,1',(67,262.498)),('18±0,1',(60.298,231.999)),('1: ⌀8+0,15',(116,192.598)),('42±0,1',(533.003,218.498)),('15±0,1',(579.298,192.001)),('2: ⌀6+0,15',(467,152.598)),('20±0,1',(387.298,81.997)),('1',(380,88.598)),('2',(368,222.598)),('Ra 6,3',(545.825,16.398)),('60±0,2',(24.298,189.998))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Все три угла гиба 90° ±1°.',328),('3. Размеры полок от точек касания гибов.',334),('4. Стенки отверстий: Ra 3,2.',340),('5. Заусенцы удалить. Развёртка не задана.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(400,38)),('Б-Б',(400,195)),('В',(515,135)),('В',(34,65)),('А',(43,231)),('А',(216,231)),('Б',(43,149)),('Б',(216,149))],('40±0,1',(90,119.4)),TT)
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
        for t,d in [((43,214),(0,-1)),((216,214),(0,-1)),((43,166),(0,1)),((216,166),(0,1))]:arrow_at(t,d)
        horizontal=[((50,121),(130,121)),((148,34),(200,34)),((50,265),(84,265)),((491,221),(575,221))]
        vertical=[((222,58),(222,86)),((27,130),(27,250)),((63,214),(63,250)),((582,177),(582,207)),((390,62),(390,102))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        assert exact((33,103),(33,117),thin),'actual thickness dimension';arrow_at((33,108),(0,1));arrow_at((33,112),(0,-1))
        tip=(44,72);tail=(29,72);head=5.5;ux,uy=1,0;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
        expected=[tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)]
        assert exact(tail,tip,thin) and any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),'displaced view arrow physical size and direction'
        tips=[]
        for c,r,a,off in [(front((40,4)),6,-45,15),(front((49,24)),8,135,12),(front((75,26)),4,45,18)]:
            a=math.radians(a);dx,dy=math.cos(a),-math.sin(a);tips.append(((c[0]+r*dx,c[1]+r*dy),(c[0]-off*dx,c[1]-off*dy)))
        tips += [((84+8/math.sqrt(2),214-8/math.sqrt(2)),(106,195)),((491-6/math.sqrt(2),177-6/math.sqrt(2)),(476,155)),(A((21,1)),(372,91)),(B((-43,17)),(375,225))]
        for tip,bend in tips:assert exact(tip,bend,thin),('leader/radius address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [(84,214),(491,177)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,d,a,b=views(s);grid={}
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
        pts=[sampled(f,front),sampled(t,top),sampled(d,D),sampled(a['full'],A),sampled(b['full'],B)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(330,109,343,111),'A_hole_void':(349,109,359,111),'A_top_material':(430,51,448,53),'B_material':(391,250,393,258),'B_hole_void':(391,238,393,246)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','A_top_material','B_material')) and all(dark[k]<.02 for k in ('A_hole_void','B_hole_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':10,'addressed_texts':len(addresses),'crosses':2,'actual_text_layout':textnorm,'actual_bend_radius_leaders':3}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0115.step';pdf=ROOT/'SPURV-0115.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('thickness','width','flat1','flat2','flat3','flat4','radius1','radius2','radius3','hole1_x','hole1_y','hole1_d','hole2_z','hole2_y','hole2_d'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('missing_D','no_A_hatch','no_B_hatch','wrong_caption','wrong_flat3','wrong_flat4','wrong_thickness','bad_radius_arrow','wrong_r1','wrong_r2','wrong_r3','small_view_arrow','reverse_A','wrong_hole1_x','wrong_hole1_d','wrong_hole2_y','wrong_hole2_z','wrong_hole2_d','wrong_flat2','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (390.9,249.9,393.1,258.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
