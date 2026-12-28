"""Independent nominal BRep inventory, drawing path/raster checks and mutations."""
from pathlib import Path
import math,re,hashlib,json,tempfile,subprocess,sys
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,top,A,detail,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_thread_section_witness import audit_fixed_thread_arc, audit_cut_arrow
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='3733ce5748d460257b4892504eac21e8c22721e145754d1b74c5f496783f47d0','profile requirement revision changed'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-27,27,-27,27,0,28)),'bounds'
    assert len(s.Faces())==31,'face count'
    cylinders=[];cones=[];plane=[];roots=[];walls=[];floors=[]
    for f in s.Faces():
        b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'axis';cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex();assert abs(d.Z())>.999999,'cone axis';cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();dist=n.dot(f.Center());pts=[v.Center().toTuple() for v in f.Vertices()];
            if abs(n.z)<1e-6:
                rec=(n.toTuple(),dist,b.zmin,b.zmax,pts)
                (roots if dist>10 else walls).append(rec)
            elif near(b.zmin,21):floors.append((n.toTuple(),f.Area(),pts))
            else:plane.append((b.zmin,b.zmax,n.z))
        else:raise AssertionError('unexpected face geometry')
    def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
    assert match(cylinders,[(27,0,0,1,28),(13,0,0,1.5,26.5)]),'diameter, centre, cylinder heights'
    assert match(cones,[(45,0,0,-26,0,1),(45,0,0,14.5,0,1.5),(45,0,0,13.5,26.5,28)]),'actual chamfer cone ranges'
    assert match(plane,[(0,0,-1),(28,28,1)]),'end planes'
    def same_pts(a,b):return len(a)==len(b) and all(any(eq(q,p) for p in b) for q in a)
    assert len(roots)==6 and len(walls)==12 and len(floors)==6,'slot face inventory'
    def xy(ang,rx,tx,z):return (rx*math.cos(ang)-tx*math.sin(ang),rx*math.sin(ang)+tx*math.cos(ang),z)
    rad=math.sqrt(27**2-3**2)
    area=3*rad+27**2*math.asin(3/27)-6*18
    for k in range(6):
        ang=k*math.pi/3
        want=[xy(ang,18,t,z) for t in (-3,3) for z in (21,28)]
        m=[a for a in roots if same_pts(a[4],want)]
        assert len(m)==1 and eq(m[0][0],(math.cos(ang),math.sin(ang),0)) and eq(m[0][1:4],(18,21,28)),'slot radial root plane/phase'
        for t in (-3,3):
            want=[xy(ang,r,t,z) for r in (18,rad) for z in (21,28)]
            m=[a for a in walls if same_pts(a[4],want)]
            assert len(m)==1 and eq(m[0][1:4],(-3,21,28)),'slot width/profile'
        want=[xy(ang,r,t,21) for r in (18,rad) for t in (-3,3)]
        if k==0:want.append((27,0,21)) # OCCT seam vertex of exterior cylinder
        m=[a for a in floors if same_pts(a[2],want)]
        assert len(m)==1 and eq(m[0][0],(0,0,1)) and near(m[0][1],area),'slot floor location/area'
    vol=math.pi*(27**2*27+(26**2+26*27+27**2)/3)-math.pi*(13**2*25+3*(13**2+13*14.5+14.5**2)/3)-6*7*area
    assert near(s.Volume(),vol,1e-4),'analytical volume'
    f,t,a=views(s);assert len(closed_loops(a['section']))==2 and len(a['full']['sharp'])>len(a['section']),'actual full cut'
    assert sum(len(v)>4 and all(abs(math.hypot(*p)-14.5)<1e-4 for p in v) for v in t['sharp']+t['silhouette'])==1,'one ordinary entry circle'
    return s,{'faces':31,'cylinders':cylinders,'cones':cones,'slots_checked':6,'slot_faces':24,'slot_floor_area_mm2':area,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'section_loops':2,'symbolic_thread_only':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g):
    from planar_datum_witness import check_planar_datum
    check_planar_datum(path,375,115,1.7,3.1,8,'В')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text());assert 'Учебныйобразец' not in norm and 'Техническиетребования' not in norm,'unconfirmed organization or redundant TT header'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((403,7,423,19),'А-А'),((134,128,156,135),'⌀54±0,15'),((65,80,73,94),'28±0,1'),((138,312,152,319),'36±0,1'),((200,195,219,218),'60°±0,5°'),((398,172,423,184),'Б(5:1)'),((403,32,423,39),'M28×2-6H'),((514,60,521,72),'7±0,1'),((282,34,322,41),'2фаски1,5±0,1×45°'),((296,139,316,146),'1±0,1×45°'),((489,66,504,73),'Ra3,2'),((438,144,452,151),'Ra1,6'),((544,24,558,31),'Ra6,3'),((515,43,524,50),'0,05')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        assert txt((540,402,588,414))=='','graph 9 unconfirmed organization stays blank'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀54±0,15')
        letters=[v for v in spans if v['text'] in ('А-А','А','Б','Б (5:1)')];assert len(letters)==5 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels'
        tts=[v for v in spans if re.match(r'^[1-5]\. ',v['text'])];assert len(tts)==5 and all(404<v['bbox'][0]/U<v['bbox'][2]/U<589 and 305<v['bbox'][1]/U<v['bbox'][3]/U<350 for v in tts),'TT above stamp'
        for q in ['6пазов','3парыпротивоположныхпазов','Шестьодинаковыхпазовсимметричнопоокружности.Ra3,2-дновсехпазов.','Резьбаправая,сквозная.Заусенцыудалить.','Учебноезадание.Недляпроизводства.']:assert q in norm,q
        # Number/stack witness in enlarged view (unilateral 0..+0.1).
        fit=check_unilateral(p,'6',(458.2,247.0),'+0,1',(0,-1),upper=True)
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for rr in paths:
            w=(rr.get('width') or 0)/U
            if rr['type']=='f' and rr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in rr['items'] if o[0]=='l' for v in o[1:]])
            for i in rr['items']:
                if i[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in i[1:]);(thick if w>=.5 else thin if .17<=w<=.30 else []).append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;want=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in want) for vv in arrows),('arrow',t,d)
        for a,b,da,db in [((91,134),(199,134),(-1,0),(1,0)),((72,59),(72,115),(0,-1),(0,1)),((109,318),(181,318),(-1,0),(1,0)),((460,230),(460,260),(0,-1),(0,1)),((385,38),(441,38),(-1,0),(1,0)),((520,59),(520,73),(0,-1),(0,1))]:
            assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,da);arrow_at(b,db)
        for q in [(76,242),(228,242)]:arrow_at(q,(0,-1))
        for xx in (385,441):assert exact((xx,60),(xx,114),thin),'actual major thread extent'
        for a,b in [((382.0,60.5),(330,40)),((360,114),(326,145)),((450,115),(434,151)),((445,59),(481,48))]:
            # first actual cone tip corrected independently below
            if a==(382.0,60.5):a=(385.5,60.5)
            if a==(360,114):a=(360,114)
            assert exact(a,b,thin),('address lead',a,b);arrow_at(a,(a[0]-b[0],a[1]-b[1]))
        assert not any(abs(a[0]-559)<.065 and abs(b[0]-559)<.065 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin+thick),'form1 graph9 unwanted divider'
        tc=check_cross(p,(145,242));assert check_raster_cross(p,tc['center_mm'])
        arc=audit_fixed_thread_arc(p,(145,242),28,expected_start_deg=40)
        # True HLR coverage samples for three base views + detail crop.
        ff,tt,aa=views(s);pts=[]
        for ii,(q,fn) in enumerate([(ff,front),(tt,top),(aa['full'],A),(tt,detail)]):
            pp=[]
            for row in q['sharp']+q['silhouette']:
                if ii in (1,3) and len(row)>4 and all(abs(math.hypot(*p)-14.5)<1e-4 for p in row):continue
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        t=(k+.39)/n;z=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                        if ii!=3 or math.dist(z,(410,245))<41.5:pp.append(z)
            pts.append(pp)
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp),('HLR geometry',i)
        for deg in (15,35,55,75,105,125,155,205,225,245,275,305,335):
            q=(145+29*math.cos(math.radians(deg)),242-29*math.sin(math.radians(deg)))
            assert not any(dist(q,a,b)<.055 for a,b in candidates(q)),'ordinary entry mouth drawn on end view'
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR contour'
        for q in [(400,68),(404,64),(408,60),(404,76),(423,83),(399,96),(426,94),(454,64),(462,66)]:assert not ink(q,1),('section void ink',q)
        empty=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[q*U for q in (395,63,408,69)]),colorspace=fitz.csGRAY,alpha=False)
        assert sum(v<145 for v in empty.samples)/len(empty.samples)<.01,'hatch crosses empty bore'
        for rect,value in texts:
            a,b,c0,d0=map(lambda n:round(n*U*4),rect)
            assert sum(buf[yy*pix.stride+xx]<125 for yy in range(b,d0) for xx in range(a,c0))>100,'addressed label raster invisible'
        # Check near narrow material band adjacent to major/minor thread lines.
        assert all(ink((386,y),1) for y in (70,74,78,82,86,90,94,98)),'thread hatch stops before minor line'
        return {'HLR_sample_counts':[len(q) for q in pts],'dimension_lines':6,'slot_detail_scale':5,'unilateral':fit,'thread_arc':arc,'form1_organization_blank':True,'TT_above_stamp_without_heading':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0083.step';pdf=ROOT/'SPURV-0083.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];delta={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        dd=tmp/'old-planar-datum.pdf';render(step,dd,'old_planar_datum');neg.append(reject(lambda:check_pdf(dd,s,g),'old inverted planar datum'))
        dd=tmp/'masked-planar-datum.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (373.5,115.4,376.5,116.1)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(dd))
        neg.append(reject(lambda:check_pdf(dd,s,g),'masked planar datum base'))
        for label in ('outer_diameter','height','outside_bevel','bore','entry_bevel','slot_width','slot_depth','slot_root','slot_count','slot_phase'):
            p=tmp/(label+'.step');m=make_model(p,label);delta[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('show_entry_circle','missing_arc','full_arc','wrong_hatch','small_label','wrong_outer','wrong_root_dim','wrong_cut_direction','wrong_pitch','wrong_width','wrong_thread_anchor','wrong_thread','wrong_depth','wrong_ra','TT_heading'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for label,rect in [('thread label masked',(403,32,423,38)),('detail contour masked',(389,229,430,261))]:
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        p=tmp/'rebuilt.step';q=tmp/'rebuilt.pdf'
        subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(p)],cwd=ROOT,check=True)
        s2,g2=check_model(p);render(p,q);check_pdf(q,s2,g2)
        # OCCT timestamps are non-deterministic; compare complete normalized header + DATA.
        def normalized(p):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
        assert normalized(p)==normalized(step),'STEP regenerated content except header timestamp';assert sha(q)==sha(pdf),'PDF byte repeatability'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':delta,'reproducibility':{'STEP_same_except_FILE_NAME_time':True,'PDF_byte_identical':True},'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
