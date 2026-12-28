"""Reopen STEP and saved PDF; fixed model addresses, not inferred fits or release."""
from pathlib import Path
import math,re,hashlib,json,tempfile,io
from fontTools.ttLib import TTFont
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='a41e5efb31e88e6976f7ebf3391fa5103bec0956f12f2b6ef895e793855ea697','requirements changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-50,40,-50,50,0,32)),'model bounds'
    assert len(s.Faces())==16,'unexpected faces'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            assert abs(d.Z())>.999999,'axis direction'
            cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex()
            assert abs(d.Z())>.999999
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face type')
    expected=[(50,0,0,0,12),(27,0,0,12,31),(7,-35,0,9,12),(4.25,-35,0,0,9),(4.25,0,38,0,12),(4.25,24,-34,0,12),(12,0,0,.8,24),(18,0,0,24,32)]
    assert len(cylinders)==8 and all(eq(x,y) for x,y in zip(sorted(cylinders),sorted(expected))),'cylinder address or depth'
    ce=[(45,0,0,12.8,0,.8),(45,0,0,58,31,32)]
    assert len(cones)==2 and all(eq(x,y) for x,y in zip(sorted(cones),sorted(ce))),'chamfer apex/angle/depth'
    assert any(eq(p,(40,40,-30,30,0,12)) for p in planes),'flat exact position'
    assert any(eq(p,(-42,-28,-7,7,9,9)) for p in planes),'mount counterbore landing'
    assert any(eq(p,(-18,18,-18,18,24,24)) for p in planes),'central counterbore landing'
    # Boolean-derived actual sections; each contains three closed regions due to cut holes.
    from geometry import closed_loops
    f,a,b=views(s);assert len(closed_loops(a['section']))==3 and len(closed_loops(b['section']))==3,'section topology'
    assert near(s.Volume(),113703.97577234491,.03),'volume regression'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'volume_mm3':s.Volume(),'sections_regions':[3,3]}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from pdf_text_layout import check_text_norm

