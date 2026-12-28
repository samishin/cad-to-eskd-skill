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
def check_model(path):
    assert sha(ROOT/'requirements.json')=='039e5aa77fcdcfde4e225c6fa42d9a3f380a2eb79a4c47a5bd1fc53ebc6a7b7a'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-20,40,-20,20,0,16)),'envelope'
    assert len(s.Faces())==11,'faces'
    cy=[];planes=[];side=[];tangent=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            if abs(d.Z())>.999999:cy.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax))
            else:
                assert abs(d.X())>.999999 and abs(d.Y())<1e-6 and abs(d.Z())<1e-6,'side axis'
                side.append((c.Radius(),l.Y(),l.Z(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax))
            if abs(n.z)<1e-6:tangent.append(n.toTuple())
        else:raise AssertionError(g)
    assert match(cy,[(20,0,0,0,16),(14,26,0,0,16),(7,0,0,0,10),(11,0,0,10,16),(4,26,0,0,16)]),'true arcs and coaxial stepped holes'
    assert match(side,[(2.5,0,8,26+math.sqrt(16-6.25),40,-2.5,2.5,5.5,10.5)]),'full intersection lateral bore'
    nx=6/26;ny=math.sqrt(1-nx*nx)
    assert match(planes,[(nx,ny,0,20,0,16),(nx,-ny,0,20,0,16),(0,0,-1,0,0,0),(0,0,1,16,16,16),(0,0,1,10,10,10)]),'tangent planes and horizontal planes'
    angles=[math.degrees(math.asin(abs(v[0]))) for v in tangent];assert len(angles)==2 and all(abs(v-13.342363797088238)<1e-7 for v in angles),'actual tangent angle'
    # Confirm that both planar generators are tangent to both circles, not
    # merely placed at the correct angle.
    for n in tangent:
        assert near(20,14+26*n[0]),'tangent plane support'
    th=math.acos(nx);area=20**2*(math.pi-th)+14**2*th+26*ny*(20+14)
    def simpson(fn,a,b,n=10000):
        h=(b-a)/n;return h/3*(fn(a)+fn(b)+sum((4 if k%2 else 2)*fn(a+k*h) for k in range(1,n)))
    sidevol=simpson(lambda t:2*2.5**2*math.cos(t)**2*(math.sqrt(196-(2.5*math.sin(t))**2)-math.sqrt(16-(2.5*math.sin(t))**2)),-math.pi/2,math.pi/2)
    V=area*16-math.pi*(7**2*10+11**2*6+4**2*16)-sidevol
    assert near(s.Volume(1e-10),V,1e-4),('analytic volume',s.Volume(1e-10),V)
    return s,{'faces':11,'cylinders':cy,'tangent_planes':tangent,'side_bore':side,'measured_tangent_angles_deg':angles,'analytical_outline_area_mm2':area,'analytical_side_bore_volume_mm3':sidevol,'volume_mm3':s.Volume(1e-10),'analytical_volume_mm3':V}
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
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Кулачок эксцентричный',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((28,167,45,174),'R20±0,05'),((350,57,367,64),'R14±0,05'),((198,199,214,206),'26±0,05'),
              ((145,213,163,220),'⌀22±0,05'),((143,297,165,305),'⌀14H7+0,018'),((250,298,266,305),'⌀8±0,05'),
              ((52,250,58,265),'16±0,05'),((184,231,190,245),'6±0,05'),((336,250,342,266),'⌀5±0,05'),((352,267,358,281),'8±0,05'),
              ((78,55,84,68),'Ra3,2'),((175,259,182,272),'Ra1,6'),((544,13,558,19),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Размердлясправок.','Профильавторский:дведугиидвеобщиекасательные.','Уголкасательнойклинии центров13,3424°*.'.replace(' ',''),'Боковоеотверстиеоткрытовотверстиедиаметром8мм.','Учебноезадание.Недляпроизводства.'])
        stack=check_unilateral(p,'⌀14H7',(143.91,302.4),'+0,018',(1,0),upper=True)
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
        for a,b,short in [((154,205),(258,205),False),((110,219),(198,219),False),((126,304),(182,304),False),((242,304),(274,304),False),((58,226),(58,290),False),((190,226),(190,250),False),((342,248),(342,268),False),((358,258),(358,290),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        for x in (62,330):arrow_at((x,112),(0,-1));assert exact((x-2.5,112),(x+2.5,112),thick)
        for x in (66,322):arrow_at((x,258),(0,1));assert exact((x-2.5,258),(x+2.5,258),thick)
        arrow_at((321,103),(-1,0));assert exact((339,103),(321,103),thin)
        for tip,bend in [(F((-20*math.sqrt(3)/2,-10)),(50,173)),(F((26+14*math.sqrt(3)/2,7)),(344,63))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='26±0,05');labs=[v for v in spans if v['text'] in ('А-А','Б-Б (2,5:1)','А','Б','В','В (2,5:1)')]
        assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b,t=checked_views(s);assert len(closed_loops(a['section']))==4 and len(closed_loops(b['section']))==2,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section'],B),samples(t['sharp']+t['silhouette'],T)]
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
        for y in (248,268):
            pp=[(276+38*k/40,y) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'side wall raster'
        for y in (104.75,117.25):
            pp=[(535+25*k/40,y) for k in range(1,40)];assert sum(map(ink,pp))/len(pp)>.95,'side channel in B-B'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((448,100,456,106))<.012,'central hole hatched'
        assert .025<frac((440,72,455,84))<.30,'B-B material hatch'
        assert frac((542,106,551,109))<.012,'side hole hatched'
        assert frac((138,232,146,242))<.012,'counterbore hatched'
        assert .025<frac((84,240,100,252))<.30,'axial section material hatch absent'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':8,'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'side_wall_raster_checked':True,'section_loops':[4,2]}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0120.step';pdf=ROOT/'SPURV-0120.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('radius0','radius1','thickness','primary_dia','counterbore_dia','counterbore_depth','secondary_dia','side_dia','side_height','center_distance','non_tangent','primary_offset','counterbore_offset','secondary_offset','side_blind','side_offset'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label))
        for label in ('hatch_bore','radius0','radius1','centre_distance','counterbore','fit','secondary_dia','thickness','counterbore_depth','side_dia','side_height','bad_cut_direction','small_label','angle'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (277,246,312,250)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'side wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
