"""Educational fixed pair: independent polar involute residuals, real profile/normal span, finished PDF."""
from pathlib import Path
import math,re,hashlib,json,tempfile,functools
import cadquery as cq,fitz
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.gp import gp_Pnt,gp_Vec
from geometry import ROOT,R,views,make_model,section_edges,closed_loops
from drawing import render,E,A,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def radial(p):return math.hypot(p.X(),p.Y())
def phase(p):return math.atan2(p.Y(),p.X())
def curve_at_radius(q,r):
    a,b=q.FirstParameter(),q.LastParameter();increasing=radial(q.Value(a))<radial(q.Value(b))
    for k in range(45):
        t=(a+b)/2
        if (radial(q.Value(t))<r)==increasing:a=t
        else:b=t
    t=(a+b)/2;p=gp_Pnt();v=gp_Vec();q.D1(t,p,v)
    return p,v
def independent_profile(s):
    z=44;m=2.;alpha=math.radians(20);rp=44.;rb=rp*math.cos(alpha);rf=41.5;ra=46.;period=2*math.pi/z
    inva=math.tan(alpha)-alpha
    h0=math.pi/(2*z)+inva
    def theta(r):
        psi=math.acos(rb/r);return h0-(math.tan(psi)-psi)
    hf,ha=theta(rf),theta(ra)
    reports=[]
    for z0 in (1,7,13):
        e=section_edges(s,z0);surfaces={};arcs={};res=[]
        for edge in e:
            q=BRepAdaptor_Curve(edge.wrapped);t0=q.FirstParameter();t1=q.LastParameter()
            p0,p1=q.Value(t0),q.Value(t1)
            if min(radial(p0),radial(p1))<40:continue
            if edge.geomType()=='BSPLINE':
                assert eq(sorted([radial(p0),radial(p1)]),[rf,ra]),'flank termini'
                pm=q.Value((t0+t1)/2);i=round(phase(pm)/period);key=(i%z,1 if math.remainder(phase(pm),period)>0 else -1)
                assert key not in surfaces,'duplicate flank';surfaces[key]=q
                for j in range(23):
                    p=q.Value(t0+(t1-t0)*j/22);rr=radial(p);delta=math.remainder(phase(p),period)
                    res.append(abs(abs(delta)-theta(rr))*rr)
                    assert near(p.Z(),z0),'axial position'
            elif edge.geomType()=='CIRCLE':
                cc=q.Circle();r=cc.Radius();v=cc.Location()
                assert near(v.X(),0) and near(v.Y(),0),'gear arc center'
                assert near(r,rf) or near(r,ra),'root or tip radius'
                mid=q.Value((t0+t1)/2);phi=phase(mid)
                if near(r,ra):
                    key=('tip',round(phi/period)%z)
                    assert abs(math.remainder(phi,period))<2e-6 and near(abs(t1-t0),2*ha),'tip arc phase/width'
                else:
                    key=('root',round(phi/period-.5)%z)
                    assert abs(abs(math.remainder(phi,period))-period/2)<2e-6 and near(abs(t1-t0),period-2*hf),'root arc phase/width'
                assert key not in arcs,'duplicate arc';arcs[key]=True
            else:raise AssertionError('gear boundary not spline/circle')
        assert len(surfaces)==88 and len(arcs)==88,'44 complete teeth'
        assert set(surfaces)=={(i,s) for i in range(z) for s in (-1,1)},'missing tooth side'
        assert res and max(res)<.00005,('involute polar residual in mm',max(res))
        # Two actual opposing B-spline profiles for a 5-tooth span:
        # analytical normal contact radius solves tan(psi)=pi*4.5/z+inv(alpha).
        k=5;t=math.pi*(k-.5)/z+inva;rr=rb*math.sqrt(1+t*t);assert rf<rr<ra
        p,v=curve_at_radius(surfaces[(0,-1)],rr);q,w=curve_at_radius(surfaces[(k-1,1)],rr)
        orientation=(k-1)*period/2
        nx,ny=-math.sin(orientation),math.cos(orientation)
        span=abs((q.X()-p.X())*nx+(q.Y()-p.Y())*ny)
        nominal=2*rb*t
        def normal_error(v):return abs(v.X()*nx+v.Y()*ny)/v.Magnitude()
        assert max(normal_error(v),normal_error(w))<.0002,'spline tangent not parallel to common normal'
        assert near(span,nominal,t=.00005) and 27.75<span<27.85,'actual theoretical contact span'
        reports.append({'z_mm':z0,'flanks':len(surfaces),'root_and_tip_arcs':len(arcs),'profile_points':len(res),'max_polar_tangential_residual_mm':max(res),'ideal_contact_radius_mm':rr,'model_span_5_mm':span,'analytic_span_5_mm':nominal})
    return reports
