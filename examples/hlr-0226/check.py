from geometry import *
from drawing import render,F,P,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='c376f7ee4e6b0d14c90072b5e92ea0521c09ed9d32d4ee177ae1070549600c2f'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==25,'one solid 25 faces'
    vol=(96*36-.5)*52-60*28*12-40*16*12-28*math.pi*(25+16)-2*math.pi*(9*31+25*5)
    assert abs(s.Volume()-vol)<1e-5,'independent analytic volume'
    cy=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();cy.append((bounds,v.Radius(),f.Area()))
        elif f.geomType()=='PLANE':pl.append((bounds,f.Area()))
        else:raise AssertionError('unexpected geometry')
    want=[((0,28,21,31,13,23),5,math.pi*10*28),((68,96,22,30,14,22),4,math.pi*8*28)]
    for x in (10,86):
        want.extend([((x-3,x+3,5,11,0,31),3,math.pi*6*31),((x-5,x+5,3,13,31,36),5,math.pi*10*5)])
    assert len(cy)==6 and all(sum(eq(q,w) and abs(a-r)<1e-5 and abs(z-area)<1e-5 for q,a,z in cy)==1 for w,r,area in want),'6 cylinder addresses, radii, length and wall area'
    pp=[((0,96,0,52,0,0),96*52-18*math.pi),((0,0,0,52,0,35),52*35-25*math.pi),((0,96,0,0,0,36),96*36-.5),((0,96,52,52,0,36),96*36-.5),((96,96,0,52,0,36),52*36-16*math.pi),((0,1,0,52,35,36),52*math.sqrt(2)),((1,96,0,52,36,36),95*52-60*28-50*math.pi)]
    for x in (10,86):pp.append(((x-5,x+5,3,13,31,31),16*math.pi))
    for y in (12,40):pp.append(((18,78,y,y,24,36),60*12))
    for x in (18,78):pp.append(((x,x,12,40,24,36),28*12))
    for y in (18,34):pp.append(((28,68,y,y,12,24),40*12))
    pp += [((28,28,18,34,12,24),16*12-25*math.pi),((68,68,18,34,12,24),16*12-16*math.pi),((28,68,18,34,12,12),40*16),((18,78,12,40,24,24),60*28-40*16)]
    assert len(pl)==19 and all(sum(eq(q,w) and abs(a-z)<1e-5 for q,a in pl)==1 for w,z in pp),'19 independently addressed planes and areas'
    # Connectivity witnesses traverse both ports into common cavity; material below and between hole walls.
    probes=[(x,26,18,False) for x in (1,14,27,29,48,67,69,82,95)]+[(x,26,10,True) for x in (14,48,82)]
    probes += [(x,8,z,False) for x in (10,86) for z in (1,30,35)]
    probes += [(x+4,8,z,inside) for x in (10,86) for z,inside in ((30,True),(35,False))]
    assert all(s.isInside(V(x,y,z),1e-6)==inside for x,y,z,inside in probes),'material/void connectivity'
    return s,{'faces':25,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'cylinders':len(cy),'planes':len(pl),'connectivity_witnesses':len(probes)}
