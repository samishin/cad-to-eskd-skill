"""Verification of this educational geometry family, including independent BRep tests."""
import json,math,re,tempfile,hashlib,copy
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,make_model,nrm,tan,v,section
from drawing import render,mainproj,viewAproj,auxproj,Aproj,Bproj,axviews,sections,CA,CB,PX,PYM,PYA,PYB,U,mass_contract
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
import sys
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from pdf_unilateral_deviation import check_unilateral

def close(a,b,tol=3e-5): return abs(a-b)<tol
def eqset(a,b,tol=3e-5):
    aa,bb=sorted(a),sorted(b)
    return len(aa)==len(bb) and all(close(x,y,tol) for x,y in zip(aa,bb))
def pt(p):return (p.x,p.y,p.z)
def dot(a,b):return sum(u*v for u,v in zip(a,b))
def local(p,a):
    return (p.x,dot(pt(p),nrm(a)),dot(pt(p),tan(a)))
def row_for(d):
    # Only the two researched intervals. Refuse all other inputs.
    if 22<d<=30:return (8,7,4,.16,.25)
    if 30<d<=38:return (10,8,5,.25,.4)
    raise ValueError('unsupported nominal diameter; new standard row required')
def validate_passport(r):
    assert hashlib.sha256((ROOT/'requirements.json').read_bytes()).hexdigest()=='2b00808020b46b121a38c97ab8ec3afede204fbf8a3b2d93cd11bcd60c7d43bf','built-in profile passport has changed'
    assert r['manufacturing_release_allowed'] is False
    assert r['normal_connection'] is True,'fit from independent design requirement'
    s,k=r['steps'],r['keyways']
    assert len(s)==len(k)==2
    for st,sl in zip(s,k):
        width,h,depth,rmin,rmax=row_for(st['diameter'])
        assert sl['width']==width and sl['depth']==depth,'GOST row from design nominal'
        assert sl['width_fit']=='N9' and sl['width_dev']==[0,-.036],'normal shaft fit'
        assert sl['depth_mode'] in ('t1','d-t1')
        assert sl['depth_dev']==([.2,0] if sl['depth_mode']=='t1' else [0,-.2]),'depth sign'
        assert sl['length_fit']=='H15' and 18<sl['length']<=30 and sl['length_dev']==[.84,0],'length field'
        rlo=sl['radius']+sl['root_radius_dev'][1];rhi=sl['radius']+sl['root_radius_dev'][0]
        assert rmin<=rlo<=rhi<=rmax,'radius limit'
        assert sl['depth']<st['diameter']/2 and st['x0']<sl['start']<sl['start']+sl['length']<st['x1']
        assert 'Ra_floor' in sl and 'Ra_flanks' in sl
    # Drawing is a fixed revision-bound one-sheet profile, not a generic parameterized layout.
    assert r==R,'profile is not revision-identical; route to manual review'
    return True

