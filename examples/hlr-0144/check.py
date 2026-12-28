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
from OCP.TopAbs import TopAbs_REVERSED
def check_model(path):
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-34,34,-26,26,0,34)),'envelope'
    # Refined BRep volume checked against actual section integration below.
    v=s.Volume(1e-8);assert abs(v-36048.11196075)<.02,'coarse independent section volume'
    types={x:sum(f.geomType()==x for f in s.Faces()) for x in set(f.geomType() for f in s.Faces())}
    assert types=={'CYLINDER':19,'BSPLINE':16,'PLANE':17},('actual surface types',types)
    def box(x,y,w,h):return (x-w/2,x+w/2,y-h/2,y+h/2)
    def bbox(w):
        b=w.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax
    def area(w,h,r):return w*h-(4-math.pi)*r*r
    def radii(w):return sorted(e._geomAdaptor().Circle().Radius() for e in w.Edges() if e.geomType()=='CIRCLE')
    def keypts(rad,w,h,r,t):
        a,b=w/2,h/2;u,v=a-r,b-r;q=r/math.sqrt(2)
        ends=[(-u,-b),(u,-b),(a,-v),(a,v),(u,b),(-u,b),(-a,v),(-a,-v)]
        mids=[(0,-b),(u+q,-v-q),(a,0),(u+q,v+q),(0,b),(-u-q,v+q),(-a,0),(-u-q,-v-q)]
        def interp(P,offset):
            return [((1-t)*rad*math.cos(math.radians(offset+45*j))+t*x,(1-t)*rad*math.sin(math.radians(offset+45*j))+t*y) for j,(x,y) in enumerate(P)]
        return interp(ends,-112.5),interp(mids,-90)
    def sampled_area(w,N=800):
        A=0
        for e in w.Edges():
            c=e._geomAdaptor();a,b=c.FirstParameter(),c.LastParameter();pts=[c.Value(a+(b-a)*j/N) for j in range(N+1)]
            d=sum(a.X()*b.Y()-b.X()*a.Y() for a,b in zip(pts,pts[1:]))/2
            A+=(-d if e.wrapped.Orientation()==TopAbs_REVERSED else d)
        return abs(A)
    slices=[];mid=None;witnesses=0
    for z in (2,5.999,6.001,9.999,10.001,14.5,19,23.5,27.999,28.001,32,33.999):
        op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,z),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
        wires=cq.Wire.combine(cq.Shape.cast(op.Shape()).Edges());actual=[bbox(w) for w in wires]
        if z<6:
            expected=[box(0,0,68,52),box(0,0,24,24),box(23,-18,10,5),box(27,0,7,7),box(-27,-14,5,5),box(-27,14,5,5)]
            assert match(actual,expected),('flange/profile/holes',z,actual)
            for coords,rs in zip(expected,([5]*4,[12],[2.5]*2,[3.5],[2.5],[2.5])):
                assert eq(radii(next(w for w in wires if eq(bbox(w),coords))),rs,1e-5),'real radii in flange section'
        elif z<10:
            expected=[box(0,0,24,24),box(0,0,36,36)]
            assert match(actual,expected),('lower cylindrical profile',z,actual)
            for coords,r in zip(expected,(12,18)):assert eq(radii(next(w for w in wires if eq(bbox(w),coords))),[r]),'actual bottom round profile'
        elif z<28:
            t=(z-10)/18
            expected=[box(0,0,24+8*t,24),box(0,0,36+8*t,36)]
            assert match(actual,expected),('actual intermediate section',z,actual)
            for coords,params in zip(expected,((12,32,24,4),(18,44,36,10))):
                w=next(w for w in wires if eq(bbox(w),coords));eds=w.Edges();assert len(eds)==8 and all(e.geomType()=='BSPLINE' for e in eds)
                ends,mids=keypts(*params,t)
                actual_ends=[e.startPoint().toTuple()[:2] for e in eds]
                # OCCT orientations may reverse all/several edges; test both endpoint sets.
                allends=[p for e in eds for p in (e.startPoint().toTuple()[:2],e.endPoint().toTuple()[:2])]
                assert all(sum(eq(q,w,1e-5) for q in allends)==2 for w in ends),'true linearly transported seams'
                # Intersection curve parameterization near a station is not a
                # geometric midpoint. Directly test distance to the true edge.
                for x,y in mids:
                    q=cq.Vertex.makeVertex(x,y,z)
                    assert min(e.distance(q) for e in eds)<1e-5,('physical transported midpoint',z,x,y)
                witnesses+=16
            if z==19:
                aa=sorted(sampled_area(q) for q in wires);mid=aa[1]-aa[0]
        else:
            expected=[box(0,0,32,24),box(0,0,44,36)]
            assert match(actual,expected),('upper rounded profile',z,actual)
            for coords,r in zip(expected,(4,10)):
                assert eq(radii(next(w for w in wires if eq(bbox(w),coords))),[r]*4,1e-5),'true upper radii'
        slices.append({'z_mm':z,'loops':actual})
    assert mid is not None
    f=area(68,52,5)-2*math.pi*2.5**2-math.pi*3.5**2-(5*5+math.pi*2.5**2)-math.pi*12**2
    a0=math.pi*(18**2-12**2);a1=area(44,36,10)-area(32,24,4)
    V=6*f+4*a0+18/6*(a0+4*mid+a1)+6*a1
    assert abs(V-v)<.02,('section integration / BRep',V,v)
    return s,{'faces':52,'surface_types':types,'volume_mm3':v,'independent_section_integration_mm3':V,'integration_residual_mm3':V-v,'actual_slices':slices,'linear_interpolation_witnesses':witnesses}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CACHE={}
