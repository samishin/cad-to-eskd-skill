"""Profile-specific independent CAD measurements and PDF geometry/annotation audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,A,B,T,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
def check_model(path):
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox()
    assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-40,40,-30,30,0,35)),'envelope'
    def area(w,h,r):return w*h-(4-math.pi)*r*r
    v=80*60*30+math.pi*6**2*5-area(16,12,3)*20-area(24,18,4)*10-area(16,36,2)*6-2*math.pi*(2.5**2*20+4.5**2*4)
    assert near(s.Volume(1e-10),v,1e-4),'independent volume'
    assert len(s.Faces())==40,'faces'
    def box(x,y,w,h,a):return (x-w/2,x+w/2,y-h/2,y+h/2,a)
    outer=box(0,0,80,60,4800)
    slices=[]
    for z in (2,10,19,19.999,20.001,21,23.999,24.001,25,29,30.001,34.999):
        op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,z),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
        wires=cq.Wire.combine(cq.Shape.cast(op.Shape()).Edges())
        actual=[]
        for wire in wires:
            b=wire.BoundingBox();prop=GProp_GProps();BRepGProp.SurfaceProperties_s(cq.Face.makeFromWires(wire).wrapped,prop,1e-10);actual.append((b.xmin,b.xmax,b.ymin,b.ymax,prop.Mass()))
        if z>30:expected=[box(30,20,12,12,math.pi*36)]
        elif z>24:expected=[outer,box(-27,0,16,36,area(16,36,2)),box(12,0,24,18,area(24,18,4))]
        elif z>20:expected=[outer,box(12,0,24,18,area(24,18,4))]+[box(-27,y,9,9,math.pi*4.5**2) for y in (-10,10)]
        else:expected=[outer,box(.6*z,0,16,12,area(16,12,3))]+[box(-27,y,5,5,math.pi*2.5**2) for y in (-10,10)]
        assert len(actual)==len(expected) and all(sum(eq(q,w,1e-4) for q in actual)==1 for w in expected),('real horizontal section at',z,actual)
        # Check each actual lower rounded corner against the independently calculated
        # horizontal circular arc, without trusting B-spline entity type.
        if z<20:
            wire=next(w for w in wires if near(w.BoundingBox().xmin,.6*z-8,1e-4))
            curves=[e for e in wire.Edges() if e.geomType()!='LINE'];assert len(curves)==4
            corners=[(.6*z+sx*5,sy*3) for sx in (-1,1) for sy in (-1,1)]
            for e in curves:
                pts=[e.positionAt(i/20) for i in range(21)]
                assert sum(all(abs(math.hypot(p.x-x,p.y-y)-3)<1e-5 for p in pts) for x,y in corners)==1,'actual rounded corner, sheared'
        slices.append({'z_mm':z,'loops':actual})
    return s,{'faces':40,'volume_mm3':s.Volume(1e-10),'analytical_volume_mm3':v,'actual_horizontal_slices':slices,'lower_shift_slope':.6,'transition_height_mm':20,'measured_corner_points':4*4*21}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CACHE={}
def checked_views(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Корпус направляющей',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[
        ((153,17,167,24),'80±0,1'),((47,103,54,117),'60±0,1'),((176,68,192,75),'24±0,05'),((214,102,221,118),'18±0,05'),((259,139,270,146),'4×R4'),
        ((98,188,114,195),'16±0,05'),((60,102,67,118),'36±0,05'),((85,32,101,39),'13±0,05'),((31,53,43,60),'4×R2'),
        ((224,34,236,41),'10±0,1'),((249,54,256,66),'10±0,1'),((263,80,278,87),'⌀12±0,1'),
        ((51,228,58,242),'30±0,1'),((247,237,254,253),'20±0,05'),((164,276,180,283),'12±0,05'),((112,288,128,295),'40±0,05'),
        ((130,271,143,278),'Ra1,6'),((264,194,271,206),'5±0,1'),
        ((367,86,374,100),'6±0,05'),((510,96,517,110),'4±0,05'),((392,65,408,72),'12±0,05'),((413,71,443,78),'2отв.⌀9±0,05'),
        ((415,151,441,159),'2отв.⌀5+0,1'),((440,164,456,171),'20±0,05'),((400,176,416,183),'20±0,05'),
        ((440,235,456,242),'16±0,05'),((474,257,481,273),'12±0,05'),((400,231,411,238),'4×R3'),((537,287,544,303),'30±0,05'),((530.5,12,545,21),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['смещаетсяна12ммпоX','безповоротапрофиля.','Центрыпрофилейнаступенисовпадают;','перпендикулярныопорнойплоскости.','Недляпроизводства.'])
        stack=check_unilateral(p,'2отв.⌀5',(416.37,156.4),'+0,1',(1,0),upper=True)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                seg=dr['items'];pts=[tuple(v/U for v in x[1]) for x in seg if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    (thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
        def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        dims=[((80,23),(240,23)),((53,50),(53,170)),((160,74),(208,74)),((220,92),(220,128)),
              ((90,194),(122,194)),((66,74),(66,146)),((80,38),(106,38)),((220,40),(240,40)),((255,50),(255,70)),
              ((57,205),(57,265)),((253,225),(253,265)),((160,282),(184,282)),((80,294),(160,294)),((270,195),(270,205)),
              ((373,87),(373,99)),((516,99),(516,107)),((388,71),(412,71)),((419,77),(437,77)),((423,158),(433,158)),((428,170),(468,170)),((388,182),(428,182)),
              ((432,241),(464,241)),((480,253),(480,277)),((543,265),(543,325))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            dx,dy=b[0]-a[0],b[1]-a[1];arrow_at(a,(-dx,-dy));arrow_at(b,(dx,dy))
        for x in (74,246):arrow_at((x,110),(0,-1));assert exact((x-2.5,110),(x+2.5,110),thick)
        for y in (44,182):arrow_at((106,y),(-1,0));assert exact((106,y-2.5),(106,y+2.5),thick)
        arrow_at((86,270),(0,-1))
        for tip,bend in [(F((12+8+4/math.sqrt(2),-5-4/math.sqrt(2))),(251,145)),(F((-27-6-2/math.sqrt(2),16+2/math.sqrt(2))),(49,59)),(F((30+6/math.sqrt(2),20-6/math.sqrt(2))),(258,86)),(T((-8+3-3/math.sqrt(2),6-3+3/math.sqrt(2))),(418,237))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='80±0,1');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б','В')]
        assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b,t=checked_views(s);assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==3,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section']+b['full']['sharp']+b['full']['silhouette'],B),samples(t['sharp']+t['silhouette'],T)]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def cand(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for j,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q)) for q in pp),('physical HLR vector',j)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.965,'raster HLR and section'
        for x0 in (144,176):
            local=[(x0+1.2*z,265-2*z) for z in [8+i*.2 for i in range(41)]]
            assert sum(map(ink,local))/len(local)>.95,'local physical skew wall raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert .025<frac((90,236,112,250))<.30,'A-A left material hatch'
        assert .025<frac((215,236,236,250))<.30,'A-A right material hatch'
        assert frac((166,245,171,250))<.02,'A-A skew hole hatch'
        assert .025<frac((396,111,411,135))<.30,'B-B material hatch'
        assert .025<frac((440,113,458,136))<.30,'B-B center material hatch'
        assert .025<frac((486,112,501,136))<.30,'B-B right material hatch'
        assert frac((424,112,427,140))<.02,'B-B bore hatch'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':len(dims),'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'section_loops':[2,3]}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0140.step';pdf=ROOT/'SPURV-0140.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('body_width','body_length','body_thickness','lower_width','lower_height','lower_r','shift','transition','upper_width','upper_height','upper_r','mount_width','mount_depth','mount_length','mount_r','hole_d','cb_d','cb_depth','boss_d','boss_h','boss_x','hole_shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
        for label in ('hatch_A','hatch_B','body_width','body_length','upper_width','upper_height','upper_R','mount_width','mount_length','mount_pos','mount_R','boss_x','boss_y','boss_d','body_thickness','transition','shift','inlet_pos','boss_height','mount_depth','cb_depth','pocket_pos','cb_d','hole_d','pitch','hole_pos','lower_width','lower_height','lower_r','lower_y','cut_direction','small_label'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (156,239,163,244)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'skew wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