def check_model(path):
    validate_passport(R)
    solid=cq.importers.importStep(str(path)).val()
    assert solid.isValid() and len(solid.Solids())==1,'one valid solid'
    box=solid.BoundingBox()
    assert close(box.xmin,0) and close(box.xmax,90),'axial size'
    seats=[];chamfers=[]
    for f in solid.Faces():
        q=f._geomAdaptor()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();b=f.BoundingBox()
            if abs(d.X())>.99999 and c.Radius()>12:
                p=c.Axis().Location();seats.append((c.Radius(),b.xmin,b.xmax,p.Y(),p.Z()))
        elif f.geomType()=='CONE':
            c=q.Cone();d=c.Axis().Direction();b=f.BoundingBox()
            assert abs(d.X())>.999999,'chamfer axis'
            chamfers.append((b.xmin,b.xmax,math.degrees(abs(c.SemiAngle()))))
    assert len(seats)==2
    for vals,tgt in zip(sorted(seats),[(15,1,45,0,0),(16,45.4,89,0,0)]):
        assert all(close(i,j) for i,j in zip(vals,tgt)),'diameter or shoulder mismatch'
    assert len(chamfers)==3
    for vals,tgt in zip(sorted(chamfers),[(0,1,45),(45,45.4,45),(89,90,45)]):
        assert all(close(i,j) for i,j in zip(vals,tgt)),'chamfer geometry'
    records=[]
    for st,k in zip(R['steps'],R['keyways']):
        a=k['angle'];n=nrm(a);e=tan(a);floor=st['diameter']/2-k['depth'];r=k['radius'];w=k['width'];start=k['start'];end=start+k['length']
        floors=[];flanks=[];ends=[];torus=[];fil=[]
        for f in solid.Faces():
            c=f.Center();b=f.BoundingBox()
            if not (st['x0']+1e-4<c.x<st['x1']-1e-4):continue
            g=f.geomType();q=f._geomAdaptor()
            if g=='PLANE':
                normal=pt(f.normalAt())
                if dot(normal,n)>.99999:
                    floors.append(f)
                elif abs(dot(normal,e))>.99999:
                    flanks.append(dot(pt(c),e))
            elif g=='CYLINDER':
                cc=q.Cylinder();d=cc.Axis().Direction();loc=cc.Axis().Location()
                if abs(dot((d.X(),d.Y(),d.Z()),n))>.99999:
                    ends.append((cc.Radius(),loc.X()))
                if abs(d.X())>.99999 and cc.Radius()<1:
                    fil.append(cc.Radius())
            elif g=='TORUS':
                tt=q.Torus();torus.append((tt.MajorRadius(),tt.MinorRadius()))
        assert len(floors)==1,'floor direction/address'
        fl=floors[0];c=fl.Center();coords=[local(vv.positionAt(i/48),a) for vv in fl.Edges() for i in range(49)]
        assert close(dot(pt(c),n),floor),'floor coordinate'
        assert close(min(p[0] for p in coords),start+r) and close(max(p[0] for p in coords),end-r),'axial slot address'
        assert close(min(p[2] for p in coords),-w/2+r) and close(max(p[2] for p in coords),w/2-r),'floor width'
        assert eqset(flanks,[-w/2,w/2]),'flank planes'
        assert len(ends)==2
        for vals,tgt in zip(sorted(ends),[(w/2,start+w/2),(w/2,end-w/2)]):
            assert all(close(i,j) for i,j in zip(vals,tgt)),'capsule ends and width'
        assert eqset(fil,[r,r]),'two straight root fillets'
        assert len(torus)==2 and all(close(x,w/2-r) and close(y,r) for x,y in torus),'two round-end root fillets'
        # Actual transverse section with analytic circle/cylindrical intersections.
        ed=section(solid,(k['section_x'],0,0),(1,0,0));root=[];out=[];horizontal=[];vertical=[]
        for edg in ed:
            if edg.geomType()=='CIRCLE':
                cc=edg._geomAdaptor().Circle()
                if cc.Radius()<1:root.append(cc.Radius())
                else:out.append(cc.Radius())
            elif edg.geomType()=='LINE':
                p,q=[local(zz,a) for zz in (edg.startPoint(),edg.endPoint())]
                if close(p[1],q[1]):horizontal.append((p,q))
                else:vertical.append((p,q))
        assert eqset(root,[r,r]) and len(out)>=1 and all(close(q,st['diameter']/2) for q in out),'section circles'
        assert len(horizontal)==1 and len(vertical)==2
        p,q=horizontal[0];assert close(p[1],floor) and close(q[1],floor) and eqset([p[2],q[2]],[-w/2+r,w/2-r]),'flat floor witness'
        tops=[]
        for p,q in vertical:
            assert close(p[2],q[2]) and close(abs(p[2]),w/2)
            assert close(min(p[1],q[1]),floor+r)
            tops.append(max(p[1],q[1]))
        chord=math.sqrt((st['diameter']/2)**2-(w/2)**2)
        assert eqset(tops,[chord,chord]),'surface/chord separate'
        # Material probes at source-dependent radial addresses.
        at=k['section_x']
        assert [bool(solid.isInside(v(at,u,0,a),1e-7)) for u in (floor-.05,floor+.05,st['diameter']/2-.1)]==[True,False,False]
        assert solid.isInside(v(at,floor+.1,w/2+.1,a),1e-7)
        records.append(dict(id=k['id'],angle_deg=math.degrees(math.atan2(c.z,c.y)),floor_mm=round(floor,6),
                            depth_t1_mm=k['depth'],opposite_to_floor_mm=st['diameter']-k['depth'],chord_to_floor_mm=round(chord-floor,6),
                            width=w,radius=r,interval=[start,end],section_edges=len(ed)))
    return solid,records

def samples(edges,fn):
    out=[]
    for e in edges:
        n=max(3,math.ceil(e.Length()/.65))
        for i in range(n):
            v=e.positionAt((i+.37)/n);out.append(fn(pt(v)))
    return out

