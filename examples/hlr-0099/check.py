"""Independent nominal CAD inventory, analytical volume and actual PDF paths/text/raster."""
from pathlib import Path
import math,re,hashlib,json,tempfile,sys,subprocess
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,E,J,ear_fn,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='9a715733a8a8b92b353890522a3b944f3a0a809b1712ae675b09e3504d463255','requirement revision'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-51,51,-48,49,0,22)),'envelope'
    assert len(s.Faces())==34,'face count'
    cyl=[];planes=[];cones=[];tor=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'cylinder direction'
            cyl.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax,f.Area()))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((n.toTuple(),n.dot(p),bb,f.Area()))
        elif g=='CONE':
            c=q.Cone();l=c.Axis().Location();cones.append((math.degrees(c.SemiAngle()),l.X(),l.Y(),b.zmin,b.zmax,b.xmax))
        elif g=='TORUS':
            c=q.Torus();l=c.Location();tor.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        else:raise AssertionError(g)
    assert len(cyl)==17 and len(planes)==15,'surface inventory'
    assert len(tor)==1 and eq(tor[0],(32,2,0,0,14,12,14)),'real torus fillet'
    assert len(cones)==1 and eq(cones[0],(45,0,0,21,22,18)),'actual bore chamfer'
    fixed=[(24,0,0,0,5),(30,0,0,14,22),(17,0,0,5,21),(2.5,3.5,35.5,8,12),(2.5,12.5,35.5,8,12)]
    ears=[(42,15,9,16,3,7),(-20,39,10,18,4,9),(-40,-19,11,15,3.5,6.5),(21,-39,9,17,2.5,8)]
    fixed += [(r,x,y,0,h) for x,y,r,h,hr,d in ears]+[(hr,x,y,h-d,h) for x,y,r,h,hr,d in ears]
    for v in fixed:assert sum(eq(q[:5],v) for q in cyl)==1,('cylinder radius, centre, depth and height',v)
    ring=[q for q in cyl if eq(q[:5],(41,0,0,0,12))];assert len(ring)==4,'four physical ring arcs'
    for x,y,r,h,hr,d in ears:
        top=(x-r,x+r,y-r,y+r,h,h);floor=(x-hr,x+hr,y-hr,y+hr,h-d,h-d)
        assert any(eq(n,(0,0,1)) and eq(bb,top) for n,k,bb,a in planes),('ear top',x,y)
        assert any(eq(n,(0,0,1)) and eq(bb,floor) and near(a,math.pi*hr**2) for n,k,bb,a in planes),('ear flat bottom',x,y)
    assert any(eq(n,(0,0,-1)) and near(k,0) for n,k,bb,a in planes),'bottom plane'
    assert any(eq(n,(0,0,-1)) and near(k,-5) and eq(bb,(-24,24,-24,24,5,5)) for n,k,bb,a in planes),'bottom recess floor'
    assert any(eq(n,(0,0,1)) and near(k,8) and eq(bb,(1,15,33,38,8,8)) and near(a,45+math.pi*2.5**2) for n,k,bb,a in planes),'slot flat floor'
    assert any(eq(n,(0,1,0)) and eq(bb,(3.5,12.5,33,33,8,12)) for n,k,bb,a in planes),'slot lower wall'
    assert any(eq(n,(0,-1,0)) and eq(bb,(3.5,12.5,38,38,8,12)) for n,k,bb,a in planes),'slot upper wall'
    # Independent analytical union volume: four disjoint ears overlap only base
    # ring disk; they do not intersect central boss/fillet or one another.
    def overlap(a,b,d):
        return a*a*math.acos((d*d+a*a-b*b)/(2*d*a))+b*b*math.acos((d*d+b*b-a*a)/(2*d*b))-.5*math.sqrt((-d+a+b)*(d+a-b)*(d-a+b)*(d+a+b))
    base=math.pi*41**2*12
    ears_vol=sum(math.pi*r*r*h-12*overlap(41,r,math.hypot(x,y))-math.pi*hr**2*d for x,y,r,h,hr,d in ears)
    fillet_vol=math.pi*(256-8/3-64*math.pi)
    boss=math.pi*30**2*10+fillet_vol
    bore=math.pi*(24**2*5+17**2*17+17+1/3)
    slot=(9*5+math.pi*2.5**2)*4
    vol=base+ears_vol+boss-bore-slot
    assert near(s.Volume(),vol,1e-4),('independent volume',s.Volume(),vol)
    # Ring arc area also confirms interruption by exact nonuniform bosses.
    expected=2*math.pi*41*12-sum(2*41*12*math.acos((math.hypot(x,y)**2+41**2-r*r)/(2*math.hypot(x,y)*41)) for x,y,r,h,hr,d in ears)
    assert near(sum(q[-1] for q in ring),expected,1e-4),'ring exterior arc area'
    return s,{'faces':34,'cylinder_count':17,'torus':tor[0],'cone':cones[0],'planes':15,'four_ear_centres':[(x,y) for x,y,r,h,hr,d in ears],'four_hole_floor_z':[h-d for x,y,r,h,hr,d in ears],'slot_center_mm':[8,35.5],'slot_length_width_depth_mm':[14,5,4],'analytical_fillet_volume_mm3':fillet_vol,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'casting_blank_inferred':False}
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
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Крышка подшипниковая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert '9' in stamp['fields_checked'],'graph9'
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        data=[((136,31,164,39),'⌀60±0,1'),((25,62,34,84),'22±0,1'),((261,74,270,92),'12±0,1'),
              ((417,25,444,33),'⌀34+0,05'),((417,97,444,105),'⌀48+0,08'),((416,110,444,118),'⌀82±0,2'),
              ((550,80,559,90.5),'5±0,1'),((527,51,551,59),'R2±0,1'),((498,36,530,44),'1±0,1×45°'),
              ((400,224,418,234),'4±0,1'),((505,226,535,234),'14±0,1'),((556,252,565,274),'5±0,1')]
        for box,v in data:assert txt(box)==v,('addressed size',box,txt(box),v)
        assert all(q in norm for q in ['А-А','Б-Б(1:1)','В-В(1:1)','Г-Г(1:1)','Д-Д(1:1)','Е-Е(1:1)','Ж(4:1)','Паз:X=+8±0,1мм;Y=+35,5±0,1мм;осьвдольX.','Концыпазаполукруглые','Ra1,6','Ra3,2-расточка,глухиеотверстияиповерхностипаза.','Глухиеотверстиясплоскимиднищами;','Учебноезадание.Недляпроизводства.','Способполучения,припуски,уклоны,','прочностьисопряжениянеподтверждены.']),'explicit requirement text'
        cols=[25,44,82,120,162,200,244,291];ys=[339,350,361,372,383,394]
        expected=[('Поз.','X','Y','⌀прилива','H','⌀отв.','t'),('1','+42±0,1','+15±0,1','18±0,2','16±0,1','6+0,1','7±0,1'),
                  ('2','-20±0,1','+39±0,1','20±0,2','18±0,1','8+0,1','9±0,1'),('3','-40±0,1','-19±0,1','22±0,2','15±0,1','7+0,1','6,5±0,1'),('4','+21±0,1','-39±0,1','18±0,2','17±0,1','5+0,1','8±0,1')]
        for i,row in enumerate(expected):
            for j,v in enumerate(row):assert txt((cols[j]+.2,ys[i]+.2,cols[j+1]-.2,ys[i+1]-.2))==v,('ear table cell',i,j,v)
        stack=[check_unilateral(p,nom,q,v,(1,0),upper=True) for nom,q,v in [
            ('⌀34',(422.5,30.4),'+0,05'),('⌀48',(422.5,102.4),'+0,08'),
            ('6',(218,358),'+0,1'),('8',(218,369),'+0,1'),('7',(218,380),'+0,1'),('5',(218,391),'+0,1')]]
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
        for a,b,da,db in [((90,38),(210,38),(-1,0),(1,0)),((33,51),(33,95),(0,-1),(0,1)),
            ((269,71),(269,95),(0,-1),(0,1)),((396,32),(464,32),(-1,0),(1,0)),
            ((382,104),(478,104),(-1,0),(1,0)),((348,117),(512,117),(-1,0),(1,0)),((558,80),(558,90),(0,-1),(0,1)),
            ((492,233),(548,233),(-1,0),(1,0)),((564,253),(564,273),(0,-1),(0,1))]:
            assert exact(a,b,thin),('dimension vector',a,b);arrow_at(a,da);arrow_at(b,db)
        assert exact((398,233),(398,251),thin),'slot depth dimension line';arrow_at((398,240),(0,1));arrow_at((398,244),(0,-1))
        assert exact((464,32),(490,32),thin),'axis tolerance attached to actual bore diameter'
        assert txt((499,28,512,36))=='⌀0,03' and txt((513,28,519,36))=='И','datum formation'
        # ГОСТ Р 2.308-2023 §6.4: triangle base on the real surface.
        assert exact((348,90),(382,90),thick),'datum receiving plane contour'
        assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in [(363.4,90),(366.6,90),(365,93)]) for vv in arrows),'datum triangle base contact'
        assert exact((365,93),(365,99),thin),'datum leader from tip away from surface'
        def datum_ink(q):
            f=600/72;pt=[v*U for v in q]
            pix=p.get_pixmap(matrix=fitz.Matrix(f,f),clip=fitz.Rect(pt[0]-.12*U,pt[1]-.12*U,pt[0]+.12*U,pt[1]+.12*U),colorspace=fitz.csGRAY,alpha=False)
            return min(pix.samples)<120
        assert all(datum_ink(q) for q in [(363.5,90),(366.5,90),(364.1,90.7),(365.9,90.7),(365,92),(365,96)]),'datum physical fill'
        assert not any(datum_ink(q) for q in [(363.4,92.4),(366.6,92.4),(364.1,95),(365.9,95)]),'datum triangle clear exterior'
        q=A((32-math.sqrt(2),14-math.sqrt(2)));assert exact(q,(521,58),thin),'fillet address';arrow_at(q,(q[0]-521,q[1]-58))
        for yy in (215,185,137,253,293):
            for xx in (34,266):arrow_at((xx,yy),(0,-1))
        for xx in (45,255):arrow_at((xx,144),(0,-1))
        ears=[(42,15,9,16,3,7),(-20,39,10,18,4,9),(-40,-19,11,15,3.5,6.5),(21,-39,9,17,2.5,8)]
        for i,((x,y,r,h,hr,depth),(bend,end)) in enumerate(zip(ears,[((275,163),(289,163)),((69,107),(53,107)),((31,278),(47,278)),((219,322),(239,322))])):
            L=math.hypot(x,y);q=T((x+r*x/L,y+r*y/L))
            assert exact(q,bend,thin) and exact(bend,end,thin),'ear-leader physical address'
            arrow_at(q,(q[0]-bend[0],q[1]-bend[1]))
            fn=ear_fn(i);a=fn((x-hr,h-depth));b=fn((x+hr,h-depth))
            assert exact(a,b,thick),'actual flat blind-hole floor'
            assert exact(a,fn((x-hr,h)),thick) and exact(b,fn((x+hr,h)),thick),'actual blind hole sidewalls'
        assert exact(E((1,8)),E((15,8)),thick),'slot section true floor'
        # Measure actual embedded glyph outlines rather than nominal font
        # size: Д has descenders and therefore a different full outline height.
        sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
        from pdf_label_font_ratio import heights
        def tx(v):return ''.join(chr(c[0]) for c in v['chars'])
        traces=p.get_texttrace()
        dim=heights(p,next(v for v in traces if tx(v)=='⌀60±0,1'),'digits',{})
        labs=[v for v in traces if tx(v) in ('А-А','Б-Б','В-В','Г-Г','Д-Д','Е-Е','Ж (4:1)','Ж','А','Б','В','Г','Д','Е')]
        hh=[heights(p,v,'letters',{}) for v in labs]
        assert dim and len(labs)==20 and all(h and 1.85<=h/dim<=2.25 for h in hh),'actual letter size ratio'
        for yy,lab,xxs in [(215,'А',(34,266)),(185,'Б',(34,266)),(137,'В',(34,266)),(253,'Г',(34,266)),(293,'Д',(34,266)),(144,'Е',(45,255))]:
            for xx in xxs:
                q=[v for v in labs if tx(v)==lab and abs((v['bbox'][0]+v['bbox'][2])/2/U-xx)<.1 and abs(v['chars'][0][2][1]/U-(yy+19))<.1]
                assert len(q)==1,'cut label clear of own arrow shaft'
        # Independent actual HLR/raster of every base image and removed
        # section, plus expanded slot contour within physical clip.
        f,t,a,ee,k=checked_views(s)
        def samples(lines,fn,clip=False):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;q=(a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v)
                        if not clip or math.dist(q,(520,263))<36.5:out.append(q)
            return out
        pts=[samples(g['sharp']+g['silhouette'],fn) for g,fn in [(f,F),(t,T),(a['full'],A)]]
        pts += [samples(g['full']['sharp']+g['full']['silhouette'] if i==0 else g['section'],ear_fn(i)) for i,g in enumerate(ee)]
        section_edges=[(ear_fn(0)(x),ear_fn(0)(y)) for l in ee[0]['section'] for x,y in zip(l,l[1:])]
        rear_only=[q for q in pts[3] if min(dist(q,x,y) for x,y in section_edges)>.25]
        assert len(closed_loops(ee[0]['section']))==2 and len(rear_only)>30,'§7.10 disconnected material and real background'
        pts.append(rear_only)
        pts += [samples(k['section'],E),samples(t['sharp']+t['silhouette'],J,True)]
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
        assert all(ink((x,157)) for x in (361,363,365,367,369)),'§7.10 actual rear-only bottom outline raster'
        for i,(x,y,r,h,hr,depth) in enumerate(ears):
            fn=ear_fn(i)
            # Critical local witness, not a global fraction that can hide one
            # erased blind floor among many other good projected contours.
            floor=[fn((x-hr+2*hr*j/20,h-depth)) for j in range(1,20)]
            assert sum(map(ink,floor))/len(floor)>.95,('blind floor raster masked',i)
            for sign in (-1,1):
                wall=[fn((x+sign*hr,h-depth+depth*j/20)) for j in range(1,20)]
                assert sum(map(ink,wall))/len(wall)>.95,('blind hole wall raster masked',i)
        slot_floor=[E((1+14*j/20,8)) for j in range(1,20)]
        assert sum(map(ink,slot_floor))/len(slot_floor)>.95,'slot floor raster masked'

        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert frac((415,59,418,69))<.012,'central bore void hatched'
        for i,(x,y,r,h,hr,depth) in enumerate(ears):
            fn=ear_fn(i);a=fn((x-hr*.72,h-depth*.15));b=fn((x-hr*.25,h-depth*.8));box=(a[0],a[1],b[0],b[1])
            assert frac(box)<.035,('actual blind bore void',i)
        assert frac((403,183,418,198))<.01,'removed section shows rear material'
        assert frac((368,241,378,243.5))<.02,'slot void hatched'
        return {'stamp_graph9_blank':True,'actual_HLR_and_section_samples':[len(q) for q in pts],'dimension_lines_checked':10,'unilateral_stacks':stack,'ear_table_cells':35,'blind_floor_vectors':4,'actual_letter_size_ratio':2,'casting_blank_not_inferred':True,'section_710_rear_samples':len(rear_only),'B_B_full_cut':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0099.step';pdf=ROOT/'SPURV-0099.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('ring_diameter','base_height','boss_diameter','height','fillet','through_diameter','recess_diameter','recess_depth','chamfer','ear1_x','ear2_height','ear3_diameter','ear4_hole_diameter','ear1_hole_depth','swap_hole_depths','shift_hole','slot_x','slot_y','slot_length','slot_width','slot_depth'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','small_label','wrong_bore_tol','wrong_recess_depth','wrong_fillet_dim','wrong_datum','wrong_section_direction','wrong_ear_leader','wrong_removed_section','wrong_slot_depth','wrong_slot_width','wrong_ear_depth_table','wrong_hole_upper','wrong_slot_position','b_section_only','old_cut_label_overlap','old_datum_tip'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'floor-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (400,145,414,150)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'blind floor mask'))
        p=tmp/'rear-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (363,156,367,158)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'B_B rear-only mask'))
        p=tmp/'datum-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (363.7,90.4,366.3,92.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'datum triangle mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
