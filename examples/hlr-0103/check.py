"""Independent nominal CAD inventory and actual PDF thread/dimensions/section witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile,sys,subprocess
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,D,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
from pdf_thread_section_witness import audit_fixed_thread_arc
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='57fdf11cb806af10943f8027b5433427e118feade3b0b518ca4026a9a3161797','requirements'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-15,15,-30/math.sqrt(3),30/math.sqrt(3),0,84)),'envelope'
    assert len(s.Faces())==21,'faces'
    cy=[];pin=[];planes=[];cones=[];tor=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();r=c.Radius()
            if abs(d.Z())>.999999:
                assert eq((l.X(),l.Y()),(0,0)),'coaxial stages'
                cy.append((r,b.zmin,b.zmax))
            else:
                assert abs(d.Y())>.999999 and abs(d.X())<1e-6 and abs(d.Z())<1e-6,'pin bore axis'
                pin.append((r,l.X(),l.Z(),b.ymin,b.ymax,b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'cone coaxiality'
            cones.append((math.degrees(c.SemiAngle()),b.zmin,b.zmax,b.xmax,b.xmin))
        elif g=='TORUS':
            c=q.Torus();l=c.Location();tor.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        else:raise AssertionError(g)
    def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
    assert match(cy,[(12,1.5,32),(10.25,32.4,34.6),(10,49,66),(8,66,83)]),'coaxial diameters, nominal thread/groove/steps'
    assert match(cones,[(45,0,1.5,12,-12),(45,83,84,8,-8)]),'real external chamfers'
    assert match(tor,[(10.65,.4,0,0,32.4,32,32.4),(10.65,.4,0,0,34.6,34.6,35)]),'real two groove root fillets'
    assert len(pin)==1 and eq(pin[0],(2.5,0,77,-8,8,74.5,79.5),.002),'pin hole position, diameter and through condition'
    expected=[(0,0,-1,0,0,0),(0,0,1,32,32,32),(0,0,-1,-35,35,35),(0,0,1,49,49,49),(0,0,1,66,66,66),(0,0,1,84,84,84)]
    expected += [(math.cos(math.radians(k)),math.sin(math.radians(k)),0,15,35,49) for k in range(0,360,60)]
    assert match(planes,expected),'hex phase/across flats or axial faces'
    # Independent analytical volume. The two concave toroidal transitions add
    # a quarter-circle revolved volume to the nominal 20.5×3 groove.
    r=10.25;f=.4;R0=r+f
    fillet=math.pi*((R0**2+f**2-r**2)*f-f**3/3-2*R0*math.pi*f*f/4)
    ext=math.pi*(12**2*30.5+1.5/3*(10.5**2+10.5*12+12**2)+r*r*3+100*17+64*17+1/3*(8**2+8*7+7**2))+2*fillet+math.sqrt(3)/2*30**2*14
    # Through bore via smooth substitution x=r*sin(theta) in cylinder intersection integral.
    n=10000;h=math.pi/n;fn=lambda t:4*2.5**2*math.cos(t)**2*math.sqrt(8**2-2.5**2*math.sin(t)**2)
    volhole=h/3*(fn(-math.pi/2)+fn(math.pi/2)+sum((4 if k%2 else 2)*fn(-math.pi/2+k*h) for k in range(1,n)))
    vol=ext-volhole
    refined=s.Volume(1e-10)
    assert near(refined,vol,1e-4),('independent volume',refined,vol)
    return s,{'faces':21,'coaxial_cylinders':cy,'thread_nominal_only':True,'groove_tori':tor,'pin_hole':pin[0],'hex_planes':6,'analytical_pin_hole_volume_mm3':volhole,'volume_mm3':refined,'OCCT_default_volume_mm3':s.Volume(),'analytical_volume_mm3':vol}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CHECK={}
def checked_views(s):
    k=id(s)
    if k not in _CHECK:_CHECK[k]=(s,views(s))
    return _CHECK[k][1]
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Винт регулировочный',scale='4:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert '9' in stamp['fields_checked'],'graph9'
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        data=[((209,17,227,24),'84±0,1'),((106,32,123,39),'32±0,1'),((209,47,226,54),'14±0,1'),((272,47,289,54),'17±0,1'),
              ((28,119,35,141),'M24×2-6g'),((177,118,184,142),'⌀20,5±0,05'),((268,118,276,142),'⌀20h6(-0,013)'),((398,120,405,140),'⌀16±0,05'),
              ((72,58,96,66),'1,5±0,1×45°'),((394,70,414,78),'1±0,1×45°'),((314,65,329,73),'⌀5+0,1'),((365,208,379,216),'7±0,1'),((477,213,497,221),'S30±0,1'),((167,226,183,234),'3±0,05'),((95,288,129,296),'2скр.R0,4±0,05')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in norm for q in ['А-А(2:1)','Б(10:1)','Резьбаправая,однозаходная.Массапоусловноймоделибезвитков.','Проточканестандартная;Ra3,2-проточкаиотверстие.','Ra1,6','Ra6,3','прочностиирабочаянагрузканеподтверждены.','Учебноезадание.Недляпроизводства.']),'explicit special profile, no production'
        stack=[check_unilateral(p,nom,q,v,di,upper=upper) for nom,q,v,di,upper in [('⌀20h6',(273.2,140.8),'(-0,013)',(0,-1),False),('⌀5',(316.6,70.5),'+0,1',(1,0),True)]]
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for a,b,da,db in [((50,23),(386,23),(-1,0),(1,0)),((50,38),(178,38),(-1,0),(1,0)),
              ((190,53),(246,53),(-1,0),(1,0)),((246,53),(314,53),(-1,0),(1,0)),
              ((35,82),(35,178),(0,-1),(0,1)),((184,89),(184,171),(0,-1),(0,1)),((275,90),(275,170),(0,-1),(0,1)),((405,98),(405,162),(0,-1),(0,1)),
              ((358,215),(386,215),(-1,0),(1,0)),((427,220),(547,220),(-1,0),(1,0)),((160,233),(190,233),(-1,0),(1,0))]:
            assert exact(a,b,thin),('dimension vector',a,b);arrow_at(a,da);arrow_at(b,db)
        # Actual nominal major diameter contour and graphic minor line with
        # physical spacing of 1.6 mm and chamfer crossing, no inferred helix.
        for y in (83.6,176.4):assert exact((54.4,y),(178,y),thin),'thread graphic minor line and chamfer crossing'
        for y in (82,178):assert exact((56,y),(178,y),thick),'actual external major cylinder outline'
        assert exact((50,88),(56,82),thick) and exact((50,172),(56,178),thick),'real chamfer geometry'
        arc=audit_fixed_thread_arc(p,(487,130),46.4,expected_start_deg=23)
        for yy in (88,174):
            arrow_at((358,yy),(-1,0));assert exact((358,yy-2.5),(358,yy+2.5),thick),'section trace terminal'
        assert exact((275,74),(275,90),thin) and txt((282,73,289,82))=='В','axis datum on actual journal size'
        assert txt((311,194,333,202))=='0,04В','radial runout datum'
        for tip,bend in [(F((11.25,.75)),(65,65)),(F((7.5,83.5)),(391,77)),((358-10/math.sqrt(2),130-10/math.sqrt(2)),(333,72)),(F((-8,72)),(337,183)),(D((10.65-.4/math.sqrt(2),32.4-.4/math.sqrt(2))),(130,295))]:
            assert exact(tip,bend,thin),'addressed leader';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='84±0,1')
        labs=[v for v in spans if v['text'] in ('А-А','А','Б','Б (10:1)')]
        scales=[v for v in spans if v['text']=='(2:1)'];assert len(scales)==1 and abs(scales[0]['size']/dim-1)<.03,'actual cut scale label size'
        assert len(labs)==5 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        # Actual physical contours of two HLR views, transverse section and
        # enlarged top groove. The only omitted physical edge is the end
        # chamfer circle, as required by the thread convention.
        f,t,a=checked_views(s);loops=closed_loops(a['section']);assert len(loops)==2,'through hole section topology'
        def samples(lines,fn,skip=False,clip=False):
            out=[]
            for row in lines:
                if skip and len(row)>4 and all(abs(math.hypot(*p0)-10.5)<1e-4 for p0 in row):continue
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;q=(a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v)
                        if not clip or math.dist(q,(175,276))<48.5:out.append(q)
            return out
        pts=[samples(f['sharp']+f['silhouette'],F),samples(t['sharp']+t['silhouette'],T,True),samples(a['section'],A),samples(a['full']['sharp']+a['full']['silhouette'],A),samples(f['sharp']+f['silhouette'],D,False,True)]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def cand(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for j,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q)) for q in pp),('physical HLR vector',j)
        # Separate witness of the retained hex behind the cutting plane:
        # 60 mm across flats at the declared 2:1, not part of section loops.
        h=30/math.sqrt(3);hexagon=[(475,277-2*h),(505,277-h),(505,277+h),(475,277+2*h),(445,277+h),(445,277-h)]
        assert all(exact(a,b,thick) for a,b in zip(hexagon,hexagon[1:]+hexagon[:1])),'actual retained hex rear contour at 2:1'
        for deg in (15,35,55,75,105,125,155,205,225,245,275,305,335):
            q=(487+42*math.cos(math.radians(deg)),130-42*math.sin(math.radians(deg)))
            assert not any(dist(q,a,b)<.06 for a,b in cand(q)),'physical bevel circle wrongly visible in thread end view'
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.965,'raster HLR and section'
        for y in (83.6,176.4):
            q=[(56+118*k/40,y) for k in range(1,40)];assert sum(map(ink,q))/len(q)>.95,'thread line raster'
        for x in (-2.5,2.5):
            q=[A((x,-7.2+14.4*k/30)) for k in range(1,30)];assert sum(map(ink,q))/len(q)>.95,'pin hole sectional wall raster'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((472.5,269,474.5,273))<.012,'through hole empty section hatched'
        assert .025<frac((463,269,467,273))<.30,'section material hatch absent'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':11,'unilateral_stacks':stack,'actual_letter_size_ratio':2,'thread_convention':arc,'pin_hole_true_section_loops':2,'full_cut_scale':'2:1','full_cut_HLR_samples':len(pts[3]),'retained_hex_rear_edges':6,'pin_hole_wall_raster_checked':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0103.step';pdf=ROOT/'SPURV-0103.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('thread_major','thread_extent','thread_chamfer','groove_diameter','groove_width','groove_radius','hex_flats','hex_length','hex_phase','journal_diameter','journal_length','pin_end_diameter','total_length','pin_chamfer','pin_hole_diameter','pin_hole_position','pin_hole_axis','pin_hole_offset','pin_hole_blind'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume(1e-10)-s.Volume(1e-10);neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','missing_thread','wrong_thread_offset','full_thread_arc','show_end_chamfer','wrong_journal_length','wrong_thread','wrong_groove_dim','wrong_fit_limit','wrong_datum','wrong_hole_tol','wrong_hole_offset','wrong_cut_direction','small_label','wrong_groove_width','wrong_fillet_dim','removed_A','wrong_cut_scale'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'wall-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (469,263,471,291)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'pin hole wall mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
