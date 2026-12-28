from geometry import *
from drawing import render,F,P,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,io,tempfile
from fontTools.ttLib import TTFont
REQHASH='1bb6cc2fd0f99006ee2ad3b3ea50650b44b08f102a8d38abd03de7ca3797f758'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==9,'one body, nine faces'
    bores=[(24,14,6,30,1),(68,34,5,45,-1)]
    areas=sum(math.pi*r*r/math.cos(math.radians(t)) for x,y,r,t,sgn in bores)
    volume=(90*26-.5)*48-26*areas
    assert abs(s.Volume()-volume)<1e-5,'independent oblique-hole volume'
    cy=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();l=v.Axis().Location();n=v.Axis().Direction()
            # Invariant analytic intersection of actual cylinder axis with two real planes.
            x=l.X()+(26-l.Z())*n.X()/n.Z();xb=l.X()-l.Z()*n.X()/n.Z()
            cy.append((v.Radius(),x,l.Y(),xb,n.X()/n.Z(),f.Area()))
        elif f.geomType()=='PLANE':pl.append(((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),f.Area(),f.normalAt().toTuple()))
        else:raise AssertionError('unexpected geometry')
    want=[(r,x,y,x+sgn*26*math.tan(math.radians(t)),-sgn*math.tan(math.radians(t)),2*math.pi*r*26/math.cos(math.radians(t))) for x,y,r,t,sgn in bores]
    assert len(cy)==2 and all(sum(eq(q,w,.0001) for q in cy)==1 for w in want),'oblique cylinders top/bottom axes and signed orientation'
    ell=[]
    for e in s.Edges():
        if e.geomType()=='ELLIPSE':
            q=e._geomAdaptor().Ellipse();l=q.Location();ell.append((q.MajorRadius(),q.MinorRadius(),l.X(),l.Y(),l.Z()))
    ew=[]
    for x,y,r,t,sgn in bores:
        ew.extend([(r/math.cos(math.radians(t)),r,x,y,26),(r/math.cos(math.radians(t)),r,x+sgn*26*math.tan(math.radians(t)),y,0)])
    assert len(ell)==4 and all(sum(eq(q,w,.0001) for q in ell)==1 for w in ew),'four true elliptical entrances/exits'
    u=math.sqrt(.5)
    planes=[((0,90,0,48,0,0),90*48-areas,(0,0,-1)),
      ((1,90,0,48,26,26),89*48-areas,(0,0,1)),
      ((0,90,0,0,0,26),90*26-.5,(0,-1,0)),((0,90,48,48,0,26),90*26-.5,(0,1,0)),
      ((90,90,0,48,0,26),48*26,(1,0,0)),((0,0,0,48,0,25),48*25,(-1,0,0)),
      ((0,1,0,48,25,26),48*math.sqrt(2),(-u,0,u))]
    assert len(pl)==len(planes) and all(sum(eq(a,c) and abs(b-d)<1e-5 and eq(n,m) for a,b,n in pl)==1 for c,d,m in planes),'all planar addressed faces and chamfer'
    return s,{'faces':9,'analytic_volume_mm3':volume,'actual_volume_mm3':s.Volume(),'oblique_cylinders':cy,'ellipses':ell,'plane_count':len(pl),'Ra_faces_verified':4}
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
    spans=[((90,27),(270,27)),((70,60),(70,112)),((48,174),(48,270)),((90,290),(138,290)),((90,304),(226,304)),((69,242),(69,270)),((302,202),(302,270))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((90,62),(90,25)),((92,60),(92,43)),((78,45),(97,45)),((138,270),(138,292)),((226,270),(226,306)),((90,242),(67,242)),((270,202),(304,202))]:
        assert exact(a0,b0,.22),('dim witness',a0,b0)
    arr((90,45),(1,0));arr((92,45),(-1,0))
    for x in (58,278):assert exact((x-3,242),(x+3,242),.6),'section A mark';arr((x,242),(0,-1))
    for x in (82,315):assert exact((x-3,202),(x+3,202),.6),'section B mark';arr((x,202),(0,-1))
    for xy in ((138,242),(226,202)):assert check_cross(p,xy) and check_raster_cross(p,xy),'actual ellipse center cross'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    font=next(x for x in p.get_fonts() if 'osifont-italic' in x[3]);ft=TTFont(io.BytesIO(d.extract_font(font[0])[3]));order=ft.getGlyphOrder()
    targets=[('90',(180,25.4),False),('26',(68.2,86),True),('1×45°',(82,43.4),False),('48',(46.2,222),True),('24±0,1',(114,288.4),False),('68±0,1',(158,302.4),False),('14±0,1',(67.2,256),True),('34±0,1',(300.2,236),True),('А-А',(455,35),False),('Б-Б',(455,175),False)]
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
    def dot(q,v):return q[0]*v[0]+q[1]*v[1]
    witnesses=[];roughs=[((180,60),(180,60),'Ra 3,2'),((150,112),(145,145),'Ra 3,2')]
    for top,theta,sign,rad,p0,label,dev,tag in [((413,80),30,1,12,28,'⌀12H7','(+0,018)','A'),((501,220),45,-1,10,34,'⌀10H7','(+0,015)','B')]:
        an=math.radians(theta);v=(sign*math.sin(an),math.cos(an));n=(math.cos(an),-sign*math.sin(an))
        def pt(t,q=0):return (top[0]+t*v[0]+q*n[0],top[1]+t*v[1]+q*n[1])
        q1,q2=pt(p0,-rad),pt(p0,rad)
        assert exact(q1,q2,.22),'bore diameter perpendicular to its own axis'
        arr(q1,(-n[0],-n[1]));arr(q2,n)
        if tag=='B':assert exact(q2,pt(p0,70),.22),'fit label on separate dimension continuation outside hatch'
        start,extent=(90,30) if tag=='A' else (45,45)
        def pol(r,t):
            th=math.radians(t);return (top[0]+r*math.cos(th),top[1]-r*math.sin(th))
        for th,sgn in ((start,-1),(start+extent,1)):
            t=math.radians(th);arr(pol(26,th),(-sgn*math.sin(t),-sgn*math.cos(t)))
        arcs=[q for q,w in cub if abs(w-.22)<.003 and all(abs(math.dist(k,top)-26)<.05 for k in (q[0],q[-1]))]
        assert arcs and eq(arcs[0][0],pol(26,start),.03) and eq(arcs[-1][-1],pol(26,start+extent),.03),'actual angular arc endpoints'
        for q in arcs:
            for t in np.linspace(0,1,51):
                z=(1-t)**3*np.array(q[0])+3*t*(1-t)**2*np.array(q[1])+3*t*t*(1-t)*np.array(q[2])+t**3*np.array(q[3])
                assert abs(math.dist(z,top)-26)<.05,'angular dimension physical radius'
        ang=trace(("30" if tag=='A' else "45")+"°±30'");assert len(ang)==1,'addressed angular tolerance'
        assert min(math.dist(q,top) for pts in glyph_rects(ang[0]) for q in pts)>26.11,'angle glyph clear of dimension stroke'
        lr=trace(label);dr=trace(dev)
        assert len(lr)==len(dr)==1 and eq(lr[0]['dir'],n,.003) and eq(dr[0]['dir'],n,.003),'true fit label orientation and numerical H7 upper deviation'
        glyphs=glyph_rects(lr[0])+glyph_rects(dr[0])
        coords=[(dot((q[0]-top[0],q[1]-top[1]),n),dot((q[0]-top[0],q[1]-top[1]),v)) for pts in glyphs for q in pts]
        gap=p0-max(y for x,y in coords)-.11
        assert gap>.5,'fit glyph clearance from dimension stroke'
        if tag=='A':
            wallgap=rad-max(abs(x) for x,y in coords)-.3
            assert wallgap>.5,'all A fit glyph bounds clear of actual bore walls'
            for aa,bb,w in lines:
                ax=dot((aa[0]-top[0],aa[1]-top[1]),n);bx=dot((bb[0]-top[0],bb[1]-top[1]),n)
                if abs(ax)<.03 and abs(bx)<.03:
                    av=dot((aa[0]-top[0],aa[1]-top[1]),v);bv=dot((bb[0]-top[0],bb[1]-top[1]),v)
                    assert not any(min(av,bv)-w/2<hi and max(av,bv)+w/2>lo for lo,hi in [(min(dot((q[0]-top[0],q[1]-top[1]),v) for q in g),max(dot((q[0]-top[0],q[1]-top[1]),v) for q in g)) for g in glyphs if min(dot((q[0]-top[0],q[1]-top[1]),n) for q in g)<.11 and max(dot((q[0]-top[0],q[1]-top[1]),n) for q in g)>-.11]),'oblique axis crosses A fit glyph'
        else:
            assert min(q[1] for pts in glyphs for q in pts)>272+.5,'all B fit glyphs outside hatched body'
            wallgap=min(q[1] for pts in glyphs for q in pts)-272-.3
        witnesses.append({'bore':tag,'dia_paper_mm':2*rad,'angle_deg':theta,'dimension_tip_paper_mm':[q1,q2],'fit_glyph_dim_clearance_mm':gap,'fit_glyph_wall_or_body_clearance_mm':wallgap})
        if tag=='A':roughs.append((pt(44,-rad),(448,147),'Ra 0,8'))
        else:roughs.append((pt(50,-rad),(450,290),'Ra 1,6'))
    for tip,el,val in roughs:
        x,y=el
        if tip!=el:
            assert exact(tip,el,.22),'Ra leader actual address'
            dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke and anchors'
        r=trace(val);assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in r)==1,'Ra assigned to addressed face'
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Координаты отверстий заданы по центрам','    эллиптических входов на верхней плоскости.', '3. Материал, сопряжения и технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('technical requirement',t)
        box=tuple(v/U for v in r[0]['bbox'])
        assert box[0]>=404 and box[2]<=589 and box[3]<360 and abs(r[0]['chars'][0][2][1]/U-(311+7*j))<.08,'technical requirement above Form1 within its width'
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def frac(r):
        x0,y0,x1,y1=[round(q*U*3) for q in r];buf=pix.samples_mv
        return sum(buf[y*pix.stride+x]<130 for x in range(x0,x1) for y in range(y0,y1))/((x1-x0)*(y1-y0))
    filled=[frac(r) for r in [(375,85,390,125),(460,85,535,125),(375,225,425,265),(510,225,535,265)]]
    empty=[frac(r) for r in [(423,85,426,89),(435,124,438,128),(493,222,496,225),(460,264,462,266)]]
    assert min(filled)>.02 and max(empty)<.025,('material hatch/void',filled,empty)
    return {'native_HLR_section_counts':counts,'addressed_labels':len(targets)+6,'oblique_diameter_witnesses':witnesses,'hatch_material':filled,'hatch_void':empty,'release_allowed':False}
def main():
    step=ROOT/'SPURV-0223.step';pdf=ROOT/'SPURV-0223.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','width','height','chamfer','A_x','A_y','A_diameter','A_angle','A_direction','B_x','B_y','B_diameter','B_angle','B_direction']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('no_hatch_A','no_hatch_B','wrong_chamfer','wrong_x_tol','wrong_y_tol','missing_cut_mark','wrong_cut_direction','wrong_angle_A','wrong_angle_B','dia_on_axis_A','dia_on_axis_B','wrong_fit_A','wrong_fit_B','swap_ra','axis_through_A','crowded_B_fit','wrong_tt','old_tt'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
