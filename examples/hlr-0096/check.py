"""Profile-level independent BRep and PDF verification, not production release."""
from pathlib import Path
import math,re,hashlib,json,tempfile,subprocess,sys
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,top,B,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='92e70787c6c384469c8f328160a07a4da165a3f4911bbe88f27171c6dce5ecb4','requirement revision changed'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-40,40,-40,40,0,42)),'bounds'
    assert len(s.Faces())==29,'face count'
    cylinders=[];cones=[];planes=[];tori=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'vertical axis';cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone axis';cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();planes.append((b.zmin,b.zmax,n.z,b.xmax,f.Area()/math.pi))
        elif g=='TORUS':
            c=q.Torus();d=c.Axis().Direction();loc=c.Location();assert abs(d.Z())>.999999,'torus axis';tori.append((c.MajorRadius(),c.MinorRadius(),loc.X(),loc.Y(),loc.Z(),b.zmin,b.zmax,f.Area()))
        else:raise AssertionError('unsupported geometry: '+g)
    assert match(cylinders,[(40,0,0,1,6),(36,0,0,7,10),(40,0,0,10,14),(35,0,0,14,18),(40,0,0,18,22),(35,0,0,22,41),(24,0,0,30,41.5),(22,0,0,26,30),(26,0,0,22,26),(22,0,0,16,22),(25,0,0,12,16),(22,0,0,.5,12)]),'all 12 cylinder radii and exact axial ranges'
    assert match(cones,[(45,0,0,-39,0,1),(45,0,0,76,41,42),(45,0,0,17.5,41.5,42),(45,0,0,22.5,0,.5)]),'all four chamfers'
    assert match(planes,[(0,0,-1,39,39**2-22.5**2),(6,6,1,40,40**2-37**2),(10,10,-1,40,40**2-36**2),(14,14,1,40,40**2-35**2),(18,18,-1,40,40**2-35**2),(22,22,1,40,40**2-35**2),(42,42,1,34,34**2-24.5**2),(30,30,1,24,24**2-22**2),(26,26,-1,26,26**2-22**2),(22,22,1,26,26**2-22**2),(16,16,-1,25,25**2-22**2),(12,12,1,25,25**2-22**2)]),'12 independently located annular planes, areas and orientations'
    assert match(tori,[(37,1,0,0,7,6,7,2*math.pi*(37*math.pi/2-1))]),'true quarter toroidal fillet R1'
    # Independent frustum and annulus integral, with analytic quarter arc radius at z6..7.
    def frus(a,b,r,t):return math.pi*(b-a)*(r*r+r*t+t*t)/3
    vout=frus(0,1,39,40)+math.pi*(40**2*(5+4+4)+36**2*3+35**2*(4+19))+math.pi*quad(lambda z:(37-math.sqrt(1-(z-7)**2))**2,6,7,epsabs=1e-10)[0]+frus(41,42,35,34)
    vv=frus(0,.5,22.5,22)+math.pi*(22**2*(11.5+6+4)+25**2*4+26**2*4+24**2*11.5)+frus(41.5,42,24,24.5)
    vol=vout-vv;assert near(s.Volume(),vol,1e-4),'independent profile+fillet volume'
    f,t,a=views(s);assert len(closed_loops(a['section']))==2,'true section loops'
    return s,{'faces':29,'cylinders':cylinders,'cones':cones,'planes':planes,'tori':tori,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'section_loops':2}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2,5:1',material=R['material'],revision='01',mass_contract=mass_contract(s),blank_organization=True)
        norm=re.sub(r'\s+','',p.get_text());assert 'Учебныйобразец' not in norm and 'Техническиетребования' not in norm
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((146,16,164,28),'А-А'),((22,96,30,109),'42±0,1'),((36,121,44,134),'22±0,1'),((147,30,163,37),'⌀70±0,1'),((267,59,275,71),'12±0,1'),((167,128,183,135),'⌀72±0,1'),((166,106,182,114),'⌀70±0,1'),((167,116,183,123),'⌀50±0,1'),((167,90,183,97),'⌀52±0,1'),((127,62,143,69),'⌀48±0,1'),((268,167,282,174),'Ra3,2'),((38,168,72,175),'2фаски1±0,1×45°'),((156,159,195,166),'2фаски0,5±0,1×45°'),((418,21,443,33),'Б(5:1)'),((450,105,458,115),'4±0,1'),((450,65,458,75),'4±0,1'),((476,130,484,140),'6±0,1'),((503,109,511,121),'14±0,1'),((430,103,443,110),'R1±0,1'),((464,43,478,50),'Ra3,2'),((423,160,448,172),'Г(5:1)'),((453,216,461,226),'4±0,1'),((453,266,461,276),'4±0,1'),((479,206,487,216),'8±0,1'),((505,230,513,242),'18±0,1'),((457,285,471,292),'Ra3,2'),((147,392,163,399),'⌀80±0,1'),((110,268,119,292),'⌀44H7(+0,025)'),((176,294,189,301),'Ra1,6'),((315,156,322,163),'0,1'),((544,24,558,31),'Ra6,3')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        assert txt((540,402,588,414))=='' and txt((115,344,121,351))=='В' and txt((327,156,332,163))=='В'
        for q in ['ОбщиедопускипоГОСТ30893.1-2002-m.','Всеторцевыеиповерхностиканавок:Ra3,2.','Условнаягеометрия;герметичностьизазорысопряжениянеподтверждены.','Учебноезадание.Недляпроизводства.']:assert q in norm,q
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀80±0,1');letters=[v for v in spans if v['text'] in ('А-А','А','Б','Б (5:1)','Г','Г (5:1)')];assert len(letters)==7 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels'
        fit=check_unilateral(p,'⌀44H7',(116.2,291.4),'(+0,025)',(0,-1),upper=True)
        thick=[];thin=[];arrows=[];cubics=[]
        for rr in p.get_drawings():
            w=(rr.get('width') or 0)/U
            if rr['type']=='f' and rr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in rr['items'] if o[0]=='l' for v in o[1:]])
            for i in rr['items']:
                if i[0]=='c' and .17<=w<=.30:cubics.append(tuple((v.x/U,v.y/U) for v in i[1:]))
                if i[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in i[1:]);(thick if w>=.5 else thin if .17<=w<=.30 else []).append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;want=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in want) for vv in arrows),('arrow',t,d)
        lines=[((29,50),(29,155),(0,-1),(0,1)),((43,100),(43,155),(0,-1),(0,1)),((67.5,36),(242.5,36),(-1,0),(1,0)),((274,50),(274,80),(0,-1),(0,1)),((65,133.75),(245,133.75),(-1,0),(1,0)),((67.5,112.5),(242.5,112.5),(-1,0),(1,0)),((92.5,121.75),(217.5,121.75),(-1,0),(1,0)),((90,96.25),(220,96.25),(-1,0),(1,0)),((95,67.5),(215,67.5),(-1,0),(1,0)),((457,100),(457,120),(0,-1),(0,1)),((457,60),(457,80),(0,-1),(0,1)),((483,120),(483,150),(0,-1),(0,1)),((510,80),(510,150),(0,-1),(0,1)),((460,211),(460,231),(0,-1),(0,1)),((460,261),(460,281),(0,-1),(0,1)),((486,191),(486,231),(0,-1),(0,1)),((512,191),(512,281),(0,-1),(0,1)),((55,398),(255,398),(-1,0),(1,0)),((118,225),(118,335),(0,-1),(0,1))]
        for a,b,da,db in lines:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,da);arrow_at(b,db)
        for q in [(45,280),(265,280)]:arrow_at(q,(0,-1))
        def gf(p):return (435+5*(p[0]+22),236-5*(p[1]-21))
        tip=B((37-1/math.sqrt(2),7-1/math.sqrt(2)));bend=(tip[0]+14/math.sqrt(2),tip[1]-14/math.sqrt(2))
        leads=[(A((30,0)),(264,174)),(A((-39.5,.5)),(82,174)),(A((-22.25,.25)),(134,165)),(tip,bend),(B((35,16)),(460,50)),(gf((-25,14)),(453,292)),(top((22/math.sqrt(2),-22/math.sqrt(2))),(172,301)),(A((35,27)),(294,117))]
        for a,b in leads:assert exact(a,b,thin),('surface leader',a,b);arrow_at(a,(a[0]-b[0],a[1]-b[1]))
        tc=check_cross(p,(155,280));assert check_raster_cross(p,tc['center_mm'])
        for (cx,cy),rr in [(A((39,10)),28),(A((-23,21)),28.5)]:
            circ=[v for v in cubics if all(math.dist(q,(cx,cy))<rr*1.25 for q in v)]
            assert len(circ)==4 and all(any(math.dist(q,w)<.06 for v in circ for q in (v[0],v[-1])) for w in ((cx+rr,cy),(cx-rr,cy),(cx,cy+rr),(cx,cy-rr))),'actual source crop'
        ff,tt,aa=views(s);pts=[]
        for ii,(q,fn) in enumerate([(aa['full'],A),(tt,top),(aa['full'],B),(aa['full'],gf)]):
            pp=[]
            for row in q['sharp']+q['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        t=(k+.39)/n;z=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                        if ii<2 or ii==2 and math.dist(z,(425,100))<55 or ii==3 and math.dist(z,(430,236))<56:pp.append(z)
            pts.append(pp)
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp),('full HLR contour missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR contour'
        def density(rect):
            p0=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[q*U for q in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<145 for v in p0.samples)/len(p0.samples)
        assert density((147,137,153,143))<.01,'hatch crosses empty bore'
        assert density((436,106,442,117))<.15,'hatch crosses outer groove void'
        assert density((425,216,432,226))<.01,'hatch crosses inner groove void'
        assert density((70,137,82,145))>.025 and density((405,85,415,95))>.025 and density((400,240,410,250))>.025,'material hatch missing'
        for rect,value in texts:assert density(rect)>.01,('invisible label',value)
        return {'HLR_sample_counts':[len(q) for q in pts],'dimension_lines':len(lines),'actual_surface_leaders':len(leads),'detail_scales':[5,5],'unilateral_fit':fit,'form1_organization_blank':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0096.step';pdf=ROOT/'SPURV-0096.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];delta={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('od','upper_od','step','height','outer_ch','out1_z','out1_w','out1_d','fillet','out2_z','out2_w','out2_d','bore','bore_ch','counter','counter_depth','in1_z','in1_w','in1_d','in2_z','in2_w','in2_d','fillet_bevel','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);delta[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','small_label','wrong_root1','root_off_surface','wrong_width','radius_off','wrong_radius','wrong_ra','reverse_cut','wrong_fit'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for label,rect in [('root diameter masked',(167,128,183,135)),('detail contour masked',(405,100,431,119))]:
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        p=tmp/'rebuilt.step';q=tmp/'rebuilt.pdf';subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(p)],cwd=ROOT,check=True);s2,g2=check_model(p);render(p,q);check_pdf(q,s2,g2)
        def normalized(p):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
        assert normalized(p)==normalized(step),'STEP regenerated content except header timestamp';assert sha(q)==sha(pdf),'PDF byte repeatability'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':delta,'reproducibility':{'STEP_same_except_FILE_NAME_time':True,'PDF_byte_identical':True},'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
