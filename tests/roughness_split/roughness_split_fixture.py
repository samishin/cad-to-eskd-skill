"""Narrow SVG-free physical STEP/PDF fixture, GOST 2.309-73 2.9.
Not an OCR engine; no interpretation of untrusted arbitrary CAD/PDF.
"""
import json, hashlib, math, sys, tempfile
from pathlib import Path
import cadquery as cq
import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
ROOT=Path(__file__).parent
U=72/25.4
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
TT=FT(FONT);CAP=TT['glyf'][TT.getBestCmap()[ord('H')]].yMax/TT['head'].unitsPerEm
pdfmetrics.registerFont(TTFont('Drawing',FONT))
REQHASH='0e26fef84bff36464bd692da828e4b9d1441215768cb56450e23270bdfac4c8b'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def close(a,b,t=.0001):return abs(a-b)<t
def same(a,b,t=.0001):return len(a)==len(b) and all(close(x,y,t) for x,y in zip(a,b))
def make_step(path,mutation=None):
    outer=cq.Solid.makeCylinder(12,71 if mutation=='wrong_length' else 70,cq.Vector(0,0,0),cq.Vector(1,0,0))
    bore=cq.Solid.makeCylinder(6 if mutation=='wrong_bore' else 5,20,cq.Vector(0,0,0),cq.Vector(1,0,0))
    solid=outer.cut(bore)
    if mutation=='groove':
        ring=cq.Solid.makeCylinder(12,2,cq.Vector(29,0,0),cq.Vector(1,0,0)).cut(cq.Solid.makeCylinder(11,2,cq.Vector(29,0,0),cq.Vector(1,0,0)))
        solid=solid.cut(ring)
    cq.exporters.export(solid,str(path))
def authority(path=ROOT/'requirements.json'):
    q=json.loads(Path(path).read_text())
    assert q['outer']=={'address':'outer-cylinder-unique-face','axis':'+X','diameter_mm':24,'interval_mm':[0,70]},'outer face authority'
    assert q['roughness_intervals']==[
        {'face':'outer-cylinder-unique-face','x_mm':[0,30],'parameter':'Ra','value_um':'0,4'},
        {'face':'outer-cylinder-unique-face','x_mm':[30,70],'parameter':'Ra','value_um':'3,2'}],'authorial interval/value association'
    assert q['boundary_from_left_end_mm']==30 and q['bore']=={'diameter_mm':10,'depth_mm':20} and q['scale']==2 and q['release_allowed'] is False,'fixture dimension authority'
    assert sha(path)==REQHASH,'exact authority hash'
    return q
def geometry(path):
    authority();s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1,'one solid'
    cyl=[];plane=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();n=v.Axis().Direction();loc=v.Axis().Location()
            assert abs(n.X())>.999999 and abs(loc.Y())<1e-5 and abs(loc.Z())<1e-5,'coaxial'
            cyl.append((v.Radius(),b.xmin,b.xmax,f.Area()))
        elif f.geomType()=='PLANE':
            plane.append((b.xmin,b.xmax,f.Area()))
        else:raise AssertionError('unexpected geometry')
    want=[(12,0,70,2*math.pi*12*70),(5,0,20,2*math.pi*5*20)]
    assert len(cyl)==2 and all(sum(same(a,b,.001) for a in cyl)==1 for b in want),'unique continuous outer face / bore extent'
    assert len(plane)==3 and all(sum(same(a,b,.001) for a in plane)==1 for b in [(0,0,math.pi*(144-25)),(20,20,math.pi*25),(70,70,math.pi*144)]),'end planes'
    assert close(s.Volume(),math.pi*(144*70-25*20),.001),'volume'
    cls=BRepClass3d_SolidClassifier(s.wrapped)
    for x,r,inside in [(10,2,False),(10,8,True),(30,2,True),(30,10,True),(50,10,True),(30,13,False)]:
        cls.Perform(gp_Pnt(x,0,r),1e-7)
        assert cls.State()==(TopAbs_IN if inside else TopAbs_OUT),'actual axial section material witness'
    return {'cylindrical_faces':cyl,'planar_faces':plane,'volume_mm3':s.Volume(),'boundary_mm':30,'outer_shape_continuous_across_boundary':True}
