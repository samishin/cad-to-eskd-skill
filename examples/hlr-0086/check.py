"""Fixed educational washer pair: independent geometry/volume, actual projected PDF, stamp and role addresses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,T,F,G,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def rot(x,y,theta):
    a=math.radians(theta);return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='1dfd57386919eafa1838d3ff190f5d0bc32b8042901d159f052ad65ab785dd5a','requirements SHA'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    xmin=-32*math.sqrt(3)/2-1.5-3;xmax=math.sqrt(28**2-1.5**2)
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(xmin,xmax,-28,37,0,2)),'external envelope or thickness'
    assert len(s.Faces())==31,'face count'
    ring=[];caps=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((n.toTuple(),n.dot(p),bb));continue
        assert g=='CYLINDER','unsupported surface'
        c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();r=c.Radius()
        assert abs(d.Z())>.999999 and eq((b.zmin,b.zmax),(0,2)),'actual cylindrical through-thickness feature'
        ang=f.Area()/r/2
        if near(r,28) or near(r,17):
            assert near(loc.X(),0) and near(loc.Y(),0),'ring concentricity';ring.append((r,ang))
        else:caps.append((r,loc.X(),loc.Y(),ang))
    out_ang=2*math.pi-2*math.asin(1.5/28)-sum(2*math.asin(w/2/28) for w in (8,12,6));in_ang=2*math.pi-2*math.asin(1.5/17)-2*math.asin(3/17)
    assert sum(near(r,28) for r,a in ring)==4 and sum(near(r,17) for r,a in ring)==2,'ring arc groups'
    assert near(sum(a for r,a in ring if near(r,28)),out_ang) and near(sum(a for r,a in ring if near(r,17)),in_ang),'ring arc lengths / width at junctions'
    expected=[(.8,-13.3,-2.2,math.pi/2),(.8,-13.3,2.2,math.pi/2),(1.6,*rot(31.5,0,210),2*math.pi)]
    for theta,b,L,r in ((90,8,37,2),(210,12,35,3),(315,6,33,1)):
        expected.extend((r,*rot(L-r,h*(b/2-r),theta),math.pi/2) for h in (-1,1))
    assert len(caps)==len(expected) and all(sum(eq(v,x) for v in caps)==1 for x in expected),'corner/registration radius or physical angular address'
    def plane(n,k):return [bb for nn,v,bb in planes if eq(nn,n) and near(v,k)]
    assert plane((0,0,-1),0) and plane((0,0,1),2),'sheet top and bottom'
    assert plane((0,1,0),-1.5) and plane((0,-1,0),-1.5),'true slit side spacing'
    assert plane((1,0,0),-12.5) and plane((0,1,0),3) and plane((0,-1,0),3),'inner tongue angle/width/face'
    for theta,b,L,r in ((90,8,37,2),(210,12,35,3),(315,6,33,1)):
        u=rot(1,0,theta);v=rot(0,1,theta)
        assert plane((*u,0),L),('tab tip distance / orientation',theta)
        assert plane((*v,0),b/2) and plane((-v[0],-v[1],0),b/2),('tab width/axis',theta)
    # Independent analytic 2D area: annulus minus slit; tongue and tabs add
    # rectangle-minus-circular-strip areas, less two quarter-round losses.
    Fq=lambda r,b:(b/2)*math.sqrt(r*r-(b/2)**2)+r*r*math.asin((b/2)/r)
    loss=lambda r:2*r*r*(1-math.pi/4)
    area=math.pi*(28**2-17**2)-(Fq(28,3)-Fq(17,3))+Fq(17,6)-12.5*6-loss(.8)+sum(L*b-Fq(28,b)-loss(r) for L,b,r in [(37,8,2),(35,12,3),(33,6,1)])-math.pi*1.6**2
    assert near(s.Volume(),2*area),'analytic volume'
    vv=views(s);loops_g=closed_loops(vv[2]['section']);loops_d=closed_loops(vv[3]['section'])
    def limits(l):return (min(p[0] for p in l),max(p[0] for p in l),min(p[1] for p in l),max(p[1] for p in l))
    assert len(loops_g)==1 and eq(limits(loops_g[0]),(-28,-12.5,0,2)),'actual slit-through-axis material'
    got=[limits(v) for v in loops_d];want=[(-28,-17,0,2),(17,29.9,0,2),(33.1,35,0,2)]
    assert len(got)==3 and all(sum(eq(v,x) for v in got)==1 for x in want),'actual oblique hole section'
    assert max(p[0] for line in vv[2]['full']['sharp']+vv[2]['full']['silhouette'] for p in line)>27.9,'rear material projected in real full cut'
    return s,{'faces':len(s.Faces()),'ring_arc_lengths_rad':[out_ang,in_ang],'cap_and_hole_cylinders':caps,'plane_count':len(planes),'section_G_material_limits':limits(loops_g[0]),'section_D_material_limits':got,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,value='Ra 3,2')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Шайба фасонная разрезная',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert '9' in stamp['fields_checked'],'graph9 not checked'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        req=['Г-Г(2:1)','Д-Д(2:1)','⌀56±0,1','3±0,1','6±0,1','12,5±0,1','R0,8±0,1','2скругления','⌀3,2+0,1','⌀34±0,1','2±0,1','Ra3,2','Ra6,3навсехкромкахреза','Кромкипритупитьдо0,1мм','31,5±0,1мм;поперёкоси±0,1мм','180°±0,5°','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert txt((432,137,489,148))=='Г-Г(2:1)' and txt((432,200,489,211))=='Д-Д(2:1)','section captions'
        assert txt((174,314,187,325))=='Е','removed view caption'
        assert txt((405,175,431,185))=='Ra6,3','edge Ra address'
        assert txt((110,244,138,254))=='⌀3,2+0,1','hole diameter tolerance address'
        cols=[350,366,414,455,493,533,580];ys=[42,53,64,75,86]
        rows=[('Поз.','Роль','φ,град','b,мм','L,мм','Rк,мм'),('1','Ориентир.','90°±0,5°','8±0,1','37±0,1','2±0,1'),
              ('2','Регистратор','210°±0,5°','12±0,1','35±0,1','3±0,1'),('3','Отличит.','315°±0,5°','6±0,1','33±0,1','1±0,1')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.25,ys[j]+.25,cols[i+1]-.25,ys[j+1]-.25))==v,('tab table',j,i)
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
        for theta,r in ((0,-35),(0,40),(210,-39),(210,39)):
            a=math.radians(theta);u=(math.cos(a),-math.sin(a));v=(-math.sin(a),-math.cos(a));q=T(rot(r,0,theta))
            arrow_at(q,v);assert exact((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),thick),'section trace terminal'
        arrow_at((230,287),(0,-1))
        # One-arrow diameter follows the actual circular contour, and line must go beyond central point.
        q=T(rot(28,0,40));st=T(rot(-4,0,40))
        assert exact(st,q,thin),'diameter line must extend past O';arrow_at(q,(math.cos(math.radians(40)),-math.sin(math.radians(40))))
        for l,r in [((130,207),(180,207)),((431,249),(499,249))]:
            assert exact(l,r,thin);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for x,a,b in [(318,172,184),(151,166,190)]:
            assert exact((x,a),(x,b),thin);arrow_at((x,a),(0,-1));arrow_at((x,b),(0,1))
        arrow_at((326,331),(0,1));arrow_at((326,339),(0,-1))
        hx,hy=T(rot(31.5,0,210));hole=(hx+6.4/math.sqrt(2),hy-6.4/math.sqrt(2))
        leads=[(T(rot(37,0,90)),(205,21)),(T(rot(35,0,210)),(38,270)),(T(rot(33,0,315)),(296,280)),
                (T((-13.3+.8/math.sqrt(2),2.2+.8/math.sqrt(2))),(109,146)),(hole,(101,253)),(G((-28,1)),(402,184))]
        for t,b in leads:assert exact(t,b,thin),('addressed leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        c=check_cross(p,(180,178));assert check_raster_cross(p,c['center_mm'])
        # Rotated cross at registration hole: radial axis and its normal.
        for theta in (210,300):
            u=(math.cos(math.radians(theta)),-math.sin(math.radians(theta)))
            intervals=[]
            for a,b in thin:
                along=lambda q:(q[0]-hx)*u[0]+(q[1]-hy)*u[1]
                normal=lambda q:(q[0]-hx)*u[1]-(q[1]-hy)*u[0]
                if max(abs(normal(a)),abs(normal(b)))<.035:
                    lo,hi=sorted((along(a),along(b)))
                    if lo<-1 and hi>1:intervals.append((lo,hi))
            assert intervals,('rotated centerline long crossing',theta)
        ff,ll,gg,dd=views(s)
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,ll,gg['full']),(T,F,G))]
        allpts.extend(sampled(v['section'],fn) for v,fn in zip((gg,dd),(G,D)))
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true HLR/section missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        for theta in (210,300):
            u=(math.cos(math.radians(theta)),-math.sin(math.radians(theta)))
            assert all(ink((hx+i*.2*u[0],hy+i*.2*u[1])) for i in range(-5,6)),'rotated raster centre cross'
        def fraction(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<160 for v in z.samples)/len(z.samples)
        assert .03<fraction((412,167.6,435,170.4))<.2,'G material hatch'
        assert fraction((453,167.6,490,170.4))<.015,'G rear material should not be hatched'
        assert fraction((436,228.5,494,233.5))<.015,'D is removed section, not full rear projection'
        assert fraction((526,228.5,530,233.5))<.015,'D true hole void'
        return {'stamp_graph9_blank':True,'graph9_developer_unconfirmed':True,'HLR_and_section_sample_counts':[len(q) for q in allpts],'table_cells':24,'checked_dim_lines':5,'checked_feature_leaders':6,'rotated_hole_centerline':True,'separate_full_cut_and_removed_section':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0086.step';pdf=ROOT/'SPURV-0086.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('outer_diameter','inner_diameter','slit_width','tongue_side','tongue_tip','tongue_radius','tab2_angle','tab3_width','tab1_radius','hole_radial','thickness'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('G_section_only','wrong_removed_section','wrong_section_ref','reverse_cut','wrong_angle_table','wrong_hole_position','swapped_tab_leader','diameter_at_center','bad_stamp_line','fake_org','rough_general_unscaled','rough_bracket_oversized','rough_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (62,231,82,252)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'registration hole mask'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert candidate.read_bytes()==pdf.read_bytes(),'PDF deterministic'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'deterministic_pdf':True,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
