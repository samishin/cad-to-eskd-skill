"""Independent actual STEP and PDF feature-witness tests; educational only."""
from pathlib import Path
import math,json,hashlib,tempfile,re,sys
import cadquery as cq
import fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,mass_contract,NAME,U,CAP
from form1_layout import verify_form1
from centerlines import check_cross
REQSHA='d8ad9b3ccaa1d8c773c8dbbca213d6266564fe528a9c8b09128ba3ddc0f8432a'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.00006):return abs(a-b)<t
def eq(a,b,t=.00006):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQSHA,'requirement revision'
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox()
    assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,84,-17,17,-17,17)),'bounds'
    assert len(s.Faces())==18,'face inventory'
    cylinders=[];cones=[];planes=[]
    def record(e):return (e.arcCenter().x,e.radius(),e.arcCenter().y,e.arcCenter().z)
    for f in s.Faces():
        g=f.geomType();circs=sorted(record(e) for e in f.Edges() if e.geomType()=='CIRCLE')
        if g=='CYLINDER':
            assert len(circs)==2 and near(circs[0][1],circs[1][1]) and all(near(q[2],0) and near(q[3],0) for q in circs),'coaxial cylinder'
            cylinders.append((circs[0][0],circs[1][0],circs[0][1]))
        elif g=='CONE':
            assert len(circs)==2 and all(near(q[2],0) and near(q[3],0) for q in circs),'coaxial chamfer'
            angle=math.degrees(f._geomAdaptor().Cone().SemiAngle())
            cones.append((circs[0][0],circs[1][0],circs[0][1],circs[1][1],abs(angle)))
        elif g=='PLANE':
            b=f.BoundingBox();assert near(b.xmin,b.xmax) and circs,'transverse plane'
            assert all(near(q[2],0) and near(q[3],0) for q in circs),'coaxial planar boundaries'
            planes.append((b.xmin,tuple(sorted(q[1] for q in circs)),f.Area()))
        else:raise AssertionError('unexpected face geometry')
    want=[(1,16,17),(16,38,14),(38,41,11),(41,65,13),(65,70,10),(70,83,12),(1,23,5.1)]
    assert len(cylinders)==len(want) and all(sum(eq(v,q) for q in cylinders)==1 for v in want),'cylinder addresses/diameters/lengths'
    expected=[(0,1,16,17,45),(83,84,12,11,45),(0,1,6.1,5.1,45)]
    assert len(cones)==3 and all(sum(eq(v,q) for q in cones)==1 for v in expected),'chamfer size/angle'
    ps=[(0,(6.1,16)),(16,(14,17)),(38,(11,14)),(41,(11,13)),(65,(10,13)),(70,(10,12)),(23,(5.1,)),(84,(11,))]
    assert len(planes)==8
    for x,rr in ps:
        area=math.pi*(rr[-1]**2-(rr[0]**2 if len(rr)>1 else 0))
        assert sum(near(a,x) and eq(b,rr) and near(c,area,1e-4) for a,b,c in planes)==1,'blind bottom or shoulder face'
    vol=math.pi*(15*17**2+22*14**2+3*11**2+24*13**2+5*10**2+13*12**2+
                 (16**2+16*17+17**2)/3+(12**2+12*11+11**2)/3
                 -22*5.1**2-(6.1**2+6.1*5.1+5.1**2)/3)
    assert near(s.Volume(),vol,1e-3),'analytic volume'
    a=views(s)[2];assert len(closed_loops(a['section']))==1,'actual axial cut topology'
    return s,{'faces':18,'cylinders':sorted(cylinders),'cones':sorted(cones),'plane_records':planes,'analytic_volume_mm3':vol,'volume_mm3':s.Volume(),'axial_section_edges':len(a['section']),'pilot_depth_mm':23,'manufacturing_release_allowed':False}