def checked_views(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Переходник кожуха',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[
        ((153,17,167,24),'68±0,1'),((49,98,56,112),'52±0,1'),((46,36,58,43),'4×R5'),((153,30,167,37),'44±0,1'),((153,44,167,51),'32±0,1'),((246,52,259,59),'4×R10'),((111,139,123,146),'4×R4'),
        ((61,222,68,236),'34±0,1'),((75,228,82,242),'28±0,1'),((240,247,247,259),'10±0,1'),((254,251,261,263),'6±0,1'),((152,273,168,280),'⌀24±0,1'),((152,285,168,292),'⌀36±0,1'),((100,269,114,276),'Ra3,2'),
        ((441,40,455,47),'36±0,1'),((441,52,455,59),'24±0,1'),((380,187,394,194),'7±0,05'),((359,218,366,234),'12±0,05'),((346,258,353,274),'28±0,05'),((412,301,438,309),'2отв.⌀5+0,1'),((502,322,516,329),'7±0,05'),((526,284,533,300),'26±0,05'),((539,239,557,246),'⌀7±0,05'),((498,181,513,188),'11±0,05'),((540,215,547,229),'8±0,05'),((486,203,502,210),'10±0,05'),((520,223,527,237),'5±0,05'),((442,229,459,236),'2×R2,5*'),((545,13,559,20),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Центрыпрофилейифланцасовпадают.','ПереходполинейчатымповерхностяммоделиSTEP.','Размердлясправок.','Недляпроизводства.'])
        stack=check_unilateral(p,'2отв.⌀5',(413.37,306.4),'+0,1',(1,0),upper=True)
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
        dims=[((92,23),(228,23)),((55,53),(55,157)),((116,36),(204,36)),((128,50),(192,50)),
              ((67,195),(67,263)),((81,207),(81,263)),((246,243),(246,263)),((260,251),(260,263)),((136,279),(184,279)),((124,291),(196,291)),
              ((412,46),(484,46)),((424,58),(472,58)),((380,193),(394,193)),((365,214),(365,238)),((352,238),(352,294)),((502,328),(516,328)),((532,266),(532,318)),((494,187),(516,187)),((546,214),(546,230)),((484,209),(504,209)),((526,225),(526,235))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            dx,dy=b[0]-a[0],b[1]-a[1];arrow_at(a,(-dx,-dy));arrow_at(b,(dx,dy))
        for x in (86,234):arrow_at((x,105),(0,-1));assert exact((x-2.5,105),(x+2.5,105),thick)
        for y in (15,163):arrow_at((160,y),(-1,0));assert exact((160,y-2.5),(160,y+2.5),thick)
        arrow_at((92,267),(0,-1))
        for tip,bend in [(F((-29-5/math.sqrt(2),21+5/math.sqrt(2))),(65,42)),(F((12+10/math.sqrt(2),8+10/math.sqrt(2))),(240,58)),(F((-12-4/math.sqrt(2),-8-4/math.sqrt(2))),(104,145)),(T((-27+2.5/math.sqrt(2),-14-2.5/math.sqrt(2))),(407,308)),(T((27+3.5/math.sqrt(2),-3.5/math.sqrt(2))),(533,245)),(T((23-2.5-2.5/math.sqrt(2),18-2.5/math.sqrt(2))),(463,235))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='68±0,1');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б','В')]
        assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b,t=checked_views(s);assert len(closed_loops(a['section']))==3 and len(closed_loops(b['section']))==2,'cut topology'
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
        for sg in (-1,1):
            local=[(160+sg*(24+8*(z-10)/18),263-2*z) for z in [12+i*.25 for i in range(57)]]
            assert sum(map(ink,local))/len(local)>.95,'local physical loft wall raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert .025<frac((117,199,127,204))<.30,'A-A left material hatch'
        assert .025<frac((193,199,202,204))<.30,'A-A right material hatch'
        assert frac((153,232,157,240))<.02,'A-A loft bore hatch'
        assert .025<frac((414,78,422,92))<.30,'B-B material hatch'
        assert .025<frac((476,78,482,92))<.30,'B-B material hatch'
        assert frac((444,109,446,118))<.02,'B-B open loft hatch'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':len(dims),'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'section_loops':[3,2]}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0144.step';pdf=ROOT/'SPURV-0144.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('flange_width','flange_length','flange_height','flange_r','inner_d','inner_width','inner_len','inner_r','outer_d','outer_width','outer_len','outer_r','z1','z2','height','left_d','right_d','slot_width','slot_length','slot_x','right_y','left_shift','inner_shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-8)-s.Volume(1e-8);neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
        for label in ('hatch_A','hatch_B','flange_width','flange_length','flange_r','outer_w','outer_h','inner_w','inner_h','outer_r','inner_r','height','upper_station','lower_station','flange_h','inner_d','outer_d','left_x','left_y','left_pitch','left_d','right_x','right_y','right_d','slot_x','slot_y','slot_l','slot_w','slot_r','cut_direction','small_label'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (130,220,136,229)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'loft wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
