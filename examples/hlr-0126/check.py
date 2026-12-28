"""Independent three-center cam geometry, real tangencies and PDF addresses."""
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
CIRC=[(-18,-12,18),(22,-6,14),(3,24,12)]
def independent_contour():
    # Independent angular form, not the CAD generator's vector construction.
    normals=[]
    for i,(x,y,r) in enumerate(CIRC):
        u,v,w=CIRC[(i+1)%3];bearing=math.atan2(v-y,u-x)
        a=bearing-math.acos((r-w)/math.hypot(u-x,v-y));normals.append(a)
    out=[]
    for i,(x,y,r) in enumerate(CIRC):
        a,b=normals[(i-1)%3],normals[i];delta=(b-a)%(2*math.pi);b=a+delta
        p=lambda q:(x+r*math.cos(q),y+r*math.sin(q))
        u,v,w=CIRC[(i+1)%3];q=(u+w*math.cos(b),v+w*math.sin(b))
        out.append((p(a),p((a+b)/2),p(b),q,a,b))
    return out, normals
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-36,36,-30,36,0,22)),'bounds'
    assert len(s.Faces())==18,'face count'
    cylinder=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'vertical cylinder axis'
            cylinder.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax,f.Area()))
        elif g=='PLANE':planes.append(f)
        else:raise AssertionError('unexpected face type')
    contour,normals=independent_contour()
    expected=[(r,x,y,0,12,r*(row[5]-row[4])*12) for (x,y,r),row in zip(CIRC,contour)]
    angle=math.asin(2.5/8)
    expected += [(14,0,0,12,22,math.pi*28*10),(8,0,0,0,22,8*(2*math.pi-2*angle)*22),(3,-18,-12,0,12,math.pi*6*12),(2.5,22,-6,0,9,math.pi*5*9),(5,22,-6,9,12,math.pi*10*3)]
    assert len(cylinder)==8 and all(any(eq(a,b) for a in cylinder) for b in expected),'actual arc sweep, hole address/bore width or counterbore depth'
    assert len(planes)==10
    key=[(math.sqrt(64-2.5**2),10.3,2.5,2.5,0,22),(math.sqrt(64-2.5**2),10.3,-2.5,-2.5,0,22),(10.3,10.3,-2.5,2.5,0,22)]
    bb=lambda f:(f.BoundingBox().xmin,f.BoundingBox().xmax,f.BoundingBox().ymin,f.BoundingBox().ymax,f.BoundingBox().zmin,f.BoundingBox().zmax)
    assert all(any(eq(bb(f),b) for f in planes) for b in key),'keyway actual side/floor addresses'
    bottom=[f for f in planes if abs(f.BoundingBox().zmin)<1e-8 and abs(f.BoundingBox().zmax)<1e-8]
    assert len(bottom)==1
    edges=bottom[0].outerWire().Edges();assert len(edges)==6 and len(bottom[0].innerWires())==3,'actual 6-edge contour, three through openings'
    def endpoints(e):return (e.startPoint().toTuple()[:2],e.endPoint().toTuple()[:2])
    def matches(e,p,q):a,b=endpoints(e);return (math.dist(a,p)<1e-6 and math.dist(b,q)<1e-6) or (math.dist(b,p)<1e-6 and math.dist(a,q)<1e-6)
    area=0;records=[];tangent_points=0
    for i,((x,y,r),(p0,pm,p1,p2,a0,a1),normal) in enumerate(zip(CIRC,contour,normals)):
        arc=[e for e in edges if e.geomType()=='CIRCLE' and matches(e,p0,p1)];line=[e for e in edges if e.geomType()=='LINE' and matches(e,p1,p2)]
        assert len(arc)==len(line)==1,('addressed actual arc/tangent endpoints',i)
        e=arc[0];q=e._geomAdaptor().Circle();p=q.Location()
        assert eq((q.Radius(),p.X(),p.Y(),e.Length()),(r,x,y,r*(a1-a0))) and math.dist(e.positionAt(.5).toTuple()[:2],pm)<1e-6,'true arc center/radius/midpoint/sweep'
        u,v,w=CIRC[(i+1)%3];a,b=endpoints(line[0]);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m
        for p,c in [(p1,(x,y)),(p2,(u,v))]:
            assert abs((p[0]-c[0])*dx+(p[1]-c[1])*dy)<1e-6,'actual tangent perpendicular to both radii';tangent_points+=1
        nx,ny=math.cos(normal),math.sin(normal);support=nx*x+ny*y+r
        actual=[]
        for f in planes:
            b=f.BoundingBox();n=f.normalAt();p=f.Center()
            if abs(b.zmin)<1e-7 and abs(b.zmax-12)<1e-7 and abs(abs(n.x*nx+n.y*ny)-1)<1e-7 and abs(n.z)<1e-7:
                if abs(nx*p.x+ny*p.y-support)<1e-6:actual.append(f)
        assert len(actual)==1,'actual tangent support plane'
        assert abs(support-(nx*u+ny*v+w))<1e-7 and all(nx*c[0]+ny*c[1]+c[2]<=support+1e-7 for c in CIRC),'support tangent hull'
        area+=.5*(r*x*(math.sin(a1)-math.sin(a0))+r*y*(math.cos(a0)-math.cos(a1))+r*r*(a1-a0)+p1[0]*p2[1]-p1[1]*p2[0])
        records.append({'center':(x,y),'radius':r,'sweep_deg':math.degrees(a1-a0),'outward_normal_deg':math.degrees(normal),'actual_tangent_length':line[0].Length(),'support_mm':support})
    assert abs(sum(q['sweep_deg'] for q in records)-360)<1e-6,'closed convex arc turn'
    keyextra=quad(lambda y:10.3-math.sqrt(64-y*y),-2.5,2.5)[0]
    bore_area=math.pi*64+keyextra
    assert abs(bottom[0].Area()-(area-bore_area-math.pi*(9+6.25)))<.005,'bottom area'
    volume=12*area+math.pi*14**2*10-bore_area*22-math.pi*(9*12+6.25*12+(25-6.25)*3)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('analytical boundary volume',volume,props.Mass())
    witnesses=[((0,0,5),False),((9,0,18),False),((-9,0,18),True),((10.5,0,18),True),((9,2.7,18),True),((9,0,1),False),((-18,-12,5),False),((-14,-12,5),True),((22,-6,5),False),((26,-6,5),True),((26,-6,11),False),((28,-6,11),True),((3,24,5),True),((3,35.8,5),True),((3,36.2,5),False)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    return s,{'faces':18,'cylinders':cylinder,'planes':10,'contour_segments':6,'tangent_points':tangent_points,'actual_support_planes':3,'derived_arc_and_tangent_angles':records,'outer_area_mm2':area,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Кулачок дисковый',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('⌀28±0,1',(125.002,39.499)),('22±0,1',(35.298,77.997)),('12±0,1',(45.298,87.999)),('К1',(38.075,269.253)),('К2',(218.69,244.382)),('К3',(141.004,130.611)),('1',(63.5,222.598)),('2',(192.5,257.598)),('⌀16H7',(492.298,235.198)),('(+0,018)',(490.456,224.251)),('5±0,05',(562.298,249.999)),('18,3±0,05',(500.751,304.498)),('2',(295,138.598)),('Ra 3,2',(329.764,49.398)),('Центры дуг от оси ступицы: X вправо, Y вверх',(326.989,223.098)),('Обход К1–К2–К3 против часовой стрелки; наружные общие касательные.',(300.891,274.098)),('Ra 6,3',(545.825,16.398)),('(5:1)',(507.998,187.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Наружный некруглый контур: Ra 1,6.',328),('3. Поверхность ⌀16H7: Ra 0,8.',334),('4. Паз сквозной, авторский.',340),('5. Заусенцы удалить.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(365,45)),('Б-Б',(365,135)),('В',(495,188)),('В',(192.5,191.5)),('А',(42,237)),('А',(208,237)),('Б',(30,215)),('Б',(220,215))],('⌀28±0,1',(125,40.4)),TT)
        import re
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        rows=[('Дуга','X±0,1','Y±0,1','R±0,1'),('К1','-18','-12','18'),('К2','22','-6','14'),('К3','3','24','12')]
        xs=[235,265,312,359,416];ys=[228,238,248,258,268]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1))==v,('contour table cell',j,i,txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1)),v)
        rows=[('Поз.','Центр','Сквозное','Цековкасверху'),('1','К1','⌀6+0,15','—'),('2','К2','⌀5+0,15','⌀10+0,2,гл.3±0,1')]
        xs=[235,257,290,332,390];ys=[280,290,300,310]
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
        for t,d0 in [((42,220),(0,-1)),((208,220),(0,-1)),((30,232),(0,1)),((220,232),(0,1))]:arrow_at(t,d0)
        horizontal=[((97,42),(153,42)),((455,307),(546.5,307))]
        vertical=[((38,56),(38,100)),((48,76),(48,100)),((495,210),(495,290)),((565,237.5),(565,262.5))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        tips=[]
        rows,_=independent_contour()
        for (x,y,r),row in zip(CIRC,rows):
            tip=top(row[1]);cx,cy=top((x,y));dx,dy=tip[0]-cx,tip[1]-cy;m=math.hypot(dx,dy);tips.append((tip,(tip[0]+15*dx/m,tip[1]+15*dy/m)))
        for x,y,r,angle,bd in [(-18,-12,6,150,(70,225)),(22,-6,10,-30,(185,260))]:
            cx,cy=top((x,y));a0=math.radians(angle);tips.append(((cx+r*math.cos(a0),cy-r*math.sin(a0)),bd))
        tips += [(B((-27,12)),(302,141)),(A((-11,22)),(349,53))]
        for tip,bend in tips:assert exact(tip,bend,thin),('leader/radius address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        cx,cy=top((0,0));r=32;tip=(cx+r/math.sqrt(2),cy-r/math.sqrt(2))
        assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail source circle'
        assert exact(tip,(180,193),thin) and not any(any(math.dist(tip,v)<.065 for v in vv) for vv in arrows),'detail source leader without arrow'
        crosses=[check_cross(p,top(xy)) for xy in [(0,0),(-18,-12),(22,-6),(3,24)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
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
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),[q for q in sampled(t,D) if 450.5<q[0]<549.5 and 208<q[1]<292]]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(315,95,330,103),'A_bore_void':(358,75,362,85),'B_material':(340,180,349,191),'B_cb_void':(318,173,325,176),'B_hole_void':(318,180,324,191)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material')) and all(dark[k]<.02 for k in ('A_bore_void','B_cb_void','B_hole_void')),('section hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':6,'addressed_texts':len(addresses),'table_cells':28,'crosses':4,'actual_text_layout':textnorm,'actual_arc_identifier_leaders':3}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0126.step';pdf=ROOT/'SPURV-0126.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('arc1_radius','arc2_radius','arc3_radius','arc1_center','arc2_center','arc3_center','arc3_chord','thickness','hub_d','hub_height','bore_d','keyway_width','keyway_floor','keyway_side','hole1_d','hole2_d','hole1_shift','hole2_shift','cb_d','cb_depth','cb_side'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('detail_missing','no_A_hatch','no_B_hatch','wrong_caption','wrong_hub_height','reverse_A','wrong_radial_address','wrong_fit','wrong_key_width','wrong_key_depth','wrong_hub_ra','wrong_r2','wrong_c3','wrong_hole_center','wrong_cb_depth','wrong_hole_tol','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (339.9,179.9,349.1,191.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
