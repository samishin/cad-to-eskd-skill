"""Profile-specific independent STEP/PDF check, not production release."""
import math,json,sys,tempfile,re,io,time
from pathlib import Path
import cadquery as cq
import fitz
from fontTools.ttLib import TTFont
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,E,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='9d274fec8a25e2a7372d7d54d6d7680b4d8abc03d9975c7e795a1cf51e154d42'
X=[0,14,21,37,44,58,65,83,90,104]
D=[16,36,14,36,18,36,12,36,16]
ECC=[0,6,12,6,0,5,10,5,0]
PHI=[0,35,35,35,0,140,140,140,0]
def near(a,b,t=.00002):return abs(a-b)<t
def eq(a,b,t=.00002):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1
    s=shapes[0];assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==19,'one valid body, full cylindrical topology'
    cy=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.X())>.99999999,'parallel cylinder axes'
            cy.append((b.xmin,b.xmax,2*c.Radius(),l.Y(),l.Z(),f.Area()))
        elif f.geomType()=='PLANE':
            n=f.normalAt();assert abs(n.x)>.99999999 and near(b.xmin,b.xmax),'axial planar transition'
            planes.append((b.xmin,n.x,f.Area()))
        else:raise AssertionError('unexpected face type')
    cy.sort();planes.sort();assert len(cy)==9 and len(planes)==10
    rows=[]
    for i,(l,r,d,y,z,area) in enumerate(cy):
        e=math.hypot(y,z);p=math.degrees(math.atan2(z,y))%360 if e>1e-8 else 0
        assert eq((l,r,d,e,p),(X[i],X[i+1],D[i],ECC[i],PHI[i])),('actual cylinder interval, axis and phase',i,l,r,d,e,p)
        assert near(area,math.pi*d*(r-l)),('actual full cylindrical face',i)
        rows.append({'x1_mm':l,'x2_mm':r,'diameter_mm':d,'axis_yz_mm':[y,z],'eccentricity_mm':e,'phase_deg':p if e else None})
    for i,(x,n,area) in enumerate(planes):
        ref=math.pi*(D[0]/2)**2 if i==0 else math.pi*(D[-1]/2)**2 if i==9 else math.pi*abs(D[i]**2-D[i-1]**2)/4
        direction=-1 if i==0 or (i<9 and D[i]>D[i-1]) else 1
        assert eq((x,n,area),(X[i],direction,ref)),('independent transition area',i)
    analytic=sum(math.pi*(d/2)**2*(b-a) for a,b,d in zip(X,X[1:],D))
    assert near(s.Volume(),analytic),'analytic nominal volume'
    # Actual independently recovered phase between two offset vectors.
    a=rows[2]['axis_yz_mm'];b=rows[6]['axis_yz_mm']
    delta=math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1]));assert near(delta,105),'signed angular separation'
    return s,{'solid_count':1,'cylinders':rows,'planar_transitions':planes,'signed_phase_difference_deg':delta,'analytic_volume_mm3':analytic,'actual_volume_mm3':s.Volume()}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in ('А-А','Б-Б','104*'):continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=3.5 if t=='104*' else 7
        assert all(abs(v-expected)<.09 for v in vs),('physical cap',t,vs)
        out[t]=vs
    assert set(out)=={'А-А','Б-Б','104*'},('cap witnesses',out)
    return out
_CACHE={}
def actual(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];assert not p.rotation and eq((p.rect.width/U,p.rect.height/U),(594,420),.04)
        verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        assert tx(p,(349,22,380,36))=='А-А' and tx(p,(484,22,516,36))=='Б-Б','section labels'
        assert tx(p,(350,159,380,173))=='В','displaced view reference'
        assert tx(p,(100,35,235,45))=='104*','overall actual dimension'
        assert '±0,1мм,углов±0,5°.' in tx(p,(404,314,587,323)),'TT training tolerance'
        assert 'Учебнаягеометрия.Недляпроизводства.' in tx(p,(404,338,587,345)),'no release'
        cap=cap_check(doc,p)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    (thick if w>=.49 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
        def build(seg):
            out={}
            for a,b in seg:
                for l,r in ((a,b),(b,a)):
                    out.setdefault((round(l[0]*10),round(l[1]*10)),[]).append((l,r))
            return out
        thickmap=build(thick);thinmap=build(thin)
        def exact(a,b,bins):
            x,y=round(a[0]*10),round(a[1]*10)
            return any(eq(a,l,.03) and eq(b,r,.03) for dx in (-1,0,1) for dy in (-1,0,1) for l,r in bins.get((x+dx,y+dy),[]))
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.03) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        for t,d in [((65,45),(-1,0)),((273,45),(1,0)),((287,110),(-1,0))]:arrow_at(t,d)
        assert exact((65,45),(273,45),thinmap),'dimension line'
        for x in (123,213):
            for y in (58,163):
                assert exact((x,y-2.5),(x,y+2.5),thickmap),'section mark'
                arrow_at((x,y),(-1,0))
        cols=[32,58,96,134,176,220,265,305]
        labels=['Опора','Щека','Шейка','Щека','Опора','Щека','Шейка','Щека','Опора']
        rows=[('Участок','X1,мм','X2,мм','⌀,мм','e,мм','φ,град','Назнач.')]
        rows += [(str(i+1),str(X[i]),str(X[i+1]),str(D[i]),str(ECC[i]),str(PHI[i]) if ECC[i] else '—',labels[i]) for i in range(9)]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):
                assert tx(p,(cols[i]+.1,284+j*10+.1,cols[i+1]-.1,294+j*10-.1))==v,('table cell',j,i,v)
        for x in cols:assert exact((x,284),(x,384),thickmap if x in (32,305) else thinmap),'table grid'
        f,t,end,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(T,t),(E,end)):
            n=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:
                        assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);n+=1
            counts.append(n)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return buf[y*pix.stride+x]<145
        h=[]
        for fn,z,i in ((A,a,2),(B,b,6)):
            loops=closed_loops(z['section']);assert len(loops)==1
            pts=[fn(q) for q in loops[0]]
            for l,r in zip(pts,pts[1:]):assert exact(l,r,thickmap),'actual removed section'
            row=g['cylinders'][i];q=fn(row['axis_yz_mm']);o=fn((0,0))
            assert check_cross(p,q) and check_raster_cross(p,q),'journal axis cross'
            assert exact(o,q,thinmap),'phase vector actual center'
            arrow_at(q,(q[0]-o[0],q[1]-o[1]))
            coords=[(q[0]+3+j*.25,q[1]+3+k*.25) for j in range(12) for k in range(12)]
            frac=sum(map(ink,coords))/len(coords);assert frac>.025,('section hatch',fn.__name__,frac);h.append(frac)
        return {'actual_HLR_segments':counts,'removed_sections':2,'hatch_ink':h,'table_rows':9,'dimension_lines':1,'cap_heights_mm':cap,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0137.step';pdf=ROOT/'SPURV-0137.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('first_phase','second_phase','mirror','second_offset','cheek_offset','cheek_diameter','journal_diameter','cheek_width','main_offset','swap_angles','length','shift'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','small_label','wrong_label','wrong_end_label','missing_axis','wrong_vector','bad_cut','wrong_length','wrong_table_phase','wrong_table_dia','wrong_table_offset','wrong_table_x','swap_table','wrong_tt','missing_end','swapped_section'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'dual_crankshaft_distinct_cheeks','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()
