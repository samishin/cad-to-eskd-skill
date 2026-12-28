"""Independently verify re-imported BRep, sheet graphics and supplied requirements."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import fitz,cadquery as cq
from geometry import ROOT,section,make_model,visible_edges,vector,tangent,nrm,A,B
from drawing import render,cutA,cutB,aux_edges,end_edges,AX,AY,BX,BY,EX,EY,VX,VY,GX,GY,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
R=json.loads((ROOT/"requirements.json").read_text())
N=R["nominal"]
def rr(x):return round(float(x),5)
def check_model(path):
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,"solid"
    b=s.BoundingBox()
    assert tuple(rr(q) for q in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))==(-36,32,-36,36,0,60),"index flat and axial extent"
    axc=[];pads=[];ports=[];cone=[];index=[]
    for f in s.Faces():
        b=f.BoundingBox();p=f.Center();g=f.geomType();q=f._geomAdaptor()
        if g=="CYLINDER":
            cc=q.Cylinder();r=rr(cc.Radius());d=cc.Axis().Direction();loc=cc.Axis().Location()
            if abs(d.Z())>.999:
                axc.append((r,rr(b.zmin),rr(b.zmax),rr(loc.X()),rr(loc.Y())))
            else:
                theta=rr(math.degrees(math.atan2(loc.Y(),loc.X())))
                ports.append((theta,r,rr(loc.Z()),rr(math.hypot(loc.X(),loc.Y()))))
                # Cylinder axis must be radial, not just located in the vicinity of pad.
                a=math.radians(theta)
                assert abs(d.X()*math.cos(a)+d.Y()*math.sin(a))>.99999,"nonradial port axis"
        elif g=="CONE":
            cc=q.Cone();d=cc.Axis().Direction();p0=cc.Axis().Location();ap=cc.Apex()
            if abs(d.Z())>.999:
                cone.append(("axial",rr(cc.SemiAngle()*180/math.pi),rr(b.zmin),rr(b.zmax)))
            else:
                theta=rr(math.degrees(math.atan2(p0.Y(),p0.X())))
                cone.append(("port",theta,rr(cc.SemiAngle()*180/math.pi),rr(math.hypot(p0.X(),p0.Y())),rr(math.hypot(ap.X(),ap.Y())),rr(p0.Z())))
        elif g=="PLANE":
            nn=f.normalAt()
            if abs(nn.z)<1e-5:
                theta=rr(math.degrees(math.atan2(nn.y,nn.x)))
                dist=rr(nn.dot(p))
                if theta==0:index.append((dist,rr(b.zmin),rr(b.zmax)))
                else:pads.append((theta,dist,rr(b.zmin),rr(b.zmax)))
    assert index==[(32,0,12)],"index flat address"
    assert sorted(pads)==[(-45,25,18,38),(45,25,18,38)],"pad angle/address"
    assert sorted(axc)==sorted([(36,1,11,0,0),(30,12,46,0,0),(10,1,48,0,0),(24,46,59,0,0),(14,48,59,0,0)]),"axial shoulders/bores"
    assert sorted(ports)==[(-45,3.5,28,24.4),(45,3.5,28,24.4)],"two radial pilot addresses"
    assert sorted(c for c in cone if c[0]=="axial")==sorted([("axial",45,0,1)]*2+[("axial",45,11,12)]+[("axial",45,59,60)]*2),"axial chamfers"
    tip=rr(15-3.5/math.tan(math.radians(59)))
    assert sorted(c for c in cone if c[0]=="port")==sorted([("port",45,45,25,20.9,28),("port",-45,45,25,20.9,28),("port",-45,59,15,tip,28)]),"blind cone addressed to negative-angle port / chamfers"
    # Direct point-in-solid tracing; distinguish actual connectivity, not just labels/diameters.
    traces={}
    for angle in (45,-45):
        seq=[]
        for u in (24,18,15.2,14,13,12,10.4,9):
            seq.append(bool(s.isInside(vector(angle,u),1e-6)))
        traces[str(angle)]=seq
    assert traces["45"]==[False]*8,"through port"
    assert traces["-45"]==[False,False,False,False,False,True,True,False],"blind web"
    ea=section(s,(0,0,0),tangent(A));eb=section(s,(0,0,0),tangent(B))
    assert len(ea)==40 and len(eb)==41,"cut topology"
    return s,ea,eb,traces
def samples(edges,transform):
    # Independent sampling of the curve, different from the renderer's subdivision.
    pts=[]
    for e in edges:
        n=max(3,math.ceil(e.Length()/0.85))
        for i in range(n):
            v=e.positionAt((i+.37)/n)
            pts.append(transform((v.x,v.y,v.z)))
    return pts
def check_pdf(path,solid,ea,eb):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1
        p=d[0]
        form1_result=verify_form1(p,page_format="А2",designation=R["designation"],name="Втулка с площадками",scale="2:1",material=N["material"],revision=R["revision"])
        cross_checks=[check_cross(p,xy) for xy in [(106,125),(103,300),(296,300)]]
        assert all(check_raster_cross(p,c['center_mm']) for c in cross_checks)
        rows=[('⌀20H7',(210.2,136),'(+0,021)',(0,-1),True),('⌀48h6',(366.2,136),'(-0,016)',(0,-1),False)]
        deviations=[check_unilateral(p,n,xy,v,d,upper=u) for n,xy,v,d,u in rows]
        norm=re.sub(r"\s+","",p.get_text())
        req=["60±0,10","12±0,05","14±0,10","12±0,10","⌀48h6","-0,016","⌀20H7","+0,021","⌀72±0,15","⌀60±0,10","⌀28±0,10","M8×1-6H","⌀7+0,10","45°±0,25°","32±0,10","18±0,10","20±0,10","28±0,05","25±0,05","7±0,10","10±0,10","118°±1°","0,6×45°","1×45°","Ra0,8","Ra1,6","Ra3,2","Ra6,3","0,05","Д(5:1)","Б-Б","А-А","Учебноезадание.Недляпроизводства."]
        assert all(t in norm for t in req),[t for t in req if t not in norm]
        assert "Техническиетребования" not in norm and "I(5:1)" not in norm,"obsolete heading/detail letter"
        assert any(line.strip()=="Д" for line in p.get_text().splitlines()),"detail leader label"
        assert norm.count("45°±0,25°")==2 and norm.count("0,6×45°")==2,"angular/countersink count"
        assert any("osifont-italic" in q[3] for q in p.get_fonts()),"font"
        def region(x0,y0,x1,y1):
            return re.sub(r"\s+","",p.get_text(clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)])))
        assert "M8×1-6H" in region(118,267,166,277),"thread at view V"
        from pdf_thread_section_witness import audit_thread_diameter
        rr=8/math.sqrt(2)
        thread_diameter=audit_thread_diameter(p,(103+rr,300-rr),(103-rr,300+rr),bend=(129,274),shelf_end=(166,274),label="M8×1-6H",label_box=(144,272,145,273))

        assert "⌀7+0,10" in region(314,317,359,327),"plain hole at view G"
        assert "Ra3,2" in region(111,259,143,269),"Ra address on V"
        assert "Ra3,2" in region(304,259,336,269),"Ra address on G"
        assert "7±0,10" in region(274,73,286,90),"thread depth on A"
        assert "10±0,10" in region(480,73,493,97),"blind depth on B"
        assert "Б-Б" in region(474,5,508,17),"section reference"
        # Exact detail callout anchored to the declared circle circumference,
        # not a nearby point in the hatch field; verify final vector and no arrow.
        center=(BX+56,BY-30);tip=(center[0]+11/math.sqrt(2),center[1]-11/math.sqrt(2))
        bend=(508,52)
        def near_mm(pt,q):return math.hypot(pt.x/U-q[0],pt.y/U-q[1])<.045
        assert any(it[0]=="l" and ((near_mm(it[1],tip) and near_mm(it[2],bend)) or (near_mm(it[2],tip) and near_mm(it[1],bend)))
                   for dr in p.get_drawings() if .15*U<(dr.get("width") or 0)<.35*U for it in dr["items"]),"detail D leader misses circumference"
        # Confirm actual circle's vector bounds and no triangular marker at tip.
        assert any(len(dr["items"])==4 and all(it[0]=="c" for it in dr["items"])
                   and all(abs(v/U-w)<.045 for v,w in zip(dr["rect"],(center[0]-11,center[1]-11,center[0]+11,center[1]+11))) for dr in p.get_drawings()),"detail D circle"
        assert not any(dr.get("fill")== (0.,0.,0.) and len(dr["items"])==3 and
                       any(it[0]=="l" and any(near_mm(pt,tip) for pt in it[1:]) for it in dr["items"]) for dr in p.get_drawings()),"detail D unexpected arrow"
        # Thick outlines in actual published PDF (not just extracted text).
        seg=[]
        for dr in p.get_drawings():
            if (dr.get("width") or 0)<.5*U:continue
            for kind,*pp in dr["items"]:
                if kind=="l":seg.append(tuple((a.x/U,a.y/U) for a in pp))
        def distance(q,a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
            t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
            return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        apts=samples(ea,cutA);bpts=samples(eb,cutB)
        ep=samples(end_edges(solid),lambda q:(EX+2*q[0],EY-2*q[1]))
        vp=samples(aux_edges(solid,45,True),lambda q:(VX+2*q[0],VY-2*q[1]))
        gp=samples(aux_edges(solid,-45,False),lambda q:(GX+2*q[0],GY-2*q[1]))
        # Spatial bucketing keeps the verifier practical for densely sampled curves.
        grid={}
        for a,b in seg:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):
                    grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return [seg for k in (-1,0,1) for l in (-1,0,1) for seg in grid.get((i+k,j+l),())]
        for pts in(apts,bpts,ep,vp,gp):
            assert all(any(distance(q,a,b)<.055 for a,b in candidates(q)) for q in pts),"BRep section or projection contour missing / shifted"
        # A true raster check rejects erased contours even if vectors/text survive.
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False)
        buf=pix.samples_mv
        def ink(x,y,rad=2):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pts in (apts,bpts,ep,vp,gp):
            assert sum(ink(*q) for q in pts)/len(pts)>.97,"section raster occluded"
        # Actual through route is clear in the cut; blind web remains hatched.
        assert not any(ink(AX+56+dx,AY-2*u,1) for dx in (-3,3) for u in (12,14,16)),"open port incorrectly hatched"
        return {"form1":form1_result,"source_tokens":len(req),"BRep_A_edges":len(ea),"BRep_B_edges":len(eb),"independent_outline_samples":[len(apts),len(bpts)],"HLR_projection_samples":[len(ep),len(vp),len(gp)],"section_visibility":"checked","deviations":deviations,"thread_diameter":thread_diameter}
def main():
    step=ROOT/"SPURV-0060.step";pdf=ROOT/"SPURV-0060.pdf"
    solid,ea,eb,tr=check_model(step);result=check_pdf(pdf,solid,ea,eb)
    rejected=[];model_tests={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for name,kwargs in [("swap_same_volume",{"swap":True}),("blind_depth_shift",{"depth_shift":.5}),("pad_shift",{"pad_shift":.2}),("port_angle_shift",{"port_angle_shift":1})]:
            p=tmp/(name+".step");m=make_model(p,**kwargs)
            model_tests[name]=m.Volume()-solid.Volume()
            try:check_model(p)
            except AssertionError:rejected.append(name)
            else:raise AssertionError(name+" accepted")
        for name in ("old_detail_letter","old_tt_heading","old_detail_tip","roles","depth","ra","sectionref","printed_zero","wrong_deviation_row","missing_parentheses","thread_old_leader","thread_minor_target","thread_missing_opposite_arrow"):
            p=tmp/(name+".pdf");render(step,p,name)
            try:check_pdf(p,solid,ea,eb)
            except AssertionError:rejected.append(name)
            else:raise AssertionError(name+" accepted")
        # Final PDF markup regression: forbidden vertical continuation and invented organization.
        for key in ("form9_extra_divider","form9_invented_organization"):
            bad=tmp/(key+".pdf")
            with fitz.open(str(pdf)) as doc:
                page=doc[0]
                x,y=page.rect.width/U-190,page.rect.height/U-60
                if key=="form9_extra_divider":
                    page.draw_line(fitz.Point((x+155)*U,(y+40)*U),fitz.Point((x+155)*U,(y+55)*U),width=.30*U)
                else:
                    page.insert_text(fitz.Point((x+140)*U,(y+50)*U),"Unknown organization",fontsize=3*U)
                doc.save(str(bad))
            try:check_pdf(bad,solid,ea,eb)
            except ValueError as exc:
                assert "PDF_FORM1_ORGANIZATION" in str(exc)
                rejected.append(key)
            else:raise AssertionError(key+" accepted")
        bad=tmp/"masked_blind.pdf"
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (BX+47,BY-53,BX+65,BY-22)]),color=(1,1,1),fill=(1,1,1),overlay=True)
            d.save(str(bad))
        try:check_pdf(bad,solid,ea,eb)
        except AssertionError:rejected.append("masked_blind")
        else:raise AssertionError("hidden contour accepted")
    out={"status":"educational prototype","manufacturing_release_allowed":False,"verified":result,"radial_probe_solid":tr,"mutations_rejected":rejected,"volume_delta_mm3":model_tests,"volume_mm3":solid.Volume(),"approximate_mass_kg_symbolic_threads":solid.Volume()*7.85e-6,
    "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (step,pdf,ROOT/"requirements.json")}}
    (ROOT/"report.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
