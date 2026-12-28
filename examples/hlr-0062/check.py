"""Geometry, actual PDF, and diagnostic DXF verification for exact authored educational profile."""
import hashlib,json,math,re,tempfile,copy
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,blank,make_model,point,section
from drawing import render,Aproj,Bproj,Mproj,Eproj,sections,views,AA,BA,FX,FY,U,mass_contract
from flat_dxf import create,audit,overlap_collinear
from form1_layout import verify_form1

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,tol=4e-5):return abs(a-b)<tol
def eqset(a,b):
    return len(a)==len(b) and all(near(x,y) for x,y in zip(sorted(a),sorted(b)))
def theta(p):return math.degrees(math.atan2(p.x,-p.z))
def load_model(path):
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,"one valid solid"
    return s
def validate_passport(r):
    assert sha(ROOT/'requirements.json')=='68f011e4dbad940e2d8ad71ead9d8ceb44bd8330bfd763b487b2ed2503a450eb',"built-in requirements changed"
    assert r['manufacturing_release_allowed'] is False
    assert r['virtual_neutral_factor']==.4 and r['neutral_factor_source']==R['neutral_factor_source'],"K is revision-bound author input"
    assert r==R,"passport not revision-identical; manual review"
def circle_witness(ed):
    c=ed._geomAdaptor().Circle()
    a,b=ed.startPoint(),ed.endPoint()
    t0,t1=sorted((theta(a),theta(b)))
    return (c.Radius(),t0,t1,ed.Length())
def end_witness(s):
    # Independent actual edges at center of window, not analytical reconstruction from input.
    e=section(s,(0,0,0),(0,1,0))
    return sorted(circle_witness(x) for x in e if x.geomType()=="CIRCLE")
def measured(s):
    box=s.BoundingBox()
    assert all(near(a,b) for a,b in zip((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(-36,10,-20,20,-10,28))),"overall extents"
    radii=[];side=[];wall=[];start=[]
    for f in s.Faces():
        p=f.Center();b=f.BoundingBox()
        if f.geomType()=="CYLINDER":
            c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Y())>.999999 and near(loc.X(),0) and near(loc.Z(),0),"cylinder axis"
            radii.append(c.Radius())
        elif f.geomType()=="PLANE":
            nn=f.normalAt()
            if abs(nn.y)>.999999 and abs(p.y)<10:side.append(p.y)
            if near(p.x,-5) and abs(nn.x)>.999999:start.append(p.x)
            if p.x>1 and p.z<0 and abs(nn.y)<1e-5 and b.ylen<12:wall.append((f,p,nn))
    assert eqset(radii,[8,10]),"inner/outer cylinders"
    assert eqset(side,[-4,4]),"window side address/width"
    assert eqset(start,[-5]),"window start measured on flat"
    assert len(wall)==1,"one end cut face"
    f,p,n=wall[0];assert near(f.Area(),16),"window end cut area"
    assert near((n.x*p.x+n.z*p.z),0),"end plane must contain the cylinder axis"
    # Section B through material outside window, two complete 90 degree circles.
    ed=section(s,(0,10,0),(0,1,0));cir=sorted(circle_witness(e) for e in ed if e.geomType()=="CIRCLE")
    assert len(ed)==8 and len(cir)==2
    for (r,t0,t1,L),target in zip(cir,(8,10)):
        assert near(r,target) and near(t0,0) and near(t1,90) and near(L,r*math.pi/2),"intact bend geometry"
    lines=[e for e in ed if e.geomType()=="LINE"]
    assert eqset([e.Length() for e in lines],[2,2,28,28,36,36]),"flat legs and thickness"
    # Section A (center window); actual distinct inner/outer cut angles.
    w=end_witness(s)
    assert len(w)==2
    for (r,t0,t1,L),target in zip(w,(8,10)):
        assert near(r,target) and near(t0,45) and near(t1,90) and near(L,r*math.pi/4),"radial window cut terminus"
    probes=[(8.01,55,0,True),(8.01,55,5,True),(9,40,0,False),(9,50,0,True),(9,40,5,True),(9.99,46,0,True),(9.99,44,0,False)]
    for rho,ang,y,expected in probes:
        assert bool(s.isInside(point(rho,ang,y),1e-7))==expected,"material probe at window"
    assert not s.isInside(cq.Vector(-4,0,-9),1e-7) and s.isInside(cq.Vector(-6,0,-9),1e-7)
    return dict(inner_radius=cir[0][0],outer_radius=cir[1][0],thickness=cir[1][0]-cir[0][0],bend_deg=cir[0][2]-cir[0][1],
                legs=[36.,28.],width=box.ylen,window_y=sorted(side),window_start=start[0],window_ang_inner=w[0][1],window_ang_outer=w[1][1],
                K=R["virtual_neutral_factor"],probe_count=len(probes)+2,volume_mm3=s.Volume())
