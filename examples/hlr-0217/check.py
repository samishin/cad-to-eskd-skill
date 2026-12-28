from geometry import *
from drawing import render,F,P,A,B,U
from form1_layout import verify_form1
import fitz,numpy as np,io,tempfile,re
from fontTools.ttLib import TTFont
REQHASH='ba4f4ba97e60435259260af27435b862857a99f27a44279300bba3271adb53ee'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==18,'one body, 18 planar faces'
    assert all(f.geomType()=='PLANE' for f in s.Faces()),'planar geometry'
    xz=[(0,0),(20,0),(20,6),(72,6),(72,2),(96,2),(96,17),(95,18),(1,18),(0,17)]
    sl=[(29,8),(65,8),(65,24),(47,24),(47,15),(29,15)]
    expected=[(x,y,z) for x,z in xz for y in (0,40)]+[(x,y,z) for x,y in sl for z in (6,18)]
    vertices=[q.toTuple() for q in s.Vertices()]
    assert len(vertices)==len(expected) and all(sum(eq(q,w) for q in vertices)==1 for w in expected),'all independent solid vertices incl. chamfers/slot/feet'
    v=(96*18-52*6-24*2-1)*40-(36*7+18*9)*12
    assert abs(s.Volume()-v)<1e-5,'analytic volume'
    for z,bounds,area in [(0,(0,20),800),(2,(72,96),960),(18,(1,95),94*40-414)]:
        found=[]
        for f in s.Faces():
            bb=f.BoundingBox()
            if abs(bb.zmin-z)<1e-6 and abs(bb.zmax-z)<1e-6 and eq((bb.xmin,bb.xmax),bounds):
                found.append(f)
        assert len(found)==1 and abs(found[0].Area()-area)<1e-5 and eq(found[0].normalAt().toTuple(),(0,0,1 if z==18 else -1)),'addressed Ra face area and normal'
    return s,{'faces':18,'vertices':len(vertices),'volume_mm3':s.Volume(),'support_z_mm':[0,2],'actual_slot_xy':sl,'Ra_three_faces_verified':True}
