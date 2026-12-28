from geometry import *
from drawing import render,F,P,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,io,tempfile,re
from fontTools.ttLib import TTFont
REQHASH='fc22e7bdbc90440504e42272e598bf3fc2e66b926b88daa5d2884d161a45e885'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==15,'single body, 15 faces'
    chord=math.sqrt(38**2-35**2);alpha=math.acos(35/38);cap=38**2*alpha-35*chord;area=math.pi*38**2-cap
    sector=math.pi/4*(24**2-21**2)
    vol=area*8+math.pi*30**2*33+math.pi*(30**2+30*29+29**2)/3-math.pi*21**2*31-math.pi*(21**2+21*22+22**2)/3-sector*5
    assert abs(s.Volume()-vol)<1e-5,'independent analytic volume with actual flat and 90 degree recess'
    cy=[];co=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();cy.append((v.Radius(),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='CONE':
            v=q.Cone();co.append((v.RefRadius(),abs(math.degrees(v.SemiAngle())),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='PLANE':pl.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,f.Area(),f.normalAt().toTuple()))
        else:raise AssertionError('unexpected geometry')
    want=[(38,0,8,(2*math.pi-2*alpha)*38*8),(30,8,41,2*math.pi*30*33),(21,10,41,2*math.pi*21*31-math.pi/2*21*5),(24,20,25,math.pi/2*24*5)]
    assert len(cy)==4 and all(sum(eq(q,w,.0001) for q in cy)==1 for w in want),'cylinder extent/arc area'
    assert len(co)==2 and all(sum(eq(q,w,.0001) for q in co)==1 for w in [(30,45,41,42,math.pi*59*math.sqrt(2)),(21,45,41,42,math.pi*43*math.sqrt(2))]),'two real cone chamfers'
    assert len(pl)==9
    for z,ar,n in [(0,area,(0,0,-1)),(8,area-math.pi*30**2,(0,0,1)),(42,math.pi*(29**2-22**2),(0,0,1)),(10,math.pi*21**2,(0,0,1)),(20,sector,(0,0,1)),(25,sector,(0,0,-1))]:
        assert sum(abs(p[4]-z)<1e-5 and abs(p[5]-z)<1e-5 and abs(p[6]-ar)<1e-5 and eq(p[7],n) for p in pl)==1,'planar face address'
    assert sum(eq(p[:6],(35,35,-chord,chord,0,8),.0001) and abs(p[6]-16*chord)<1e-5 and eq(p[7],(1,0,0)) for p in pl)==1,'flange flat address'
    for sign in (-1,1):
        assert sum(eq(p[7],(math.sqrt(.5),sign*math.sqrt(.5),0)) and eq(p[4:7],(20,25,15)) for p in pl)==1,'sector radial plane, angle and phase relative to flat'
    return s,{'faces':15,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'cylinders':cy,'cones':co,'sector_degrees':90,'radial_normals_deg':[-45,45],'flat_x_mm':35,'groove_radius_mm':24}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];assert len(d)==1 and not p.rotation
    verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    lines=[];arrows=[];cub=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
            elif it[0]=='c':cub.append((tuple(tuple(v/U for v in x) for x in it[1:]),width))
        if dr['type']=='f' and pts:arrows.append(pts)
    bins={}
    for a,b,w in lines:
        for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d)
    f,pv,a,b=gs;counts=[]
    for fn,g in [(F,f),(P,pv),(A,a['full']),(B,b['full'])]:
        c=0
        for line in g['sharp']+g['silhouette']:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    spans=[((80,25),(200,25)),((48,46),(48,130)),((231,114),(231,130)),((48,167),(48,319)),((140,340),(210,340)),((358,66),(442,66)),((306,110),(306,130)),((480,80),(480,90)),((503,90),(503,130))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((198,46),(198,33)),((200,48),(200,23)),((192,35),(221,35)),((442,48),(442,33)),((444,46),(444,33)),((435,35),(464,35)),((448,80),(482,80)),((448,90),(505,90))]:
        assert exact(a0,b0,.22),('dim witness',a0,b0)
    for x0,x1,y in ((198,200,35),(442,444,35)):
        arr((x0,y),(1,0));arr((x1,y),(-1,0))
    theta=math.radians(20);rv=(math.cos(theta),-math.sin(theta));rn=(-math.sin(theta),-math.cos(theta))
    radius_center=(420,226);radius_tip=(420+48*rv[0],226+48*rv[1])
    assert exact(radius_center,radius_tip,.22),'radial dimension independent of axes, 20 degree line to actual R24 arc'
    arr(radius_tip,rv)
    assert not exact(radius_center,(468,226),.22),'prohibited radius dimension on horizontal centreline'
    assert check_cross(p,P((0,0))) and check_raster_cross(p,P((0,0))),'actual top view center cross'
    assert check_cross(p,B((0,0))) and check_raster_cross(p,B((0,0))),'actual B-B center cross'
    for x in (74,207):assert exact((x-3,85),(x+3,85),.6),'section B mark';arr((x,85),(0,1))
    for x in (57,222):assert exact((x-3,243),(x+3,243),.6),'section A mark';arr((x,243),(0,-1))
    def pol(r,angle):
        t=math.radians(angle);return (420+r*math.cos(t),226-r*math.sin(t))
    for angle in (-45,45):
        assert exact(pol(48,angle),pol(88,angle),.22),'sector radial extension'
        t=math.radians(angle);arr(pol(85,angle),(-abs(math.sin(t)),-math.copysign(math.cos(t),angle)))
    assert len(cub)>=1
    # Actual Bézier angular arc, endpoints and radius sampled independently.
    arcs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(k,(420,226))-85)<.05 for k in (q[0],q[-1]))]
    assert arcs and eq(arcs[0][0],pol(85,-45),.03) and eq(arcs[-1][-1],pol(85,45),.03),'angular arc endpoints'
    for q in arcs:
        for t in np.linspace(0,1,51):
            z=(1-t)**3*np.array(q[0])+3*t*(1-t)**2*np.array(q[1])+3*t*t*(1-t)*np.array(q[2])+t**3*np.array(q[3])
            assert abs(math.dist(z,(420,226))-85)<.05,'actual angular arc radius'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    font=next(x for x in p.get_fonts() if 'osifont-italic' in x[3]);ft=TTFont(io.BytesIO(d.extract_font(font[0])[3]));order=ft.getGlyphOrder()
    targets=[('⌀60',(140,23.4),False),('42',(46.2,88),True),('8',(229.2,122),True),('⌀76',(46.2,243),True),('35',(175,338.4),False),('10',(304.2,120),True),('5±0,05',(478.2,85),True),('20',(501.2,110),True),('1×45°',(213,33.4),False),('1×45°',(456,33.4),False),('А-А',(400,29),False),('Б-Б',(420,142),False),("90°±30'",(511,226),True)]
    for txt,(x,y),vert in targets:
        cand=[]
        for r in trace(txt):
            bb=r['bbox'];o=r['chars'][0][2]
            if vert:good=abs(o[0]/U-x)<.08 and abs((bb[1]+bb[3])/2/U-y)<.3
            else:good=abs(o[1]/U-y)<.08 and abs((bb[0]+bb[2])/2/U-x)<.3
            if good:cand.append(r)
        assert len(cand)==1,('addressed numeric annotation',txt,x,y)
        r=cand[0];heights=[]
        for c in r['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
                k=ft['glyf'][order[c[1]]];heights.append((k.yMax-k.yMin)/ft['head'].unitsPerEm*r['size']/U)
        assert heights and all(abs(h-(7 if txt in ('А-А','Б-Б') else 3.5))<.09 for h in heights),'physical glyph cap'
    # Radius label follows the dimension baseline, with real ink completely
    # above the line and clear of each of the orthogonal center lines.
    r=trace('R24±0,1');assert len(r)==1 and eq(r[0]['dir'],rv,.003),'radius text stays parallel to its oblique dimension line'
    r=r[0];up=(rv[1],-rv[0]);rdot=lambda q,v:q[0]*v[0]+q[1]*v[1]
    expected=(420+26*rv[0]+1.6*rn[0],226+26*rv[1]+1.6*rn[1])
    char_origin=tuple(v/U for v in r['chars'][0][2]);assert abs(rdot((char_origin[0]-expected[0],char_origin[1]-expected[1]),rn))<.03,'oblique label baseline offset'
    def glyph_rects(tr):
        direction=tuple(tr['dir']);up=(direction[1],-direction[0]);scale=tr['size']/U/ft['head'].unitsPerEm
        rects=[]
        for ch in tr['chars']:
            g=ft['glyf'][order[ch[1]]]
            if not hasattr(g,'xMin'):continue
            base=tuple(v/U for v in ch[2])
            pts=[(base[0]+scale*(direction[0]*x+up[0]*y),base[1]+scale*(direction[1]*x+up[1]*y)) for x in (g.xMin,g.xMax) for y in (g.yMin,g.yMax)]
            rects.append(pts)
        return rects
    glyphs=glyph_rects(r);clearance=min(rdot((q[0]-420,q[1]-226),rn) for pts in glyphs for q in pts)-.11
    assert clearance>.5 and all(q[0]>420+.11 and q[1]<226-.11 for pts in glyphs for q in pts),'actual embedded glyph bounds clear of dimension stroke and both axes'
    assert all(abs((ft['glyf'][order[c[1]]].yMax-ft['glyf'][order[c[1]]].yMin)*r['size']/U/ft['head'].unitsPerEm-3.5)<.09 for c in r['chars'] if chr(c[0]).isdigit()),'radius label physical cap'
    assert len(trace('⌀42H7'))==1 and len(trace('(+0,025)'))==1,'numerical H7 upper deviation per table 6; zero not printed'
    assert abs(trace('⌀42H7')[0]['chars'][0][2][1]/U-64.4)<.08 and abs(trace('(+0,025)')[0]['chars'][0][2][1]/U-62.3)<.08,'H7 deviation baseline'
    bore_glyphs=glyph_rects(trace('⌀42H7')[0])+glyph_rects(trace('(+0,025)')[0])
    bore_intervals=[(min(q[1] for q in g),max(q[1] for q in g)) for g in bore_glyphs if min(q[0] for q in g)<=400+.11 and max(q[0] for q in g)>=400-.11]
    assert bore_intervals,'bore label intersects hypothetical axis; physical break must protect it'
    gap=min(min(abs(a-y) for y in (55,69)) for pair in bore_intervals for a in pair)
    for a0,b0,w in lines:
        if abs(a0[0]-400)<.03 and abs(b0[0]-400)<.03:
            assert not any(min(a0[1],b0[1])-.5*w<hi and max(a0[1],b0[1])+.5*w>lo for lo,hi in bore_intervals),'physical vertical axis intersects bore label glyph bounds'
    assert gap>1,'axis gap clears actual glyph bounds'
    for tip,el,val in [((110,130),(102,151),'Ra 3,2'),((210,255),(230,280),'Ra 6,3'),((358,74),(373,91),'Ra 1,6'),((448,85),(411,78),'Ra 3,2')]:
        x,y=el;assert exact(tip,el,.22),'Ra leader actual address'
        dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke and anchors'
        r=trace(val);assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in r)==1,'Ra assigned to addressed face'
    assert len([r for r in traces if ''.join(chr(c[0]) for c in r['chars']).startswith('Ra ')])==4
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Биссектриса сектора канавки направлена','    перпендикулярно лыске фланца.', '3. Материал, сопряжения и технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('technical requirement',t)
        box=tuple(v/U for v in r[0]['bbox'])
        assert box[0]>=404 and box[2]<=589 and box[3]<360 and abs(r[0]['chars'][0][2][1]/U-(314+7*j))<.08,'technical requirement above Form1 within its width'
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def frac(r):
        x0,y0,x1,y1=[round(q*U*3) for q in r];buf=pix.samples_mv
        return sum(buf[y*pix.stride+x]<130 for x in range(x0,x1) for y in range(y0,y1))/((x1-x0)*(y1-y0))
    filled=[frac(r) for r in [(345,56,355,105),(450,95,458,110),(377,117,390,125),(364,214,374,240),(469,215,478,236)]]
    empty=[frac(r) for r in [(380,71,390,79),(443,87,446,89),(431,235,448,249),(484,230,487,237)]]
    assert min(filled)>.02 and max(empty)<.025,('material hatch/void',filled,empty)
    return {'native_HLR_section_counts':counts,'addressed_labels':len(targets)+3,'radial_dimension':{'center_mm':radius_center,'tip_mm':radius_tip,'angle_deg':20,'radius_paper_mm':48,'ink_clearance_from_dim_stroke_mm':clearance},'bore_axis_gap_mm':gap,'hatch_material':filled,'hatch_void':empty,'release_allowed':False}
def main():
    step=ROOT/'SPURV-0219.step';pdf=ROOT/'SPURV-0219.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['outer_dia','flange_dia','height','flange_h','flat','bore_dia','bore_depth','groove_radius','groove_position','groove_width','groove_angle','groove_phase','full_groove','outer_chamfer','inner_chamfer']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('missing_hatch_A','missing_hatch_B','wrong_outer_chamfer','missing_cut_mark','wrong_cut_direction','wrong_bore_fit','wrong_inner_chamfer','wrong_width_tol','swap_bore_ra','wrong_angle_tol','wrong_radius_tol','wrong_tt','old_tt','radius_on_axis','radius_wrong_arc','radius_wrong_arrow','radius_flat_text','axis_through_bore_text'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
