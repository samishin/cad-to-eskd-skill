from geometry import *
from drawing import render,F,P,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,io,tempfile
from fontTools.ttLib import TTFont
REQHASH='30ea96352d92cffd82557bce835c2c8f8d54bf7c5c7b6fda469a3267269f9a21'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==19,'one body, 19 faces'
    section=25*18+20*(18+38)/2+47*38-.5
    volume=section*46-math.pi*6**2*18-math.pi*9**2*38/2-12*12*(8+4)
    assert abs(s.Volume()-volume)<1e-5,'independent analytic volume'
    cy=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();l=v.Axis().Location();cy.append((v.Radius(),l.X(),l.Y(),b.zmin,b.zmax,f.Area()))
        elif f.geomType()=='PLANE':pl.append(((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),f.Area(),f.normalAt().toTuple()))
        else:raise AssertionError('unexpected geometry')
    want=[(6,16,32,0,18,2*math.pi*6*18),(9,92,13,0,38,math.pi*9*38)]
    assert len(cy)==2 and all(sum(eq(q,w,.0001) for q in cy)==1 for w in want),'two addressed cylindrical faces / bore and open semicircle'
    u=math.sqrt(.5)
    planes=[((0,92,0,46,0,0),92*46-math.pi*36-math.pi*81/2,(0,0,-1)),
      ((0,92,0,0,0,38),section,(0,-1,0)),((0,92,46,46,0,38),section,(0,1,0)),
      ((92,92,0,4,0,38),4*38,(1,0,0)),((92,92,22,46,0,38),24*38,(1,0,0)),
      ((0,0,0,46,0,17),46*17,(-1,0,0)),((45,92,0,46,38,38),47*46-math.pi*81/2-24*12,(0,0,1)),
      ((25,45,0,46,18,38),20*46*math.sqrt(2),(-u,0,u)),((1,25,0,46,18,18),24*46-math.pi*36,(0,0,1)),
      ((0,1,0,46,17,18),46*math.sqrt(2),(-u,0,u)),
      ((54,78,27,27,30,38),12*(8+4),(0,1,0)),((54,78,39,39,30,38),12*(8+4),(0,-1,0)),
      ((54,54,27,39,30,38),96,(1,0,0)),((78,78,27,39,34,38),48,(-1,0,0)),
      ((54,66,27,39,30,30),144,(0,0,1)),((66,78,27,39,34,34),144,(0,0,1)),((66,66,27,39,30,34),48,(-1,0,0))]
    assert len(pl)==len(planes) and all(sum(eq(a,c) and abs(b-d)<1e-5 and eq(n,m) for a,b,n in pl)==1 for c,d,m in planes),'all planar addressed faces / slope, chamfer, pocket step and Ra'
    return s,{'faces':19,'analytic_volume_mm3':volume,'actual_volume_mm3':s.Volume(),'cylinders':cy,'plane_count':len(pl),'slope_angle_deg':45,'pocket_floor_z_mm':[30,34],'Ra_faces_verified':4}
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
    spans=[((90,27),(274,27)),((55,110),(55,146)),((298,70),(298,146)),((90,45),(140,45)),((55,188),(55,280)),((90,171),(198,171)),((198,171),(222,171)),((222,171),(246,171)),((90,291),(122,291)),((70,216),(70,280)),((310,254),(310,280)),((331,226),(331,280)),((331,202),(331,226)),((303,310),(303,326)),((432,160),(456,160))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((90,112),(90,25)),((92,110),(92,83)),((78,85),(97,85)),((140,110),(140,43)),((180,70),(141,70)),((246,310),(305,310)),((222,326),(305,326)),((246,318),(288,318)),((286,304),(286,340))]:
        assert exact(a0,b0,.22),('dim witness',a0,b0)
    arr((90,85),(1,0));arr((92,85),(-1,0));arr((286,310),(0,1));arr((286,318),(0,-1))
    for x in (62,281):assert exact((x-3,214),(x+3,214),.6),'section A mark';arr((x,214),(0,-1))
    for y in (180,304):assert exact((122,y-3),(122,y+3),.6),'section B mark';arr((122,y),(-1,0))
    def pol(r,angle):
        t=math.radians(angle);return (180+r*math.cos(t),70-r*math.sin(t))
    arr(pol(35,180),(0,-1));arr(pol(35,225),(math.sqrt(.5),math.sqrt(.5)))
    arcs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(k,(180,70))-35)<.05 for k in (q[0],q[-1]))]
    assert arcs and eq(arcs[0][0],pol(35,180),.03) and eq(arcs[-1][-1],pol(35,225),.03),'slope angular arc endpoints'
    for q in arcs:
        for t in np.linspace(0,1,51):
            z=(1-t)**3*np.array(q[0])+3*t*(1-t)**2*np.array(q[1])+3*t*t*(1-t)*np.array(q[2])+t**3*np.array(q[3])
            assert abs(math.dist(z,(180,70))-35)<.05,'actual slope angular arc radius'
    # Radius must be a true separate oblique line through the centre.
    rv=(-math.sqrt(3)/2,-.5);tip=(274+18*rv[0],254+18*rv[1]);end=(274-30*rv[0],254-30*rv[1])
    assert exact(tip,end,.22),'oblique radius independent of axes to actual R9 arc'
    arr(tip,rv);radius_tip=tip
    assert check_cross(p,(122,216)) and check_raster_cross(p,(122,216)),'actual bore centre cross'
    assert check_cross(p,(274,254)) and check_raster_cross(p,(274,254)),'actual cutout centre cross'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    font=next(x for x in p.get_fonts() if 'osifont-italic' in x[3]);ft=TTFont(io.BytesIO(d.extract_font(font[0])[3]));order=ft.getGlyphOrder()
    targets=[('92',(182,25.4),False),('18',(53.2,128),True),('38±0,1',(296.2,108),True),('25±0,1',(115,43.4),False),('1×45°',(82,83.4),False),('46',(53.2,234),True),('54',(144,169.4),False),('12',(210,169.4),False),('12',(234,169.4),False),('16',(106,289.4),False),('32',(68.2,248),True),('13',(308.2,267),True),('27',(329.2,253),True),('12±0,1',(329.2,214),True),('8±0,05',(301.2,318),True),('4±0,05',(284.2,333),True),('А-А',(182,301),False),('Б-Б',(426,116),False)]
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
    def glyph_rects(tr):
        direction=tuple(tr['dir']);up=(direction[1],-direction[0]);scale=tr['size']/U/ft['head'].unitsPerEm
        rects=[]
        for ch in tr['chars']:
            g=ft['glyf'][order[ch[1]]]
            if not hasattr(g,'xMin'):continue
            base=tuple(v/U for v in ch[2])
            rects.append([(base[0]+scale*(direction[0]*x+up[0]*y),base[1]+scale*(direction[1]*x+up[1]*y)) for x in (g.xMin,g.xMax) for y in (g.yMin,g.yMax)])
        return rects
    ang=trace("45°±30'");assert len(ang)==1 and eq(ang[0]['dir'],(math.cos(math.radians(67.5)),math.sin(math.radians(67.5))),.003),'slope angular inscription'
    assert all(math.dist(q,(180,70))<34.89 for pts in glyph_rects(ang[0]) for q in pts),'angular glyphs clear of arc stroke'
    rad=trace('R9±0,1');assert len(rad)==1 and eq(rad[0]['dir'],(-rv[0],-rv[1]),.003),'radius inscription orientation'
    rvtext=(-rv[0],-rv[1]);normal=(rvtext[1],-rvtext[0])
    rg=glyph_rects(rad[0]);clearance=min((q[0]-274)*normal[0]+(q[1]-254)*normal[1] for pts in rg for q in pts)-.11
    assert clearance>.5 and all(q[0]>274+.11 and q[1]>254+.11 for pts in rg for q in pts),'radius glyph bounds clear of dimension stroke and both axes'
    assert len(trace('⌀12H7'))==1 and len(trace('(+0,018)'))==1,'numeric H7 upper deviation, zero not printed'
    bore_glyphs=glyph_rects(trace('⌀12H7')[0])+glyph_rects(trace('(+0,018)')[0])
    bore_intervals=[(min(q[1] for q in g),max(q[1] for q in g)) for g in bore_glyphs if min(q[0] for q in g)<=444+.11 and max(q[0] for q in g)>=444-.11]
    for a0,b0,w in lines:
        if abs(a0[0]-444)<.03 and abs(b0[0]-444)<.03:
            assert not any(min(a0[1],b0[1])-.5*w<hi and max(a0[1],b0[1])+.5*w>lo for lo,hi in bore_intervals),'physical axis intersects bore label'
    for tip,el,val in [((216,70),(216,70),'Ra 1,6'),((162,328),(146,308),'Ra 6,3'),((432,146),(434,129),'Ra 0,8'),((394,176),(395,197),'Ra 3,2')]:
        x,y=el
        if tip!=el:
            assert exact(tip,el,.22),'Ra leader actual address'
            dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke and anchors'
        r=trace(val);assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in r)==1,'Ra assigned to addressed face'
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Внутренние углы кармана номинально острые.', '    Радиусы инструмента и технология не заданы.', '3. Материал и условия сопряжения не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('technical requirement',t)
        box=tuple(v/U for v in r[0]['bbox'])
        assert box[0]>=404 and box[2]<=589 and box[3]<360 and abs(r[0]['chars'][0][2][1]/U-(311+7*j))<.08,'technical requirement above Form1 within its width'
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def frac(r):
        x0,y0,x1,y1=[round(q*U*3) for q in r];buf=pix.samples_mv
        return sum(buf[y*pix.stride+x]<130 for x in range(x0,x1) for y in range(y0,y1))/((x1-x0)*(y1-y0))
    filled=[frac(r) for r in [(96,354,105,382),(150,356,165,380),(225,340,245,378),(385,145,425,173),(460,145,470,173)]]
    empty=[frac(r) for r in [(112,354,130,380),(202,313,218,323),(226,312,242,316),(436,166,440,172),(448,166,452,172)]]
    assert min(filled)>.02 and max(empty)<.025,('material hatch/void',filled,empty)
    return {'native_HLR_section_counts':counts,'addressed_labels':len(targets)+4,'radial_arrow_tip_mm':radius_tip,'radius_glyph_clearance_mm':clearance,'hatch_material':filled,'hatch_void':empty,'release_allowed':False}
def main():
    step=ROOT/'SPURV-0221.step';pdf=ROOT/'SPURV-0221.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','width','low_height','high_height','slope_x','slope_angle','chamfer','bore_x','bore_y','bore_dia','cutout_y','cutout_r','pocket_x','pocket_width','pocket_depth1','pocket_depth2']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('no_hatch_A','no_hatch_B','wrong_height_tol','wrong_chamfer','wrong_angle','wrong_top_ra','radius_on_axis','wrong_radius_arc','wrong_radius','wrong_width_tol','missing_cut_mark','wrong_cut_direction','wrong_depth_tol','wrong_slope_ra','axis_through_bore','wrong_fit','wrong_bore_ra','wrong_tt','old_tt'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
