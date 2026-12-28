from pdf_roughness_witness import check_general_finish
"""Reopen STEP and verify exact authored V-block; actual final PDF witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='954079889036680c8f465442e1cfc0a6bb7ef5f5c7bcadd19800821a19c98689','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1,'one STEP transfer root'
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,100,0,38)),'bounds'
    assert len(s.Faces())==37,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'vertical axis'
            cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex();assert abs(d.Z())>.999999,'cone axis'
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,*f.normalAt().toTuple()))
        else:raise AssertionError('unexpected face')
    locs=[(18,11),(82,11),(18,89),(82,89)]
    expected=[(r,x,y,a,b) for x,y in locs for r,a,b in [(4.25,.6,7),(7.5,7,12)]]
    assert len(cylinders)==8 and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinder address or counterbore depth/entry'
    ce=[(45,x,y,4.85,0,.6) for x,y in locs]
    assert len(cones)==4 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'chamfer side/angle/depth'
    def plane(p):assert any(eq(p,q) for q in planes),('required plane address',p)
    rt=math.sqrt(.5)
    plane((0,100,28,50,16,38,0,rt,rt));plane((0,100,50,72,16,38,0,-rt,rt))
    plane((0,100,22,22,12,38,0,-1,0));plane((0,100,78,78,12,38,0,1,0))
    plane((0,100,0,100,0,0,0,0,-1))
    for y0,y1 in [(22,40),(60,78)]:
        plane((46,54,y0,y1,26,26,0,0,1))
        plane((46,46,y0,y1,26,38,1,0,0));plane((54,54,y0,y1,26,38,-1,0,0))
    f,t,a,b=views(s);maxz=lambda arr:max(y for row in arr for x,y in row)
    assert near(maxz(a['section']),26) and near(maxz(a['full']['sharp']+a['full']['silhouette']),38),'A full rear height'
    assert near(maxz(b['section']),12) and near(maxz(b['full']['sharp']+b['full']['silhouette']),38),'B full rear height'
    # Independent analytical volume: base, central rectangular prism minus V,
    # minus the two relief trapezoids, minus 4 stepped/chamfered cylindrical holes.
    # Area V opening at z38 is 22^2, prism area 56*26; each relief
    # removed at z>=26 is trapezoid 12*(6+18)/2.
    # Cylinders overlap with chamfer removed volume only outside pilot radius.
    vol=100*100*12+100*(56*26-22*22)-8*2*12*(6+18)/2
    vol-=4*math.pi*(7.5**2*5+4.25**2*(7-.6)+.6*(4.85**2+4.85*4.25+4.25**2)/3)
    assert near(s.Volume(),vol,1e-4),'analytical material volume'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'A_cut_section_z_mm':26,'A_full_view_z_mm':38,'B_cut_section_z_mm':12,'B_full_view_z_mm':38,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from pdf_text_layout import check_text_norm

def check_pdf(path,s,geo):
    from planar_datum import verify as verify_planar_datum
    verify_planar_datum(path,"0067")
    roughness=check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Опора призматическая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        text_norm=check_text_norm(p,[('А-А', (435, 18)), ('Б-Б', (435, 163)), ('А', (41, 264)), ('А', (258.5, 264)), ('Б', (62, 137)), ('Б', (62, 354))],('100±0,2', (152, 125.4)),[('1. Общие допуски по ГОСТ 30893.1-2002 - m.', 321), ('2. Заусенцы удалить.', 329), ('3. Учебное задание. Не для производства.', 337)])
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','100±0,2','56±0,1','22±0,1','38±0,1','12±0,1','90°±0,5°','Ra1,6','50±0,1','16±0,1','26±0,1','0,05','Ra3,2','Ra6,3','46±0,1','8±0,1','⌀8,5+0,1','⌀15+0,2','5±0,1','4отв.сквозные','4цековки','0,6±0,1×45°','4фаски','ОбщиедопускипоГОСТ30893.1-2002-m.','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert norm.count('100±0,2')==2,'two independent overall dimensions'
        assert norm.count('Ra1,6')==2,'two V flank labels'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((144,121,160,128),'100±0,2'),((145,14,159,21),'56±0,1'),((67,70,80,77),'22±0,1'),((29,65,35,79),'38±0,1'),((263,92,269,104),'12±0,1'),((144,38,160,44),'90°±0,5°'),((136,29,149,35.5),'Ra1,6'),((178,29,191,35.5),'Ra1,6'),((379,126,391,133),'50±0,1'),((316,88,322,100),'16±0,1'),((546,78,552,90),'26±0,1'),((295,58,304,64.5),'0,05'),((530,122,543,128.5),'Ra3,2'),((530,12,550,19),'Ra6,3'),((27,237,33,252),'100±0,2'),((269,184,275,198),'46±0,1'),((279,240,285,250),'8±0,1'),((546,239,552,249),'5±0,1'),((512,269,534,275),'0,6±0,1×45°'),((515,277,531,283),'4фаски')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        cols=[26,65,166,266];ys=[371,378,385,392,399,406]
        rows=[('Поз.','Отверхнеготорца±0,1','Отлевоготорца±0,1'),('1','18','11'),('2','82','11'),('3','18','89'),('4','82','89')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.2,ys[j]+.2,cols[i+1]-.2,ys[j+1]-.01))==v,('coordinate table',j,i,txt((cols[i]+.2,ys[j]+.2,cols[i+1]-.2,ys[j+1]-.01)),v)
        fits=[check_unilateral(p,'⌀8,5',(363.94,277.4),'+0,1',(1,0),upper=True),check_unilateral(p,'⌀15',(492.63,227.4),'+0,2',(1,0),upper=True)]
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
        for t,d in [((45,245),(0,-1)),((259,245),(0,-1)),((74,138),(1,0)),((74,358),(1,0))]:arrow_at(t,d)
        s2=math.sqrt(2);leads=[]
        for cx,cy,dx,n in [(74,181,-1,'1'),(74,309,-1,'2'),(230,181,1,'3'),(230,309,1,'4')]:
            t=(cx+dx*15/s2,cy-15/s2);b=(cx+dx*13,cy-22);e=(cx+dx*19,cy-22)
            leads.append((t,b));assert exact(t,b,thin) and exact(b,e,thin),'position lead'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]));assert txt((min(b[0],e[0])-1,b[1]-7,max(b[0],e[0])+1,b[1]+.5))==n,'position id'
        for t,b in [((122,48),(132,36)),((182,48),(174,36)),((515,110),(526,129)),((379,70),(325,62))]:
            assert exact(t,b,thin),'Ra / GD&T lead'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        hds=[((52,127),(252,127)),((96,20),(208,20)),((52,76),(96,76)),((335,132),(435,132)),((362.5,279),(379.5,279)),((484,229),(514,229))]
        for l,r in hds:
            assert exact(l,r,thin),('horizontal dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        vds=[((35,34),(35,110)),((269,86),(269,110)),((322,78),(322,110)),((552,58),(552,110)),((33,145),(33,345)),((275,145),(275,237)),((285,237),(285,253)),((552,239),(552,249))]
        for l,r in vds:
            assert exact(l,r,thin),('vertical dimension',l,r)
            arrow_at(l,(0,-1));arrow_at(r,(0,1))
        # Small shown chamfer: short dimension, both outside arrows, actual
        # horizontal witness from the two chamfer endpoints; separate shelf.
        assert exact((490.5,261.8),(497,261.8),thin) and exact((489.3,263),(497,263),thin),'chamfer endpoints'
        assert exact((495,255.8),(495,275),thin) and exact((495,275),(550,275),thin),'chamfer dimension continuity'
        arrow_at((495,261.8),(0,1));arrow_at((495,263),(0,-1))
        c=[check_cross(p,xy) for xy in [(74,181),(74,309),(230,181),(230,309)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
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
        # Hard-coded rear planes not part of cutting-plane contour.
        assert exact((379,34),(391,34),thick) and exact((479,34),(491,34),thick),'A rear top edges'
        assert exact((335,187),(427,187),thick) and exact((443,187),(535,187),thick),'B rear main edges'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        for seg in [[(380,34),(385,34),(390,34)],[(480,34),(485,34),(490,34)],[(350,187),(390,187),(420,187)],[(450,187),(490,187),(520,187)]]:
            assert all(map(ink,seg)),'rear upper line masked'
        # Interior sample areas: both full-cut rear projected surfaces
        # stay unhatched. B drilled voids also remain clear away from axes.
        clean=[(383,40),(390,45),(485,40),(480,48),(355,200),(390,200),(470,200),(520,200),(365,243),(375,243),(491,243),(507,243)]
        assert not any(ink(q) for q in clean),'rear projection or drill void is hatched'
        for q in [(350,98),(400,90),(455,85),(520,100),(350,250),(420,250)]:
            # At least one real diagonal hatch stroke in the neighborhood.
            assert any(ink((q[0]+dx,q[1]+dy),0) for dx in range(-2,3) for dy in range(-2,3)),'missing hatch'
        # Actual angular arc centered on the measured V apex; both endpoint arrows
        # have their tips and tangent directions appropriate to the flanks.
        for deg,direction in ((45,-1),(135,1)):
            th=math.radians(deg);pt=(152+34*math.cos(th),78-34*math.sin(th))
            arrow_at(pt,(-direction*math.sin(th),-direction*math.cos(th)))
        assert all(ink((152+34*math.cos(math.radians(q)),78-34*math.sin(math.radians(q)))) for q in (50,65,80,95,115,130)),'angular arc missing'
        # Check rendered pixels in otherwise-empty label zones against white masks.
        for rect,_ in texts:
            a,b,c0,d0=map(lambda n:round(n*U*2),rect)
            assert sum(buf[yy*pix.stride+xx]<125 for yy in range(b,d0) for xx in range(a,c0))>40,'addressed label raster invisible'
        return {'roughness':roughness,'text_layout_normative_subset':text_norm,'full_HLR_sample_counts':[len(q) for q in allpts],'rear_surfaces_visible_unhatched':True,'table_cells':15,'checked_crosses':len(c),'checked_dim_lines':len(hds)+len(vds)+1,'checked_positional_leaders':len(leads),'unilateral':fits,'chamfer_exterior_arrows':True,'angle_arc':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0067.step';pdf=ROOT/'SPURV-0067.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('v_shift','v_angle','v_depth','relief_shift','relief_depth','mount_shift','counterbore_reverse','counterbore_depth'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('general_unscaled','bracket_oversized','small_image_labels','old_tt_header','tt_left','A_section_only','B_section_only','wrong_A_label','wrong_angle','wrong_ra','wrong_relief_height','wrong_table','reverse_cut_arrow','wrong_counterbore_fit','wrong_chamfer_count'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for lab,rect in [('rear top masked',(379,30,392,38)),('left Ra masked',(136,29,149,35.5))]:
            q=tmp/(lab+'.pdf')
            with fitz.open(str(pdf)) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),lab))
        # Specific old orientation and physical suppression, independent of the legacy profile checks.
        q=tmp/'inverted_planar_datum.pdf';render(step,q,'inverted_planar_datum')
        neg.append(reject(lambda:check_pdf(q,s,g),'inverted_planar_datum'))
        from planar_datum import XY
        x,y=XY['0067'];q=tmp/'masked_planar_datum.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (x-1.6,y+.4,x+1.6,y+2.8)]),fill=(1,1,1),color=None,overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'masked_planar_datum'))
        candidate=tmp/'exact_datum_repeat.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'datum PDF exact replay'
    e['planar_datum_orientation']='full_element_base_on_contour'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