def check_pdf(path,s):
    doc=fitz.open(path);p=doc[0];assert len(doc)==1 and not p.rotation
    verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    for rect in [(555,381,570,394),(540,401,588,414),(420,386,458,414)]:
        assert not p.get_text(clip=fitz.Rect(*(v*U for v in rect))).strip(),'unconfirmed mass, organization or signatures'
    lines=[];arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U
        pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
            elif it[0]=='re':
                q=it[1];t=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((a,b,width) for a,b in zip(t,t[1:]+t[:1]))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        return any(abs(width-w)<.004 and ((eq(a,x,.03) and eq(b,y,.03)) or (eq(a,y,.03) and eq(b,x,.03))) for x,y,width in lines)
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d)
    hatch_widths=[w for a,b,w in lines if abs(abs(a[0]-b[0])-420)<.03 and abs(abs(a[1]-b[1])-420)<.03]
    assert hatch_widths and all(abs(w-.22)<.003 for w in hatch_widths),'actual hatch stroke'
    f,pv,a,b=views(s);counts=[]
    for fn,g in [(F,f),(P,pv),(A,a['full']),(B,b['full'])]:
        c=0
        for line in g['sharp']+g['silhouette']:
            for z,k in zip(line,line[1:]):
                if math.dist(z,k)>1e-8:assert exact(fn(z),fn(k),.6),('native contour',fn.__name__,z,k);c+=1
        counts.append(c)
    spans=[((100,30),(292,30)),((100,126),(140,126)),((244,126),(292,126)),((69,74),(69,110)),((69,155),(69,235)),((157,98),(157,110)),((100,250),(158,250)),((158,250),(194,250)),((194,250),(230,250)),((321,219),(321,235)),((321,205),(321,219)),((340,187),(340,219))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for a0,b0 in [((100,76),(100,28)),((292,76),(292,28)),((102,74),(102,56)),((290,74),(290,56)),((81,58),(107,58)),((285,58),(311,58)),((140,110),(315,110)),((292,106),(315,106)),((313,100),(313,131)),((194,205),(194,252)),((230,219),(342,219))]:
        assert exact(a0,b0,.22),('physical dim witness',a0,b0)
    for x0,x1,y in ((100,102,58),(290,292,58)):
        arr((x0,y),(1,0));arr((x1,y),(-1,0))
    arr((313,106),(0,1));arr((313,110),(0,-1))
    for x in (93,299):
        assert exact((x-3,211),(x+3,211),.6),'section A mark';arr((x,211),(0,-1))
    for y in (146,263):
        assert exact((212,y-3),(212,y+3),.6),'section B mark';arr((212,y),(-1,0))
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    # Label address uses exact drawn baseline; centered text checked by physical midpoint.
    targets=[('96',(196,28.4),False),('18±0,1',(67.2,92),True),('20±0,1',(120,124.4),False),('24±0,1',(268,124.4),False),('6',(155,104),True),('2±0,05',(311,121),True),('40',(67.2,195),True),('29',(129,248.4),False),('18',(176,248.4),False),('18',(212,248.4),False),('8',(319.2,227),True),('7±0,05',(319.2,212),True),('16±0,1',(338.2,203),True),('1×45°',(88,56.4),False),('1×45°',(304,56.4),False),('А-А',(196,278),False),('Б-Б',(429,132),False)]
    fonts=p.get_fonts();font=next(x for x in fonts if 'osifont-italic' in x[3])
    ft=TTFont(io.BytesIO(doc.extract_font(font[0])[3]));order=ft.getGlyphOrder()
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
    for tip,el,val in [((172,74),(172,74),'Ra 1,6'),((116,324),(125,349),'Ra 0,8'),((270,320),(279,345),'Ra 3,2')]:
        x,y=el
        if tip!=el:
            assert exact(tip,el,.22),'Ra leader actual address'
            dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke and anchors'
        r=trace(val);assert len(r)==1 and eq(tuple(k/U for k in r[0]['chars'][0][2]),(x+5,y-2.7),.04),'Ra assigned to addressed face'
    assert len([r for r in traces if ''.join(chr(c[0]) for c in r['chars']).startswith('Ra ')])==3
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±0,5°.', '2. Требования Ra заданы для учебного примера.', '    Остальные поверхности не нормированы.', '3. Внутренние углы паза номинально острые.', '    Радиусы инструмента и технология не заданы.', '4. Материал и условия сопряжения не заданы.', '5. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t)
        assert len(r)==1 or len(trace(t.lstrip()))==1,('technical requirement exact line',t)
        if not r:r=trace(t.lstrip())
        box=tuple(v/U for v in r[0]['bbox'])
        assert box[0]>=404 and box[2]<=589 and box[3]<360 and abs(r[0]['chars'][0][2][1]/U-(290+8*j))<.08,('technical requirement above Form1 within its 185mm width',t,box)
    assert 'Учебная геометрия. Не для производства.' in p.get_text(),'release disclaimer'
    # Raster witnesses: actual section material vs background behind cuts. No full-view hatch.
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    def frac(r):
        x0,y0,x1,y1=[round(q*U*3) for q in r];buf=pix.samples_mv
        return sum(buf[y*pix.stride+x]<130 for x in range(x0,x1) for y in range(y0,y1))/((x1-x0)*(y1-y0))
    filled=[frac(r) for r in [(110,294,135,320),(238,292,260,307),(391,142,402,161),(440,142,460,161)]]
    empty=[frac(r) for r in [(165,291,190,309),(199,291,220,309),(408,142,416,161),(421,142,432,161),(395,166,455,173),(110,82,135,100)]]
    assert min(filled)>.025 and max(empty)<.02,('material hatch/void',filled,empty)
    return {'native_HLR_section_counts':counts,'dimension_lines':15,'addressed_labels':len(targets),'hatch_material':filled,'hatch_void':empty,'release_allowed':False}
def main():
    step=ROOT/'SPURV-0217.step';pdf=ROOT/'SPURV-0217.pdf'
    s,geom=check_model(step);out=check_pdf(pdf,s);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','height','left_support','right_support','step','relief','left_chamfer','right_chamfer','slot_shift','slot_narrow','slot_wide','slot_transition','blind_slot']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('missing_hatch','bad_hatch_stroke','wrong_ra_address','wrong_chamfer_arrow','invented_material','wrong_scale','invented_mass','wrong_overall','old_chamfer','wrong_chamfer','wrong_height_tol','wrong_left_tol','wrong_step_tol','wrong_top_ra','swap_support_ra','wrong_narrow_tol','wrong_wide_tol','missing_cut_mark','wrong_cut_direction','wrong_tt','old_tt_location'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
