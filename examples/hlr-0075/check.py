from pdf_roughness_witness import check_general_finish
"""Reopen STEP, independent flange nut shape/requirements, final PDF witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
from pdf_thread_section_witness import audit_fixed_thread_arc
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='465a1d94a732ac3dfdaffb0cd2710da593a020aa4ee4233ec70e310946af1bc7','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1,'one STEP transfer root'
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-40,40,-40,40,0,38)),'bounds'
    assert len(s.Faces())==18,'face count'
    cylinders=[];cones=[];planes=[];hex=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'vertical axis'
            cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex();assert abs(d.Z())>.999999,'cone axis'
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();planes.append((b.zmin,b.zmax,*n.toTuple()))
            if abs(n.z)<1e-6:
                hex.append((math.degrees(math.atan2(n.y,n.x))%360,n.dot(f.Center()),b.zmin,b.zmax))
        else:raise AssertionError('unexpected face')
    locs=[(32,0),(-16,math.sqrt(3)*16),(-16,-math.sqrt(3)*16)]
    expected=[(40,0,0,0,10),(11,0,0,12,36.5),(13,0,0,.8,12)]+[(3.3,x,y,0,10) for x,y in locs]
    # Compare independently known addresses by tolerance, not numeric sort of nearly equal radius.
    assert len(cylinders)==6 and all(sum(eq(a,b) for a in cylinders)==1 for b in expected),'cylinder radius/axis/depth'
    ce=[(45,0,0,13.8,0,.8),(45,0,0,25.5,36.5,38)]
    assert len(cones)==2 and all(sum(eq(a,b) for a in cones)==1 for b in ce),'entry/exit cone geometry'
    he=[(30+k*60,22,10,38) for k in range(6)]
    assert len(hex)==6 and all(sum(eq(a,b) for a in hex)==1 for b in he),'hex wrench flats, phase or height'
    for z,sgn in [(0,-1),(10,1),(12,-1),(38,1)]:assert any(eq(q,(z,z,0,0,sgn)) for q in planes),'plane address'
    vol=math.pi*40**2*10+math.sqrt(3)/2*44**2*28
    vol-=math.pi*(13**2*(12-.8)+.8*(13.8**2+13.8*13+13**2)/3)
    vol-=math.pi*(11**2*(36.5-12)+1.5*(11**2+11*12.5+12.5**2)/3)
    vol-=3*math.pi*3.3**2*10
    assert near(s.Volume(),vol,1e-4),'independent analytical volume'
    f,t,a=views(s);assert len(a['section'])>10 and len(a['full']['sharp'])>len(a['section']),'actual full cut'
    # Actual top HLR has a single ordinary entry-mouth contour, deliberately
    # excluded on the finished conventional end projection only.
    suppressed=[v for v in t['sharp']+t['silhouette'] if len(v)>4 and all(abs(math.hypot(*p)-12.5)<1e-4 for p in v)]
    assert len(suppressed)==1,'single ordinary entry contour'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'hex_planes':hex,'volume_mm3':s.Volume(),'analytical_volume_mm3':vol,'entry_contour_omitted_in_end_projection':True,'symbolic_thread_only':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from datum_orientation_gate import check as check_planar_datum
    datum_orientation=check_planar_datum(path,350,118,'Б',8)
    roughness=check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Гайка фланцевая регулировочная',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','⌀80±0,2','38±0,1','10±0,1','44-0,2','Подключ','M24×2-6H','24±0,1','12±0,1','1,5±0,1×45°','⌀26H8(+0,033)','0,8±0,1×45°','⌀6,6+0,1','3отв.сквозные','0,05','Ra1,6','Ra3,2','Ra6,3','⌀64±0,1','Угол±0,5°','120°','240°','Сбегрезьбыдоплоскостирасточки.','ОбщиедопускипоГОСТ30893.1-2002-m.','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        texts=[((407,7,423,19),'А-А'),((142,126,158,133),'⌀80±0,2'),((47,71,53,83),'38±0,1'),((241,99,247,111),'10±0,1'),((405,24,425,31),'M24×2-6H'),((309,60,315,72),'24±0,1'),((564,100,570,112),'12±0,1'),((408,49,428,55),'1,5±0,1×45°'),((408,123,430,129),'0,8±0,1×45°'),((453,152,466,158.5),'Ra1,6'),((379,146,392,152.5),'Ra3,2'),((530,12,550,19),'Ra6,3'),((528,77,537,83.5),'0,05')]
        for rect,value in texts:assert txt(rect)==value,('addressed text',rect,txt(rect),value)
        cols=[358,415,540];ys=[226,236,246,256,266]
        rows=[('Поз.','Угол±0,5°'),('1','0°'),('2','120°'),('3','240°')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.2,ys[j]+.2,cols[i+1]-.2,ys[j+1]-.2))==v,('polar table',j,i)
        assert txt((419,200,479,208))=='Окружностьцентров⌀64±0,1мм','polar pitch diameter text unit'
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim_size=next(v['size'] for v in spans if v['text']=='⌀80±0,2')
        letters=[v for v in spans if v['text'] in ('А-А','А')]
        assert len(letters)==3 and all(abs(v['size']/dim_size-2)<.03 for v in letters),'image labels must be approximately double dimension text'
        assert txt((348,127,352,134))=='Б' and txt((541,77,546,84))=='Б','distinct datum and frame'
        assert 'Техническиетребования' not in norm,'unneeded requirements heading'
        tts=[v for v in spans if re.match(r'^[1-4]\. ',v['text'])]
        assert len(tts)==4 and all(404<=v['bbox'][0]/U<v['bbox'][2]/U<=589 and 295<v['bbox'][1]/U<v['bbox'][3]/U<340 for v in tts),'TT above stamp with change-table gap'
        fits=[check_unilateral(p,'44',(269.2,262.31),'-0,2',(0,-1),upper=False),check_unilateral(p,'⌀26H8',(403.63,140.4),'(+0,033)',(1,0),upper=True),check_unilateral(p,'⌀6,6',(471.99,130),'+0,1',(1,0),upper=True)]
        paths=p.get_drawings();thick=[];thin=[];arrows=[];cubics=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]=='c' and .17<=w<=.30:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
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
        for t,dr in [((61,257),(0,-1)),((239,257),(0,-1))]:arrow_at(t,dr)
        # Actual hex flats and symbolic thread line endpoints, not just label.
        for x in (391,439):
            assert exact((x,43),(x,90),thin),'major line extent'
            assert exact((x,90),(393 if x==391 else 437,94),thin),'runout endpoints'
        assert exact((391,90),(439,90),thick),'full thread boundary'
        hds=[((70,132),(230,132)),((391,30),(439,30)),((389,142),(441,142))]
        for l,r in hds:
            assert exact(l,r,thin),('horizontal dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        vds=[((53,39),(53,115)),((247,95),(247,115)),((271,213),(271,301)),((315,42),(315,90)),((570,94),(570,118))]
        for l,r in vds:
            assert exact(l,r,thin),('vertical dimension',l,r)
            arrow_at(l,(0,-1));arrow_at(r,(0,1))
        assert exact((467.4,132),(490.6,132),thin),'short hole external dimension'
        arrow_at((472.4,132),(1,0));arrow_at((485.6,132),(-1,0))
        for x,y0,y1,ex0,ex1,end in [(401,42,45,390,393,55),(402,116.4,118,389,387.4,129)]:
            assert exact((ex0,y0),(x+2,y0),thin) and exact((ex1,y1),(x+2,y1),thin),'chamfer witnesses'
            assert exact((x,y1+10 if x==401 else y1+11),(435,end),thin),'chamfer shelf'
            arrow_at((x,y0),(0,1));arrow_at((x,y1),(0,-1))
        # Address leads to each actual drilled circle and material surface.
        rr=6.6/math.sqrt(2);leads=[]
        for cx,cy,dx,dy,b,e,id in [(214,257,1,-1,(246,235),(258,235),'1'),(118,257-32*math.sqrt(3),-1,-1,(104,187),(91,187),'2'),(118,257+32*math.sqrt(3),-1,1,(104,327),(91,327),'3')]:
            t=(cx+dx*rr,cy+dy*rr);leads.append((t,b));assert exact(t,b,thin) and exact(b,e,thin),'position lead'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]));assert txt((min(b[0],e[0])-1,b[1]-7,max(b[0],e[0])+1,b[1]+.5))==id,'position id'
        for t,b in [((441,105),(449,159)),((360,118),(375,153)),((489,98),(506,85))]:
            assert exact(t,b,thin),'surface leader'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        tc=check_cross(p,(150,257));assert check_raster_cross(p,tc['center_mm'])
        arc=audit_fixed_thread_arc(p,(150,257),24,expected_start_deg=40)
        ff,tt,aa=views(s);geo2=[ff,tt,aa['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[]
        for i,(q,fn) in enumerate(zip(geo2,[front,top,A])):
            lines=q['sharp']+q['silhouette']
            if i==1:lines=[v for v in lines if not (len(v)>4 and all(abs(math.hypot(*p)-12.5)<1e-4 for p in v))]
            allpts.append(sampled(lines,fn))
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        # No thick ordinary chamfer mouth circle in the perpendicular projection;
        # actual STEP circle is still present in longitudinal section.
        for deg in (15,35,55,75,105,125,155,205,225,245,275,305,335):
            q=(150+25*math.cos(math.radians(deg)),257-25*math.sin(math.radians(deg)))
            assert not any(dist(q,a,b)<.055 for a,b in candidates(q)),'ordinary entry mouth drawn on end view'
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Pitch circle is a true segmented thin arc: each of the 3 actual
        # centre points and neighboring tangential points are on a long stroke.
        def curve(a,b,c,d,t):return tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in (0,1))
        pts=[curve(*v,k/32) for v in cubics for k in range(33)]
        for deg in (0,120,240):
            for off in (-1.5,0,1.5):
                th=math.radians(deg+off);q=(150+64*math.cos(th),257-64*math.sin(th))
                assert min(math.dist(q,b) for b in pts)<.4 and ink(q,2),'pitch long stroke at drilled centre'
            q=(150+64*math.cos(math.radians(deg)),257-64*math.sin(math.radians(deg)))
            assert ink(q,2),'pitch radial centre'
        # Hatching goes to the thick minor contour: independent witness
        # positions in the thin-to-thick band, plus clear bore away from labels.
        for x,ys in [(392,(60,64,68,72,76,80,84)),(438,(58,62,66,70,74,78,82))]:
            assert all(ink((x,y),1) for y in ys),'hatch stops incorrectly at major thread'
        for q in [(395,60),(435,62),(400,75),(430,78),(398,102),(432,108)]:assert not ink(q,1),'bore hatched'
        for rect,value in texts:
            a,b,c0,d0=map(lambda n:round(n*U*4),rect)
            assert sum(buf[yy*pix.stride+xx]<125 for yy in range(b,d0) for xx in range(a,c0))>100,'addressed label raster invisible'
        assert all(ink((x,90),1) for x in (397,405,425,433)),'boundary raster missing'
        return {'datum_orientation':datum_orientation,'roughness':roughness,'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':8,'checked_dim_lines':11,'checked_positional_leaders':len(leads),'unilateral':fits,'thread_arc':arc,'ordinary_entry_contour_suppressed':True,'major_runout_boundary_hatch_witnesses':True,'pitch_three_center_strokes':True,'image_label_size_ratio':2,'TT_above_stamp_without_heading':True,'text_pcd_unit_mm':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0075.step';pdf=ROOT/'SPURV-0075.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('hex_rotate','hex_width','flange_height','pilot','relief_depth','entry_chamfer','exit_chamfer','hole_angle','hole_radius'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('general_unscaled','bracket_oversized','show_entry_circle','missing_arc','full_arc','wrong_boundary','half_boundary','wrong_runout','minor_callout','wrong_thread_text','wrong_thread_length','wrong_relief_depth','wrong_table','wrong_ra','reverse_cut_arrow','hatch_to_major','missing_unit','small_image_labels','repeat_datum','TT_heading','TT_wrong_place'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        for lab,rect in [('thread boundary masked',(396,89.5,434,90.5)),('thread callout masked',(405,24,425,31))]:
            q=tmp/(lab+'.pdf')
            with fitz.open(str(pdf)) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
            neg.append(reject(lambda:check_pdf(q,s,g),lab))
        old=tmp/'old_datum_orientation.pdf';render(step,old,'old_datum_orientation');neg.append(reject(lambda:check_pdf(old,s,g),'old planar datum apex to contour'))
        masked=tmp/'masked_datum_triangle.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (349.05,118.35,349.32,118.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(masked))
        neg.append(reject(lambda:check_pdf(masked,s,g),'physical datum base interior masked'))
        same=tmp/'datum_exact_replay.pdf';render(step,same);assert sha(same)==sha(pdf),'datum exact replay mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