def dist(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def axis_symbol_at(page,x,y,bottom):
    # Derived axis sign §6.6 fig25a: base aligned with diameter-line continuation.
    h=3.5;half=h*math.tan(math.pi/6)
    exp=[(x-half,y),(x+half,y),(x,y-h)]
    def pt(v):return (v.x/U,v.y/U)
    def close(a,b):return math.dist(a,b)<.06
    triangles=[];stems=[]
    for q in page.get_drawings():
        items=q['items']
        if q.get('fill')==(0.,0.,0.) and len(items)==3 and all(i[0]=='l' for i in items):
            v=[pt(i[1]) for i in items]
            if all(any(close(a,b) for b in v) for a in exp):triangles.append(v)
        if q.get('color')==(0.,0.,0.) and .17<(q.get('width') or 0)/U<.31:
            stems.extend((pt(i[1]),pt(i[2])) for i in items if i[0]=='l')
            for i in items:
                if i[0]=='re':
                    x0,y0,x1,y1=[v/U for v in i[1]];corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
                    stems.extend(zip(corners,corners[1:]+corners[:1]))
    assert len(triangles)==1,'axis symbol triangle base inverted or disconnected'
    def line(a,b):return any((close(a,l) and close(b,r)) or (close(a,r) and close(b,l)) for l,r in stems)
    assert line((x,y),(x,bottom)) and line((x,y-h),(x,y-8)),'axis symbol diameter continuation/stem'
    for xx,yy in ((x,y-.5),(x-.5,y-.5),(x+.5,y-.5),(x,y-2),(x,y-5)):
        q=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (xx-.1,yy-.1,xx+.1,yy+.1)]),colorspace=fitz.csGRAY,alpha=False)
        assert q.samples and min(q.samples)<120,'axis triangle/stem masked'
    for a,b in [((x-3.5,y-15),(x+3.5,y-15)),((x+3.5,y-15),(x+3.5,y-8)),((x+3.5,y-8),(x-3.5,y-8)),((x-3.5,y-8),(x-3.5,y-15))]:
        assert line(a,b),'datum frame size 2h'
    return {'height_mm':h,'apex_angle_deg':60,'frame_height_mm':7,'base_mm':exp[:2],'vertex_mm':exp[2],'diameter_line_mm':[(x,y),(x,bottom)],'scope':'graphic only; functional authority not inferred'}

