"""Profile-level independent BRep and PDF verification, not production release."""
from pathlib import Path
import math,re,hashlib,json,tempfile,subprocess,sys
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,top,detail,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='25302584a2d201ac9b3fd9c4bafd72e13b7c03105723b14645ec2e6104fe5cb2','requirement revision changed'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-60,60,-60,60,0,34)),'bounds'
    assert len(s.Faces())==19,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'vertical axis';cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone axis';cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,n.x,n.y,n.z))
        else:raise AssertionError('unsupported geometry: '+g)
    assert match(cylinders,[(60,0,0,1,4),(60,0,0,16,19),(60,0,0,29,33),(52,0,0,8,12),(56,0,0,21,27),(16,0,0,.5,33.5)]),'all six cylinder radii and exact axial ranges'
    a=math.degrees(math.atan(2))
    assert match(cones,[(45,0,0,-59,0,1),(45,0,0,93,33,34),(45,0,0,16.5,0,.5),(45,0,0,17.5,33.5,34),(a,0,0,34,4,8),(a,0,0,-14,12,16),(a,0,0,49,19,21),(a,0,0,-1,27,29)]),'all flank inclinations, locations, chamfers'
    x=math.sqrt(16**2-5**2)
    assert match(planes,[(-59,59,-59,59,0,0,0,0,-1),(-59,59,-59,59,34,34,0,0,1),(x,19,5,5,0,34,0,-1,0),(x,19,-5,-5,0,34,0,1,0),(19,19,-5,5,0,34,-1,0,0)]),'keyway wall/floor bounds, offset and end faces'
    # Independent frustum integral and exact circular segment subtraction from full-height keyway.
    zs=[0,1,4,8,12,16,19,21,27,29,33,34];rs=[59,60,60,52,52,60,60,56,56,60,60,59]
    vout=sum(math.pi*(b-a)*(r*r+r*t+t*t)/3 for a,b,r,t in zip(zs,zs[1:],rs,rs[1:]))
    def void_area(r):return math.pi*r*r+190-(5*math.sqrt(r*r-25)+r*r*math.asin(5/r))
    vv=33*void_area(16)+2*quad(void_area,16,16.5,epsabs=1e-10)[0]
    vol=vout-vv;assert near(s.Volume(),vol,1e-4),'independent profile+keyway volume'
    f,t,a=views(s);assert len(closed_loops(a['section']))==2,'true section loops'
    return s,{'faces':19,'cylinders':cylinders,'cones':cones,'planes':planes,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'section_loops':2}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s),blank_organization=True)
        norm=re.sub(r'\s+','',p.get_text());assert 'Учебныйобразец' not in norm and 'Техническиетребования' not in norm
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((166,20,184,32),'А-А'),((31,92,39,105),'34±0,1'),((149,106,167,113),'⌀104±0,1'),((149,78,167,85),'⌀112±0,1'),((84,44,98,51),'Ra3,2'),((38,147,72,154),'2фаски1±0,1×45°'),((160,142,198,149),'2фаски0,5±0,1×45°'),((432,22,458,34),'Б(5:1)'),((413,170,421,180),'4±0,1'),((436,100,444,110),'6±0,1'),((471,169,479,181),'12±0,1'),((471,99,479,111),'10±0,1'),((495,210,503,220),'4±0,1'),((519,172,527,184),'19±0,1'),((471,209,485,216),'Ra3,2'),((474,58,488,65),'Ra3,2'),((166,398,184,405),'⌀120±0,2'),((122,258,131,282),'⌀32H7(+0,025)'),((225,263,233,277),'10±0,05'),((186,315,200,322),'35±0,1'),((248,242,262,249),'Ra3,2'),((99,158,112,165),'Ra1,6'),((329,166,336,173),'0,1'),((544,24,558,31),'Ra6,3')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        assert txt((540,402,588,414))=='' and txt((127,311,133,318))=='В' and txt((341,166,346,173))=='В'
        for q in ['Профилиобеихканавоксимметричныотносительносреднихплоскостей.','ОбщиедопускипоГОСТ30893.1-2002-m.','Смещениесреднейплоскостипазаотосиотверстиянеболее0,05мм.','Канавкинестандартные;ремниибалансировкатребуютотдельногосогласования.','Обеторцевыеивсеповерхностиканавокишпоночногопаза:Ra3,2.','Учебноезадание.Недляпроизводства.']:assert q in norm,q
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀120±0,2');letters=[v for v in spans if v['text'] in ('А-А','А','Б','Б (5:1)')];assert len(letters)==5 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels'
        fit=check_unilateral(p,'⌀32H7',(128.2,281.3),'(+0,025)',(0,-1),upper=True)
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
        lines=[((38,64),(38,132),(0,-1),(0,1)),((71,112),(279,112),(-1,0),(1,0)),((63,84),(287,84),(-1,0),(1,0)),((420,165),(420,185),(0,-1),(0,1)),((443,90),(443,120),(0,-1),(0,1)),((478,145),(478,205),(0,-1),(0,1)),((478,80),(478,130),(0,-1),(0,1)),((502,205),(502,225),(0,-1),(0,1)),((526,130),(526,225),(0,-1),(0,1)),((55,404),(295,404),(-1,0),(1,0)),((130,238),(130,302),(0,-1),(0,1)),((232,260),(232,280),(0,-1),(0,1)),((143,321),(213,321),(-1,0),(1,0))]
        for a,b,da,db in lines:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,da);arrow_at(b,db)
        for q in [(45,270),(305,270)]:arrow_at(q,(0,-1))
        leads=[(A((-39,34)),(80,51)),(A((-59.5,.5)),(82,153)),(A((-16.25,.25)),(134,148)),(detail((56,6)),(467,216)),(detail((58,28)),(470,65)),((213,268),(244,249)),(A((-16,18)),(95,165)),(A((60,1.8)),(313,139))]
        for a,b in leads:assert exact(a,b,thin),('surface leader',a,b);arrow_at(a,(a[0]-b[0],a[1]-b[1]))
        tc=check_cross(p,(175,270));assert check_raster_cross(p,tc['center_mm'])
        cx,cy=A((59,17));rr=37
        circ=[v for v in cubics if all(math.dist(q,(cx,cy))<rr*1.25 for q in v)]
        assert len(circ)==4 and all(any(math.dist(q,w)<.06 for v in circ for q in (v[0],v[-1])) for w in ((cx+rr,cy),(cx-rr,cy),(cx,cy+rr),(cx,cy-rr))),'actual source crop'
        ff,tt,aa=views(s);pts=[]
        for ii,(q,fn) in enumerate([(aa['full'],A),(tt,top),(aa['full'],detail)]):
            pp=[]
            for row in q['sharp']+q['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        t=(k+.39)/n;z=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                        if ii!=2 or math.dist(z,(445,140))<91.5:pp.append(z)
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
        assert density((159,116,169,126))<.01,'hatch crosses empty bore'
        assert density((425,171,440,178))<.01,'hatch crosses groove void'
        assert density((120,116,130,126))>.025 and density((405,150,415,160))>.025,'material hatch missing'
        for rect,value in texts:assert density(rect)>.01,('invisible label',value)
        return {'HLR_sample_counts':[len(q) for q in pts],'dimension_lines':len(lines),'actual_surface_leaders':len(leads),'detail_scale':5,'unilateral_fit':fit,'form1_organization_blank':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0093.step';pdf=ROOT/'SPURV-0093.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];delta={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('g1_start','g2_start','g1_mouth','g2_mouth','g1_root','g2_root','g1_diameter','g2_diameter','outer_diameter','width','edge_chamfer','bore','bore_chamfer','key_width','key_depth','key_offset','unequal_flanks','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);delta[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','small_label','wrong_root1','root_off_surface','wrong_mouth','wrong_ra','reverse_cut','wrong_fit','wrong_key'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for label,rect in [('root diameter masked',(149,106,167,113)),('detail contour masked',(409,150,450,222))]:
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        p=tmp/'rebuilt.step';q=tmp/'rebuilt.pdf';subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(p)],cwd=ROOT,check=True);s2,g2=check_model(p);render(p,q);check_pdf(q,s2,g2)
        def normalized(p):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
        assert normalized(p)==normalized(step),'STEP regenerated content except header timestamp';assert sha(q)==sha(pdf),'PDF byte repeatability'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':delta,'reproducibility':{'STEP_same_except_FILE_NAME_time':True,'PDF_byte_identical':True},'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
