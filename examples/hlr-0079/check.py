from pdf_roughness_witness import check_general_finish
"""Reopen STEP, verify exact indexing pin geometry, independent final PDF witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,end,A,detail,mass_contract,precise_volume,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='efc2ee8197784039274bb1e2cbca178ce707e1c8b306df63358c45e681f75145','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1,'one STEP transfer root'
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,96,-14,14,-17,17)),'bounds'
    assert len(s.Faces())==17,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            if abs(d.X())>.999999:cylinders.append((0,c.Radius(),loc.Y(),loc.Z(),b.xmin,b.xmax))
            elif abs(d.Y())>.999999:cylinders.append((1,c.Radius(),loc.X(),loc.Z(),b.ymin,b.ymax))
            else:raise AssertionError('transverse axis orientation')
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex();assert abs(d.X())>.999999,'cone axis'
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.xmin,b.xmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,*f.normalAt().toTuple()))
        else:raise AssertionError('unexpected face')
    expected=[(0,17,0,0,0,10)]*2+[(0,12,0,0,10,41.2),(0,9,0,0,42,70),(0,7,0,0,70,74),(0,9,0,0,74,95),(1,2.5,88,0,-9,9)]
    # Match each physical face with multiplicity; duplicate head segments intentional.
    pool=list(cylinders)
    for r in expected:
        i=next((i for i,q in enumerate(pool) if eq(r,q)),None)
        assert i is not None,('cylinder address or radius/axial interval',r)
        pool.pop(i)
    assert not pool,'unexpected cylinders'
    ce=[(45,53.2,0,0,41.2,42),(45,104,0,0,95,96)]
    assert len(cones)==2 and all(sum(eq(a,b) for a in cones)==1 for b in ce),'chamfer address/angle'
    def plane(p):assert any(eq(p,q) for q in planes),('required plane address and normal',p)
    zz=math.sqrt(17**2-14**2)
    plane((0,10,14,14,-zz,zz,0,1,0));plane((0,10,-14,-14,-zz,zz,0,-1,0))
    plane((10,10,-14,14,-17,17,1,0,0));plane((42,42,-11.2,11.2,-11.2,11.2,1,0,0))
    plane((70,70,-9,9,-9,9,1,0,0));plane((74,74,-9,9,-9,9,-1,0,0))
    plane((96,96,-8,8,-8,8,1,0,0))
    # Independent analytical volume: truncated circular head, cylinders,
    # frusta, minus transverse drill intersection integral. At z=r*sin(t)
    # the hole/cylinder intersection integral is smooth; Simpson quadrature.
    vol=10*2*(14*zz+17**2*math.asin(14/17))
    vol+=math.pi*(12**2*31.2+.8*(12**2+12*11.2+11.2**2)/3+9**2*49+7**2*4+(9**2+9*8+8**2)/3)
    r=2.5;R0=9;N=4096;h=math.pi/2/N
    fn=lambda t:8*r*r*math.cos(t)**2*math.sqrt(R0*R0-r*r*math.sin(t)**2)
    removed=h/3*(fn(0)+fn(math.pi/2)+sum((4 if k%2 else 2)*fn(k*h) for k in range(1,N)))
    vol-=removed
    assert near(precise_volume(s),vol,1e-4),'independent analytical volume'
    ff,ee,aa=views(s);assert len(aa['section'])>10 and len(aa['full']['sharp'])>len(aa['section']),'actual full cut'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'volume_mm3':precise_volume(s),'default_CQ_volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'transverse_drill_removed_volume_mm3':removed,'cross_hole_axis_perpendicular_to_flats':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    roughness=check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Палец фиксирующий',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','96±0,2','42±0,1','10±0,1','⌀34±0,2','⌀24h6(-0,013)','⌀18h6(-0,011)','Ra1,6','Ra0,8','60±0,1','8±0,1','28-0,2','0,8±0,1×45°','1±0,1×45°','⌀5+0,1','Сквозное','0,05','Б(5:1)','4±0,1','⌀14-0,1','Ra3,2','Ra6,3','Осьпоперечногоотверстияперпендикулярналыскамголовки,отклонение±1°.','Расстояниемеждуосямиотверстияишейки⌀18неболее0,1мм.','ОбщиедопускипоГОСТ30893.1-2002-m.','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert norm.count('Ra0,8')==3,'both seat zones and note'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((143,165,159,177),'А-А'),((145,18,157,25),'96±0,2'),((91,25,103,32),'42±0,1'),((59,39,71,46),'10±0,1'),((31,82,37,98),'⌀34±0,2'),((99,59,112,65.5),'Ra1,6'),((157,65,171,71.5),'Ra0,8'),((215,65,229,71.5),'Ra0,8'),((129,133,141,140),'60±0,1'),((234,133,244,139),'8±0,1'),((151,184,174,190),'0,8±0,1×45°'),((263,196,281,202),'1±0,1×45°'),((160,269,169,275.5),'0,05'),((383,161,407,173),'Б(5:1)'),((390,174,400,181),'4±0,1'),((399,288,413,294.5),'Ra3,2'),((530,12,550,19),'Ra6,3')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        # ГОСТ Р 2.316-2023 §§5.9–5.10, 6.2–6.3, 6.9:
        # Cyrillic detail designation, doubled image/trace letters and no TT heading.
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='96±0,2')
        lettersp=[v for v in spans if v['text'] in ('А-А','А','Б','Б (5:1)')]
        assert len(lettersp)==5 and all(abs(v['size']/dim_size-2)<.03 for v in lettersp),'image letters approximately double dimension text'
        assert txt((203,170,211,182))=='Б','detail Cyrillic callout'
        assert txt((81,272,85,279))=='В' and txt((174,269,178,276))=='В','distinct datum and label'
        assert 'Техническиетребования' not in norm,'unneeded requirements heading'
        tts=[v for v in spans if re.match(r'^[1-5]\. ',v['text'])]
        assert len(tts)==5 and all(404<=v['bbox'][0]/U<v['bbox'][2]/U<=589 and 295<v['bbox'][1]/U<v['bbox'][3]/U<345 for v in tts),'TT above stamp with change-table gap'
        fits=[check_unilateral(p,'⌀24h6',(121.2,100.9),'(-0,013)',(0,-1),upper=False),check_unilateral(p,'⌀18h6',(177.2,100.41),'(-0,011)',(0,-1),upper=False),check_unilateral(p,'28',(369.79,137.4),'-0,2',(1,0),upper=False),check_unilateral(p,'⌀5',(246.58,268.4),'+0,1',(1,0),upper=True),check_unilateral(p,'⌀14',(445.2,241.21),'-0,1',(0,-1),upper=False)]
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
        for t,dr in [((47,90),(0,1)),((255,90),(0,1))]:arrow_at(t,dr)
        hds=[((55,24),(247,24)),((55,31),(139,31)),((55,45),(75,45)),((75,139),(195,139)),((347,139),(403,139)),((385,180),(405,180))]
        for l,r in hds:
            assert exact(l,r,thin),('horizontal dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        vds=[((37,56),(37,124)),((123,66),(123,114)),((179,72),(179,108)),((447,200),(447,270))]
        for l,r in vds:
            assert exact(l,r,thin),('vertical dimension',l,r)
            arrow_at(l,(0,-1));arrow_at(r,(0,1))
        # Two short sizes and two shown chamfers: independently visible
        # exterior arrow tips, extended dimension line and feature witnesses.
        for l,r,y,e0,e1 in [(231,247,139,226,252),(226,236,270,220,265),(137.4,139,190,131.4,180),(245,247,202,239,291)]:
            assert exact((e0,y),(e1,y),thin),'outside arrow dimension line'
            arrow_at((l,y),(1,0));arrow_at((r,y),(-1,0))
        for x,y0,y1 in [(137.4,206,188),(139,207.6,188),(245,212,200),(247,214,200)]:
            assert exact((x,y0),(x,y1),thin),'true chamfer axial endpoint'
        assert exact((226,248),(226,272),thin) and exact((236,248),(236,272),thin),'hole side witness'
        # Real groove root and walls in the actual 5:1 cropped element.
        for p0,p1 in [((385,190),(385,200)),((385,200),(405,200)),((405,200),(405,190)),((385,280),(385,270)),((385,270),(405,270)),((405,270),(405,280))]:
            assert exact(p0,p1,thick),'detail groove geometry'
        assert exact((199,208),(199,180),thin) and exact((199,180),(215,180),thin),'detail source callout'
        for t,b in [((139,250),(143,263)),((395,270),(395,295))]:
            assert exact(t,b,thin),'surface leader'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        c=[check_cross(p,(231,90),solid=True,radius=7),check_cross(p,(375,90)),check_cross(p,(231,230))]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        ff,ee,aa=views(s);geo2=[ff,ee,aa['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[front,end,A])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Through-slot section has a clear opening and genuine curved far
        # wall/exit trace; the groove detail has clean root and break clipping.
        for q in [(228,218),(234,221),(228,240),(234,243)]:assert not ink(q),'through-bore void hatched'
        # Far half of radial bore gives a projected exit curve with minimum
        # outer Y radius sqrt(9^2 - z^2), Z=-2.5 at the projected centre.
        delta=2*math.sqrt(9**2-2.5**2)
        assert ink((231,230-delta),2) and ink((231,230+delta),2),'far wall projection lost'
        for q in [(388,195),(398,195),(388,275),(398,275),(360,210),(430,210)]:assert not ink(q),'groove void or outside detail hatched'
        for q in [(387,200),(395,200),(403,200),(387,270),(395,270),(403,270)]:assert ink(q),'detail root raster masked'
        for q in [(100,222),(160,220),(377,212),(412,253)]:assert any(ink((q[0]+dx,q[1]+dy),0) for dx in range(-2,3) for dy in range(-2,3)),'missing hatch'
        for rect,value in texts:
            a,b,c0,d0=map(lambda n:round(n*U*4),rect)
            assert sum(buf[yy*pix.stride+xx]<125 for yy in range(b,d0) for xx in range(a,c0))>100,'addressed label raster invisible'
        return {'roughness':roughness,'full_HLR_sample_counts':[len(q) for q in allpts],'checked_dim_lines':len(hds)+len(vds)+4,'unilateral':fits,'checked_crosses':len(c),'small_circle_center_solid':True,'detail_true_scale':5,'cross_hole_full_section':True,'image_label_size_ratio':2,'TT_above_stamp_without_heading':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0079.step';pdf=ROOT/'SPURV-0079.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('flats_width','flats_rotate','neck_diameter','shoulder_shift','groove_shift','groove_diameter','hole_shift','hole_offset','hole_rotate','tip_chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=precise_volume(m)-precise_volume(s)
            neg.append(reject(lambda:check_model(p),label))
        for label in ('general_unscaled','bracket_oversized','section_only','wrong_fit','wrong_ra','wrong_groove_offset','reverse_cut_arrow','wrong_tip_chamfer','missing_detail','wrong_small_center','small_image_labels','latin_detail','TT_heading','TT_wrong_place','repeat_datum'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for lab,rect in [('detail root masked',(385,199.5,405,200.5)),('dimension masked',(129,133,141,140))]:
            q=tmp/(lab+'.pdf')
            with fitz.open(str(pdf)) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),lab))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