def app_a_check(page,frames,dim_tokens,axis):
    """Actual PDF geometry and embedded subset glyph IDs, not nominal point sizes."""
    import io
    from fontTools.ttLib import TTFont
    fonts=[f for f in page.get_fonts(full=True) if 'osifont-italic' in f[3]]
    assert len(fonts)==1,'one embedded drawing font'
    b=page.parent.extract_font(fonts[0][0])[-1];assert b,'embedded drawing font'
    font=TTFont(io.BytesIO(b));units=font['head'].unitsPerEm;order=font.getGlyphOrder()
    traces=[(''.join(chr(c[0]) for c in tr['chars']),tr) for tr in page.get_texttrace()]
    def h_of(tr):
        hs=[]
        for c in tr['chars']:
            if not (chr(c[0]).isdigit() or chr(c[0])=='А'):continue
            g=font['glyf'][order[c[1]]];hs.append(g.yMax*tr['size']/units/U)
        assert hs,'no bound numeric/source glyph'
        assert all(abs(h-3.5)<.035 for h in hs),('actual font h',hs)
        return hs
    observed=[]
    for token,count in dim_tokens:
        matches=[tr for text,tr in traces if text==token]
        assert len(matches)==count,('dimension token count',token,len(matches))
        observed.extend(h for tr in matches for h in h_of(tr))
    lines=[((it[1].x/U,it[1].y/U),(it[2].x/U,it[2].y/U)) for dr in page.get_drawings() if .17<(dr.get('width') or 0)/U<.31 for it in dr['items'] if it[0]=='l']
    for dr in page.get_drawings():
        if not .17<(dr.get('width') or 0)/U<.31:continue
        for it in dr['items']:
            if it[0]=='re':
                x0,y0,x1,y1=[v/U for v in it[1]];corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
                lines.extend(zip(corners,corners[1:]+corners[:1]))
    close=lambda a,b:math.dist(a,b)<.06
    def ln(a,b):
        assert any((close(a,l) and close(b,r)) or (close(a,r) and close(b,l)) for l,r in lines),('App.A frame or symbol',a,b)
    def local_font(text,x0,y0,x1,y1):
        m=[tr for t,tr in traces if t==text and x0<tr['chars'][0][2][0]/U<x1 and y0<tr['chars'][0][2][1]/U<y1]
        assert len(m)==1,('addressed FCF or datum text',text,x0,y0)
        return h_of(m[0])
    def raster(a,b):
        for i in (.2,.5,.8):
            x=a[0]+i*(b[0]-a[0]);y=a[1]+i*(b[1]-a[1])
            pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x-.1,y-.1,x+.1,y+.1)]),colorspace=fitz.csGRAY,alpha=False)
            assert pix.samples and min(pix.samples)<120,'App.A selected stroke masked'
    symbols=[]
    for x,y,val,kind in frames:
        for a,b in [((x,y),(x+29,y)),((x+29,y),(x+29,y+7)),((x+29,y+7),(x,y+7)),((x,y+7),(x,y)),((x+7,y),(x+7,y+7)),((x+22,y),(x+22,y+7))]:
            ln(a,b);raster(a,b)
        ss=[((x+.7,y+6.3),(x+6.3,y+.7))] if kind=='runout' else [((x+.7,y+6.3),(x+6.3,y+6.3)),((x+3.5,y+.7),(x+3.5,y+6.3))]
        for a,b in ss:ln(a,b);raster(a,b)
        if kind=='runout':
            tip=(x+6.3,y+.7);witnesses=[]
            for dr in page.get_drawings():
                items=dr['items']
                if dr.get('fill')==(0.,0.,0.) and len(items)==3 and all(it[0]=='l' for it in items):
                    pts=[(it[1].x/U,it[1].y/U) for it in items]
                    if close(pts[0],tip):witnesses.append(pts)
            assert len(witnesses)==1,'radial runout arrow tip'
        ff=local_font(val,x+7,y,x+22,y+7)+local_font('А',x+22,y,x+29,y+7)
        symbols.append({'symbol':kind,'frame_height_mm':7,'symbol_extent_mm':5.6,'font_h_range_mm':[min(ff),max(ff)]})
    xx,yy=axis;ah=local_font('А',xx-3.5,yy-15,xx+3.5,yy-8)
    return {'dimension_numeric_glyphs':len(observed),'dimension_font_h_range_mm':[min(observed),max(observed)],'datum_font_h_mm':ah[0],'symbols':symbols}

