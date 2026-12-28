"""Actual STEP/PDF witness checks for blind socket and symbolic external thread."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq
import fitz
from geometry import ROOT,R,views,make_model
from drawing import render,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
from pdf_thread_section_witness import audit_fixed_thread_arc,audit_cut_arrow,audit_thread_diameter
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='4208d5a2be257036962c2b5227ab094e45be8c2070d24e370d9156a4dd3df3d7','profile requirements revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,84,-17,17,-17,17)),'bounds'
    assert len(s.Faces())==24,'face count'
    cylinders=[];cones=[];walls=[];bevels=[];bottom=[]
    for f in s.Faces():
        ad=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g in ('CYLINDER','CONE'):
            ee=sorted((e.radius(),*e.arcCenter().toTuple()) for e in f.Edges() if e.geomType()=='CIRCLE')
            assert len(ee)==2,'complete cylindrical/conical edge witnesses'
            if g=='CYLINDER':cylinders.append(tuple(ee))
            else:cones.append((math.degrees(ad.Cone().SemiAngle()),tuple(ee)))
        elif g=='PLANE':
            d=ad.Axis().Direction();p=ad.Location();n=(d.X(),d.Y(),d.Z());loc=(p.X(),p.Y(),p.Z());v=[x.Center().toTuple() for x in f.Vertices()]
            if near(b.xmin,1) and near(b.xmax,10):walls.append((n,loc,v))
            if near(b.xmin,0) and near(b.xmax,1):bevels.append((n,loc,v))
            if near(b.xmin,10) and near(b.xmax,10):bottom.append((n,f.Area(),v))
        else:raise AssertionError('unexpected face geometry')
    expected=[((11,52,0,0),(11,83,0,0)),((9.2,48,0,0),(9.2,52,0,0)),((12.5,18,0,0),(12.5,48,0,0)),((17,1,0,0),(17,18,0,0))]
    bad=list(cylinders)
    for e in expected:
        # Sort by axial coordinate (raw radius may differ at floating noise).
        e=sorted(e,key=lambda q:q[1])
        matches=[i for i,a in enumerate(bad) if all(eq(q,p) for q,p in zip(sorted(a,key=lambda q:q[1]),e))]
        assert len(matches)==1,('cylinder address or physical axial length',e,bad)
        bad.pop(matches[0])
    assert not bad,'unexpected cylinders'
    ce=[(45,[(10,84,0,0),(11,83,0,0)]),(45,[(16,0,0,0),(17,1,0,0)])]
    assert len(cones)==2
    for angle,ee in ce:
        assert len([c for c in cones if near(c[0],angle) and all(eq(q,p) for q,p in zip(c[1],ee))])==1,'cone end bevel'
    # Six actual planar wall faces with wrench width AF12; independently
    # compare all vertex sets and the plane distances, not just bounding box.
    assert len(walls)==6 and len(bevels)==6 and len(bottom)==1,'blind socket flat count'
    def vertices(x,af):
        return [(x,af/math.sqrt(3)*math.cos(math.radians(60*k)),af/math.sqrt(3)*math.sin(math.radians(60*k))) for k in range(6)]
    def same_pts(a,b):
        return len(a)==len(b) and all(any(eq(q,p) for p in b) for q in a)
    r0,r1,r2=vertices(0,14),vertices(1,12),vertices(10,12)
    wall_records=[];bevel_records=[]
    for k in range(6):
        j=(k+1)%6;want=[r1[k],r1[j],r2[k],r2[j]]
        m=[a for a in walls if same_pts(a[2],want)]
        assert len(m)==1,'AF12 socket wall/address/depth'
        n,p,va=m[0];assert near(n[0],0) and near(abs(n[1]*p[1]+n[2]*p[2]),6),'opposite flat distances'
        wall_records.append({'normal':n,'vertices':va})
        want=[r0[k],r0[j],r1[k],r1[j]];m=[a for a in bevels if same_pts(a[2],want)]
        assert len(m)==1,'AF14 true hex entry bevel'
        n,p,va=m[0];assert near(abs(n[0]),math.sqrt(.5)) and near(math.hypot(n[1],n[2]),math.sqrt(.5)),'true bevel plane angle'
        bevel_records.append({'normal':n,'vertices':va})
    n,area,v=bottom[0];assert near(abs(n[0]),1) and near(area,math.sqrt(3)/2*12**2) and same_pts(v,r2),'flat blind bottom'
    from section_geometry import closed_loops
    assert len(closed_loops(views(s)[3]['section']))==1,'axial cut loop'
    return s,{'faces':len(s.Faces()),'cylinder_edge_records':cylinders,'cone_records':cones,'true_hex_walls':wall_records,'true_hex_bevels':bevel_records,'blind_bottom_mm':10,'across_flats_mm':12,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from terminal_tick import audit_pdf
def check_pdf(path,s,geo):
    audit_pdf(path,"0082")
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','18±0,1','30±0,1','4±0,1','32±0,1','84*','⌀25h6(-0,013)','⌀18,4±0,1','M22×2-6g','⌀34±0,15','12±0,1','10±0,1','6фасок1±0,1×45°±1°','Ra1,6','Ra3,2','Ra6,3','0,05','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((211,192,237,204))=='А-А','cut label'
        spans=[sp for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for sp in l['spans']]
        cut_label=[sp for sp in spans if sp['text']=='А-А']
        assert len(cut_label)==1 and cut_label[0]['size']*25.4/72*__import__('sheet_style').CAP>6.8,'cut label approximately double dimension height'
        tt=''.join(sp['text'] for sp in spans if sp['bbox'][0]/U>=405 and 284<sp['bbox'][1]/U<350)
        assert '1. Неуказанные предельные отклонения:' in tt and '6. Учебное задание.' in tt and 'мм' in tt,'technical requirements not above stamp'
        assert 'Технические требования' not in p.get_text(),'unneeded TT title'
        assert txt((422,98,429,126))=='12±0,1','actual AF label address'
        assert txt((140,203,160,209))=='10±0,1','actual blind depth label address'
        assert txt((244,51,308,57))=='32±0,1','thread length to end face'
        assert txt((250,159,284,167))=='M22×2-6g','thread designation address'
        thread_diameter=audit_thread_diameter(p,(290,90),(290,134),bend=(290,167),shelf_end=(245,167),label='M22×2-6g',label_box=(258,165,260,166))
        fit=check_unilateral(p,'⌀25h6',(205.4,110.6609),'(-0,013)',(0,-1),upper=False)
        assert txt((191,78,214,86))=='Ra1,6','shoulder roughness'
        assert txt((132,294,154,303))=='Ra3,2','seat roughness'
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
        front=lambda xz:(140+2*xz[0],112-2*xz[1])
        right=lambda yz:(70+2*yz[0],112-2*yz[1])
        left=lambda yz:(380+2*yz[0],112-2*yz[1])
        A=lambda xz:(140+2*xz[0],253-2*xz[1])
        for yy in (68,156):audit_cut_arrow(p,(380,yy),(-1,0),'А',(392,yy-4 if yy<112 else yy+10),trace_ends=((380,yy-2.5),(380,yy+5.7)) if yy<112 else ((380,yy-5.7),(380,yy+2.5)))
        arc=audit_fixed_thread_arc(p,(70,112),20,expected_start_deg=35)
        # Ordinary end chamfer Ø20 is actual CAD circle but shall not be drawn
        # thick in this end projection; the thin symbolic ring is not geometry.
        assert not any(math.dist(a,b)>.1 and all(abs(math.dist(v,(70,112))-20)<.065 for v in (a,b)) for a,b in thick),'ordinary end chamfer circle drawn thick'
        for fn in (front,A):
            for z in (-10,10):assert exact(fn((52,z)),fn((84,z)),thin),'thread thin line extent, must cross chamfer boundary'
        assert exact(A((52,-9.2)),A((52,9.2)),thick),'section symbolic full-profile boundary missing'
        assert exact(front((52,11)),front((83,11)),thick) and exact(front((52,-11)),front((83,-11)),thick),'actual major contour missing'
        dims=[((140,57),(176,57)),((176,57),(236,57)),((244,57),(308,57)),((140,186),(308,186)),((207,87),(207,137)),((240,93.6),(240,130.4)),((450,78),(450,146)),((429,100),(429,124)),((140,209),(160,209))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        assert exact((231,43),(249,43),thin),'outside arrow dimension'
        arrow_at((236,43),(1,0));arrow_at((244,43),(-1,0))
        assert exact((429,100),(380+12/math.sqrt(3),100),thin) or any(max(abs(a[1]-100),abs(b[1]-100))<.065 and min(a[0],b[0])<387.0 and max(a[0],b[0])>429 for a,b in thin),'AF witness from true hex flat'
        # Thread callout, all three chamfer callout addresses and seating face.
        for t,b in [(front((.5,16.5)),(120,72)),(A((83.5,10.5)),(330,214)),(A((.5,6.5)),(109,222)),(A((18,-15)),(155,303)),(A((18,-15)),(181,296))]:lead(t,b)
        assert exact((207,137),(207,142),thin),'axial datum not on diameter dimension continuation'
        centers=[(70,112),(380,112)]
        reports=[check_cross(p,xy) for xy in centers];assert all(check_raster_cross(p,v['center_mm']) for v in reports)
        ff,rr,ll,aa=views(s);geo2=[ff,rr,ll,aa['full']]
        def sampled(lines,fn,exclude=False):
            out=[];suppressed=0
            for row in lines:
                if exclude and len(row)>20 and all(abs(math.hypot(*p)-10)<1e-5 for p in row):
                    suppressed+=1;continue
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out,suppressed
        samples=[sampled(q['sharp']+q['silhouette'],fn,exclude=i==1) for i,(q,fn) in enumerate(zip(geo2,[front,right,left,A]))]
        assert samples[1][1]>=1,'actual end chamfer suppression witness absent'
        allpts=[a[0] for a in samples]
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
        def density_box(x0,y0,x1,y1):
            pp=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<170 for v in pp.samples)/len(pp.samples)
        def density(q,r=2):
            x,y=q;return density_box(x-r,y-r,x+r,y+r)
        md=[density(A((5,12)),2.7),density(A((30,5)),2.7),density(A((65,6)),2.7)]
        vd=[density(A((4,3)),.9),density(A((4,-3)),.9)]
        # Hatch must be present in narrow bands between symbolic minor and
        # real major line (without sampling either enclosing line).
        band=[density_box(260,231.4,298,232.6),density_box(260,273.4,298,274.6)]
        assert all(v>.02 for v in md+band),'cut hatching missing or stops at minor'
        assert all(v<.005 for v in vd),'hex socket void incorrectly hatched'
        return {'full_HLR_sample_counts':[len(q) for q in allpts],'checked_centres':len(centers),'checked_dim_lines':len(dims)+1,'checked_leaders':5,'thread_diameter':thread_diameter,'fit':fit,'thread_arc':arc,'ordinary_chamfer_suppressed_rows':samples[1][1],'material_fill_density':md,'void_density':vd,'outer_thread_bands_density':band}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0082.step';pdf=ROOT/'SPURV-0082.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('socket_depth','socket_af','socket_offset','socket_bevel','shoulder_dia','groove_dia','thread_major','thread_extent','end_chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('show_wrong_chamfer_circle','no_hatch','cut_ref','reverse_cut_arrow','thread_arc_missing','thread_arc_full','thread_line_short','thread_boundary_missing','wrong_thread_length','wrong_fit','wrong_pitch_label','wrong_AF','wrong_ra','wrong_depth','small_cut_label','tt_wrong_place','thread_old_leader','thread_minor_target','thread_missing_opposite_arrow'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (376,108,384,116)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'centre mask'))
        candidate=tmp/'same.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'PDF not reproducible'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