def check_model(path):
    validate_passport(R);s=load_model(path)
    return s,measured(s)
def samples(edges,fn):
    out=[]
    for e in edges:
        n=max(3,math.ceil(e.Length()/.65))
        for i in range(n):
            p=e.positionAt((i+.37)/n);out.append(fn((p.x,p.y,p.z)))
    return out
def dist(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1
        p=d[0]
        verify_form1(p,page_format="А2",designation=R['designation'],name="Угольник с окном",scale="2:1",material=R["material"],revision=R["revision"],mass_contract=mass_contract(s))
        raw=re.sub(r'\s+','',p.get_text())
        req=["Б-Б(5:1)","А-А(5:1)","36±0,15","28±0,15","2±0,10","R8±0,2","90°±0,5°","45°*","КромкаК","40±0,20","Развёртка","Линиясгиба",
             "31±0,15","11,91±0,10","16±0,15","8±0,10","K=0,4","Ra3,2наповерхностяхлистабезснятияматериала","Ra6,3навсехторцахреза,включаяокно","Размердлясправок","Учебноезадание.Недляпроизводства."]
        assert all(t in raw for t in req),[t for t in req if t not in raw]
        assert raw.count("40±0,20")==1 and raw.count("11,91±0,10")==1,"do not repeat derived/working dimensions"
        assert any("osifont-italic" in q[3] for q in p.get_fonts()),"font"
        def region(x0,y0,x1,y1):
            return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)])))
        assert "36±0,15" in region(95,214,177,226),"leg length region"
        assert "28±0,15" in region(281,82,294,103),"second leg region"
        assert "45°*" in region(492,186,519,203),"reference angle in cut A"
        assert "11,91±0,10" in region(378,340,407,356),"window length on unfolded"
        # Separate thick outline, thin dimensions and two-dot dash bending lines.
        thick=[];thin=[];bd=[]
        for dr in p.get_drawings():
            w=(dr.get("width") or 0)/U
            for kind,*pp in dr["items"]:
                if kind=="l":lines=[tuple((a.x/U,a.y/U) for a in pp)]
                elif kind=="re":
                    x0,y0,x1,y1=[v/U for v in pp[0]]
                    p0=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
                    lines=list(zip(p0,p0[1:]+p0[:1]))
                else:continue
                for q in lines:
                    if w>=.5:thick.append(q)
                    if .17<=w<=.30:thin.append(q)
                    if len(re.findall(r'[0-9.]+',(dr.get("dashes") or "")))>=7:bd.append(q)
        def exact(a,b,segments):
            return any((math.dist(a,x)<.055 and math.dist(b,y)<.055) or (math.dist(a,y)<.055 and math.dist(b,x)<.055) for x,y in segments)
        # Native HLR / section geometry in actual PDF vectors and raster.
        allpts=[samples(ee,fn) for ee,fn in zip(views(s)+sections(s),[Mproj,Eproj,Bproj,Aproj])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):
                    grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for ni,pts in enumerate(allpts):
            bad=[(q,min((dist(q,a,b) for a,b in candidates(q)),default=999)) for q in pts if not any(dist(q,a,b)<.06 for a,b in candidates(q))]
            assert not bad,(ni,len(bad),bad[:8])
        # Nominal neutral-line pattern independently recomputed from BRep, only K comes from passport.
        rn=geo['inner_radius']+geo['K']*geo['thickness']
        B=rn*math.radians(geo['bend_deg']);L=geo['legs'][0]+geo['legs'][1]+B
        x0=geo['legs'][0]+geo['window_start'];x1=geo['legs'][0]+rn*math.radians(geo['window_ang_outer'])
        y0=geo['width']/2+geo['window_y'][0];y1=geo['width']/2+geo['window_y'][1];W=geo['width'];mid=geo['legs'][0]+B/2
        Q=lambda a,b:(FX+2*a,FY+2*b)
        outer=[Q(0,0),Q(L,0),Q(L,W),Q(0,W)]
        hole=[Q(x0,y0),Q(x1,y0),Q(x1,y1),Q(x0,y1)]
        flat_edges=list(zip(outer,outer[1:]+outer[:1]))+list(zip(hole,hole[1:]+hole[:1]))
        assert all(exact(a,b,thick) for a,b in flat_edges),"flat-pattern contour/address"
        for c,d in bd:
            assert not any(overlap_collinear(a,b,c,d,tol=.0002) for a,b in flat_edges),"PDF BEND duplicates CUT"
        assert len(bd)==2 and exact(Q(mid,0),Q(mid,y0),bd) and exact(Q(mid,y1),Q(mid,W),bd),"bend marker divided around window"
        hx0,hy0=hole[0];hx1,hy1=hole[2];leg=FX+2*L
        strokes=[((FX,343),(hx0,343)),((hx0,352),(hx1,352)),((488,FY),(488,hy0)),((488,hy0),(488,hy1)),
                 ((hx0,hy1),(hx0,354)),((hx1,hy1),(hx1,354))]
        assert all(exact(a,b,thin) for a,b in strokes),"dimensions not tied to window edge"
        # Raster check actual contours, DXF correspondence and dimension lines.
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=2):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pts in allpts:
            assert sum(ink(*q) for q in pts)/len(pts)>.97,"section or projection raster occluded"
        for a,b in flat_edges+strokes:
            pts=[(a[0]+(b[0]-a[0])*i/20,a[1]+(b[1]-a[1])*i/20) for i in range(1,20)]
            assert sum(ink(*q) for q in pts)/len(pts)>.9,"flat outline or dimension raster occluded"
        return dict(tokens=len(req),outline_samples=[len(q) for q in allpts],BRep_edges=[len(x) for x in views(s)+sections(s)],flat_cut_edges=len(flat_edges),
                    dimension_strokes_bound=len(strokes),split_bend_marker=True,flat_window_length=round(x1-x0,6))
