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
    b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-15,15,-30/math.sqrt(3),30/math.sqrt(3),0,24)),'envelope'
    R0=12.5;r=9.75;a=2
    seg=lambda q:a*math.sqrt(q*q-a*a)+q*q*math.asin(a/q)
    V=math.sqrt(3)/2*30**2*13+math.pi*R0**2*11-math.pi*8.25**2*14-math.pi*r**2*10-(math.pi/3*(9.25**2+9.25*8.25+8.25**2)-math.pi*8.25**2)-36*(seg(R0)-seg(r))
    v=s.Volume(1e-10);assert abs(v-V)<1e-5,('independent volume',v,V)
    assert len(s.Faces())==37,'actual face count'
    cy=[];co=[];hexplanes=[];slots=[];floors=[];tops=[];horizontal=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();p=f.Center()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999,'cylinder axis';cy.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();co.append((abs(c.SemiAngle()),c.RefRadius(),l.X(),l.Y(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt()
            if abs(n.z)<1e-6 and near(b.zmin,0) and near(b.zmax,13):hexplanes.append((n.x,n.y,n.dot(p)))
            elif abs(n.z)<1e-6 and near(b.zmin,18) and near(b.zmax,24):slots.append((n.x,n.y,p.x,p.y,n.dot(p),f.Area()))
            elif abs(n.z)>.999999 and near(b.zmin,18) and near(b.zmax,18):floors.append((math.degrees(math.atan2(p.y,p.x))%360,f.Area()))
            elif abs(n.z)>.999999 and near(b.zmin,24) and near(b.zmax,24):tops.append(math.degrees(math.atan2(p.y,p.x))%360)
            else:horizontal.append((n.z,b.zmin,b.zmax))
        else:raise AssertionError(g)
    assert match(cy,[(12.5,0,0,13,24),(8.25,0,0,1,14),(9.75,0,0,14,24)]),'coaxial cylinders'
    assert match(co,[(math.pi/4,9.25,0,0,0,1)]),'true 45 degree cone'
    assert match(hexplanes,[(math.cos(math.radians(j*60)),math.sin(math.radians(j*60)),15) for j in range(6)]),'six true hex planes'
    assert match(horizontal,[(-1,0,0),(1,13,13),(1,14,14)]),'bottom, shoulder, bore step'
    assert len(slots)==12 and len(floors)==6 and len(tops)==6,'six slots and six crown segments'
    assert all(sum(abs((ang-j*60+180)%360-180)<1e-5 and abs(A-(seg(R0)-seg(r)))<1e-5 for ang,A in floors)==1 for j in range(6)),'addressed slot floor areas/phase'
    assert all(sum(abs((ang-(30+j*60)+180)%360-180)<1e-5 for ang in tops)==1 for j in range(6)),'actual crown sector angles'
    for j in range(6):
        a=math.radians(j*60);rad=(math.cos(a),math.sin(a));tan=(-rad[1],rad[0])
        for sign in (-1,1):
            found=[(nx,ny,x,y,d,A) for nx,ny,x,y,d,A in slots if eq((nx,ny),(-sign*tan[0],-sign*tan[1])) and x*rad[0]+y*rad[1]>9.75]
            assert len(found)==1,('addressed slot wall',j,sign)
            nx,ny,x,y,d,A=found[0]
            assert near(x*tan[0]+y*tan[1],sign*2) and near(d,-2),'actual 4 mm width'
            assert near(A,6*(math.sqrt(R0**2-4)-math.sqrt(r**2-4))),'actual wall area'
    return s,{'faces':37,'volume_mm3':v,'independent_analytical_volume_mm3':V,'cylinders':cy,'cone':co,'slot_floor_angles_and_areas':floors,'slot_walls':slots,'crown_sector_angles':tops,'true_hex_planes':hexplanes,'symbolic_thread_not_helical':True}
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
    rough=check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Гайка корончатая',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        data=[((148,16,162,23),'30±0,1'),((239,54,256,61),'⌀25±0,1'),((100,229,107,243),'24±0,1'),((111,239,118,255),'13±0,05'),((207,222,227,231),'6±0,05'),((209,238,216,254),'14±0,05'),((144,195,166,202),'⌀19,5±0,05'),((227,244,234,250),'13'),((147,279,163,286),'M18×1,5'),((93,265,106,272),'1×45°'),((195,266,209,273),'Ra1,6'),((361,113,368,127),'4±0,05'),((528,62,542,79),'60°±0,5°'),((530,12,545,20),'Ra6,3')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in re.sub(r'\s+','',p.get_text()) for q in ['Шестьпазовчерез60°;','перпендикулярнагранишестигранника.','Полныйпрофильрезьбыпослефаскидо13мм','Поледопускаисбегненазначены.','Недляпроизводства.'])
        angle=next(l for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) if any(v['text']=='60°±0,5°' for v in l['spans']))
        assert eq(angle['dir'],(.5,math.sqrt(3)/2),.01),'tangential angle reading direction'
        # Independently tie the reference helper to the actual local sign.
        local_pairs=[((188.5,269),(191,273)),((191,273),(195.5,265.2)),((195.5,265.2),(215,265.2))]
        paths=p.get_drawings()
        for a,b in local_pairs:
            assert sum(abs((dr.get('width') or 0)/U-.22)<.003 and i[0]=='l' and ((eq(a,tuple(v/U for v in i[1]),.035) and eq(b,tuple(v/U for v in i[2]),.035)) or (eq(a,tuple(v/U for v in i[2]),.035) and eq(b,tuple(v/U for v in i[1]),.035))) for dr in paths for i in dr['items'])==1,'actual local roughness geometry and stroke'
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
        dims=[((95,22),(215,22)),((106,212),(106,260)),((117,234),(117,260)),((215,232),(215,260)),((135.5,201),(174.5,201)),((233,234),(233,260)),((137,285),(173,285)),((367,110),(367,130))]
        for a,b in dims:
            assert exact(a,b,thin),('dimension line',a,b)
            dx,dy=b[0]-a[0],b[1]-a[1];arrow_at(a,(-dx,-dy));arrow_at(b,(dx,dy))
        for a,b in [((180,212),(204,212)),((180,224),(204,224)),((202,207),(202,230)),((202,230),(232,230))]:assert exact(a,b,thin),'short external depth and shelf'
        arrow_at((202,212),(0,1));arrow_at((202,224),(0,-1))
        for x in (88,222):arrow_at((x,105),(0,-1));assert exact((x-2.5,105),(x+2.5,105),thick)
        for x in (118,192):arrow_at((x,218),(0,1));assert exact((x-2.5,218),(x+2.5,218),thick)
        arrow_at((125,278),(0,-1))
        for tip,bend in [(F((12.5*math.cos(math.pi/6),12.5*math.sin(math.pi/6))),(231,60)),(A((-8.75,.5)),(114,271))]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        # Thread thin major lines and full-profile boundary have physical thickness
        # and lengths, rather than solely nominal label.
        for x in (137,173):
            assert exact((x,259.5),(x,234),thin),'thread thin major line'
            assert not exact((x,259.5),(x,234),thick),'wrong thread lineweight'
        assert exact((137,234),(173,234),thick),'full-profile boundary'
        curves=[]
        for dr in p.get_drawings():
            if abs((dr.get('width') or 0)/U-.22)<.015 and any(i[0]=='c' for i in dr['items']):
                curves.append([[(q.x/U,q.y/U) for q in i[1:]] for i in dr['items'] if i[0]=='c'])
        assert len(curves)==2,'two addressed arcs'
        dimarc=next(q for q in curves if eq(q[0][0],(544,120),.025));assert len(dimarc)==1 and eq(dimarc[-1][-1],(497,120-94*math.sqrt(3)/2),.025),'actual 60-degree angular dimension arc'
        arrow_at((544,120),(0,1));arrow_at((497,120-94*math.sqrt(3)/2),(-math.sqrt(3)/2,-.5))
        threadarc=next(q for q in curves if eq(q[0][0],(450+18*math.cos(math.radians(40)),265-18*math.sin(math.radians(40))),.025))
        assert len(threadarc)==3 and eq(threadarc[-1][-1],(450+18*math.cos(math.radians(310)),265-18*math.sin(math.radians(310))),.025),'true three-quarter open thread arc'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='30±0,1');labs=[v for v in spans if v['text'] in ('А-А (2:1)','Б-Б (5:1)','А','Б','В','В (2:1)')]
        assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,b,t=checked_views(s);assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==6,'cut topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['full']['sharp']+b['full']['silhouette'],B),samples([row for row in t['sharp']+t['silhouette'] if not(len(row)>2 and max(abs(math.hypot(*p)-9.25) for p in row)<1e-5)],T)]
        section_edges=[(B(x),B(y)) for l in b['section'] for x,y in zip(l,l[1:])]
        rear_only=[q for q in pts[2] if min(dist(q,x,y) for x,y in section_edges)>.25]
        assert len(rear_only)>30,'§7.10 true background'
        pts.append(rear_only)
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
        assert all(ink((375,y)) for y in (114,116,118,120,122,124,126)),'§7.10 actual rear-only hex outline raster'
        local=[(x,110) for x in [498+i*.2 for i in range(66)]]
        assert sum(map(ink,local))/len(local)>.95,'local physical slot wall raster'
        # Excluded chamfer ring and retained real minor circle: checked against
        # vector thick strokes at non-axis samples so a false full ring fails.
        def circlept(r,deg):return (450+r*math.cos(math.radians(deg)),265-r*math.sin(math.radians(deg)))
        for deg in range(5,360,10):
            q=circlept(18.5,deg)
            assert not any(dist(q,a,b)<.06 for a,b in cand(q)),'thread entry chamfer incorrectly drawn in end view'
        for deg in range(50,300,10):assert ink(circlept(18,deg)),'physical thin thread arc'
        for deg in (10,20,30,330,340,350):assert not ink(circlept(18,deg),0),'thread arc gap wrongly filled'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert .025<frac((127,238,135,253))<.30,'A-A left material hatch'
        assert .025<frac((175,238,183,253))<.30,'A-A right material hatch'
        assert frac((144,239,150,253))<.02,'A-A thread bore hatch'
        for j in range(6):
            th=math.radians(30+j*60);q=(450+55*math.cos(th),120-55*math.sin(th))
            assert .015<frac((q[0]-2,q[1]-2,q[0]+2,q[1]+2))<.40,('actual crown segment hatch',j)
        for j in range(6):
            th=math.radians(j*60);q=(450+55*math.cos(th)-3*math.sin(th),120-55*math.sin(th)-3*math.cos(th))
            assert frac((q[0]-1,q[1]-1,q[0]+1,q[1]+1))<.02,('slot void hatch',j)
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':len(dims),'actual_letter_size_ratio':2,'section_loops':[2,6],'three_quarter_thread_arc_verified':True,'thread_boundary_z_mm':13,'angle_tangent_verified':True,'roughness_size_and_stroke':rough,'local_roughness_h_mm':4,'local_roughness_H_mm':7.8,'local_roughness_stroke_mm':.22,'section_710_rear_samples':len(rear_only),'B_B_full_cut':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0147.step';pdf=ROOT/'SPURV-0147.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('hex_s','hex_h','crown_d','height','slot_width','slot_depth','slot_count','slot_phase','slot_pitch','clearance','step_z','minor','chamfer','one_wide','one_deep','offset_bore'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
        for label in ('hatch_A','hatch_B','hex_s','crown_d','height','hex_h','slot_depth','step_z','clearance','thread_length','thread_size','thread','thread_thick','chamfer','slot_width','angle','angle_direction','thread_circle','thread_chamfer_drawn','cut_direction','small_label','rough_main_1x','rough_bracket_1_5x','b_section_only','old_short_depth_overlap'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
        p=tmp/'slot-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (501,108,508,112)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'physical crown slot wall mask'))
        p=tmp/'rear-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (373,116,377,124)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'B_B rear-only mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