X=lambda x:145+2*x
Y=lambda z:112-2*z
Z=lambda z:240-2*z
det=lambda p:(438+5*(p[0]-61),224-5*(p[1]-8))
from terminal_tick import audit_pdf
def check_pdf(path,s,geo):
    audit_pdf(path,"0108")
    with fitz.open(path) as d:
        p,=d
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert p.rotation==0 and p.cropbox==p.mediabox
        paths=p.get_drawings();lines=[];arrows=[];curves=[]
        for v in paths:
            w=(v.get('width') or 0)/U
            if v['type']=='f' and len(v['items'])==3 and all(k[0]=='l' for k in v['items']):
                arrows.append(tuple(c/U for c in v['items'][0][1]))
            if all(k[0]=='c' for k in v['items']):curves.append(v)
            for k in v['items']:
                if k[0]=='l':lines.append((tuple(c/U for c in k[1]),tuple(c/U for c in k[2]),w))
        def has(a,b,w):
            return any(abs(z-w)<.035 and ((eq(a,u,.04) and eq(b,v,.04)) or (eq(a,v,.04) and eq(b,u,.04))) for u,v,z in lines)
        def arrow(a):return sum(eq(v,a,.045) for v in arrows)
        tr=p.get_texttrace()
        def t(q):return ''.join(chr(c[0]) for c in q['chars'])
        def at(txt,box,height=None):
            m=[v for v in tr if t(v)==txt and box[0]-.05<=v['chars'][0][2][0]/U<=box[2]+.05 and box[1]-.05<=v['chars'][0][2][1]/U<=box[3]+.05]
            assert len(m)==1,('addressed annotation',txt,box,len(m))
            z=m[0]
            if height:assert near(z['size']/U*CAP,height,.12),('physical cap',txt)
            rec=fitz.Rect(z['bbox']);pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=rec,colorspace=fitz.csGRAY)
            assert sum(v<130 for v in pix.samples_mv)>15,('visible annotation',txt)
            return z
        # Exact physical coordinates for all independent dimension witnesses.
        for txt,box in [('84*',(221,30,232,34)),('16±0,1',(153,50,169,54)),('22±0,1',(191,50,208,54)),('3±0,1',(216,37,232,43)),('24±0,1',(243,50,260,54)),('14±0,1',(291,50,309,54)),('⌀34±0,15',(151,118,158,123)),('⌀28',(190,117,195,122)),('-0,02',(191,109,196,114)),('⌀22±0,1',(194,156,214,161)),('⌀26',(247,116,253,123)),('-0,03',(248,109,253,114)),('⌀20±0,1',(286,154,303,160)),('⌀24±0,1',(297,116,302,122)),('18±0,1',(154,198,168,204)),('23±0,1',(160,174,175,179)),('M12×1,75-6H',(62,207,80,213)),('⌀10,2',(210,283,217,287)),('+0,1',(221,281,225,285)),('5±0,1',(464,170,473,175)),('Ra 0,8',(187,80,190,83)),('Ra 1,6',(234,82,239,85)),('Ra 3,2',(543,235,547,239)),('Ra 6,3',(537,11,542,15))]:
            at(txt,box)
        for txt,box in [('1±0,1×45°±1°',(94,65,103,71)),('1±0,1×45°±1°',(336,72,347,78)),('1±0,1×45°±1°',(66,266,77,272))]:at(txt,box)
        for txt,box in [('А–А',(220,187,224,193)),('А',(82,65,86,69)),('А',(82,162,86,166)),('Б',(331,211,336,216)),('Б (5:1)',(459,149,464,154))]:
            z=at(txt,box,7)
            # actual raster cap of a first Cyrillic character, not nominal font size
            c=z['chars'][0];rec=fitz.Rect(c[3][0],c[2][1]-7.4*U,c[3][2],c[2][1]+.3*U)
            pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=rec,colorspace=fitz.csGRAY)
            rr=[i for i in range(pix.height) if min(pix.samples_mv[i*pix.stride:i*pix.stride+pix.width],default=255)<145]
            assert rr and 6.7<=(max(rr)-min(rr)+1)/(8*U)<=7.3,('rendered cap',txt)
        # Actual contour from complete centre-plane section; no reconstruction from labels.
        a=views(s)[2]
        for row in a['section']:
            u,v=row[0],row[-1]
            assert has((X(u[0]),Z(u[1])),(X(v[0]),Z(v[1])),.6),('axial cut edge',u,v)
        for lo,hi,r in [(1,16,17),(16,38,14),(38,41,11),(41,65,13),(65,70,10),(70,83,12)]:
            for z in (r,-r):assert has((X(lo),Y(z)),(X(hi),Y(z)),.6),('front HLR',lo,hi,z)
        # Distinct groove cylinders, diameter witness arrows, width on actual detail.
        for x,r in ((156,17),(194,14),(224,11),(251,13),(280,10),(301,12)):
            assert has((x,Y(r)),(x,Y(-r)),.22) and arrow((x,Y(r))) and arrow((x,Y(-r))),('diameter witness',x,r)
        for x,r in ((224,11),(280,10)):
            assert has((x,Y(-r)),(x,160 if x==224 else 158),.22),('groove label leader',x)
        for a,b in [((61,13),(65,13)),((65,13),(65,10)),((65,10),(70,10)),((70,10),(70,12)),((70,12),(75,12))]:
            assert has(det(a),det(b),.6),('actual enlarged groove contour',a,b)
        assert has((458,174),(483,174),.22) and arrow((458,174)) and arrow((483,174)),'actual detail width'
        # Thread symbol: 3/4 arc at nominal major, full minor at real bore, no chamfer circle.
        arc=[v for v in curves if abs((v.get('width') or 0)/U-.22)<.03 and len(v['items'])==3 and
             all(near(math.hypot(k.x/U-72,k.y/U-112),12,.05) for item in v['items'] for k in (item[1],item[-1]))]
        assert len(arc)==1,'internal thread 270° major arc'
        for rr in (34,32,10.2):
            assert sum(len(v['items'])==4 and abs(v['width']/U-.6)<.03 and eq(tuple(q/U for q in v['rect']),(72-rr,112-rr,72+rr,112+rr),.04) for v in curves)==1,'end-view circle'
        assert not any(len(v['items'])==4 and eq(tuple(q/U for q in v['rect']),(59.8,99.8,84.2,124.2),.04) for v in curves),'ordinary thread chamfer not shown in end view'
        for z in (6,-6):
            assert has((X(.1),Z(z)),(X(18),Z(z)),.22) and has((X(18),Z(z)),(X(18),Z(math.copysign(5.1,z))),.6),'thread full profile address'
        assert arrow((X(8),Z(6))) and arrow((X(.5),Z(-5.6))),'thread and bore chamfer leaders'
        assert arrow((72,70)) and arrow((72,154))
        # Direction and arrow heads are geometrically verified, not just tips.
        for yy in (70,154):
            match=[v for v in paths if v['type']=='f' and len(v['items'])==3 and eq(tuple(c/U for c in v['items'][0][1]),(72,yy),.04)]
            assert len(match)==1
            q=[k[1] for k in match[0]['items']]
            assert all(k.x/U>72 for k in q[1:]),'cut arrow orientation'
        check_cross(p,(72,112))
        # Independent visible hatch witnesses away from contour/text and white bore interior.
        def darkness(box):
            pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csGRAY)
            return sum(q<160 for q in pix.samples_mv)/(pix.width*pix.height)
        assert darkness((272,230,282,236))>.025,'axial section hatch'
        assert darkness((166,236,174,238))<.005,'unhatched true bore void'
        assert darkness((462,215,477,220))>.02,'enlarged detail hatch'
        assert arrow(detail_point:=(470.5,214)),'detail roughness actual floor'
        # All technical requirements must stay above the main inscription in its right-hand zone.
        for i in range(1,8):
            assert any(t(v).startswith(str(i)+'. ') and v['chars'][0][2][0]/U>=405 and 284<v['chars'][0][2][1]/U<355 for v in tr),'TT address'
        txt=p.get_text()
        assert 'Учебное задание. Не для производства.' in txt and 'Технические требования' not in txt
        assert '⌀10,2 — отверстие под резьбу в STEP.' in txt,'truthful pilot/thread representation'
    return {'pdf_sha256':sha(path),'true_section_edges':geo['axial_section_edges'],'physical_labels_checked':5,'nominal_diameters_checked':6,'thread_representation':'internal symbolic nominal major arc / actual minor bore, no inference','manufacturing_release_allowed':False}