def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Фланец установочный',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        text_norm=check_text_norm(p,[('А-А', (433, 22)), ('Б-Б', (433, 174)), ('А', (41, 166)), ('А', (240, 166)), ('Б', (165, 42)), ('Б', (165, 264))],('⌀100±0,2', (433, 292.4)),[('1. Неуказанные предельные отклонения: линейных ±0,2 мм, углов ±1°.', 310), ('2. Координаты отверстий от оси посадки по направлениям X и Y.', 318), ('3. Цековка поз. 1 от верхнего торца фланца; остальные без цековки.', 326), ('4. Острые кромки притупить, заусенцы удалить.', 334), ('5. Учебное задание. Не для производства.', 342)])
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','⌀36+0,1','⌀24H7(+0,021)','8±0,1','12±0,1','32±0,1','40±0,1','⌀54±0,05','⌀100±0,2','1±0,1×45°','0,8±0,1×45°','Ra1,6','Ra3,2','Ra6,3','0,05','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        assert txt((425,14,442,24))=='А-А' and txt((425,166,442,176))=='Б-Б','section labels'
        assert txt((411,65,420,83))=='8±0,1','central counterbore depth label address'
        fit=check_unilateral(p,'⌀24H7',(421.91,46.2),'(+0,021)',(1,0),upper=True)
        other=check_unilateral(p,'⌀36',(426.53,33.4),'+0,1',(1,0),upper=True)
        assert txt((447,208,459,238))=='Ra1,6','seat roughness address'
        assert txt((532,271,552,279))=='Ra3,2','bottom roughness address'
        cols=[26,52,98,144,195,251,294];ys=[289,301,313,325,337]
        rows=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина'),('1','-35','0','⌀8,5+0,1','⌀14+0,2','3±0,1'),('2','0','+38','⌀8,5+0,1','—','—'),('3','+24','-34','⌀8,5+0,1','—','—')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3))==v,('coordinate table',j,i,txt((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3)))
        for y in (309,321,333):check_unilateral(p,'⌀8,5',(162.44,y),'+0,1',(1,0),upper=True)
        check_unilateral(p,'⌀14',(216.596,309),'+0,2',(1,0),upper=True)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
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
        for t,d in [((45,155),(0,-1)),((244,155),(0,-1)),((153,46),(-1,0)),((153,266),(-1,0))]:arrow_at(t,d)
        rt=math.sqrt(2)
        leads=[((83-14/rt,155-14/rt),(60,128)),((153+8.5/rt,79-8.5/rt),(172,65)),((201+8.5/rt,223+8.5/rt),(222,244))]
        for t,b in leads:assert exact(t,b,thin),'position lead';arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        for l,r in [((397,35),(469,35)),((409,48),(457,48)),((433,151),(513,151)),((379,187),(487,187)),((333,294),(533,294))]:
            assert exact(l,r,thin),('diameter dimension line',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((420,66),(420,82)),((315,106),(315,130)),((575,66),(575,130))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        for t,bend in [((486,67),(499,56)),((408.2,265.2),(395,279)),((515,266),(528,280)),((513,118),(526,112))]:
            assert exact(t,bend,thin),('chamfer/Ra/flat leader',t);arrow_at(t,(t[0]-bend[0],t[1]-bend[1]))
        # Datum A: validate actual supporting contour, physical triangle base and stem to frame.
        datum_support=((333, 130),(354.5, 130))
        assert exact(*datum_support,thick),'datum A actual supporting plane contour'
        datum_vertices=((347.97927405783634, 130), (352.02072594216366, 130), (350, 133.5))
        datum_witnesses=[]
        for vv in arrows:
         pts=[]
         for q in vv:
          if not any(math.dist(q,v)<.01 for v in pts):pts.append(q)
         if len(pts)==3 and all(any(math.dist(q,v)<.065 for v in pts) for q in datum_vertices):datum_witnesses.append(pts)
        assert len(datum_witnesses)==1,'datum A base on plane and apex outward'
        assert exact((350, 133.5),(350, 138),thin),'datum A apex-stem-frame connection'
        datum_frame=(346.5, 138, 353.5, 145)
        assert any(dr['type']=='s' and any(it[0]=='re' and max(abs(v/U-w) for v,w in zip(it[1],datum_frame))<.06 for it in dr['items']) for dr in p.get_drawings()),'datum A actual frame'
        assert txt(datum_frame)=='А','datum A label/frame address'
        # Mandatory App. A: h=3.5 mm actual glyph, triangle equilateral and 2h frame.
        font_a=TTFont(io.BytesIO(p.parent.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]))
        glyph_order_a=font_a.getGlyphOrder()
        def physical_h_at(label,box):
         found=[]
         for z in p.get_texttrace():
          t0=''.join(chr(c[0]) for c in z['chars']);rx,ry,rz,rw=(v/U for v in z['bbox'])
          if t0==label and box[0]<(rx+rz)/2<box[2] and box[1]<(ry+rw)/2<box[3]:
           heights=[(font_a['glyf'][glyph_order_a[c[1]]].yMax-font_a['glyf'][glyph_order_a[c[1]]].yMin)*z['size']/U/font_a['head'].unitsPerEm for c in z['chars'] if chr(c[0]).isalpha() or chr(c[0]).isdigit()]
           found.append(heights)
         assert len(found)==1 and found[0] and all(abs(v-3.5)<.055 for v in found[0]),('GDT/datum physical glyph h',label,found)
        physical_h_at('А',datum_frame)
        physical_h_at('0,05',(542, 83, 557, 90))
        physical_h_at('А',(557, 83, 564, 90))
        for a,b in [((535.7, 88.25),(541.3, 88.25)),((538.5, 84.75),(538.5, 88.25))]:
         assert exact(a,b,thin),'perpendicularity physical symbol 1.6h by h'
        # Raster witness interior of triangle, separated from plane and connecting line.
        datum_pix=p.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(*[v*U for v in (348,129.8,352,133.29999999999998)]),colorspace=fitz.csGRAY,alpha=False)
        for q in [(349.4, 131.1),(350.6, 131.1)]:
         ix,iy=(round(v*U*6)-o for v,o in zip(q,(datum_pix.x,datum_pix.y)))
         assert datum_pix.samples_mv[iy*datum_pix.stride+ix]<80,'datum A triangle ink masked'
        centers=[check_cross(p,xy) for xy in [(153,155),(83,155),(153,79),(201,223)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in centers)
        # Reconstruct each actual STEP HLR independently from drawing coordinates.
        top,a,b=views(s)
        trans=[lambda q:(153+2*q[0],155-2*q[1]),lambda q:(433+2*q[0],130-2*q[1]),lambda q:(433+2*q[0],266-2*q[1])]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((top,a['full'],b['full']),trans)]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        # Check independent fixed addresses of the flange flat and counterbore shoulder.
        assert exact((513,106),(513,130),thick),'flat cut line'
        assert exact((349,106),(349,112),thick),'counterbore wall'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Specific complete circles must stay visible (global ratio can hide a tiny opening).
        for cx,cy,r in [(83,155,14),(83,155,8.5),(153,79,8.5),(201,223,8.5)]:
            assert all(ink((cx+r*math.cos(math.radians(t)),cy+r*math.sin(math.radians(t))),2) for t in range(0,360,15)),'circle masked'
        # Raster check voids away from axes and dim/roughness: no arbitrary hatch.
        assert not any(ink((x,y),1) for x in (350,352,355,358,360) for y in (114,117,120) if x>354.6 and x<371.4),'counterbore hole filled'
        assert not any(ink((x,y),1) for x in (505,508,510,512) for y in (250,255,260) if 500.5<x<517.5),'B-B hole filled'
        return {'text_layout_normative_subset':text_norm,'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':24,'checked_crosses':len(centers),'checked_dim_lines':8,'checked_positional_leaders':3,'checked_chamfer_ra_flat_leaders':4,'fit':fit,'counterbore_deviation':other}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0069.step';pdf=ROOT/'SPURV-0069.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('flat_shift','boss_chamfer','bore_depth','bore_chamfer','third_mount_shift','counterbore_wrong_mount','counterbore_reverse'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('small_image_labels','old_tt_header','tt_left','missing_tt_mm','wrong_A_projection','ref','depth_label','wrong_fit','wrong_ra','wrong_table','reverse_cut_arrow','wrong_hole_address','general_unscaled','bracket_oversized','general_wrong_value','datum_tip','datum_displaced','datum_stem_gap','datum_label','datum_old_scale','datum_old_frame','gdt_old_symbol','gdt_old_font'):
            p=tmp/(label+'.pdf');render(step,p,label)
            if label in ('datum_tip','datum_displaced','datum_stem_gap'):
                with fitz.open(str(p)) as a,fitz.open(str(pdf)) as b:assert a[0].get_text()==b[0].get_text(),'datum negative changes text'
            neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (190,212,212,234)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'third opening masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
