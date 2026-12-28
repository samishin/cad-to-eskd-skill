"""Civil educational fixture: solid screw and blind threaded support.
STEP is deliberately simplified (nominal cylinders, no real helical flanks).
PDFs are narrowly scoped graphic diagnostic sections, not production drawings.
"""
from pathlib import Path
import math,sys,hashlib,json,tempfile,shutil,argparse
import cadquery as cq
import fitz
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet,U
from thread_visibility import visible_internal_intervals
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
X,Y=90,65;S=2
R_MAJOR=5;R_MINOR=4.25;ENTRY=0;FULL=12;PILOT=16;TIP=8;STEM=-4
V=cq.Vector
def solid_cylinder(r,a,b):
    return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def make_sources(out):
    block=cq.Solid.makeBox(20,22,22,V(0,-11,-11))
    body=block.cut(solid_cylinder(R_MAJOR,0,FULL)).cut(solid_cylinder(R_MINOR,FULL,PILOT))
    screw=solid_cylinder(R_MAJOR,STEM,TIP).fuse(solid_cylinder(7.5,-7,STEM))
    assert body.isValid() and screw.isValid()
    for name,obj in [('body',body),('screw',screw),('assembly',cq.Compound.makeCompound([body,screw]))]:
        cq.exporters.export(obj,str(out/f'{name}.step'))
def bbox(s):
    b=s.BoundingBox()
    return tuple(round(v,6) for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
def shape(path):
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid()
    return s
def cyl(s):
    result=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            a=f._geomAdaptor().Cylinder();d=a.Axis().Direction();p=a.Axis().Location();b=f.BoundingBox()
            assert abs(d.X())>.999999 and abs(p.Y())<1e-6 and abs(p.Z())<1e-6
            result.append(tuple(round(v,6) for v in (a.Radius(),b.xmin,b.xmax)))
    return sorted(result)
def section(s):
    sec=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,1,0)),False);sec.Build()
    assert sec.IsDone()
    return cq.Shape.cast(sec.Shape())
def geom_audit(out):
    body=shape(out/'body.step');screw=shape(out/'screw.step');assy=shape(out/'assembly.step')
    assert len(body.Solids())==len(screw.Solids())==1 and len(assy.Solids())==2
    assert cyl(body)==[(4.25,12,16),(5.,0,12)] and cyl(screw)==[(5.,-4,8),(7.5,-7,-4)]
    assert bbox(body)==(0,20,-11,11,-11,11) and bbox(screw)==(-7,8,-7.5,7.5,-7.5,7.5)
    assert abs(body.intersect(screw).Volume())<1e-7
    for component in (body,screw):
        matches=[a for a in assy.Solids() if abs(a.Volume()-component.Volume())<1e-6 and abs(a.intersect(component).Volume()-component.Volume())<1e-6]
        assert len(matches)==1
    # True section of symbolic cylinders is checked separately from drafting convention.
    for s,witnesses in [(body,[(0,5),(12,5),(12,4.25),(16,4.25)]),(screw,[(-7,7.5),(-4,7.5),(-4,5),(8,5)])]:
        edges=section(s).Edges()
        pts=[(v.X,v.Z) for e in edges for v in e.Vertices()]
        for x,z in witnesses:
            for a in (-1,1):
                assert any(math.dist(q,(x,a*z))<1e-5 for q in pts),(x,z,pts)
    return {'body_cylinders':cyl(body),'screw_cylinders':cyl(screw),'assembly_solids':2,
            'intersection_volume_mm3':body.intersect(screw).Volume(),'section_edges':[len(section(body).Edges()),len(section(screw).Edges())]}