def test():
    step=ROOT/'SPURV-0108.step';pdf=ROOT/'SPURV-0108.pdf';s,g=check_model(step)
    result=check_pdf(pdf,s,g)
    steperrs=['seat1_dia','seat2_dia','groove1_dia','groove2_dia','groove1_width','groove2_width','swap_grooves','bore_depth','bore_diameter','mouth','head_chamfer','tail_chamfer','through','bore_offset']
    pdferrs=['reverse_cut','arc_missing','arc_minor','arc_full','bevel_ring','no_hatch','wrong_section_label','small_heading','thread_short','thread_end_missing','groove1_width_label','swap_groove_labels','wrong_seat_deviation','wrong_ra','thread_length_label','bore_depth_label','wrong_pitch','detail_no_hatch','detail_floor_shift','detail_width','tt_left','false_thread_model']
    evidence=[]
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        for m in steperrs:
            x=w/(m+'.step');make_model(x,m)
            try:check_model(x)
            except (AssertionError,ValueError) as e:evidence.append({'format':'STEP','mutation':m,'rejection':str(e)})
            else:raise AssertionError('accepted wrong STEP '+m)
            print('PASS STEP',m,flush=True)
        for m in pdferrs:
            x=w/(m+'.pdf');render(step,x,m)
            try:check_pdf(x,s,g)
            except (AssertionError,ValueError) as e:evidence.append({'format':'PDF','mutation':m,'rejection':str(e)})
            else:raise AssertionError('accepted wrong PDF '+m)
            print('PASS PDF',m,flush=True)
        x=w/'repeat.pdf';render(step,x);assert x.read_bytes()==pdf.read_bytes(),'repeat PDF'
    result.update(step_sha256=sha(step),requirements_sha256=sha(ROOT/'requirements.json'),geometry=g,negative_cases=evidence,repeat_pdf_exact=True)
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'negatives':len(evidence),'pdf_sha256':sha(pdf),'step_sha256':sha(step)},ensure_ascii=False))
if __name__=='__main__':test()
