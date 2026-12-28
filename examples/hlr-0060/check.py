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
def axis_symbol_at(page,x,y,bottom):
    # Derived axis sign §6.6 fig25a: base aligned with diameter-line continuation.
    h=3.5;half=h*math.tan(math.pi/6)
    exp=[(x-half,y),(x+half,y),(x,y-h)]
    def pt(v):return (v.x/U,v.y/U)
    def close(a,b):return math.dist(a,b)<.06
    triangles=[];stems=[]
    for q in page.get_drawings():
        items=q['items']
        if q.get('fill')==(0.,0.,0.) and len(items)==3 and all(i[0]=='l' for i in items):
            v=[pt(i[1]) for i in items]
            if all(any(close(a,b) for b in v) for a in exp):triangles.append(v)
        if q.get('color')==(0.,0.,0.) and .17<(q.get('width') or 0)/U<.31:
            stems.extend((pt(i[1]),pt(i[2])) for i in items if i[0]=='l')
            for i in items:
                if i[0]=='re':
                    x0,y0,x1,y1=[v/U for v in i[1]];corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
                    stems.extend(zip(corners,corners[1:]+corners[:1]))
    assert len(triangles)==1,'axis symbol triangle base inverted or disconnected'
    def line(a,b):return any((close(a,l) and close(b,r)) or (close(a,r) and close(b,l)) for l,r in stems)
    assert line((x,y),(x,bottom)) and line((x,y-h),(x,y-8)),'axis symbol diameter continuation/stem'
    for xx,yy in ((x,y-.5),(x-.5,y-.5),(x+.5,y-.5),(x,y-2),(x,y-5)):
        q=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (xx-.1,yy-.1,xx+.1,yy+.1)]),colorspace=fitz.csGRAY,alpha=False)
        assert q.samples and min(q.samples)<120,'axis triangle/stem masked'
    for a,b in [((x-3.5,y-15),(x+3.5,y-15)),((x+3.5,y-15),(x+3.5,y-8)),((x+3.5,y-8),(x-3.5,y-8)),((x-3.5,y-8),(x-3.5,y-15))]:
        assert line(a,b),'datum frame size 2h'
    return {'height_mm':h,'apex_angle_deg':60,'frame_height_mm':7,'base_mm':exp[:2],'vertex_mm':exp[2],'diameter_line_mm':[(x,y),(x,bottom)],'scope':'graphic only; functional authority not inferred'}

def app_a_check(page,frames,dim_tokens,axis):
    """Actual PDF geometry and embedded subset glyph IDs, not nominal point sizes."""
    import io
    from fontTools.ttLib import TTFont
    fonts=[f for f in page.get_fonts(full=True) if 'osifont-italic' in f[3]]
    assert len(fonts)==1,'one embedded drawing font'
    b=page.parent.extract_font(fonts[0][0])[-1];assert b,'embedded drawing font'
    font=TTFont(io.BytesIO(b));units=font['head'].unitsPerEm;order=font.getGlyphOrder()
    traces=[(''.join(chr(c[0]) for c in tr['chars']),tr) for tr in page.get_texttrace()]
    def h_of(tr):
        hs=[]
        for c in tr['chars']:
            if not (chr(c[0]).isdigit() or chr(c[0])=='А'):continue
            g=font['glyf'][order[c[1]]];hs.append(g.yMax*tr['size']/units/U)
        assert hs,'no bound numeric/source glyph'
        assert all(abs(h-3.5)<.035 for h in hs),('actual font h',hs)
        return hs
    observed=[]
    for token,count in dim_tokens:
        matches=[tr for text,tr in traces if text==token]
        assert len(matches)==count,('dimension token count',token,len(matches))
        observed.extend(h for tr in matches for h in h_of(tr))
    lines=[((it[1].x/U,it[1].y/U),(it[2].x/U,it[2].y/U)) for dr in page.get_drawings() if .17<(dr.get('width') or 0)/U<.31 for it in dr['items'] if it[0]=='l']
    for dr in page.get_drawings():
        if not .17<(dr.get('width') or 0)/U<.31:continue
        for it in dr['items']:
            if it[0]=='re':
                x0,y0,x1,y1=[v/U for v in it[1]];corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
                lines.extend(zip(corners,corners[1:]+corners[:1]))
    close=lambda a,b:math.dist(a,b)<.06
    def ln(a,b):
        assert any((close(a,l) and close(b,r)) or (close(a,r) and close(b,l)) for l,r in lines),('App.A frame or symbol',a,b)
    def local_font(text,x0,y0,x1,y1):
        m=[tr for t,tr in traces if t==text and x0<tr['chars'][0][2][0]/U<x1 and y0<tr['chars'][0][2][1]/U<y1]
        assert len(m)==1,('addressed FCF or datum text',text,x0,y0)
        return h_of(m[0])
    def raster(a,b):
        for i in (.2,.5,.8):
            x=a[0]+i*(b[0]-a[0]);y=a[1]+i*(b[1]-a[1])
            pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x-.1,y-.1,x+.1,y+.1)]),colorspace=fitz.csGRAY,alpha=False)
            assert pix.samples and min(pix.samples)<120,'App.A selected stroke masked'
    symbols=[]
    for x,y,val,kind in frames:
        for a,b in [((x,y),(x+29,y)),((x+29,y),(x+29,y+7)),((x+29,y+7),(x,y+7)),((x,y+7),(x,y)),((x+7,y),(x+7,y+7)),((x+22,y),(x+22,y+7))]:
            ln(a,b);raster(a,b)
        ss=[((x+.7,y+6.3),(x+6.3,y+.7))] if kind=='runout' else [((x+.7,y+6.3),(x+6.3,y+6.3)),((x+3.5,y+.7),(x+3.5,y+6.3))]
        for a,b in ss:ln(a,b);raster(a,b)
        if kind=='runout':
            tip=(x+6.3,y+.7);witnesses=[]
            for dr in page.get_drawings():
                items=dr['items']
                if dr.get('fill')==(0.,0.,0.) and len(items)==3 and all(it[0]=='l' for it in items):
                    pts=[(it[1].x/U,it[1].y/U) for it in items]
                    if close(pts[0],tip):witnesses.append(pts)
            assert len(witnesses)==1,'radial runout arrow tip'
        ff=local_font(val,x+7,y,x+22,y+7)+local_font('А',x+22,y,x+29,y+7)
        symbols.append({'symbol':kind,'frame_height_mm':7,'symbol_extent_mm':5.6,'font_h_range_mm':[min(ff),max(ff)]})
    xx,yy=axis;ah=local_font('А',xx-3.5,yy-15,xx+3.5,yy-8)
    return {'dimension_numeric_glyphs':len(observed),'dimension_font_h_range_mm':[min(observed),max(observed)],'datum_font_h_mm':ah[0],'symbols':symbols}