def p(x,z):return X+S*x,Y-S*z
def draw(out,assembly=False,mutation=None):
    s=Sheet(out,210,148)
    s.text(105,18,'Продольный разрез — '+('соединение' if assembly else 'деталь'),5)
    s.text(105,26,'Учебная условная графика резьбы, 2:1',3.3)
    # Material section in conventional graphic representation. At an engaged
    # external thread the solid screw occupies the covered internal profile.
    r=R_MINOR
    # Only material is hatched; central strip behind blind bottom is continuous.
    # Avoid a fictitious middle seam at the bottom by hatching one polygon
    # that follows both sides of the bore opening.
    if assembly:
        outline=[(0,11),(20,11),(20,-11),(0,-11),(0,-R_MAJOR),(TIP,-R_MAJOR),(TIP,-r),(PILOT,-r),(PILOT,r),(TIP,r),(TIP,R_MAJOR),(0,R_MAJOR)]
    else:
        outline=[(0,11),(20,11),(20,-11),(0,-11),(0,-r),(PILOT,-r),(PILOT,r),(0,r)]
    s.hatch([p(*q) for q in outline],1,3)
    s.poly([p(*q) for q in outline],.6)
    if assembly:
        screw=[(-7,7.5),(-4,7.5),(-4,5),(TIP,5),(TIP,-5),(-4,-5),(-4,-7.5),(-7,-7.5)]
        if mutation=='hatched_screw':s.hatch([p(*v) for v in screw],-1,4)
        s.poly([p(*v) for v in screw],.6)
        for side in (-1,1):s.line(p(STEM,side*r),p(TIP,side*r),.22)
    intervals=visible_internal_intervals((ENTRY,FULL),[(STEM,TIP)] if assembly else [],longitudinal_confirmed=True,pair_confirmed=True)
    if mutation=='visible_hidden':intervals=[(ENTRY,FULL)]
    if mutation=='drop_open':intervals=[]
    if mutation=='short_open':intervals=[(TIP,FULL-1)]
    if mutation=='detail_truncated':intervals=[(TIP,FULL)]
    for lo,hi in intervals:
        for side in (-1,1):s.line(p(lo,side*R_MAJOR),p(hi,side*R_MAJOR),.22)
    # Boundary of the full thread, on both sides of the hole only.
    for side in (-1,1):s.line(p(FULL,side*r),p(FULL,side*R_MAJOR),.6)
    s.c.setDash([6*U,1.4*U,1.0*U,1.4*U]);s.line(p(-9 if assembly else -2,0),p(22,0),.22);s.c.setDash()
    s.text(105,102,'M10×1,5; полная резьба и глубина отверстия различны.',3.1)
    s.text(105,112,'Винт условный, резьбовой профиль не моделирован.',3.1)
    s.text(105,124,'ДИАГНОСТИКА. НЕ РАБОЧИЙ ЧЕРТЁЖ.',3.5)
    s.finish()