# physical paper mapping, independent from requirements when checking
X0=55; Y0=100; S=2; LEFT=55; RIGHT=195; TOP=76; BOTTOM=124; BOUND=115; DIM=48; BORE_END=95; BORE_TOP=90; BORE_BOTTOM=110
H=210;W=297
def render(step,pdf,section=False,mutation=None):
    g=geometry(step)
    outer=next(q for q in g['cylindrical_faces'] if q[0]>10)
    r,a,b,_=outer; bore=next(q for q in g['cylindrical_faces'] if q[0]<10)
    x0=X0+S*a;x1=X0+S*b;top=Y0-S*r;bottom=Y0+S*r;bt=Y0-S*bore[0];bb=Y0+S*bore[0];bx=X0+S*bore[2]
    c=Canvas(str(pdf),pagesize=(W*U,H*U),invariant=True,initialFontName='Drawing')
    def p(x,y):return x*U,(H-y)*U
    def line(a,b,width=.22,dash=None):
        c.setLineWidth(width*U);c.setDash([k*U for k in dash] if dash else []);c.line(*p(*a),*p(*b));c.setDash([])
    def poly(pts,width=.6,fill=False):
        path=c.beginPath();path.moveTo(*p(*pts[0]))
        for z in pts[1:]:path.lineTo(*p(*z))
        path.close();c.setLineWidth(width*U);c.drawPath(path,stroke=not fill,fill=fill)
    def tx(x,y,val,size=3.5,center=False):
        c.setFont('Drawing',size*U/CAP);(c.drawCentredString if center else c.drawString)(*p(x,y),val)
    def arrow(x,y,d):
        poly([(x,y),(x-2.7*d,y-.55),(x-2.7*d,y+.55)],fill=True)
    if section:
        outline=[(x0,top),(x1,top),(x1,bottom),(x0,bottom),(x0,bb),(bx,bb),(bx,bt),(x0,bt)]
        path=c.beginPath();path.moveTo(*p(*outline[0]))
        for k in outline[1:]:path.lineTo(*p(*k))
        path.close()
        if mutation!='missing_hatch':
            c.saveState();c.clipPath(path,stroke=0,fill=0)
            for x in range(-102,320,4):line((x,0),(x+H,H))
            c.restoreState()
        poly(outline)
    else:
        poly([(x0,top),(x1,top),(x1,bottom),(x0,bottom)])
    # centerline, at nominal cylinder axis
    line((x0-6,Y0),(x1+6,Y0),.22,[12,2,2,2])
    boundary=BOUND+(2 if mutation=='boundary_shift' else 0)
    if mutation!='missing_boundary':
        end=bottom if not section or mutation=='cross_hatch' else top
        style=[3,2] if mutation=='dashed_boundary' else None
        line((boundary,DIM-2),(boundary,end),.6 if mutation=='thick_boundary' else .22,style)
        if section and mutation=='partial_hatch_intrusion':line((boundary,top+2),(boundary,top+9))
    if mutation!='missing_dim':
        line((x0,top),(x0,DIM-2))
        endx=boundary+3 if mutation=='dim_wrong_end' else boundary
        line((x0,DIM),(endx,DIM));arrow(x0,DIM,-1);arrow(endx,DIM,-1 if mutation=='wrong_dim_arrow' else 1)
        if mutation!='missing_dim_text':tx((x0+endx)/2,DIM-1.6,'32' if mutation=='wrong_dim_value' else '30',center=True)
    for i,(x,val) in enumerate([(75,'0,4'),(150,'3,2')]):
        if mutation=='swap_ra':val='3,2' if i==0 else '0,4'
        if mutation=='misplaced_sign' and i==0:x=130
        if mutation=='off_contour' and i==0:y=top-3
        else:y=top
        if mutation=='missing_sign' and i==0:continue
        if mutation=='missing_ra_text' and i==1:val=''
        line((x-2.5,y-3.5),(x,y),.3)
        line((x,y),(x+4.5,y-7.8),.6 if mutation=='bad_symbol_stroke' and i==0 else .3)
        line((x+4.5,y-7.8),(x+22,y-7.8),.3)
        if val:tx(x+5,y-2.1,'Ra '+val,size=2.5 if mutation=='small_ra_font' and i==0 else 3.5)
    if mutation=='extra_same_ra':
        x=185;y=top
        line((x-2.5,y-3.5),(x,y),.3);line((x,y),(x+4.5,y-7.8),.3);line((x+4.5,y-7.8),(x+22,y-7.8),.3);tx(x+5,y-2.1,'Ra 3,2')
    tx(25,26,'Учебный фрагмент: '+('осевой разрез' if section else 'вид'),4.2)
    tx(25,160,'Масштаб 2:1. Условные требования Ra заданы автором.',3.5)
    tx(25,170,'Не для производства. Не полная КД.',3.5)
    c.save()
