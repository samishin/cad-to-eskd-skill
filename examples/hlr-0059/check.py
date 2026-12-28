"""Independently verify re-imported BRep, sheet graphics and supplied requirements."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import fitz,cadquery as cq
from geometry import ROOT,section,make_model,visible_edges,end_projection
from drawing import render,A,B,OX,CY,BX,BY,EX,EY,TX,TY,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import sys
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from pdf_unilateral_deviation import check_unilateral
from pdf_dimension_spacing import inspect as inspect_spacing
from pdf_thread_section_witness import audit_fixed_thread_arc,audit_cut_arrow
R=json.loads((ROOT/"requirements.json").read_text())
N=R["nominal"]

def rr(x):return round(float(x),5)
def bbtuple(b):return tuple(rr(v) for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
def check_model(path):
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,"solid"
    assert bbtuple(s.BoundingBox())==(0,88,-35,35,-42,42),"overall / centered flats"
    axc=[];holes=[];cones=[];slotwall=[];floor=[];flats=[];slotends=[]
    for f in s.Faces():
        b=f.BoundingBox(); box=bbtuple(b);a=f._geomAdaptor()
        if f.geomType()=="CYLINDER":
            c=a.Cylinder();r=rr(c.Radius());axis=c.Axis();pos=axis.Location();d=axis.Direction()
            if abs(d.X())>.999:
                y,z=rr(pos.Y()),rr(pos.Z())
                row=(r,box[0],box[1],y,z)
                if r==4:holes.append(row)
                else:axc.append(row)
            elif abs(d.Z())>.999:slotends.append((r,rr(pos.X()),rr(pos.Y())))
        elif f.geomType()=="CONE":
            c=a.Cone();cones.append((rr(c.SemiAngle()),box[0],box[1]))
        elif f.geomType()=="PLANE":
            if box[4]==box[5]==21:floor.append((box,rr(f.Area())))
            if box[2]==box[3] and abs(box[2])>30:flats.append((box[2],box[0],box[1]))
            if box[2]==box[3] and abs(box[2])==4:slotwall.append(box)
    # Cylinder axis, not centre of mass of interrupted cylinder.
    assert sorted(axc)==sorted([(20,1,20,0,0),(10,1,58,0,0),(18.5,20,24,0,0),(14,58,86.5,0,0),(24,24,66,0,0),(42,68,86,0,0),(42,68,86,0,0)]),"axial geometry"
    assert sorted(holes)==sorted([(4,66,88,y,z) for y,z in N["holes"]["centers_yz"]]),"nonidentical hole addresses"
    assert sorted(flats)==[(-35,66,88),(35,66,88)],"flat addresses"
    assert sorted(slotends)==[(4,34,0),(4,56,0)],"slot endpoint radii and centres"
    assert len(slotwall)==2 and sorted(q[2] for q in slotwall)==[-4,4] and all(q[:2]==(34,56) for q in slotwall),"slot width/sides"
    assert len(floor)==1 and floor[0][0]==(30,60,-4,4,21,21) and abs(floor[0][1]-(22*8+math.pi*16))<.0001,"slot address/depth/floor"
    angle=rr(math.pi/4)
    assert sorted(cones)==sorted([(angle,0,1)]*2+[(angle,66,68)]*2+[(angle,86,88)]*2+[(angle,86.5,88)]),"five chamfers (seven conical patches)"
    ea=section(s,(0,0,0),(0,1,0));eb=section(s,(45,0,0),(1,0,0))
    assert len(ea)==38 and len(eb)==6,"section topology"
    return s,ea,eb
def samples(edges,transform):
    # Independent sampling of the curve, different from the renderer's subdivision.
    pts=[]
    for e in edges:
        n=max(3,math.ceil(e.Length()/0.85))
        for i in range(n):
            v=e.positionAt((i+.37)/n)
            pts.append(transform((v.x,v.y,v.z)))
    return pts
from terminal_tick import audit_pdf
def check_pdf(path,solid,ea,eb):
    audit_pdf(path,"0059")
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1
        p=d[0]
        form1_result=verify_form1(p,page_format="А2",designation=R["designation"],name="Втулка с пазом",scale="2:1",material=R["material"],revision=R["revision"])
        cross_checks=[check_cross(p,xy) for xy in [(111,125),(71,85),(151,85),(71,165),(151,165),(502,117),(315,TY)]]
        assert all(check_raster_cross(p,c['center_mm']) for c in cross_checks)
        rows=[('⌀48h6', (193.2, 136), '(-0,016)', (0, -1), False), ('⌀20H7', (216.2, 136), '(+0,021)', (0, -1), True), ('8', (496.3, 57), '+0,025', (1, 0), True)]
        deviations=[check_unilateral(p,n,xy,t,d,upper=u) for n,xy,t,d,u in rows]
        thread_witness=audit_fixed_thread_arc(p,(111,125),30,expected_start_deg=40)
        cuts=[audit_cut_arrow(p,(111,y),(1,0),"А",(95,y+1.6),trace_ends=((111,y-2.5),(111,y+5.7)) if y<EY else ((111,y-5.7),(111,y+2.5))) for y in (33,217)]
        cuts += [audit_cut_arrow(p,(315,y),(1,0),"Б",(299,y+1.5),trace_ends=((315,y-2.5),(315,y+5.7)) if y<TY else ((315,y-5.7),(315,y+2.5))) for y in (TY-57,TY+57)]
        norm=re.sub(r"\s+","",p.get_text())
        req=["88±0,10","22±0,05","20±0,10","22±0,10","30±0,10","⌀48h6(-0,016)","⌀20H7(+0,021)","M40×1,5-6g","M30×2-6H","⌀84±0,15","⌀28±0,10","⌀37±0,10","70±0,10","4отв.⌀8+0,15","сквозные","4+0,10","2×45°2фаски","1,5×45°","Ra0,8","Ra1,6","Ra3,2","Ra6,3","0,04","0,05","В(5:1)","Б-Б","А-А","45±0,05","8+0,025","R4*","Учебноезадание.Недляпроизводства."]
        assert all(t in norm for t in req),[t for t in req if t not in norm]
        assert "Техническиетребования" not in norm and "I(5:1)" not in norm,"obsolete heading/detail letter"
        assert any(line.strip()=="В" for line in p.get_text().splitlines()),"detail leader label"
        assert norm.count("20±0,05")==4 and norm.count("30±0,10")==3,"coordinate/dimension count"
        assert any("osifont-italic" in q[3] for q in p.get_fonts()),"font"
        def region(x0,y0,x1,y1):
            return re.sub(r"\s+","",p.get_text(clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)])))
        assert "Ra0,8" in region(305,175,339,188),"seat Ra address"
        assert "Ra3,2" in region(532,45,566,56),"slot Ra address"
        assert "45±0,05" in region(556,65,568,166),"slot depth label address"
        assert "22±0,05" in region(354,24,403,31),"flange thickness tolerance address"
        assert "22±0,10" in region(354,213,403,220),"thread length tolerance address"
        # Independently declared paper positions of the flange size and adjacent
        # dimension, not inferred from the text. STEP geometry is checked above.
        spacing=inspect_spacing(p,[
            {'id':'flange-upper-contour','against':'contour','dimension':[357,30.5,401,30.5],'reference':[361,41,397,41]},
            {'id':'flange-upper-parallel','against':'dimension','dimension':[357,30.5,401,30.5],'reference':[225,22.5,401,22.5]},
            {'id':'flange-lower-contour','against':'contour','dimension':[357,219.5,401,219.5],'reference':[361,209,397,209]},
            {'id':'flange-lower-parallel','against':'dimension','dimension':[357,219.5,401,219.5],'reference':[341,228,401,228]},
        ])
        assert all(q['state']=='selected_pair_ok' for q in spacing), spacing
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
        apts=samples(ea,A);bpts=samples(eb,B)
        ep=samples(end_projection(solid),lambda q:(EX+2*q[0],EY-2*q[1]))
        tp=samples(visible_edges(solid,(0,0,1),(1,0,0)),lambda q:(TX+2*q[0],TY+2*q[1]))
        # Spatial bucketing keeps the verifier practical for densely sampled curves.
        grid={}
        for a,b in seg:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):
                    grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return [seg for k in (-1,0,1) for l in (-1,0,1) for seg in grid.get((i+k,j+l),())]
        for pts in(apts,bpts,ep,tp):
            assert all(any(distance(q,a,b)<.055 for a,b in candidates(q)) for q in pts),"BRep section or projection contour missing / shifted"
        # A true raster check rejects erased contours even if vectors/text survive.
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False)
        buf=pix.samples_mv
        def ink(x,y,rad=2):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pts in (apts,bpts,ep,tp):
            assert sum(ink(*q) for q in pts)/len(pts)>.97,"section raster occluded"
        # Bore interior must remain unhatched. Check several point offsets away from axes.
        assert not any(ink(BX+x,BY+y,1) for x in (-7,-5,5,7) for y in (-7,-5,5,7)),"bore hatch false"
        return {"form1":form1_result,"source_tokens":len(req),"unilateral_deviations":deviations,"thread_arc":thread_witness,"cut_arrows":cuts,"BRep_A_edges":len(ea),"BRep_B_edges":len(eb),"independent_outline_samples":[len(apts),len(bpts)],"HLR_projection_samples":[len(ep),len(tp)],"section_visibility":"checked","dimension_spacing":spacing}
def main():
    step=ROOT/"SPURV-0059.step";pdf=ROOT/"SPURV-0059.pdf"
    solid,ea,eb=check_model(step);result=check_pdf(pdf,solid,ea,eb)
    rejected=[];model_tests={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for name,kwargs in [("slot_shift_same_volume",{"slot_shift":2}),("whole_flats_shift",{"flat_shift":1}),("hole_shift_same_volume",{"hole_shift":1})]:
            p=tmp/(name+".step");m=make_model(p,**kwargs)
            model_tests[name]=m.Volume()-solid.Volume()
            try:check_model(p)
            except AssertionError:rejected.append(name)
            else:raise AssertionError(name+" accepted")
        for name in ("old_detail_letter","old_tt_heading","slotdim","thread","rough","swap_tolerance","missing_b","printed_zero","missing_parentheses","wrong_deviation_row","missing_thread_arc","wrong_thread_arc_radius","arc_on_axis","shift_reference_arc","full_thread_circle","thick_thread_arc","reverse_A_arrow","wrong_B_label","old_spacing_upper","old_spacing_lower","tight_parallel_lower"):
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
        bad=tmp/"masked_b.pdf"
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (BX-47,BY-47,BX+47,BY+47)]),color=(1,1,1),fill=(1,1,1),overlay=True)
            d.save(str(bad))
        try:check_pdf(bad,solid,ea,eb)
        except AssertionError:rejected.append("masked_b")
        else:raise AssertionError("hidden contour accepted")
    out={"status":"educational prototype","manufacturing_release_allowed":False,"verified":result,"mutations_rejected":rejected,"volume_delta_mm3":model_tests,"volume_mm3":solid.Volume(),"approximate_mass_kg_symbolic_threads":solid.Volume()*7.85e-6,
    "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (step,pdf,ROOT/"requirements.json")}}
    (ROOT/"report.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