def check_model(path):
    assert sha(ROOT/'requirements.json')=='1aa7789083bf5650b6c4a24f5ef3de731e1958e568dd17450548d0d87b47e5ec','requirements SHA'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-46,46,-46,46,0,24)),'envelope'
    assert len(s.Faces())==186,'face count'
    small=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if g=='PLANE':
            n=f.normalAt();planes.append((n.toTuple(),bb))
        elif g=='CYLINDER':
            c=q.Cylinder();r=c.Radius()
            if r<30:
                p=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'hub/bore axis'
                small.append((r,p.X(),p.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();p=c.Apex();d=c.Axis().Direction();assert abs(d.Z())>.999999,'chamfer axis'
            cones.append((abs(math.degrees(c.SemiAngle())),p.X(),p.Y(),b.zmin,b.zmax,p.Z()))
    def compare(actual,expected,role):
        assert len(actual)==len(expected) and all(eq(a,b) for a,b in zip(sorted(actual),sorted(expected))),role
    compare(small,[(10,0,0,1,23),(25,0,0,14,24)],'bore / hub cylinder')
    compare(cones,[(45,0,0,0,1,11),(45,0,0,23,24,13)],'actual entry chamfers')
    def hasplane(n,bb):return any(eq(nn,n) and eq(x,bb) for nn,x in planes)
    # Flat floor at X=12.8 is on declared +X, not opposite or merged with bore.
    assert hasplane((-1,0,0),(12.8,12.8,-3,3,0,24)),'key floor address'
    assert any(eq(n,(0,1,0)) and near(b[2],-3) and near(b[3],-3) and near(b[1],12.8) and near(b[4],0) and near(b[5],24) for n,b in planes),'key flank width'
    assert any(eq(n,(0,-1,0)) and near(b[2],3) and near(b[3],3) and near(b[1],12.8) and near(b[4],0) and near(b[5],24) for n,b in planes),'key flank width'
    assert any(eq(n,(0,0,1)) and near(bb[4],14) and near(bb[5],14) for n,bb in planes),'gear width plane'
    reports=independent_profile(s)
    return s,{'faces':len(s.Faces()),'bore_and_hub':small,'chamfers':cones,'three_profile_sections':reports,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_cache={}
def cached_views(s):
    if id(s) not in _cache:_cache.clear();_cache[id(s)]=(s,*views(s))
    return _cache[id(s)][1:]
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,value='Ra 6,3')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Колесо зубчатое',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','6±0,05','22,8±0,05','⌀92±0,1','⌀50±0,1','⌀20H7(+0,021)','14±0,05','24±0,1','1±0,1×45°±1°','2фаски','Ra1,6','Ra3,2','Ra6,3','Б(10:1)','Кромкизубьевпритупитьдо0,2мм','Недляпроизводства.Учебноезадание.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert txt((203,284,232,295))=='Ra3,2','tooth flank Ra address'
        assert txt((294,141,321,152))=='Ra1,6','bore Ra address'
        assert txt((128,264,165,276))=='Б(10:1)','detail scale caption'
        from gear_table_0081 import check as check_table
        from field26 import check as check_field26
        table=check_table(p);field26=check_field26(p,R['designation'])
        from aux_locality import inspect as verify_aux
        verify_aux(p,128)
        paths=p.get_drawings();thick=[];thin=[];arrows=[];circles=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']):
                r=dr['rect'];circles.append((tuple(v/U for v in (r.x0,r.y0,r.x1,r.y1)),w,dr.get('dashes')))
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        for rad,width,dashed in ((92,.6,False),(88,.22,True),(83,.22,False)):
            target=(145-rad,140-rad,145+rad,140+rad)
            assert any(all(abs(a-b)<.04 for a,b in zip(target,rr)) and abs(w-width)<.02 and (dashes!='[] 0')==dashed for rr,w,dashes in circles),('conventional gear circle',rad,width,dashed)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for y in (40,240):
            arrow_at((145,y),(1,0));assert exact((145,y-2.5),(145,y+2.5),thick),'section trace terminal'
        for y in (57,223):assert exact((278,y),(306,y),thick),'root line in axial section'
        for l,r in [((119.4,174),(165,174)),((278,32),(306,32)),((278,253),(326,253))]:
            assert exact(l,r,thin);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for x,a,b in [(107,134,146),(262,48,232),(346,90,190),(363,120,160)]:
            assert exact((x,a),(x,b),thin);arrow_at((x,a),(0,-1));arrow_at((x,b),(0,1))
        ang=math.pi/88;flank=(145+440*math.sin(ang),335-10*(44*math.cos(ang)-41.5))
        for t,b in [((325,119),(342,101)),((298,160),(293,151)),(flank,(205,294))]:
            assert exact(t,b,thin),('requirement leader',t);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        c=check_cross(p,(145,140));assert check_raster_cross(p,c['center_mm'])
        f,a=cached_views(s);assert len(closed_loops(a['section']))==2,'axial cut two sides'
        def sampled(lines,fn,detail=False):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    n=max(1,int(math.dist(a,b)/.15))
                    for k in range(n):
                        pp=(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n)
                        if not detail or (41.02<pp[0]<46.98 and -4.48<pp[1]<4.48):out.append(fn(pp))
            return out
        hlr=f['sharp']+f['silhouette']
        allpts=[sampled([l for l in hlr if max(math.hypot(*p) for p in l)<30],E),sampled(a['section'],A),sampled(hlr,D,detail=True)]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert points and all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true profile/section/detail missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        def fraction(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<160 for v in z.samples)/len(z.samples)
        assert .03<fraction((281,62,303,82))<.2,'gear body hatch'
        assert all(fraction(box)<.015 for box in ((281,49,303,51),(281,53,303,56),(281,224,303,226.5),(281,229,303,231))),'axial teeth incorrectly hatched'
        return {'three_conventional_radii':True,'three_thick_table_boundaries':True,'table_cells':51,'table':table,'field26':field26,'checked_dim_lines':7,'profile_section_detail_sample_counts':[len(q) for q in allpts],'tooth_hatching_excluded':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0081.step';pdf=ROOT/'SPURV-0081.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        # Real erroneous profile with same tip/root radii and ends, same tooth count.
        p=tmp/'not_involute.step';m=make_model(p,'not_involute');deltas['not_involute']=m.Volume()-s.Volume()
        neg.append(reject(lambda:check_model(p),'not_involute'))
        # 180° rotation preserves every gear tooth position while flips keyed datum address.
        p=tmp/'opposite_key.step';m=s.rotate((0,0,0),(0,0,1),180);cq.exporters.export(m,str(p));deltas['opposite_key']=m.Volume()-s.Volume()
        neg.append(reject(lambda:check_model(p),'opposite_key'))
        # Alter only hub length with a real Boolean cut.
        p=tmp/'hub_short.step';m=s.cut(cq.Solid.makeBox(100,100,2,cq.Vector(-50,-50,23)));cq.exporters.export(m,str(p));deltas['hub_short']=m.Volume()-s.Volume()
        neg.append(reject(lambda:check_model(p),'hub_short'))
        for label in ('wrong_teeth','wrong_alpha','wrong_span','invented_control','swap_symbol','pitch_continuous','hatched_tooth','wrong_trace','wrong_fit','wrong_ra','detail_wrong_scale','rough_general_unscaled','rough_bracket_oversized','rough_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (145,286,167,314)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'tooth flank masked'))
        from field26 import check as verify26
        for label in ('field26_empty','field26_mask','field26_wrong_angle','field26_wrong_name','table_mask'):
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:
                p=d[0]
                if label=='table_mask':
                    box=fitz.Rect(*[v*U for v in (555,128.4,588,136.6)])
                    p.draw_rect(box,color=(1,1,1),fill=(1,1,1),overlay=True)
                else:
                    box=fitz.Rect(*[v*U for v in (40,6,70,17)])
                    if label=='field26_mask':p.draw_rect(box,color=(1,1,1),fill=(1,1,1),overlay=True)
                    elif label=='field26_empty':
                        p.add_redact_annot(box,fill=False);p.apply_redactions(images=0,graphics=0,text=0)
                    else:
                        pass
                d.save(str(q))
            if label in ('field26_wrong_angle','field26_wrong_name'):
                from pypdf import PdfReader,PdfWriter
                from pypdf.generic import ContentStream,NumberObject,FloatObject,TextStringObject
                rr=PdfReader(str(pdf));ww=PdfWriter(clone_from=rr);page=ww.pages[0];cc=ContentStream(page.get_contents(),ww);ops=cc.operations
                assert ops[-9][1]==b'cm' and ops[-4][1]==b'Tj'
                if label=='field26_wrong_angle':
                    ops[-9]=([NumberObject(1),NumberObject(0),NumberObject(0),NumberObject(1),ops[-9][0][4],FloatObject(1155.0)],b'cm')
                else:
                    old=str(ops[-4][0][0]);ops[-4]=([TextStringObject(old[:-1]+'2')],b'Tj')
                cc.operations=ops;page.replace_contents(cc);ww.write(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        repeat=tmp/'repeat.pdf';render(step,repeat);assert sha(repeat)==sha(pdf),'exact replay'

    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
