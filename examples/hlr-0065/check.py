"""Reopen STEP and verify actual visible rear geometry, requirements and final PDF."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
from pdf_thread_section_witness import audit_fixed_thread_arc
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='dd35f636b0ce1a0e487aec3c4c000c42feb5d205923c776c36ae24363e5d2bf2','profile requirements revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,72,0,40)),'bounds'
    assert len(s.Faces())==18,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            if abs(d.Z())>.999999:cylinders.append((0,c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
            elif abs(d.Y())>.999999:cylinders.append((1,c.Radius(),loc.X(),loc.Z(),b.ymin,b.ymax))
            else:raise AssertionError('axis')
        elif g=='CONE':
            c=q.Cone();a=c.Apex();cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z()))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face')
    expected=[(0,13,58,30,11,16),(0,4.25,20,50,0,16),(0,4.25,80,50,0,16),(0,8,58,30,.8,11),(1,4.25,20,28,0,12)]
    assert len(cylinders)==len(expected) and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinder address or depth'
    ce=[(45,58,30,8.8),(59,20,12+4.25/math.tan(math.radians(59)),28)]
    assert len(cones)==2 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'cone address or angle'
    # Actual boss top plane and both side planes, independent of generator order.
    assert any(eq(p,(8,32,0,18,40,40)) for p in planes),'boss top position'
    assert any(eq(p,(8,8,0,18,16,40)) for p in planes) and any(eq(p,(32,32,0,18,16,40)) for p in planes),'boss sides'
    f,t,a,b=views(s)
    maxz=lambda q:max(y for row in q for x,y in row)
    assert near(maxz(a['section']),16) and near(maxz(a['full']['sharp']+a['full']['silhouette']),40),'rear upright omitted in full section'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'A_cut_section_z_mm':16,'A_full_view_z_mm':40,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Опора установочная с упором',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','100±0,2','8±0,1','24±0,1','40±0,1','16±0,1','M10×1,5-6H','20±0,1','28±0,1','72±0,2','⌀16H7(+0,018)','⌀26+0,2','5±0,1','0,8±0,1×45°','Ra1,6','12±0,1','18±0,1','⌀8,5','118°±1°','⌀8,5+0,1','2отв.сквозные','В(5:1)','0,05','Ra3,2','Ra6,3','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((429,8,451,21))=='А-А' and txt((405,147,427,160))=='Б-Б','section labels'
        fit=check_unilateral(p,'⌀16H7',(413.16,141.4),'(+0,018)',(1,0),upper=True)
        assert txt((275,181,327,191))=='M10×1,5-6H','thread address'
        assert 'Ra1,6' in txt((411,124,437,133.5)),'seat roughness address'
        cols=[26,65,123,181,250];ys=[324,334,344,354,364]
        rows=[('Поз.','X±0,1','Y±0,1','Отверстие'),('1','58','30','⌀16H7'),('2','20','50','⌀8,5'),('3','80','50','⌀8,5')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3))==v,('coordinate table',j,i)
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
        for t,d in [((43,244),(0,1)),((257,244),(0,1)),((90,153),(-1,0)),((90,311),(-1,0))]:arrow_at(t,d)
        for y in (199,219):assert exact((344,y),(323,y),thin),'thread major diameter extension'
        assert exact((325,199),(325,219),thin),'thread diameter line'
        arrow_at((325,199),(0,-1));arrow_at((325,219),(0,1))
        assert 'Техническиетребования' not in norm and 'линейных±0,2мм' in norm,'TT header or unit'
        assert txt((402,317,587,353)).startswith('1.Неуказанныепредельныеотклонения'),'TT position'
        assert txt((399,164,420,173))=='В','detail marker'
        s2=math.sqrt(2)
        leads=[((166-26/s2,244-26/s2),(135,209)),((90-8.5/s2,204-8.5/s2),(74,187)),((210+8.5/s2,204-8.5/s2),(226,187))]
        for t,b in leads:assert exact(t,b,thin);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        for l,r in [((50,132),(250,132)),((66,31),(114,31)),((408,143),(440,143)),((398,76),(450,76)),((344,161),(368,161)),((344,278),(380,278))]:
            assert exact(l,r,thin),('dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        c=[check_cross(p,xy) for xy in [(90,64),(166,244),(90,204),(210,204)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        audit_fixed_thread_arc(p,(90,64),10,expected_start_deg=40)
        # Major lines along full thread extent, no continuation to cone.
        for y in (199,219):assert exact((344,y),(360,y),thin),'thread major extent'
        # Full cut witnesses: real HLR of retained halves, not only intersection.
        ff,tt,aa,bb=views(s);geo2=[ff,tt,aa['full'],bb['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[front,top,A,B])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        # Independent hard-coded rear boss top edge in A-A is not on cutting plane.
        assert exact((476,40),(524,40),thick),'rear boss top omitted'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Detail I includes the actual 5:1 slopes and the drill-tip vertex.
        apex=(520+5*(12+4.25/math.tan(math.radians(59))-9),210)
        for deg,direction in ((121,-1),(239,1)):
            th=math.radians(deg);pt=(apex[0]+12*math.cos(th),apex[1]-12*math.sin(th))
            arrow_at(pt,(-direction*math.sin(th),-direction*math.cos(th)))
        assert all(ink((apex[0]+12*math.cos(math.radians(q)),apex[1]-12*math.sin(math.radians(q)))) for q in (140,155,185,200,220)),'detail angular arc'
        assert all(ink((535+(apex[0]-535)*k,188.75+(210-188.75)*k)) for k in (.2,.4,.6,.8)),'detail cone slope'
        assert all(ink((535+(apex[0]-535)*k,231.25+(210-231.25)*k)) for k in (.2,.4,.6,.8)),'detail cone lower slope'
        assert all(ink((x,40)) for x in (480,490,505,520)),'rear upper line masked'
        assert not any(ink((x,y),1) for x in (483,493,503,513) for y in (50,60,70)),'rear upright must not be hatched'
        return {'full_HLR_sample_counts':[len(q) for q in allpts],'rear_upright_visible_unhatched':True,'table_cells':16,'checked_crosses':len(c),'checked_dim_lines':6,'checked_positional_leaders':3,'fit':fit}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    from datum_planar_witness import check as datum_check
    step=ROOT/'SPURV-0065.step';pdf=ROOT/'SPURV-0065.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    from glyph_seat_witness import verify_page,verify_visual
    with fitz.open(str(pdf)) as doc:
        e['planar_datum_witness']=datum_check(doc[0],'0065');e['local_glyph_witness']=verify_page(doc[0],s)
    e['physical_glyph_screen']=verify_visual(pdf)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('boss_shift','boss_height','seat_shift','counterbore_reverse','mount_shift','blind_depth','blind_axis'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('section_not_cut','ref','depth_label','wrong_fit','wrong_ra','wrong_table','reverse_cut_arrow','thread_arc_missing','missing_detail','bad_thread_designation','roman_detail','tt_header','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (476,35,525,45)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'rear boss masked'))
        old=tmp/'datum-old.pdf';render(step,old,'datum_old_orientation')
        def bad_datum(q):
            with fitz.open(str(q)) as doc:datum_check(doc[0],'0065')
        neg.append(reject(lambda:bad_datum(old),'datum_old_orientation'))
        mask=tmp/'datum-mask.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (418,265.3,422,268.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(mask))
        neg.append(reject(lambda:bad_datum(mask),'datum_white_mask'))
        for label in ('glyph_old_28','glyph_old_ra','glyph_wrong_ra_surface','glyph_wrong_28_address'):
            bad=tmp/(label+'.pdf');render(step,bad,label)
            def local_bad():
                with fitz.open(str(bad)) as doc:verify_page(doc[0],s)
            neg.append(reject(local_bad,label))
            if label in ('glyph_old_28','glyph_old_ra'):neg.append(reject(lambda:verify_visual(bad),label+'_physical'))
        bad=tmp/'glyph-mask.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (408,125,437,133.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(bad))
        neg.append(reject(lambda:verify_visual(bad),'glyph_masked_ra'))
        again=tmp/'repeat.pdf';render(step,again);assert sha(again)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
