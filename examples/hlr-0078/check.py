"""Reopen actual STEP and PDF; independent exact arc/line and surface addresses."""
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
def check_model(path):
    assert sha(ROOT/'requirements.json')=='421e72f4315422242372431067492afbec6426602533bd68a00b8e1490f47ee6','profile requirements revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-34,72,-34,34,0,16)),'bounds'
    assert len(s.Faces())==15,'face count'
    cylinders=[];cones=[];planes=[];topf=None
    for f in s.Faces():
        ad=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g in ('CYLINDER','CONE'):
            ee=sorted((e.radius(),*e.arcCenter().toTuple()) for e in f.Edges() if e.geomType()=='CIRCLE')
            assert len(ee)==2,'complete cylindrical/conical edge witnesses'
            if g=='CYLINDER':cylinders.append(tuple(ee))
            else:cones.append((math.degrees(ad.Cone().SemiAngle()),tuple(ee)))
        elif g=='PLANE':
            d=ad.Axis().Direction();p=ad.Location();z=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
            planes.append(((d.X(),d.Y(),d.Z()),(p.X(),p.Y(),p.Z()),z,f.Area()))
            if eq(z,(-34,72,-34,34,16,16)):topf=f
        else:raise AssertionError('unexpected face geometry')
    expected=[((34,0,0,0),(34,0,0,16)),((20,52,0,0),(20,52,0,16)),((12,0,0,.8),(12,0,0,13)),((18,0,0,13),(18,0,0,16)),((4,52,0,6),(4,52,0,16)),((3.25,20,15,4),(3.25,20,15,16)),((6,20,15,0),(6,20,15,4))]
    bad=list(cylinders)
    for e in expected:
        matches=[i for i,a in enumerate(bad) if all(eq(q,p) for q,p in zip(a,e))]
        assert len(matches)==1,('cylinder address or physical axial depth',e,bad)
        bad.pop(matches[0])
    assert not bad,'unexpected cylinders'
    assert len(cones)==1 and near(cones[0][0],45) and all(eq(q,p) for q,p in zip(cones[0][1],[(12,0,0,.8),(12.8,0,0,0)])),'pivot bottom chamfer'
    assert any(eq(x[2],(48,56,-4,4,6,6)) and near(x[3],16*math.pi) for x in planes),'flat pin bottom'
    # Actual top face exterior wire has two exact circle segments and
    # two true lines. Compute expected tangent normals and endpoints
    # independently, verify both radii, centres, sweeps and tangency.
    assert topf is not None
    wire=topf.outerWire();edges=wire.Edges();assert len(edges)==4,'outer wire edge count'
    nx=7/26;ny=math.sqrt(627)/26
    A=(34*nx,34*ny,16);B=(52+20*nx,20*ny,16);C=(52+20*nx,-20*ny,16);D=(34*nx,-34*ny,16)
    theta=math.acos(nx);arcs=[];lines=[]
    def pair(e,a,b):
        p,q=e.startPoint().toTuple(),e.endPoint().toTuple();return eq(p,a) and eq(q,b) or eq(p,b) and eq(q,a)
    for rad,c0,p,q,L in [(34,(0,0,16),D,A,34*(2*math.pi-2*theta)),(20,(52,0,16),B,C,20*2*theta)]:
        m=[e for e in edges if e.geomType()=='CIRCLE' and near(e.radius(),rad) and eq(e.arcCenter().toTuple(),c0)]
        assert len(m)==1 and pair(m[0],p,q) and near(m[0].Length(),L),'true contour radius, centre, sweep or endpoint'
        arcs.append({'radius':rad,'center':c0,'length_mm':m[0].Length(),'endpoints':[p,q]})
    for p,q in [(A,B),(C,D)]:
        m=[e for e in edges if e.geomType()=='LINE' and pair(e,p,q)]
        assert len(m)==1 and near(m[0].Length(),math.sqrt(52**2-14**2)),'external tangent line length/endpoints'
        p0,p1=m[0].startPoint(),m[0].endPoint();v=p1-p0;v=v.normalized()
        for pt in (p0,p1):
            ctr=cq.Vector(0,0,16) if pt.x<20 else cq.Vector(52,0,16)
            assert near((pt-ctr).dot(v),0),'not tangent to actual radius'
        lines.append({'length_mm':m[0].Length(),'endpoints':[p,q]})
    aa,bb=views(s)[2:]
    from section_geometry import closed_loops
    assert len(closed_loops(aa['section']))==len(closed_loops(bb['section']))==2,'cut loops'
    return s,{'faces':len(s.Faces()),'cylinder_edge_records':cylinders,'cone_records':cones,'true_arcs':arcs,'true_tangents':lines,'cut_loops':[2,2],'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from planar_datum import verify as verify_planar_datum
    verify_planar_datum(path,"0078")
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','16±0,1','R34±0,1','R20±0,1','52±0,05','⌀36+0,2','⌀8H7(+0,015)','⌀24H7(+0,021)','3±0,1','10±0,1','0,8±0,1×45°±1°','Ra1,6','Ra3,2','⌀6,5+0,15','⌀12+0,2','4±0,1','Ra6,3','0,05','общиенаружныекасательныекнаружнымдугам','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((452,22,474,34))=='А-А' and txt((452,168,474,181))=='Б-Б','cut labels'
        assert txt((483,241,490,260))=='4±0,1','bottom counterbore depth label address'
        assert txt((375,72,380,90))=='3±0,1','pivot counterbore depth label address'
        assert txt((575,93,580,114))=='10±0,1','blind pin depth label address'
        fits=[]
        for label,origin,dev in [('⌀36',(418.53,63.4),'+0,2'),('⌀8H7',(519.09,63.4),'(+0,015)'),('⌀24H7',(414.11,145.4),'(+0,021)'),('⌀6,5',(457.41,186.4),'+0,15'),('⌀12',(458.90,252.4),'+0,2')]:
            fits.append(check_unilateral(p,label,origin,dev,(1,0),upper=True))
        assert txt((355,126,377,135))=='Ra1,6','pivot wall roughness'
        assert txt((496,85,518,93))=='Ra3,2','top face roughness'
        cols=[26,65,133,201,286];ys=[296,307,318]
        rows=[('Поз.','X±0,1','Y±0,1','Отверстие'),('1','20','15','см.Б-Б')]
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
        front=lambda xz:(130+2*xz[0],82-2*xz[1])
        top=lambda xy:(130+2*xy[0],182-2*xy[1])
        A=lambda xz:(425+2*xz[0],125-2*xz[1])
        B=lambda xz:(425+2*xz[0],236-2*xz[1])
        # Each radius leader exact end and direction tied to outer arc centre.
        for cx,r,angle,far in [(0,34,140,45),(52,20,-30,32)]:
            v=(math.cos(math.radians(angle)),math.sin(math.radians(angle)))
            lead(top((cx+r*v[0],r*v[1])),top((cx+far*v[0],far*v[1])))
        for t in ((51,182),(286,182),(51,152),(286,152)):arrow_at(t,(0,-1))
        dims=[((287,50),(287,82)),((130,268),(234,268)),((389,65),(461,65)),((521,65),(537,65)),((401,147),(449,147)),((580,93),(580,113)),((458.5,188),(471.5,188)),((453,254),(477,254))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for x,a,b,lo,hi in [(380,93,99,71,104),(490,228,236,223,258)]:
            assert exact((x,lo),(x,hi),thin),'outside arrow dimension'
            arrow_at((x,a),(0,1));arrow_at((x,b),(0,-1))
        lead((449.8,124.2),(478,149));lead(A((-12,7)),(379,135))
        lead((170+6.5/math.sqrt(2),152-6.5/math.sqrt(2)),(194,143))
        lead(A((32,16)),(487,82))
        centers=[top((0,0)),top((52,0)),top((20,15))]
        reports=[check_cross(p,xy) for xy in centers];assert all(check_raster_cross(p,v['center_mm']) for v in reports)
        ff,tt,aa,bb=views(s);geo2=[ff,tt,aa['full'],bb['full']]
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
        # Outer tangent edges actually visible as single straight segments,
        # not sampled arbitrary spline. (HLR can split at tangent boundaries,
        # so verify samples on exact mathematical straight segment.)
        for t in geo['true_tangents']:
            a,b=[top(q[:2]) for q in t['endpoints']]
            for k in (.02,.2,.4,.6,.8,.98):
                q=(a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1]))
                assert any(dist(q,u,v)<.065 for u,v in candidates(q)),'tangent graphic absent/shifted'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour masked'
        def density(q,r=2):
            x,y=q;box=fitz.Rect((x-r)*U,(y-r)*U,(x+r)*U,(y+r)*U)
            pp=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY,alpha=False)
            return sum(v<170 for v in pp.samples)/len(pp.samples)
        mat=[A((-26,7)),A((30,7)),B((-18,6)),B((40,9))]
        void=[A((6,6)),A((54,10)),B((21.6,8)),B((16,2))]
        md=[density(q,2.7) for q in mat];vd=[density(q,.7) for q in void]
        assert all(v>.02 for v in md),'cut hatching missing'
        assert all(v<.005 for v in vd),'cut void incorrectly hatched'
        return {'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':8,'checked_centres':len(centers),'checked_dim_lines':len(dims)+2,'checked_leaders':6,'deviations':fits,'checked_tangents':2,'material_fill_density':md,'void_density':vd}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0078.step';pdf=ROOT/'SPURV-0078.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('major_radius','radius_swap','arc_center','pivot_shift','pin_shift','pin_depth','aux_mirror','counterbore_side','chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('no_hatch','cut_ref','wrong_radius','wrong_radius_target','wrong_ctr','reverse_cut_arrow','wrong_fit','pin_depth_label','rough_swap','aux_depth_label','wrong_coord'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (126,176,135,187)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'centre mask'))
        candidate=tmp/'same.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'PDF not reproducible'
        # Specific old orientation and physical suppression, independent of the legacy profile checks.
        q=tmp/'inverted_planar_datum.pdf';render(step,q,'inverted_planar_datum')
        neg.append(reject(lambda:check_pdf(q,s,g),'inverted_planar_datum'))
        from planar_datum import XY
        x,y=XY['0078'];q=tmp/'masked_planar_datum.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (x-1.6,y+.4,x+1.6,y+2.8)]),fill=(1,1,1),color=None,overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'masked_planar_datum'))
        candidate=tmp/'exact_datum_repeat.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'datum PDF exact replay'
    e['planar_datum_orientation']='full_element_base_on_contour'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
