"""Independent actual STEP feature witnesses and actual PDF raster/vector checks."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq
import fitz
from geometry import ROOT,R,views,make_model
from drawing import render,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def expected_c(d):
    # Independent reviewed exact normal/centre construction.
    return (20+35*math.sqrt(3)/2+d/2,35,43.5-d*math.sqrt(3)/2)
def expected_edge(r,d):return (r,*expected_c(d))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='8bafde04f6caaad54b67b14eef508ff7cb8bafe42894a73cb528f7b1624cf0c1','profile requirements revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,70,0,26+60/math.sqrt(3))),'overall/wedge angle'
    assert len(s.Faces())==19,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        ad=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g in ('CYLINDER','CONE'):
            ee=sorted((e.radius(),*e.arcCenter().toTuple()) for e in f.Edges() if e.geomType()=='CIRCLE')
            assert len(ee)==2,'complete cylindrical/conical edge witnesses'
            if g=='CYLINDER':cylinders.append(tuple(ee))
            else:
                c=ad.Cone();cones.append((math.degrees(c.SemiAngle()),tuple(ee)))
        elif g=='PLANE':
            d=ad.Axis().Direction();p=ad.Location()
            planes.append(((d.X(),d.Y(),d.Z()),(p.X(),p.Y(),p.Z()),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),f.Area()))
        else:raise AssertionError('unexpected face geometry')
    expected=[((4.5,10,35,0),(4.5,10,35,12)),((4.5,90,35,0),(4.5,90,35,12)),((4,30,10,21),(4,30,60,21)),(expected_edge(13,1),expected_edge(13,3)),(expected_edge(8,3),expected_edge(8,18))]
    # Pair same radius/address independently of face order and STEP seams.
    expected=[sorted(e) for e in expected];bad=list(cylinders)
    for e in expected:
        matches=[i for i,a in enumerate(bad) if all(eq(q,p) for q,p in zip(a,e))]
        assert len(matches)==1,('cylinder address or physical axial depth',e,bad)
        bad.pop(matches[0])
    assert not bad,'unexpected cylinders'
    assert len(cones)==1 and near(cones[0][0],45) and all(eq(q,p) for q,p in zip(cones[0][1],sorted([expected_edge(14,0),expected_edge(13,1)]))),'coaxial normal entry chamfer'
    top=[x for x in planes if eq(x[2],(20,80,10,60,26,26+60/math.sqrt(3)))]
    assert len(top)==1 and (eq(top[0][0],(-.5,0,math.sqrt(3)/2)) or eq(top[0][0],(.5,0,-math.sqrt(3)/2))),'true inclined plane'
    # Flat blind bottom area and plane equation; not a cone or counterbore step.
    n=cq.Vector(-.5,0,math.sqrt(3)/2);target=cq.Vector(*expected_c(18))
    bottoms=[x for x in planes if near(abs(cq.Vector(*x[0]).dot(n)),1) and near(x[3],64*math.pi) and near((cq.Vector(*x[1])-target).dot(n),0)]
    assert len(bottoms)==1,'blind seat flat bottom actual normal depth'
    assert any(eq(x[2],(20,20,10,60,12,26)) for x in planes),'wedge start plane'
    assert any(eq(x[2],(80,80,10,60,12,26+60/math.sqrt(3))) for x in planes),'wedge end plane'
    a=views(s)[2]
    # Three through-hole voids split into loops + open inclined pocket notch.
    from section_geometry import closed_loops
    assert len(closed_loops(a['section']))==4,'central cut boundary count'
    return s,{'faces':len(s.Faces()),'cylinder_edge_records':cylinders,'cone_records':cones,'top_normal':top[0][0],'normal_blind_depth_mm':18,'section_loops':4,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from pdf_view_arrows import view_arrow_at
def check_rotated_symbol(page,cx,cy):
    """Check actual vector circle diameter ≥5 mm + fixed left/down chevron, visible raster."""
    eps=.07
    def xy(p):return (p.x/U,p.y/U)
    def near(a,b):return math.dist(a,b)<eps
    circle=[];strokes=[]
    for q in page.get_drawings():
        w=(q.get('width') or 0.)/U
        if not (.5<=w<=.62) or q.get('color')!=(0.,0.,0.):continue
        items=q['items'];r=q['rect']
        if len(items)==4 and all(t[0]=='c' for t in items):
            bbox=(r.x0/U,r.y0/U,r.x1/U,r.y1/U)
            if all(abs(a-b)<eps for a,b in zip(bbox,(cx-3,cy-3,cx+3,cy+3))):circle.append(bbox)
        for t in items:
            if t[0]=='l':strokes.append(tuple(map(xy,t[1:])))
    assert len(circle)==1,('rotated-view circle fig67',cx,cy)
    tip=(cx-3,cy)
    for t in [(cx-4.2,cy-1.2),(cx-1.8,cy-1.2)]:
        assert any((near(a,tip) and near(b,t)) or (near(b,tip) and near(a,t)) for a,b in strokes),('rotated-view chevron fig67',tip,t)
    for q in [(cx,cy-3),(cx+3,cy),(cx,cy+3),(cx-3.6,cy-.6),(cx-2.4,cy-.6)]:
        r=.12
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect((q[0]-r)*U,(q[1]-r)*U,(q[0]+r)*U,(q[1]+r)*U),colorspace=fitz.csGRAY,alpha=False)
        assert bool(pix.samples) and min(pix.samples)<120,('rotated-view mark masked',q)
    return {'circle_diameter_mm':circle[0][2]-circle[0][0],'center_mm':[cx,cy]}
def check_pdf(path,s,geo):
    from planar_datum import verify as verify_planar_datum
    verify_planar_datum(path,"0071")
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','100±0,2','20±0,1','60±0,1','26±0,1','12±0,1',"30°±0°15'",'70±0,2','50±0,1','10±0,1','3±0,1','18±0,1','1±0,1×45°±1°','Ra1,6','Ra3,2','0,05','35±0,1','25±0,1','⌀16H7(+0,018)','⌀26+0,2','Ra6,3','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((428,7,452,21))=='А-А' and txt((429,172,445,185))=='Б' and txt((455,174,480,185))=='330°','cut and aux view labels'
        assert 'Техническиетребования' not in norm and 'линейных±0,2мм' in txt((404,338,588,343)),'technical requirements position/units'
        fit=check_unilateral(p,'⌀16H7',(545.355,328.4),'(+0,018)',(1,0),upper=True)
        cb=check_unilateral(p,'⌀26',(549.564,231.4),'+0,2',(1,0),upper=True)
        assert txt((360,98,383,108))=='Ra1,6','seat wall roughness'
        assert 'Ra3,2' in txt((391,92,415,107)),'slope roughness'
        cols=[26,51,95,139,177,243];ys=[350,360,370,380,390]
        rows=[('Поз.','X±0,1','Y±0,1','Z±0,1','⌀,мм'),('1','10','35','—','9+0,15'),('2','90','35','—','9+0,15'),('3','30','—','21','8+0,1')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3))==v,('coordinate table',j,i)
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if .5<=w<=.62:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow tip/direction',t,d)
        def lead(t,b):
            assert exact(t,b,thin),('leader path',t,b)
            arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        # Independent mappings and address-based checks.
        front=lambda xz:(47+2*xz[0],165-2*xz[1])
        top=lambda xy:(47+2*xy[0],338-2*xy[1])
        A=lambda xz:(340+2*xz[0],165-2*xz[1])
        B=lambda uy:(319+2*uy[0],338-2*uy[1])
        sx,sy,sz=expected_c(0);sx1=sx*math.sqrt(3)/2+sz/2
        bx,by=B((sx1,sy));x0=B((20*math.sqrt(3)/2+26/2,35))[0]
        local=lambda u,depth:A((sx+u*math.sqrt(3)/2+depth/2,sz+u/2-depth*math.sqrt(3)/2))
        for t,dr in [((38,268),(0,-1)),((256,268),(0,-1))]:arrow_at(t,dr)
        view_arrows=[view_arrow_at(p,(143,39+10*math.sqrt(3)),(.5,math.sqrt(3)/2))]
        rotation=check_rotated_symbol(p,450,180)
        # Exact dimension line and relevant extension directions: short normal
        # counterbore, normal blind depth, positioning and bounding geometry.
        dims=[((47,184),(247,184)),((47,94),(87,94)),((87,25),(207,25)),((33,113),(33,165)),((263,141),(263,165)),((29,198),(29,338)),((264,218),(264,318)),((264,318),(264,338)),((x0,207),(bx,207)),((550,268),(550,318)),(local(48,0),local(48,18))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        a,b=local(38,0),local(38,3)
        assert exact(local(38,-12),local(38,5.5),thin),'outside arrow dimension line'
        arrow_at(a,(.5,math.sqrt(3)/2));arrow_at(b,(-.5,-math.sqrt(3)/2))
        assert exact(local(13,3),local(39.3,3),thin),'counterbore witness extension'
        assert exact(local(8,18),local(49.3,18),thin),'blind seat depth witness extension'
        # Angle arc arrows on the actual top-slope endpoints.
        ax,ay=front((80,26+60/math.sqrt(3)))
        arrow_at((ax-32,ay),(0,-1));arrow_at((ax-16*math.sqrt(3),ay+16),(.5,math.sqrt(3)/2))
        lead((bx+16/math.sqrt(2),by+16/math.sqrt(2)),(532,330))
        lead((bx+26/math.sqrt(2),by-26/math.sqrt(2)),(532,233))
        lead(local(-13.5,.5),(402,69))
        lead(local(-8,11),(383,108))
        for x,sign in [(10,-1),(90,1)]:
            mx,my=top((x,35));lead((mx+sign*9/math.sqrt(2),my+9/math.sqrt(2)),(mx+sign*14,my+18))
        cx,cy=front((30,21));lead((cx+8/math.sqrt(2),cy+8/math.sqrt(2)),(139,137))
        # Verify centreline intersection and actual raster ink.
        centers=[front((30,21)),top((10,35)),top((90,35)),top((sx,35)),A((30,21)),(bx,by)]
        center_reports=[check_cross(p,xy) for xy in centers]
        assert all(check_raster_cross(p,v['center_mm']) for v in center_reports)
        ff,tt,aa,bb=views(s);geo2=[ff,tt,aa['full'],bb]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[front,top,A,B])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.065 for a,b in candidates(q)) for q in points),('actual HLR mismatch',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour masked'
        def density(q,r=2):
            x,y=q;box=fitz.Rect((x-r)*U,(y-r)*U,(x+r)*U,(y+r)*U)
            pp=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY,alpha=False)
            return sum(v<170 for v in pp.samples)/len(pp.samples)
        mat=[A((42,6)),A((77,25)),A((36,15))]
        void=[A((12,6)),A((92,6)),local(4,10),A((31.5,22.5))]
        material_density=[density(q,2.7) for q in mat];void_density=[density(q,.7) for q in void]
        assert all(v>.02 for v in material_density),'section hatching missing'
        assert all(v<.005 for v in void_density),'section void incorrectly hatched'
        return {'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':20,'checked_centres':len(centers),'checked_dim_lines':len(dims)+1,'checked_leaders':7,'fit':fit,'counterbore':cb,'material_fill_density':material_density,'void_density':void_density,'view_arrow_geometry':view_arrows,'rotated_view':rotation}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0071.step';pdf=ROOT/'SPURV-0071.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('slope','seat_shift','seat_y','seat_depth','counterbore_depth','mount_shift','cross_shift','chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('omit_aux','cut_ref','wrong_angle','reverse_cut_arrow','depth_label','rough_swap','wrong_aux_offset','wrong_fit_target','wrong_fit','wrong_table','no_hatch','old_view_B','rotation_missing','rotation_wrong','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (440,240,462,295)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'normal view masked'))
        candidate=tmp/'same.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'PDF not reproducible'
        # Specific old orientation and physical suppression, independent of the legacy profile checks.
        q=tmp/'inverted_planar_datum.pdf';render(step,q,'inverted_planar_datum')
        neg.append(reject(lambda:check_pdf(q,s,g),'inverted_planar_datum'))
        from planar_datum import XY
        x,y=XY['0071'];q=tmp/'masked_planar_datum.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (x-1.6,y+.4,x+1.6,y+2.8)]),fill=(1,1,1),color=None,overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'masked_planar_datum'))
        candidate=tmp/'exact_datum_repeat.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'datum PDF exact replay'
    e['planar_datum_orientation']='full_element_base_on_contour'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