def check_pdf(path,solid,ea,eb):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1
        p=d[0]
        form1_result=verify_form1(p,page_format="А2",designation=R["designation"],name="Втулка с площадками",scale="2:1",material=N["material"],revision=R["revision"])
        from pdf_view_arrows import view_arrow_at
        q=86/math.sqrt(2)
        view_arrows=[view_arrow_at(p,(106+q,125-q),(-1,1)),view_arrow_at(p,(106+q,125+q),(-1,-1))]
        axis=axis_symbol_at(p,368,77,173)
        app_a=app_a_check(p,[(230,204,'0,05','perp')],[('45°±0,25°',2),('60±0,10',1),('32±0,10',1),('⌀20H7',1),('⌀48h6',1),('10±0,10',1),('M8×1-6H',1)],(368,77))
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
        assert "10±0,10" in region(480,44,491,62),"blind depth on B"
        assert "Б-Б" in region(474,5,508,17),"section reference"
        # Relocated depth numeral remains on upward continuation of the same real 75..95 mm dimension.
        def point(q):return (q.x/U,q.y/U)
        def same(a,b):return math.dist(a,b)<.06
        line_witnesses=[((488,75),(488,95)),((488,75),(488,45))]
        lines=[(point(it[1]),point(it[2])) for dr in p.get_drawings() if .17<(dr.get('width') or 0)/U<.31 for it in dr['items'] if it[0]=='l']
        for a,b in line_witnesses:assert any((same(a,l) and same(b,r)) or (same(a,r) and same(b,l)) for l,r in lines),'blind depth dimension/address'
        for a in ((488,75),(488,95)):
            assert any(dr.get('fill')==(0.,0.,0.) and len(dr['items'])==3 and all(it[0]=='l' for it in dr['items']) and same(point(dr['items'][0][1]),a) for dr in p.get_drawings()),'blind depth arrow'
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
        return {"form1":form1_result,"source_tokens":len(req),"BRep_A_edges":len(ea),"BRep_B_edges":len(eb),"independent_outline_samples":[len(apts),len(bpts)],"HLR_projection_samples":[len(ep),len(vp),len(gp)],"section_visibility":"checked","deviations":deviations,"thread_diameter":thread_diameter,"view_arrows_fig14":view_arrows,"axis_symbol_graphic":axis,"app_a":app_a}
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
        for name in ("old_detail_letter","old_tt_heading","old_detail_tip","roles","depth","ra","sectionref","printed_zero","wrong_deviation_row","missing_parentheses","thread_old_leader","thread_minor_target","thread_missing_opposite_arrow","old_view_arrow","reverse_view_arrow","short_view_stem","old_axis_triangle","axis_off_dimension","old_triangle_size","old_fcf_symbol","old_fcf_font","short_fcf_frame","wrong_angle_font"):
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
        bad=tmp/'masked_view_arrow.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (171,54,176,60)]),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(str(bad))
        try:check_pdf(bad,solid,ea,eb)
        except AssertionError:rejected.append('masked_view_arrow')
        else:raise AssertionError('masked view arrow accepted')
        from pdf_glyph_collision_screen import review
        glyphs=review(pdf);assert glyphs['state']=='NO_SELECTED_INK_OVERLAP',glyphs
        repeat=tmp/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    out={"glyph_screen":glyphs,"exact_pdf_repeat":True,"status":"educational prototype","manufacturing_release_allowed":False,"verified":result,"radial_probe_solid":tr,"mutations_rejected":rejected,"volume_delta_mm3":model_tests,"volume_mm3":solid.Volume(),"approximate_mass_kg_symbolic_threads":solid.Volume()*7.85e-6,
    "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (step,pdf,ROOT/"requirements.json")}}
    (ROOT/"report.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
