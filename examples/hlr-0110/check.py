"""Profile-level independent BRep and PDF verification, not production release."""
from pathlib import Path
import math,re,hashlib,json,tempfile,subprocess,sys
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,top,B,G,mass_contract,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')=='4f1f5c1ee1d472ef02abe58536548096136bb8ee67a7794b91df7f6e482140fb','requirement revision changed'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-26,26,-26,26,0,52)),'bounds'
    assert len(s.Faces())==18,'face count'
    axial=[];radial=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            if abs(d.Z())>.999999:axial.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
            else:radial.append((c.Radius(),abs(d.X()),abs(d.Y()),abs(d.Z()),loc.Z(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone axis';cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();planes.append((b.zmin,b.zmax,n.z,b.xmax,f.Area()/math.pi))
        else:raise AssertionError('unsupported geometry: '+g)
    assert match(axial,[(26,0,0,1,12),(18,0,0,12,38),(16,0,0,38,41),(15,0,0,41,51),(10,0,0,.5,10),(6,0,0,10,51.5)]),'all six axial cylinder radii and ranges'
    assert match(radial,[(2.5,1,0,0,6,math.sqrt(10**2-2.5**2),26,-2.5,2.5,3.5,8.5),(3,0,1,0,46,-3,3,math.sqrt(6**2-3**2),15,43,49)]),'radial port identity, direction, one-side connection and axial position'
    assert match(cones,[(45,0,0,-25,0,1),(45,0,0,66,51,52),(45,0,0,10.5,0,.5),(45,0,0,45.5,51.5,52)]),'all four axial chamfers'
    assert match(planes,[(0,0,-1,25,25**2-10.5**2),(10,10,-1,10,10**2-6**2),(12,12,1,26,26**2-18**2),(38,38,1,18,18**2-16**2),(41,41,1,16,16**2-15**2),(52,52,1,14,14**2-6.5**2)]),'six independently located annular planes, areas and orientations'
    # Independent frustum/annulus volume; perpendicular ports intersect a uniform annulus
    # at their own z positions. Integrate exact ray chord lengths over the circular cross sections.
    def frus(a,b,r,t):return math.pi*(b-a)*(r*r+r*t+t*t)/3
    vout=frus(0,1,25,26)+math.pi*(26**2*11+18**2*26+16**2*3+15**2*10)+frus(51,52,15,14)
    vvoid=frus(0,.5,10.5,10)+math.pi*(10**2*9.5+6**2*41.5)+frus(51.5,52,6,6.5)
    def port(a,ro,ri):return quad(lambda u:2*math.sqrt(a*a-u*u)*(math.sqrt(ro*ro-u*u)-math.sqrt(ri*ri-u*u)),-a,a,epsabs=1e-8)[0]
    v1,v2=port(2.5,26,10),port(3,15,6);vol=vout-vvoid-v1-v2
    assert near(s.Volume(1e-8),vol,1e-4),'independent stepped profile and radial cut volumes'
    for q in [(15,0,6),(0,10,46),(0,0,6),(0,0,46)]:assert not s.isInside(cq.Vector(*q),1e-6),'port communicates with axial bore'
    for q in [(-15,0,6),(0,-10,46),(15,0,9),(0,10,42)]:assert s.isInside(cq.Vector(*q),1e-6),'opposite wall or neighbouring z preserved'
    t,a,b,g=views(s);assert [len(closed_loops(q['section'])) for q in (a,b,g)]==[3,3,1],'two genuine axial sections and transverse section'
    return s,{'faces':18,'axial_cylinders':axial,'radial_cylinders':radial,'cones':cones,'planes':planes,'volume_mm3':s.Volume(1e-8),'default_OCC_volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'analytical_radial_removed_mm3':[v1,v2],'section_loops':[3,3,1],'thread_BRep':'major_envelope_only_no_helical_flanks'}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2,5:1',material=R['material'],revision='01',blank_organization=True)
        norm=re.sub(r'\s+','',p.get_text());assert 'Учебныйобразец' not in norm and 'Техническиетребования' not in norm
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((136,15,154,27),'А-А'),((342,15,358,27),'Б-Б'),((342,230,358,242),'Г-Г'),((31,109,39,121),'52±0,1'),((48,159,56,171),'12±0,1'),((137,196,153,203),'⌀52±0,1'),((133,30,157,37),'M36×1,5-6g'),((219,111,227,124),'26±0,1'),((250,63,262,70),'3±0,1'),((135,76,153,82),'⌀32±0,1'),((125,169,141,176),'⌀20±0,1'),((63,162,71,174),'10±0,1'),((342,30,358,37),'⌀30±0,1'),((262,147,281,154),'P1⌀5±0,1'),((272,167,280,178),'6±0,1'),((32,185,67,192),'2фаски1±0,1×45°'),((262,37,300,44),'2фаски0,5±0,1×45°'),((338,192,361,200),'⌀12H7(+0,018)'),((426,46,446,52),'P2⌀6±0,1'),((443,116,451,129),'46±0,1'),((485,102,492,109),'0,1'),((399,240,413,247),'Ra3,2'),((226,208,240,215),'Ra3,2'),((232,313,245,320),'Ra1,6'),((544,24,558,31),'Ra6,3')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        assert txt((540,402,588,414))=='' and txt((557,382,569,397))=='' and txt((332,208,338,215))=='В' and txt((497,102,502,109))=='В'
        for q in ['ОсиP1иP2впроекциинаторецобразуютугол90°±0,5°;выходывосевойканал.','Raрасточки⌀20иканаловP1,P2:3,2.','ОбщиедопускиГОСТ30893.1-2002-m.','Резьбаусловная;сбегиобработканезаданы.','Массаненазначенапоусловнойрезьбе.','Учебноезадание.Недляпроизводства.']:assert q in norm,q
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀52±0,1');letters=[v for v in spans if v['text'] in ('А-А','А','Б-Б','Б','Г-Г','Г')];assert len(letters)==9 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels'
        fit=check_unilateral(p,'⌀12H7',(339.2,197.4),'(+0,018)',(1,0),upper=True)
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
        lines=[((38,50),(38,180),(0,-1),(0,1)),((55,150),(55,180),(0,-1),(0,1)),((80,202),(210,202),(-1,0),(1,0)),((100,36),(190,36),(-1,0),(1,0)),((226,85),(226,150),(0,-1),(0,1)),((105,81.25),(185,81.25),(-1,0),(1,0)),((120,175),(170,175),(-1,0),(1,0)),((70,155),(70,180),(0,-1),(0,1)),((312.5,36),(387.5,36),(-1,0),(1,0)),((279,165),(279,180),(0,-1),(0,1)),((335,199),(365,199),(-1,0),(1,0)),((450,65),(450,180),(0,-1),(0,1))]
        for a,b,da,db in lines:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,da);arrow_at(b,db)
        for x,ya,yb,extra0,extra1,shelf in [(245,77.5,85,8,4,267),(259,158.75,171.25,6,4,284),(423,57.5,72.5,6,4,449)]:
            assert exact((x,ya-extra0),(x,yb+extra1),thin) and exact((x,ya-extra0),(shelf,ya-extra0),thin),'short external dimension and shelf'
            arrow_at((x,ya),(0,1));arrow_at((x,yb),(0,-1))
        # Cut traces must point in their actual observer directions.
        for q in [(70,288),(220,288)]:arrow_at(q,(0,-1))
        for q in [(145,218),(145,370)]:arrow_at(q,(-1,0))
        for q in [(304.5,65),(395.5,65)]:arrow_at(q,(0,1))
        leads=[(A((-25.5,.5)),(72,191)),(B((-6.25,51.75)),(304,43)),(B((15,42)),(465,88)),(G((3,10)),(395,247)),(A((20,0)),(222,215)),(top((6/math.sqrt(2),-6/math.sqrt(2))),(228,320))]
        for a,b in leads:assert exact(a,b,thin),('surface leader',a,b);arrow_at(a,(a[0]-b[0],a[1]-b[1]))
        for center in [(145,288),(350,287)]:
            tc=check_cross(p,center);assert check_raster_cross(p,tc['center_mm'])
        # Conditional external thread: major is actual HLR, minor explicitly thin,
        # four axial lines plus a 270-degree visible arc (not a whole circle).
        for fn in (A,B):
            for sign in (-1,1):
                assert exact(fn((sign*17,12)),fn((sign*17,38)),thin),'thread minor line'
        arcs=[v for v in cubics if all(math.dist(q,(145,288))<57 for q in v)]
        assert len(arcs)==3,'thread must be a three-quarter thin arc'
        for j,q in enumerate(arcs):
            for i,z in enumerate((35+90*j,125+90*j)):
                w=q[0 if i==0 else -1];assert math.dist(w,(145+42.5*math.cos(math.radians(z)),288-42.5*math.sin(math.radians(z))))<.075,'thread arc endpoints'
        tt,aa,bb,gg=views(s);pts=[]
        for ii,(q,fn) in enumerate([(aa['full'],A),(bb['full'],B),(tt,top),({'sharp':gg['section'],'silhouette':[]},G)]):
            pp=[]
            for row in q['sharp']+q['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for k in range(n):
                        t=(k+.39)/n;z=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t);pp.append(z)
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
        assert density((138,158,143,169))<.035,'hatch crosses axial bore'
        assert density((187,161,203,169))<.035,'hatch crosses radial P1'
        assert density((370,60,381,67))<.035,'hatch crosses radial P2'
        assert density((346,254,354,268))<.035,'hatch crosses transverse P2'
        assert density((112,110,123,122))>.025 and density((315,100,326,112))>.025 and density((322,280,330,295))>.025,'material hatch missing'
        for rect,value in texts:assert density(rect)>.01,('invisible label',value)
        return {'HLR_sample_counts':[len(q) for q in pts],'dimension_lines':len(lines),'actual_surface_leaders':len(leads),'conditional_thread_minor_lines':4,'conditional_thread_arc_degrees':270,'section_types':['axial_full_A','axial_full_B','transverse_removed_G'],'unilateral_fit':fit,'form1_organization_blank':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0110.step';pdf=ROOT/'SPURV-0110.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];delta={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('head_diameter','head_length','overall','thread_diameter','thread_end','relief_diameter','relief_width','tip_diameter','edge_chamfer','bore','counterbore','counter_depth','bore_chamfer','P1_diameter','P1_z','P2_diameter','P2_z','P2_azimuth','P2_opposite','P1_blind','P2_through_both','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);delta[label]=m.Volume(1e-8)-s.Volume(1e-8);neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_hatch','small_label','wrong_thread_line','full_thread_arc','wrong_thread','wrong_p1','wrong_fit','wrong_p2_z','reverse_g','reverse_b','wrong_ra'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for label,rect in [('thread designation masked',(133,30,157,37)),('transverse contour masked',(312,250,352,320))]:
            q=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),label))
        p=tmp/'rebuilt.step';q=tmp/'rebuilt.pdf';subprocess.run([sys.executable,'-c','from geometry import make_model; import sys; make_model(sys.argv[1])',str(p)],cwd=ROOT,check=True);s2,g2=check_model(p);render(p,q);check_pdf(q,s2,g2)
        def normalized(p):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
        assert normalized(p)==normalized(step),'STEP regenerated content except header timestamp';assert sha(q)==sha(pdf),'PDF byte repeatability'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':delta,'reproducibility':{'STEP_same_except_FILE_NAME_time':True,'PDF_byte_identical':True},'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