def check_pdf(path,solid):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1
        p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Вал с двумя пазами',scale='2:1',material=R['material'],revision=R['revision'],mass_contract=mass_contract(solid))
        from pdf_view_arrows import view_arrow_at
        th=math.radians(67)
        tip=(CB[0]-120*math.sin(th),CB[1]-120*math.cos(th))
        view_arrows=[view_arrow_at(p,(103,49),(0,1)),view_arrow_at(p,tip,(math.sin(th),math.cos(th)))]
        assert R['datum']=='axis of diameter 30 seat','axis authority'
        axis=axis_symbol_at(p,45,52,112)
        app_a=app_a_check(p,[(205,123,'0,04','runout'),(164,117,'0,05','perp')],[('90±0,10',1),('45±0,05',1),('⌀30h6',1),('⌀32h6',1),('28H15',2),('8N9',1),('10N9',1),('67°±0,5°',1)],(45,52))
        cross_checks=[check_cross(p,xy) for xy in [(370,117),(474,267)]]
        assert all(check_raster_cross(p,c['center_mm']) for c in cross_checks)
        rows=[('⌀30h6', (43.2, 93), '(-0,013)', (0, -1), False), ('⌀32h6', (266.2, 93), '(-0,016)', (0, -1), False), ('28H15', (105, 224.4), '(+0,84)', (1, 0), True), ('28H15', (199, 322.4), '(+0,84)', (1, 0), True), ('8N9', (361, 24.4), '(-0,036)', (1, 0), False), ('4', (456.2, 56), '+0,2', (0, -1), True), ('27', (516.7, 185.2), '-0,2', (0.920505, 0.390731), False), ('10N9', (369, 232.8), '(-0,036)', (0.390731, -0.920505), False)]
        deviations=[check_unilateral(p,n,xy,t,d,upper=u) for n,xy,t,d,u in rows]
        norm=re.sub(r'\s+','',p.get_text())
        req=['90±0,10','45±0,05','⌀30h6(-0,013)','⌀32h6(-0,016)','10±0,10','57±0,10','28H15(+0,84)','8N9(-0,036)','10N9(-0,036)','4+0,2','27-0,2','67°±0,5°','R0,2±0,03','R0,3±0,05','1×45°','0,4×45°','Ra0,8','Ra1,6','Ra3,2','Ra6,3','0,04','0,05','А-А(5:1)','Б-Б(5:1)','ГОСТ23360-78','Raбоковыхстенок1,6','Raднаобоихпазов3,2','противчасовойстрелки','Учебноезадание.Недляпроизводства.']
        assert all(t in norm for t in req),[x for x in req if x not in norm]
        assert norm.count('28H15(+0,84)')==2 and norm.count('8N9(-0,036)')==norm.count('10N9(-0,036)')==1
        assert norm.count('1×45°')==2 and '5+0,2' not in norm,'duplicate working depth / chamfer count'
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'technical font'
        def region(x0,y0,x1,y1):
            return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)])))
        assert '8N9' in region(335,18,405,30),'A width region'
        assert '4+0,2' in region(444,38,461,65),'A t1 region'
        assert '10N9' in region(350,190,405,255),'B width region'
        assert '27' in region(490,170,545,199),'B opposite reference region'
        assert 'Ra3,2' in region(349,49,397,65),'A floor roughness'
        assert '28H15' in region(85,213,145,230) and '28H15' in region(181,311,239,328),'slot length addressed to each view'
        seg=[];thin=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            for kind,*pp in dr['items']:
                if kind!='l':continue
                q=tuple((a.x/U,a.y/U) for a in pp)
                if w>=.5:seg.append(q)
                if .17<=w<=.30:thin.append(q)
        # Bind the actual dimension strokes to physical witnesses, independently of label text.
        def line(a,b):
            return any((math.dist(a,x)<.055 and math.dist(b,y)<.055) or (math.dist(a,y)<.055 and math.dist(b,x)<.055) for x,y in thin)
        # Target lies strictly inside the actual annular shoulder, not the shared edge with cylinder.
        assert R['perpendicularity_shoulder_to_A']==.05
        shoulder=[f for f in solid.Faces() if f.geomType()=='PLANE' and abs(f.BoundingBox().xmin-45)<1e-5 and abs(f.BoundingBox().xmax-45)<1e-5]
        assert len(shoulder)==1 and abs(shoulder[0].BoundingBox().ymax-15.6)<1e-5,'physical shoulder'
        tip=(157,112.6)
        assert line((160,120),tip),'perpendicularity arrow address on shoulder interior'
        matches=0
        for dr in p.get_drawings():
            items=dr['items']
            if dr.get('fill')==(0.,0.,0.) and len(items)==3 and all(i[0]=='l' for i in items):
                pts=[(it[1].x/U,it[1].y/U) for it in items]
                if math.dist(pts[0],tip)<.06:matches+=1
        assert matches==1,'perpendicularity arrow missing'
        assert line((458,42),(458,62)),'t1 is tangent-to-floor not chord-to-floor'
        assert line((390,42),(460,42)) and line((380,62),(460,62)),'A dimension extension endpoints'
        th=math.radians(67)
        ref=(CB[0]+5*16*math.sin(th),CB[1]+5*16*math.cos(th))
        floor=(CB[0]-5*11*math.sin(th),CB[1]-5*11*math.cos(th))
        off=(90*math.cos(th),-90*math.sin(th))
        ar=(ref[0]+off[0],ref[1]+off[1]);br=(floor[0]+off[0],floor[1]+off[1])
        assert line(ar,br),'d-t1 dimension line address'
        end=(2*math.cos(th),-2*math.sin(th))
        assert line(ref,(ar[0]+end[0],ar[1]+end[1])) and line(floor,(br[0]+end[0],br[1]+end[1])),'B opposite and floor extension endpoints'
        # Native HLR / section geometry must map onto actual PDF vectors AND rendered visible ink.
        views=axviews(solid);secs=sections(solid)
        allpts=[samples(ee,fn) for ee,fn in zip(views+secs,[mainproj,viewAproj,auxproj,Aproj,Bproj])]
        grid={}
        for a,b in seg:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):
                    grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return [s for k in (-1,0,1) for l in (-1,0,1) for s in grid.get((i+k,j+l),())]
        for pts in allpts:
            assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pts),'native contour omitted or shifted'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=2):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pts in allpts:
            assert sum(ink(*q) for q in pts)/len(pts)>.97,'raster contour occluded'
        # Visibility of the six bound dimension strokes, independently of vector existence.
        strokes=[((458,42),(458,62)),((390,42),(460,42)),((380,62),(460,62)),
                 (ar,br),(ref,(ar[0]+end[0],ar[1]+end[1])),(floor,(br[0]+end[0],br[1]+end[1]))]
        for a,b in strokes:
            pts=[(a[0]+(b[0]-a[0])*i/25,a[1]+(b[1]-a[1])*i/25) for i in range(1,25)]
            assert sum(ink(*q) for q in pts)/len(pts)>.92,'dimension stroke occluded'
        # Empty opening and actual hatch, away from centerlines, dimensions and roughness.
        assert not ink(377,48,1) and not ink(362,48,1),'slot A opening incorrectly hatched'
        return {'source_tokens':len(req),'unilateral_deviations':deviations,'native_HLR_edges':[len(x) for x in views],'native_section_edges':[len(x) for x in secs],
                'projection_samples':[len(x) for x in allpts[:3]],'section_samples':[len(x) for x in allpts[3:]],
                'dimension_strokes_bound':6,'view_arrows_fig14':view_arrows,'axis_symbol_graphic':axis,'app_a':app_a,'mass_kg_calculated':round(solid.Volume()*7.85e-6,9)}