def verify(pdf,step,section):
    g=geometry(step)
    d=fitz.open(pdf);p=d[0]
    assert len(d)==1 and same((p.rect.width/U,p.rect.height/U),(W,H),.02),'A4 physical format'
    lines=[];arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;dash=dr.get('dashes','')
        pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width,dash));pts.append(a);pts.append(b)
            elif it[0]=='re':
                q=it[1];t=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)]
                lines.extend((a,b,width,dash) for a,b in zip(t,t[1:]+t[:1]))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        return any(close(width,w,.003) and dash in ('[] 0','[] 0.0',None) and ((same(a,x,.03) and same(b,y,.03)) or (same(a,y,.03) and same(b,x,.03))) for x,y,width,dash in lines)
    def arrow(t,d):
        return any(any(same(t,q,.03) for q in pts) and all((q[0]-t[0])*d<.04 for q in pts) and any((q[0]-t[0])*d<-1 for q in pts) for pts in arrows)
    def trace(txt):
        return [r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])==txt]
    assert exact((LEFT,TOP),(RIGHT,TOP),.6) and exact((LEFT,BOTTOM),(RIGHT,BOTTOM),.6),'actual outer silhouette'
    assert exact((BOUND,DIM-2),(BOUND,TOP if section else BOTTOM),.22),'addressed boundary: exact physical position, extent, continuous thin'
    if section:
        # reject any extra near-vertical strokes intruding into actual nominal material at boundary (x=30);
        # hatch strokes are diagonal and hence cannot be mistaken for the boundary.
        for a,b,w,dash in lines:
            if abs(a[0]-b[0])<.03 and abs(a[0]-BOUND)<.08:
                assert not (min(a[1],b[1])<BOTTOM-.03 and max(a[1],b[1])>TOP+.03),'boundary intrudes into hatched section'
        assert exact((LEFT,BORE_TOP),(BORE_END,BORE_TOP),.6) and exact((BORE_END,BORE_TOP),(BORE_END,BORE_BOTTOM),.6),'actual bore section'
        # Rendered pixels demonstrate hatched material and unhatched bore.
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def frac(rect):
            a,b,c,e=[round(v*U*3) for v in rect];buf=pix.samples_mv
            return sum(buf[y*pix.stride+x]<130 for x in range(a,c) for y in range(b,e))/((c-a)*(e-b))
        assert frac((125,80,145,118))>.035 and frac((60,92,90,98))<.015,'material hatch / bore void'
    assert exact((LEFT,TOP),(LEFT,DIM-2),.22) and exact((LEFT,DIM),(BOUND,DIM),.22),'boundary locating dimension'
    assert arrow((LEFT,DIM),-1) and arrow((BOUND,DIM),1),'dimension arrow addresses'
    dim=trace('30');assert len(dim)==1 and abs(dim[0]['chars'][0][2][1]/U-(DIM-1.6))<.1,'boundary size shown 30'
    traces=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars']).startswith('Ra ')]
    assert len(traces)==2,'two addressed roughness inscriptions, no duplication'
    embedded=next(x for x in p.get_fonts() if 'osifont-italic' in x[3])
    import io
    font=FT(io.BytesIO(d.extract_font(embedded[0])[3]));order=font.getGlyphOrder()
    witnesses=[]
    for x,val,interval in [(75,'0,4',(0,30)),(150,'3,2',(30,70))]:
        for a,b in [((x-2.5,TOP-3.5),(x,TOP)),((x,TOP),(x+4.5,TOP-7.8)),((x+4.5,TOP-7.8),(x+22,TOP-7.8))]:
            assert exact(a,b,.3),'roughness geometry / true contour address'
        r=trace('Ra '+val);assert len(r)==1,'correct Ra value present'
        origin=tuple(v/U for v in r[0]['chars'][0][2])
        assert same(origin,(x+5,TOP-2.1),.04),'Ra assigned to correct physical interval, not merely matching bag of text'
        heights=[]
        for c in r[0]['chars']:
            if chr(c[0]).isdigit():
                glyph=font['glyf'][order[c[1]]]
                heights.append((glyph.yMax-glyph.yMin)/font['head'].unitsPerEm*r[0]['size']/U)
        assert all(abs(q-3.5)<.09 for q in heights),'physical roughness font cap'
        addr=(x-X0)/2;assert interval[0]<addr<interval[1]
        witnesses.append({'interval_mm':interval,'sign_anchor_paper_mm':[x,TOP],'outer_face_x_mm':addr,'value_um':val,'cap_mm':heights})
    return {'geometry':g,'section':section,'boundary_paper_x_mm':BOUND,'boundary_mm':30,'width_mm':.22,'roughness_witnesses':witnesses,'release_allowed':False}
