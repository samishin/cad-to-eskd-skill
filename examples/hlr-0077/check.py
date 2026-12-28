"""Fixed training pair: analytic BRep dimensions; compare final PDF vectors and raster to actual HLR/section."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,B,I,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='7b2ed2d3fd39133f294048a753e6c3dedae0b854a126211c2f0fbebf14b06aae','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,105,0,62,0,20)),'envelope'
    assert len(s.Faces())==32,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if g=='PLANE':
            n=f.normalAt();planes.append((n.toTuple(),bb));continue
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();r=c.Radius()
            assert abs(d.Z())>.999999,'cylinder normal';h=b.zmax-b.zmin
            cylinders.append((r,loc.X(),loc.Y(),b.zmin,b.zmax,f.Area()/r/h))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex()
            assert abs(d.Z())>.999999,'cone axis'
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax,b.xmin,b.xmax))
        else:raise AssertionError('unsupported surface')
    def compare(actual,expected,role):
        assert len(actual)==len(expected) and all(eq(a,b) for a,b in zip(sorted(actual),sorted(expected))),role
    half=math.pi/2
    compare(cylinders,[(2,17,17,0,20,half),(2,17,41,0,20,half),(2,30,41,0,20,half),(2,34,29,0,20,half),(2,65,17,0,12,half),(2,65,25,0,12,half),
        (3,97,43,0,12,half),(3,97,51,0,12,half),(3,9,7,0,18,2*math.pi),(3.25,88,7,0,10,2*math.pi),(5.5,88,7,10,12,2*math.pi)],'cylindrical radii / physical addresses and depths')
    compare(cones,[(45,9,7,15,18,20,4,14)],'countersink axis / angle / diameter ')
    def plane(n,bb):return any(eq(nn,n) and eq(x,bb) for nn,x in planes)
    assert plane((0,0,-1),(0,105,0,62,0,0)),'base plane'
    assert plane((0,0,1),(0,46,0,62,20,20)) and plane((0,0,1),(46,105,0,62,12,12)),'step plateau thickness/address'
    assert plane((1,0,0),(46,46,0,15,12,20)) and plane((1,0,0),(46,46,27,62,12,20)),'step material edges'
    straight=[((0,1,0),(17,65,15,15,0,20)),((-1,0,0),(67,67,17,25,0,12)),((0,-1,0),(34,65,27,27,0,20)),((-1,0,0),(32,32,29,41,0,20)),((0,-1,0),(17,30,43,43,0,20)),((1,0,0),(15,15,17,41,0,20))]
    assert all(plane(*x) for x in straight),'six straight walls of L opening'
    recess=[((1,0,0),(94,94,43,51,0,12)),((0,1,0),(97,105,40,40,0,12)),((0,-1,0),(97,105,54,54,0,12))]
    assert all(plane(*x) for x in recess),'open right recess straight walls'
    assert plane((0,0,1),(82.5,93.5,1.5,12.5,10,10)),'counterbore floor'
    # Independent analytic volume, not rounded-box mass approximation:
    # four net rounded-corner area corrections (5 convex minus 1 concave);
    # two each in varying-height plate regions.
    l2=4*(1-math.pi/4);l3=9*(1-math.pi/4)
    expected=105*62*12+46*62*8-(644-2*l2)*20-(252-2*l2)*12-(154-2*l3)*12-math.pi*(3**2*20+2*(3**2+3*5+5**2)/3-3**2*2)-math.pi*(3.25**2*12+(5.5**2-3.25**2)*2)
    assert near(s.Volume(),expected),'analytic volume'
    vv=views(s);assert [len(closed_loops(v['section'])) for v in vv[2:]]==[3,2],'actual material loops'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'section_loop_counts':[3,2],'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,tip=(524, 22),bracket_tip=(574, 20),value='Ra 6,3')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Планка ступенчатая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','46±0,1','20±0,05','12±0,05','105±0,1','62±0,1','11±0,1','14±0,1','40±0,15','R3±0,2','2скругления','⌀6+0,1','⌀10+0,2','⌀6,5+0,1','⌀11+0,2','90°±1°','2±0,1','Ra1,6','Ra3,2','В(2,5:1)','52±0,1','28±0,1','17±0,1','12±0,1','R2±0,1','6скруглений','Ra6,3','Кромкипритупитьдо0,2','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert txt((427,7,454,21))=='А-А' and txt((427,126,454,140))=='Б-Б','cut labels'
        assert txt((425,216,469,229))=='В(2,5:1)' and txt((63,155,78,166))=='В','Russian detail caption and source letter'
        assert 'РазмерыокнаВ' in norm and 'стенкахокнаВ' in norm and 'окнаI' not in norm,'detail references'
        assert 'Техническиетребования' not in norm and 'Кромкипритупитьдо0,2мм' in txt((405,344,588,352)),'requirements placement/units'
        assert txt((342,104,365,114))=='⌀6+0,1' and txt((500,104,522,114))=='⌀6,5+0,1','diameters addresses'
        assert txt((339,32,367,43))=='⌀10+0,2' and txt((496,32,526,43))=='⌀11+0,2','entry addresses'
        assert norm.count('15±0,15')==2,'window position X / Y'
        assert txt((367,205,395,214))=='Ra3,2','Ra address on L window wall'
        assert txt((417,111,445,120))=='Ra1,6','Ra address on base'
        cols=[26,65,123,181,300];ys=[324,334,344,354]
        rows=[('Поз.','X±0,1','Y±0,1','Обозначениевхода'),('1','9','7','Зенковка'),('2','88','7','Цековка')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.25,ys[j]+.25,cols[i+1]-.25,ys[j+1]-.25))==v,('table',j,i)
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for x in (54,285):
            for y in (251,223):
                arrow_at((x,y),(0,-1));assert exact((x-2.5,y),(x+2.5,y),thick),'section trace terminal'
        # Three independently located physical leaders plus cone/roughness.
        leads=[((83+10/math.sqrt(2),251+10/math.sqrt(2)),(102,268)),((241-11/math.sqrt(2),251+11/math.sqrt(2)),(222,268)),
          ((65+2*(97-3/math.sqrt(2)),265-2*(43-3/math.sqrt(2))),(243,155)),
          ((361,62),(374,55)),((420,100),(415,120)),((365,184),(365,214)),
          ((382+2.5*(2-2/math.sqrt(2)),310-2.5*(2-2/math.sqrt(2))),(397,290))]
        for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        for l,r in [((65,40),(157,40)),((65,302),(275,302)),((65,278),(95,278)),((253,126),(275,126)),
                    ((347,113),(359,113)),((504.5,113),(517.5,113)),((343,42),(363,42)),((500,42),(522,42)),((382,323),(512,323)),((382,234),(424.5,234))]:
            assert exact(l,r,thin),('dimension',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        arrow_at((553,76),(0,1));arrow_at((553,80),(0,-1))
        c=[check_cross(p,xy) for xy in [(83,251),(241,251)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        ff,ll,aa,bb=views(s);geo2=[ff,ll,aa['full'],bb['full']]
        def sampled(lines,fn,detail=False):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    n=max(1,int(math.dist(a,b)/.35))
                    for k in range(n):
                        pp=(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n)
                        if not detail or (14.1<pp[0]<67.9 and 14.1<pp[1]<43.9):out.append(fn(pp))
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[T,F,A,B])]
        allpts.extend(sampled(v['section'],fn) for v,fn in zip((aa,bb),(A,B)))
        allpts.append(sampled(ff['sharp']+ff['silhouette'],I,detail=True))
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true HLR/section/detail missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        def fraction(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<160 for v in z.samples)/len(z.samples)
        assert .03<fraction((385,67,405,96))<.2,'A material hatch'
        assert fraction((350,75,356,90))<.05,'left through hole hatched'
        assert .03<fraction((340,165,360,195))<.2,'B material hatch'
        assert fraction((380,165,395,195))<.015,'L opening void hatched'
        return {'HLR_section_detail_sample_counts':[len(q) for q in allpts],'table_cells':12,'checked_crosses':len(c),'checked_dim_lines':10,'checked_feature_leaders':7,'distinct_material_and_void_hatching':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0077.step';pdf=ROOT/'SPURV-0077.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('step_shift','window_shift','window_shift_y','window_leg','window_radius','recess_shift','recess_depth','hole_shift','counterbore_depth','countersink_angle'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('B_section_only','ref','wrong_trace','wrong_cone','wrong_ra','wrong_table','window_size','detail_wrong_scale','old_detail_letter','lost_mm','old_tt_heading','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (440,276,468,286)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'detail lower arm boundary masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
