"""Profile-specific independent STEP/PDF checks; nominal thread only, no release."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,A,B,U,polar,add
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='b7cdebf5933393bbf5418f9bdf8f80c85f032f3aacb567c0c0f3691a0d30a1cd'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==38,'one body, full topology'
    center=list(range(-45,46,15));rad=math.radians
    # Green's theorem: exact polar arcs and cross products for straight flanks.
    sector=.5*(32**2-16**2)*rad(110)
    tooth=.5*(38**2*rad(5)+2*32*38*math.sin(rad(2.5))-32**2*rad(10))
    blank=sector+7*tooth
    baseholes=math.pi*(2**2+2.5**2);cb=math.pi*(4**2-2.5**2)
    vol=(blank-baseholes)*12-cb*3
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True);actual=props.Mass()
    assert near(vol,actual,.00001),'independent exact sector/chord volume'
    outline=[];hole=[];sides=[];planes=[]
    def phi(p):return math.degrees(math.atan2(p.y,p.x))
    def pt(r,a):return (r*math.cos(rad(a)),r*math.sin(rad(a)))
    def side(a,b):
        x,y=b[0]-a[0],b[1]-a[1];l=math.hypot(x,y)
        return (*[min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1]),0,12],y/l,-x/l,0,12*l)
    expect_side=[side(pt(16,-55),pt(32,-55)),side(pt(32,55),pt(16,55))]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction();r=c.Radius()
            assert abs(n.Z())>.99999999
            if r>15:
                assert eq((l.X(),l.Y(),bb[4],bb[5]),(0,0,0,12)),'outline arc axes'
                es=[e for e in f.Edges() if e.geomType()=='CIRCLE' and e.BoundingBox().zmax<1e-6]
                assert len(es)==1
                e=es[0];aa,bb=sorted([phi(e.positionAt(0)),phi(e.positionAt(1))]);mid=phi(e.positionAt(.5))
                assert near(mid,(aa+bb)/2) and near(ar,r*rad(bb-aa)*12,.0001),'actual circular arc span/area'
                outline.append((r,aa,bb))
            else:hole.append((r,l.X(),l.Y(),bb[4],bb[5],ar))
        elif f.geomType()=='PLANE':
            n=f.normalAt().toTuple()
            if abs(n[2])>.9999999:planes.append((bb[4],n[2],ar,len(f.Wires())))
            else:sides.append((*bb,*n,ar))
        else:raise AssertionError('unexpected geometry; no involute claim')
    expect_outline=[(16,-55,55)];cur=-55
    for p in center:
        expect_outline.extend([(32,cur,p-5),(38,p-2.5,p+2.5)])
        expect_side.extend([side(pt(32,p-5),pt(38,p-2.5)),side(pt(38,p+2.5),pt(32,p+5))]);cur=p+5
    expect_outline.append((32,cur,55))
    assert match(outline,expect_outline,.0001),'each actual arc and angle'
    assert match(sides,expect_side,.0001),'each straight tooth flank/sector end geometry outward normal'
    hx1,hy1=pt(24,-30);hx2,hy2=pt(24,30)
    assert match(hole,[(2,hx1,hy1,0,12,2*math.pi*2*12),(2.5,hx2,hy2,0,9,2*math.pi*2.5*9),(4,hx2,hy2,9,12,2*math.pi*4*3)],.0001),'hole and counterbore addresses'
    assert match(planes,[(0,-1,blank-baseholes,3),(12,1,blank-baseholes-cb,3),(9,1,cb,2)],.0001),'actual flat faces area and topology'
    for p in center:
        x,y=pt(35,p);assert s.isInside(cq.Vector(x,y,6),1e-7),'actual tooth'
        x,y=pt(35,p+7.5);assert not s.isInside(cq.Vector(x,y,6),1e-7),'actual gap'
    assert not s.isInside(cq.Vector(hx2+3,hy2,9.1),1e-7) and s.isInside(cq.Vector(hx2+3,hy2,8.9),1e-7),'actual counterbore floor'
    return s,{'faces':38,'outline_arcs':outline,'straight_faces':sides,'hole_addresses':hole,'planar_cap_faces':planes,'blank_area_mm2':blank,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'tooth_profile':'author-defined circular crests/roots with straight chord flanks; no involute or gear standards claim'}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','R16±0,1','R32±0,1','R38±0,1','12±0,1','Глубина 3±0,1')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if t in ('А-А','Б-Б') else 3.5
        assert all(abs(q-expected)<.09 for q in vs),('physical cap',t,vs)
        out.setdefault(t,[]).append(vs)
    assert set(out)==set(targets),('cap witnesses',out)
    return out
_CACHE={}
def actual(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];assert not p.rotation and eq((p.rect.width/U,p.rect.height/U),(594,420),.04)
        verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='5:1',material='',revision='01')
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        assert not re.search(r'R[az]\s*\d',p.get_text(clip=fitz.Rect(*(v*U for v in (518,5,589,38))))),'unapproved general roughness'
        pairs=[((430,19,460,35),'А-А'),((430,150,460,165),'Б-Б'),
               ((34,193,88,204),'R16±0,1'),((276,116,309,127),'R32±0,1'),((273,210,308,221),'R38±0,1'),((519,50,525,100),'12±0,1'),
               ((66,240,112,251),'Н1'),((39,54,93,65),'Н2'),((486,253,507,265),'Ra1,6'),((324,239,374,250),'Глубина3±0,1'),
               ((405,340,588,348),'3.Учебныеотклонения±0,1мм,±0,5°.'),((405,348,588,356),'4.Учебнаягеометрия.Недляпроизводства.')]
        for rect,want in pairs:assert tx(p,rect)==want,('addressed numeric annotation',want,tx(p,rect))
        cap=cap_check(doc,p)
        thick=[];thin=[];arrows=[];rough_lines=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    pair=(tuple(v/U for v in x[1]),tuple(v/U for v in x[2]));(thick if w>=.49 else thin).append(pair)
                    if abs(w-.22)<.003:rough_lines.append(pair)
                elif x[0]=='qu' and w>=.18:
                    q=x[1];pts=[tuple(v/U for v in q.ul),tuple(v/U for v in q.ur),tuple(v/U for v in q.lr),tuple(v/U for v in q.ll)]
                    (thick if w>=.49 else thin).extend(zip(pts,pts[1:]+pts[:1]))
                elif x[0]=='re' and w>=.18:
                    r=x[1];pts=[(r.x0/U,r.y0/U),(r.x1/U,r.y0/U),(r.x1/U,r.y1/U),(r.x0/U,r.y1/U)]
                    (thick if w>=.49 else thin).extend(zip(pts,pts[1:]+pts[:1]))
        def build(seg):
            out={}
            for a,b in seg:
                for l,r in ((a,b),(b,a)):out.setdefault((round(l[0]*10),round(l[1]*10)),[]).append((l,r))
            return out
        thickmap=build(thick);thinmap=build(thin);roughmap=build(rough_lines)
        def exact(a,b,bins):
            x,y=round(a[0]*10),round(a[1]*10)
            return any(eq(a,l,.03) and eq(b,r,.03) for dx in (-1,0,1) for dy in (-1,0,1) for l,r in bins.get((x+dx,y+dy),[]))
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.03) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        a,b=(525,45),(525,105)
        assert exact(a,b,thinmap),'thickness dimension line';arrow_at(a,(0,-1));arrow_at(b,(0,1))
        O=F((0,0))
        for phi in (0,30):
            rad=math.radians(phi);d=(math.cos(rad),-math.sin(rad));n=(-math.sin(rad),-math.cos(rad))
            for r in (9,42):
                q=add(O,d,5*r);tail=add(q,n,-9)
                assert exact(add(q,d,-2.5),add(q,d,2.5),thickmap),'actual section mark'
                assert exact(tail,q,thinmap),'section mark arrow stem'
                arrow_at(q,n)
        h1=polar(24,-30);h2=polar(24,30)
        for center in (F(h1),F(h2)):
            assert check_cross(p,center) and check_raster_cross(p,center),'actual hole centerlines'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(F(polar(16,-20)),(88,203));leader(F(polar(32,7.5)),(276,126));leader(F(polar(38,-15)),(273,220))
        leader(F((h1[0]-2,h1[1])),(112,250));leader(F((h2[0]-4,h2[1])),(93,64))
        leader(B((27,9)),(482,264));leader(B((21,9)),(374,249))
        x,y=482,264
        for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
            assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([32,142,220,310],300,[('Параметр','Значение','Ед.'),('Началосектора','-55','град'),('Конецсектора','55','град'),('Углыцентров','-45...45','град'),('Шагуглов','15','град'),('Полууголоснования','5','град'),('Полууголвершины','2,5','град')]),([324,363,412,462,511,583],283,[('Элемент','r,мм','φ,град','⌀,мм','Цековка⌀'),('Н1','24','-30','4','—'),('Н2','24','30','5','8')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,w in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==w,('table cell',j,i,w)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(A,a['full']),(B,b['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);nn+=1
            counts.append(nn)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(412,65),frac(485,85),frac(406,206),frac(478,207)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(370,65,8),frac(428,180,8),frac(428,210,8)]
        assert all(q<.02 for q in void_samples),('actual void must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':10,'dimension_lines':1,'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0179.step';pdf=ROOT/'SPURV-0179.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('inner_r','root_r','tip_r','start_angle','end_angle','thickness','root_half','tip_half','tooth_shift','tooth_swap','tooth_count','hole1_angle','hole2_r','hole1_dia','hole2_dia','cb_depth','cb_swap'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','missing_cut','wrong_cut_direction','wrong_inner','wrong_root','wrong_tip','wrong_hole_label','missing_hole_axis','wrong_thickness','wrong_ra','wrong_cb_depth','wrong_start','wrong_end','wrong_tooth_angle','wrong_step','wrong_root_half','wrong_tip_half','wrong_hole1','wrong_hole2','wrong_hole_dia','wrong_cb_dia','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()