def main():
    step=ROOT/'fixture.step'
    if not step.is_file():make_step(step)
    geometry(step)
    cases=[];positive=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for sec in (False,True):
            name='section' if sec else 'view'
            pdf=ROOT/(name+'.pdf');render(step,pdf,sec);positive.append(verify(pdf,step,sec))
            repeat=tmp/'repeat.pdf';render(step,repeat,sec);assert sha(repeat)==sha(pdf),'exact PDF repeat'
            base=['swap_ra','boundary_shift','missing_boundary','dashed_boundary','thick_boundary','missing_dim','missing_dim_text','wrong_dim_value','dim_wrong_end','wrong_dim_arrow','misplaced_sign','off_contour','missing_sign','missing_ra_text','bad_symbol_stroke','small_ra_font','extra_same_ra']
            if sec:base+=['cross_hatch','partial_hatch_intrusion','missing_hatch']
            for m in base:
                candidate=tmp/'negative.pdf';render(step,candidate,sec,m)
                try:verify(candidate,step,sec)
                except AssertionError as e:cases.append({'case':name+':'+m,'rejected':True,'reason':str(e)})
                else:raise AssertionError('ACCEPTED '+name+':'+m)
        for m in ('swapped_ra','shifted_boundary','wrong_face','release','tampered_metadata'):
            candidate=tmp/'bad-requirements.json';q=authority()
            if m=='swapped_ra':q['roughness_intervals'][0]['value_um'],q['roughness_intervals'][1]['value_um']=q['roughness_intervals'][1]['value_um'],q['roughness_intervals'][0]['value_um']
            if m=='shifted_boundary':q['boundary_from_left_end_mm']=31
            if m=='wrong_face':q['roughness_intervals'][1]['face']='bore'
            if m=='release':q['release_allowed']=True
            if m=='tampered_metadata':q['purpose']='other'
            candidate.write_text(json.dumps(q))
            try:authority(candidate)
            except AssertionError as e:cases.append({'case':'requirements:'+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED requirements '+m)
        for m in ('wrong_length','wrong_bore','groove'):
            candidate=tmp/'bad.step';make_step(candidate,m)
            try:geometry(candidate)
            except AssertionError as e:cases.append({'case':'STEP:'+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
    (ROOT/'report.json').write_text(json.dumps({'status':'PASS','norm':'ГОСТ 2.309-73 п.2.9 черт.15','source':'СГАУ 2014 Рыжкова/Комаровская стр.21 рис.40','positive':positive,'negative_count':len(cases),'negatives':cases,'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':{k:sha(ROOT/(k+'.pdf')) for k in ('view','section')},'requirements_sha256':sha(ROOT/'requirements.json'),'release_allowed':False},indent=2,ensure_ascii=False)+'\n')
    print('PASS',len(cases))
if __name__=='__main__':main()