def must_reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:150])
    raise AssertionError('mutation accepted: '+label)

def main():
    step=ROOT/'SPURV-0061.step';pdf=ROOT/'SPURV-0061.pdf'
    solid,records=check_model(step)
    result=check_pdf(pdf,solid);rejected=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('mirrored','axial_shift','depth_shift','wrong_width','wrong_radius','wrong_step'):
            p=tmp/(label+'.step');make_model(p,label)
            bad=cq.importers.importStep(str(p)).val();deltas[label]=bad.Volume()-solid.Volume()
            rejected.append(must_reject(lambda:check_model(p),label))
        for label in ('ref','depthA','depthB','chord','wrongBanchor','sign','swap_width','angle','duplicate','ra','mass','printed_zero','missing_parentheses','wrong_deviation_row','general_unscaled','bracket_oversized','general_wrong_value','old_view_arrow','reverse_view_arrow','short_view_stem','old_axis_triangle','axis_off_dimension','old_shoulder_corner','old_triangle_size','old_fcf_symbol','old_fcf_font','short_fcf_frame','wrong_angle_font'):
            p=tmp/(label+'.pdf');render(step,p,label)
            rejected.append(must_reject(lambda:check_pdf(p,solid),label))
        bad=tmp/'white-mask.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (CB[0]-83,CB[1]-30,CB[0]-55,CB[1]+15)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(bad))
        rejected.append(must_reject(lambda:check_pdf(bad,solid),'masked_section'))
        bad=tmp/'dimension-mask.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[q*U for q in (525,185,550,201)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(bad))
        rejected.append(must_reject(lambda:check_pdf(bad,solid),'masked_dimension'))
        r=copy.deepcopy(R);r['steps'][0]['diameter']=30.001
        rejected.append(must_reject(lambda:validate_passport(r),'nominal_crosses_row'))
        for label,field,testval in [('bad_nominal_row','width',10),('bad_fit','width_fit','Js9'),('bad_depth_sign','depth_dev',[0,-.2]),('bad_length','length_dev',[.2,0]),('bad_root_radius','root_radius_dev',[.2,-.1]),('bad_surface_requirement','Ra_floor',6.3)]:
            r=copy.deepcopy(R);r['keyways'][0][field]=testval
            rejected.append(must_reject(lambda:validate_passport(r),label))
        bad=tmp/'masked_view_arrow.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (102,36,104,41)]),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(str(bad))
        rejected.append(must_reject(lambda:check_pdf(bad,solid),'masked_view_arrow'))
        from pdf_glyph_collision_screen import review
        glyphs=review(pdf);assert glyphs['state']=='NO_SELECTED_INK_OVERLAP',glyphs
        repeat=tmp/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    report={'glyph_screen':glyphs,'exact_pdf_repeat':True,'status':'local educational prototype, no release','manufacturing_release_allowed':False,'verified':result,'geometry':records,'volume_mm3':solid.Volume(),
            'mass_estimate_kg':solid.Volume()*7.85e-6,'mutation_rejections':rejected,'volume_delta_mm3':deltas,
            'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