def audit(path,assembly):
    with fitz.open(str(path)) as d:
        assert len(d)==1
        q=d[0];paths=q.get_drawings(extended=True);pix=q.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            px,py=round(x*U*3),round(y*U*3)
            return any(buf[(py+j)*pix.stride+px+i]<100 for j in range(-rad,rad+1) for i in range(-rad,rad+1))
        def thin_at(z):
            hits=[]
            y=Y-S*z
            for path in paths:
                if path['type']!='s' or path['level']!=0 or abs(path['width']/U-.22)>.015 or path['dashes']!='[] 0':continue
                for kind,*ab in path['items']:
                    if kind!='l':continue
                    a,b=[(v.x/U,v.y/U) for v in ab]
                    if abs(a[1]-y)<.03 and abs(b[1]-y)<.03:
                        hits.append(tuple(round((v-X)/S,4) for v in sorted([a[0],b[0]])))
            return sorted(hits)
        # Independent literal geometry expectations, not interval function.
        for side in (-1,1):
            expected=[(8.,12.)] if assembly else [(0.,12.)]
            assert thin_at(side*5)==expected,('internal thread lines',thin_at(side*5),expected)
            assert thin_at(side*4.25)==([(-4.,8.)] if assembly else []),'external thread lines'
            for a,b in expected:
                assert sum(ink(*p(a+(b-a)*i/20,side*5)) for i in range(1,20))>=18,'visible line obscured'
        # Interior black ink in the fastener would contradict its non-cut graphic.
        if assembly:
            pts=[p(x,z) for x in range(-3,8) for z in (-3,-2,-1,1,2,3)]
            assert not any(ink(*a) for a in pts),'longitudinal solid screw hatched'
            # Dense raster area excludes axis, edges and minor/major lines.
            for x1,x2 in ((-3.5,7.5),):
                a=p(x1,3.8);b=p(x2,.6)
                crop=q.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(a[0]*U,a[1]*U,b[0]*U,b[1]*U),colorspace=fitz.csGRAY)
                assert min(crop.samples)>220,'screw interior raster not white'
        # White cavity where open; black hatch in surrounding material.
        assert not any(ink(*p(x,z)) for x in (9,10,11,13,14,15) for z in (-3,-2,-1,1,2,3)),'hole interior not white'
        area=q.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(*[v*U for v in (X+1,Y-21,X+38,Y-13)]),colorspace=fitz.csGRAY)
        assert sum(v<150 for v in area.samples)/len(area.samples)>.025,'missing section hatch'
        return {'internal_intervals_each_side':expected,'screw_unhatched_verified':assembly,'visible_open_cavity':True}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_existing(out):
    manifest=json.loads((out/'requirements.json').read_text())
    report=json.loads((out/'report.json').read_text())
    assert manifest['manufacturing_release_allowed'] is False and report['manufacturing_release_allowed'] is False
    assert manifest['internal']=={'designation':'M10×1,5','axial_full_profile':[0,12],'pilot_depth':16}
    assert manifest['external']=={'designation':'M10×1,5','shaft_interval':[-4,8]}
    assert manifest['longitudinal_plane']=='Y=0'
    for name in ('body','screw','assembly'):
        assert manifest['step_sha256'][name]==sha(out/(name+'.step'))
    assert set(report['sha256'])=={'body.step','screw.step','assembly.step','requirements.json','assembly.pdf','detail.pdf'}
    for name,h in report['sha256'].items():assert sha(out/name)==h,(name,'hash mismatch')
    return {'status':'archive_verified','geometry':geom_audit(out),'detail':audit(out/'detail.pdf',False),'assembly':audit(out/'assembly.pdf',True)}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--verify-existing',action='store_true')
    args=parser.parse_args();OUT=args.out
    if args.verify_existing:
        print(json.dumps(verify_existing(OUT),ensure_ascii=False,indent=2));return
    if OUT.exists():raise FileExistsError('Output directory must not exist')
    OUT.mkdir(parents=True)
    make_sources(OUT);g=geom_audit(OUT)
    req={'scope':'fixed educational symbolic thread pair; diagnostic only','internal':{'designation':'M10×1,5','axial_full_profile':[0,12],'pilot_depth':16},'external':{'designation':'M10×1,5','shaft_interval':[-4,8]},'longitudinal_plane':'Y=0','manufacturing_release_allowed':False,'step_sha256':{n:sha(OUT/(n+'.step')) for n in ('body','screw','assembly')}}
    (OUT/'requirements.json').write_text(json.dumps(req,ensure_ascii=False,indent=2)+'\n')
    results={}
    for name,a in [('detail',False),('assembly',True)]:
        path=OUT/(name+'.pdf');draw(path,a);results[name]=audit(path,a)
    rejected=[]
    with tempfile.TemporaryDirectory() as t:
        for label,a in [('visible_hidden',True),('drop_open',True),('short_open',True),('hatched_screw',True),('detail_truncated',False)]:
            p=Path(t)/(label+'.pdf');draw(p,a,label)
            try:audit(p,a)
            except AssertionError as e:rejected.append({'case':label,'reason':str(e)})
            else:raise AssertionError(('accepted bad PDF',label))
    negative_geometry=[]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for label in ('shifted_instance_same_volume','changed_full_profile'):
            for n in ('body','screw','assembly'):shutil.copyfile(OUT/(n+'.step'),t/(n+'.step'))
            body=shape(OUT/'body.step');screw=shape(OUT/'screw.step')
            if label=='shifted_instance_same_volume':
                moved=screw.translate(V(1,0,0))
                assert abs(moved.Volume()-screw.Volume())<1e-8
                cq.exporters.export(cq.Compound.makeCompound([body,moved]),str(t/'assembly.step'))
            else:
                changed=cq.Solid.makeBox(20,22,22,V(0,-11,-11)).cut(solid_cylinder(R_MAJOR,0,11)).cut(solid_cylinder(R_MINOR,11,PILOT))
                cq.exporters.export(changed,str(t/'body.step'))
                cq.exporters.export(cq.Compound.makeCompound([changed,screw]),str(t/'assembly.step'))
            try:geom_audit(t)
            except AssertionError:negative_geometry.append(label)
            else:raise AssertionError(('accepted wrong STEP',label))
    intervals=[
        ((0,12),[(-4,8)],[(8,12)]),((0,12),[(0,12)],[]),((0,12),[(-2,0),(12,13)],[(0,12)]),
        ((0,12),[(2,4),(7,10)],[(0,2),(4,7),(10,12)]),((0,12),[(2,8),(4,11)],[(0,2),(11,12)])]
    for a,c,e in intervals:assert visible_internal_intervals(a,c,longitudinal_confirmed=True,pair_confirmed=True)==e
    for plane,pair in [(False,True),(True,False),(False,False)]:
        try:visible_internal_intervals((0,12),[],longitudinal_confirmed=plane,pair_confirmed=pair)
        except ValueError:pass
        else:raise AssertionError('missing evidence accepted')
    result={'geometry':g,'positive_pdfs':results,'negative_pdfs_rejected':rejected,'negative_step_rejected':negative_geometry,'interval_cases':8,'manufacturing_release_allowed':False,'corpus_count_increment':0,'sha256':{p.name:sha(p) for p in OUT.iterdir() if p.suffix in ('.step','.pdf','.json') and p.name!='report.json'}}
    (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
