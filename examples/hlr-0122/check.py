"""Independent guide-roller geometry and address-specific vector/raster checks."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,right,A,B,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,70,-24,24,-24,24)),'bounds'
    assert len(s.Faces())==18,'face count'
    cylinder=[];planes=[];tori=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.X())>.999999 and abs(l.Y())<1e-6 and abs(l.Z())<1e-6,'cylinders concentric'
            cylinder.append((c.Radius(),*bb))
        elif g=='TORUS':
            c=q.Torus();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.X())>.999999 and abs(l.Y())<1e-6 and abs(l.Z())<1e-6,'torus axes concentric'
            tori.append((c.MajorRadius(),c.MinorRadius(),l.X(),f.Area(),*bb))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.X())>.999999 and abs(l.Y())<1e-6 and abs(l.Z())<1e-6,'chamfer axis'
            cones.append((abs(c.SemiAngle()),*bb))
        elif g=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    expected=[(24,1,25,-24,24,-24,24),(18,29,39,-18,18,-18,18),(21,41.5,68.5,-21,21,-21,21),(14,0,12,-14,14,-14,14),(8,12,62,-8,8,-8,8),(11,62,70,-11,11,-11,11)]
    assert len(cylinder)==6 and all(any(eq(a,b) for a in cylinder) for b in expected),'track/bore diameter and axial addresses'
    expected_t=[]
    for R0,r0,x,sign,a,b,rr in [(22,2,25,1,25,27,24),(20,2,29,-1,27,29,20),(19.5,1.5,39,-1,39,40.5,19.5),(20,1,41.5,1,40.5,41.5,21)]:
        area=2*math.pi*r0*(R0*math.pi/2+sign*r0)
        expected_t.append((R0,r0,x,area,a,b,-rr,rr,-rr,rr))
    assert len(tori)==4 and all(any(eq(a,b) for a in tori) for b in expected_t),'actual radius, torus center/quarter arc or address'
    expected_c=[(math.pi/4,0,1,-24,24,-24,24),(math.pi/4,68.5,70,-21,21,-21,21)]
    assert len(cones)==2 and all(any(eq(a,b) for a in cones) for b in expected_c),'actual end chamfer angle/length'
    expected_p=[(0,0,-23,23,-23,23),(12,12,-14,14,-14,14),(27,27,-22,22,-22,22),(62,62,-11,11,-11,11),(70,70,-19.5,19.5,-19.5,19.5),(40.5,40.5,-20,20,-20,20)]
    assert len(planes)==6 and all(any(eq(a,b) for a in planes) for b in expected_p),'end and shoulder planes'
    witnesses=[((26,23.5,0),True),((26,24,0),False),((28,18.1,0),True),((28,18.5,0),False),((40,18.2,0),True),((40,18.6,0),False),((41,20.6,0),True),((41,21.1,0),False),((6,10,0),False),((6,15,0),True),((50,10,0),True),((65,10,0),False),((65,12,0),True),((13,10,0),True),((61,10,0),True),((.3,23.1,0),True),((.3,23.5,0),False),((69.5,19.8,0),True),((69.5,20.2,0),False)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    segs=[(0,1,lambda x:23+x),(1,25,lambda x:24),(25,27,lambda x:22+math.sqrt(4-(x-25)**2)),(27,29,lambda x:20-math.sqrt(4-(x-29)**2)),(29,39,lambda x:18),(39,40.5,lambda x:19.5-math.sqrt(2.25-(x-39)**2)),(40.5,41.5,lambda x:20+math.sqrt(1-(x-41.5)**2)),(41.5,68.5,lambda x:21),(68.5,70,lambda x:21-(x-68.5))]
    vol=math.pi*(sum(quad(lambda x:f(x)**2,a,b)[0] for a,b,f in segs)-8**2*50-14**2*12-11**2*8)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(vol-props.Mass())<.005,('analytical meridian volume',vol,props.Mass())
    return s,{'faces':18,'cylinders':cylinder,'tori':tori,'cones':cones,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':vol,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Ролик направляющий',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('70±0,2',(120.002,32.498)),('25±0,1',(75.001,45.498)),('10±0,1',(118.001,169.498)),('⌀48h6',(29.298,115.162)),('(-0,016)',(30.206,104.036)),('⌀42h7',(201.298,115.364)),('(-0,025)',(202.206,104.178)),('⌀36±0,1',(314.298,260)),('1±0,1×45°',(45.5,191.598)),('1,5±0,1×45°',(219.999,194.598)),('⌀28±0,1',(29.298,259.998)),('⌀22±0,1',(202.298,259.998)),('⌀16H7',(122.298,260.698)),('(+0,018)',(120.456,249.751)),('12±0,1',(62.001,318.498)),('8±0,1',(182.002,318.498)),('Ra 0,8',(80.845,176.398)),('Ra 1,6',(180.518,174.398)),('R2±0,2',(389.841,239.921)),('R2±0,2',(403.866,254.87)),('R1,5±0,2',(420.004,262.108)),('R1±0,2',(446.512,258.123)),('Ra 6,3',(545.825,16.398)),('(5:1)',(419.998,224.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Поверхность ⌀16H7: Ra 0,8.',328),('3. Цековка ⌀28: Ra 1,6; ⌀22: Ra 3,2.',334),('4. Поверхность ⌀36: Ra 3,2.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(120,190)),('Б-Б',(270,211)),('Г',(385,50)),('Г',(219,42)),('В',(407,225)),('В',(157,43.5)),('А',(275,57)),('А',(275,167)),('Б',(135,207)),('Б',(135,317))],('70±0,2',(120,33.4)),TT)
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
        for t,d0 in [((260,55),(-1,0)),((260,165),(-1,0)),((120,205),(-1,0)),((120,315),(-1,0))]:arrow_at(t,d0)
        horizontal=[((50,35),(190,35)),((50,48),(100,48)),((108,172),(128,172)),((50,321),(74,321)),((174,321),(190,321))]
        vertical=[((32,62),(32,158)),((204,68),(204,152)),((317,224),(317,296)),((32,232),(32,288)),((205,238),(205,282)),((125,244),(125,276))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        tip=(199,48);tail=(214,48);head=5.5;ux,uy=-1,0;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
        expected=[tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)]
        assert exact(tail,tip,thin) and any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),'displaced end view arrow physical size and direction'
        tips=[]
        for c,r,a,off in [(D((25,22)),10,45,25),(D((29,20)),10,225,-18),(D((39,19.5)),7.5,315,-11.3),(D((41.5,20)),5,135,13.4)]:
            a=math.radians(a);dx,dy=math.cos(a),-math.sin(a);tips.append(((c[0]+r*dx,c[1]+r*dy),(c[0]+off*dx,c[1]+off*dy)))
        tips += [(A((.5,23.5)),(34,194)),(A((69.25,20.25)),(205,197)),(front((10,-24)),(61,180)),(front((55,-21)),(161,178))]
        for tip,bend in tips:assert exact(tip,bend,thin),('leader/radius address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        cx,cy=front((34,19));r=24;tip=(cx+r/math.sqrt(2),cy-r/math.sqrt(2))
        assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail source circle'
        assert exact(tip,(150,45),thin) and not any(any(math.dist(tip,v)<.065 for v in vv) for vv in arrows),'detail source leader without arrow'
        crosses=[check_cross(p,xy) for xy in [(260,110),(385,110),(270,260)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,l,r,a,b=views(s);grid={}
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
        pts=[sampled(f,front),sampled(l,top),sampled(r,right),sampled(a['full'],A),sampled({'sharp':b['section'],'silhouette':[]},B),[q for q in sampled(f,D) if 355.5<q[0]<459.5 and 245.5<q[1]<289.5]]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(90,220,100,230),'A_bore_void':(140,248,152,256),'B_material':(250,241,260,250),'B_bore_void':(263,251,268,256)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material')) and all(dark[k]<.02 for k in ('A_bore_void','B_bore_void')),('section hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':11,'addressed_texts':len(addresses),'crosses':3,'actual_text_layout':textnorm,'actual_radius_leaders':4}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0122.step';pdf=ROOT/'SPURV-0122.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('length','track1_d','track2_d','neck_d','track1_end','neck_length','radius1','radius2','radius3','radius4','chamfer_left','chamfer_right','bore','cb_left_d','cb_right_d','cb_left_depth','cb_right_depth','swap_cb'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('detail_missing','missing_right','no_A_hatch','no_B_hatch','wrong_caption','wrong_track1_end','wrong_neck_length','wrong_fit1','wrong_fit2','wrong_neck_d','small_view_arrow','reverse_A','wrong_chamfer_left','wrong_chamfer_right','wrong_cb_left_d','wrong_cb_right_d','wrong_bore_fit','wrong_cb_left_depth','wrong_cb_right_depth','wrong_track1_ra','wrong_track2_ra','bad_radius_arrow','wrong_r1','wrong_r2','wrong_r3','wrong_r4','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (249.9,240.9,260.1,250.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