def check_pdf(path,s,gs):
    d=fitz.open(path);p=d[0];assert len(d)==1 and not p.rotation
    verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    lines=[];arrows=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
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
    spans=[((88,22),(280,22)),((66,40),(66,112)),((40,172),(40,276)),((88,157),(124,157)),((124,157),(244,157)),((88,143),(144,143)),((144,143),(224,143)),((53,252),(53,276)),((53,196),(53,252)),((312,240),(312,276)),((312,208),(312,240)),((88,301),(108,301)),((108,301),(260,301)),((76,260),(76,276)),((328,224),(328,276)),((342,43),(342,67)),((579,43),(579,91)),((342,79),(342,115)),((572,201),(572,211))]
    for a0,b0 in spans:
        assert exact(a0,b0,.22),('dimension line',a0,b0)
        m=math.dist(a0,b0);dx=(a0[0]-b0[0])/m;dy=(a0[1]-b0[1])/m
        arr(a0,(dx,dy));arr(b0,(-dx,-dy))
    for x,y1,y2,edge in ((352,69,89,365),(568,71,87,557)):
        assert exact((x,32),(x,y2),.22),'addressed external diameter continuation'
        for y in (y1,y2):assert exact((edge,y),(x+(-2 if x<edge else 2),y),.22),'actual bore end witness'
        arr((x,y1),(0,-1));arr((x,y2),(0,1))
    for a0,b0 in [((88,276),(88,305)),((108,273),(108,305)),((260,273),(260,305)),((144,208),(144,141)),((224,208),(224,141)),((124,196),(124,155)),((244,196),(244,155)),((280,224),(330,224))]:
        assert exact(a0,b0,.22),'dim witness'
    assert exact((70,30),(98,30),.22),'chamfer dimension offset 10 mm'
    assert exact((90,40),(90,28),.22),'chamfer extension 2 mm'
    arr((88,30),(1,0));arr((90,30),(-1,0))
    for x1,x2,y,q in ((375,395,190,201),(379,391,288,273)):
        assert exact((x1-5,y),(x2+32,y),.22),'two hole diameter continuations'
        for x in (x1,x2):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22),'hole extension protrusion 2 mm'
        arr((x1,y),(1,0));arr((x2,y),(-1,0))
    for y,xx in ((224,(78,290)),(260,(83,285))):
        for x in xx:assert exact((x-3,y),(x+3,y),.6),'section mark';arr((x,y),(0,-1))
    for xy in ((108,260),(260,260)):assert check_cross(p,xy) and check_raster_cross(p,xy),'true hole center cross'
    traces=p.get_texttrace()
    def trace(txt):return [r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==txt]
    targets=[('96',(184,19.5)),('36',(63.3,76)),('1×45°',(77,27.5)),('52',(37.3,224)),('18',(106,154.5)),('60',(184,154.5)),('28',(116,140.5)),('40',(184,140.5)),('12',(50.3,264)),('28',(50.3,224)),('18',(309.3,258)),('16',(309.3,217)),('10',(98,298.5)),('76',(184,298.5)),('8',(73.3,268)),('26',(325.3,250)),('12±0,1',(339.3,55)),('24±0,1',(576.3,67)),('18',(339.3,97)),('⌀10H7',(349.3,54.2)),('(+0,015)',(347.5,43.3)),('⌀8H8',(565.3,54.3)),('(+0,022)',(563.5,43.9)),('2 отв. ⌀10',(412,187.5)),('2 отв. ⌀6',(408,285.5)),('5',(569.3,206)),('А-А',(461,20.2)),('Б-Б',(461,179.2))]
    for txt,xy in targets:
        assert sum(eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.25) for r in trace(txt))==1,('addressed text',txt,xy)
    # Physical address-specific outer offsets: known contour and dimension segments, not arbitrary nearest strokes.
    assert exact((280,40),(90,40),.6) and exact((70,30),(98,30),.22),'chamfer contour/dimension actual pair'
    assert exact((527,201),(395,201),.6) and exact((370,190),(427,190),.22),'counterbore contour/dimension actual pair'
    tr=trace('1×45°');assert len(tr)==1
    font=next(x for x in p.get_fonts(full=True) if 'osifont-italic' in x[3])
    tt=TTFont(io.BytesIO(d.extract_font(font[0])[3]));upm=tt['head'].unitsPerEm
    ch=tr[0]['chars'][-1];g=tt['glyf'][tt.getGlyphOrder()[ch[1]]]
    degree_right=(ch[2][0]+g.xMax/upm*tr[0]['size'])/U
    assert degree_right+2<88,'physical degree glyph vs shared extension'
    roughs=[(A((42,24)),(441,58),'Ra 3,2'),(A((48,12)),(463,82),'Ra 1,6'),(A((16,23)),(404,58),'Ra 0,8'),(A((82,22)),(478,58),'Ra 1,6')]
    for tip,el,val in roughs:
        x,y=el;assert exact(tip,el,.22),'Ra leader actual address'
        dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy);arr(tip,(dx/m,dy/m))
        for a0,b0 in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:
            assert exact(a0,b0,.3),'Ra symbol physical stroke'
        assert sum(eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.04) for q in trace(val))==1,'Ra address text'
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Координаты осей общие для двух торцов.', '3. Размер глубины 5 относится к двум цековкам.', '4. Остальные поверхности не нормированы.', '5. Материал, сопряжения и технология не заданы.', '6. Учебная геометрия. Не для производства.']
    for j,t in enumerate(notes):
        r=trace(t) or trace(t.lstrip());assert len(r)==1,('TT',t)
        box=tuple(v/U for v in r[0]['bbox']);assert box[0]>=404 and box[2]<=589 and box[3]<360 and abs(r[0]['chars'][0][2][1]/U-(311+7*j))<.08,'TT within stamp width'
    # Sample actual painted hatch along its 4mm pitch; avoid text and all contours
    # by comparing analytic occupancy on the surrounding tolerance disc.
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY)
    def black(x,y):
        a,b=round(x*U*5),round(y*U*5);v=pix.samples_mv
        return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<170
    def inside(x,z,which):
        if not(0<x<96 and 0<z<36 and not(x<1 and z>35+x)):return False
        if which=='A':
            if 18<x<78 and z>24 or 28<x<68 and z>12 or 0<x<28 and 13<z<23 or 68<x<96 and 14<z<22:return False
        else:
            if any(abs(x-k)<3 or abs(x-k)<5 and z>31 for k in (10,86)):return False
        return True
    hatch={}
    for which,fn in [('A',A),('B',B)]:
        hit=[0,0];count=[0,0]
        for x in np.arange(2,95,1.7):
            for z in np.arange(2,35,1.5):
                px,py=fn((x,z));py=round((px+py)/4)*4-px;z=(fn((0,0))[1]-py)/2
                n={inside(x+dx,z+dz,which) for dx in (-.6,0,.6) for dz in (-.6,0,.6)}
                if len(n)!=1 or not 1<z<35:continue
                k=int(n.pop());count[k]+=1;hit[k]+=black(px,py)
        ratios=[hit[i]/count[i] for i in (0,1)]
        assert ratios[1]>.95 and ratios[0]<.16,('actual hatch material/void',which,count,ratios)
        hatch[which]={'samples_void_material':count,'black_ratios':ratios}
    return {'native_HLR_segment_counts':counts,'addressed_texts':len(targets),'outer_dimension_offsets_mm':{'chamfer_to_contour':10,'counterbore_to_contour':11,'chamfer_to_length':8,'chamfer_degree_actual_right':degree_right,'shared_extension_x':88},'hatch_sample_results':hatch,'release_allowed':False}
def main():
    step=ROOT/'SPURV-0226.step';pdf=ROOT/'SPURV-0226.pdf'
    s,geom=check_model(step);gs=views(s);out=check_pdf(pdf,s,gs);cases=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['length','chamfer','floor1','floor2','pocket_x','port_y','port_dia','hole_x','counter_depth']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ('no_hatch_A','no_hatch_B','wrong_chamfer','missing_cut_mark','wrong_cut_dir','wrong_depth_tol','wrong_fit','swap_ra','wrong_tt','old_tt','old_chamfer_offset','old_counter_offset'):
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,s,gs)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact PDF repeat'
    report={'status':'pass','geometry':geom,'pdf':out,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