def rejected(fn,label):
    try:fn()
    except (ValueError,AssertionError) as e:return (label,str(e)[:180])
    raise AssertionError("incorrect variant accepted: "+label)
def main():
    step=ROOT/'SPURV-0062.step';pdf=ROOT/'SPURV-0062.pdf'
    solid,g=check_model(step)
    results=dict(PDF=check_pdf(pdf,solid,g),cut=audit(ROOT/'cut-only.dxf',g),layout=audit(ROOT/'layout-diagnostic.dxf',g,layout=True))
    neg=[];matches={};profile=load_model(ROOT/'prism.step');w=end_witness(profile)
    # The SAME external end angle but different internal end angle measured, not inferred from a silhouette.
    assert near(w[1][1],45) and near(w[0][1],62.114433)
    assert abs(profile.Volume()-solid.Volume())>17
    assert not profile.isInside(point(8.01,55,0),1e-7) and solid.isInside(point(8.01,55,0),1e-7)
    matches["prism_witness"]={"inner_angle_deg":w[0][1],"outer_angle_deg":w[1][1],"volume_mm3":profile.Volume(),"delta_volume_mm3":profile.Volume()-solid.Volume()}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('prism','until_tangent','wrong_angle','shift_width','shift_length','wrong_width'):
            p=tmp/(label+'.step');make_model(p,label)
            neg.append(rejected(lambda:check_model(p),label))
        for label in ("ref","angle","flat_position","flat_length","flat_k","bend_duplicate","bend_partial_duplicate","flat_text","ra"):
            p=tmp/(label+'.pdf');render(step,p,label)
            neg.append(rejected(lambda:check_pdf(p,solid,g),label))
        for label,is_layout in [('shift',False),('wrong_K',False),('wrong_window',False),('inch',False),('open',False),('bend_in_cut',False),('duplicate_cut',False),('duplicate',True),('partial_duplicate',True),('wrong_layer',True)]:
            p=tmp/(label+'.dxf');create(p,layout=is_layout,mutation=label)
            neg.append(rejected(lambda:audit(p,g,layout=is_layout),label))
        r=copy.deepcopy(R);r['virtual_neutral_factor']=.5
        neg.append(rejected(lambda:validate_passport(r),'passport K replaced'))
        p=tmp/'white-mask.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (FX+59,FY+31,FX+82,FY+49)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(rejected(lambda:check_pdf(p,solid,g),'masked_window'))
        p=tmp/'white-mask-cut.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (AA[0]+23,AA[1]+24,AA[0]+47,AA[1]+41)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
        neg.append(rejected(lambda:check_pdf(p,solid,g),'masked_section_A'))
    report=dict(status="diagnostic educational reference; no NC or release",manufacturing_release_allowed=False,
                measured=g,contrast=matches,verified=results,mutation_rejections=neg,sha256={p.name:sha(p) for p in (step,pdf,ROOT/'prism.step',ROOT/'cut-only.dxf',ROOT/'layout-diagnostic.dxf',ROOT/'requirements.json')})
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
