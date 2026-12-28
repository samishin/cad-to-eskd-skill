from geometry import *
from drawing import render,F,P,L,Vv,U
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io,itertools
from fontTools.ttLib import TTFont
REQHASH='f2c9b4e120f8e56b32b9f7efe163979565339516471cdc8e18759fa6b21ca42b'
def eq(a,b,t=.04):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def norm(x):return math.sqrt(sum(v*v for v in x))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def unit(a):return tuple(v/norm(a) for v in a)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'requirements authority and release block'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==7,'one solid seven planes'
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,50,0,40,0,70),1e-6),'bounds'
    # Independent analytical plane equations, areas, and actual normal orientations.
    Q=math.sqrt
    wants=[((0,0,-1),0,2000),((0,-1,0),0,2850),((0,1,0),40,1650),((-1,0,0),0,1200),((1,0,0),50,1600),((1/Q(2),0,1/Q(2)),90/Q(2),800*Q(2)),((-1/Q(3),1/Q(3),1/Q(3)),50/Q(3),1200*Q(3))]
    actual=[]
    for f in s.Faces():
        assert f.geomType()=='PLANE','nonplanar unexpected'
        n=f.normalAt().toTuple();c=f.Center().toTuple()
        actual.append((n,dot(n,c),f.Area()))
    for n,h,a in wants:assert sum(eq(n,u,1e-7) and abs(h-v)<1e-7 and abs(a-w)<1e-6 for u,v,w in actual)==1,('physical plane identity',n,h,a)
    assert abs(dot(actual[-1][0],actual[-2][0]))<1e-8 or any(abs(dot(n,m))<1e-8 and n[2]>.5 and m[2]>.5 for n,_,_ in actual for m,_,_ in actual),'true face perpendicularity'
    vol=92666+2/3;assert abs(s.Volume()-vol)<1e-6,'volume'
    edges=[[v.toTuple() for v in e.Vertices()] for e in s.Edges()]
    assert any(all(any(eq(q,v,1e-6) for v in edge) for q in ((20,0,70),(40,40,50))) for edge in edges),'3D roof ridge endpoints'
    for x,y in itertools.product((.5,12.5,24,35.5,49.5),(.5,20,39.5)):
        z=min(90-x,50+x-y)
        assert s.isInside(V(x,y,z-.1),1e-7) and not s.isInside(V(x,y,z+.1),1e-7),'roof support witnesses'
        assert s.isInside(V(x,y,.1),1e-7) and not s.isInside(V(x,y,-.1),1e-7),'bottom true whole plane'
    g=views(s);cut=g[-1];loops=closed_loops(cut['section']);assert len(loops)==1
    pts=[q for loop in loops for q in loop]
    for q in ((-30/Q(2),0),(30/Q(2),0),(30/Q(2),20),(-50/(3*Q(2)),200/3),(-30/Q(2),60)):
        assert any(eq(q,g,1e-6) for g in pts),('actual oblique section corner',q)
    return s,g,{'planes':7,'volume_mm3':s.Volume(),'orthogonal_face_dot':dot(wants[-1][0],wants[-2][0]),'ridge_length_mm':20*Q(6),'surface_probe_pairs':30,'actual_cut_loop_vertices':5,'nominal_datum_not_modelled_as_groove':True}
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0];verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
        lines=[];tris=[];rects=[];cubs=[];polys=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
                elif it[0]=='re':
                    r=tuple(v/U for v in it[1]);rects.append((r,w));a,b,c,e=r
                    q=[(a,b),(c,b),(c,e),(a,e)]
                    for u,v in zip(q,q[1:]+q[:1]):lines.append((u,v,w))
                elif it[0]=='c':cubs.append(([tuple(v/U for v in q) for q in it[1:]],w))
            if pts:
                unique=[]
                for q in pts:
                    if not any(eq(q,y,.005) for y in unique):unique.append(q)
                if dr['type']=='f' and len(unique)==3 and dr.get('fill')==(0.,0.,0.):tris.append(unique)
                if dr['type']=='s' and len(unique)==4:polys.append(unique)
        def exact(a,b,w):
            return any(abs(w-v)<.008 and (eq(a,x)&eq(b,y) or eq(a,y)&eq(b,x)) for x,y,v in lines)
        def arrow(t,d):
            n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
            assert any(all(any(eq(q,v,.045) for v in tri) for q in want) for tri in tris),('arrow address/direction',t,d)
        def rect(r,w):
            return any(eq(r,b,.04) and abs(w-v)<.008 for b,v in rects)
        tr=p.get_texttrace()
        def txt(t,at):
            q=[x for x in tr if ''.join(chr(c[0]) for c in x['chars'])==t and eq(((x['bbox'][0]+x['bbox'][2])/2/U,(x['bbox'][1]+x['bbox'][3])/2/U),at,.16)]
            assert len(q)==1,('text/address',t,at);return q[0]
        def height(t):
            f=TTFont(io.BytesIO(d.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=f.getGlyphOrder()
            return [(f['glyf'][order[c[1]]].yMax-f['glyf'][order[c[1]]].yMin)*t['size']/U/f['head'].unitsPerEm for c in t['chars'] if chr(c[0]).isalpha() or chr(c[0]).isdigit()]
        def hcheck(t,h):assert all(abs(z-h)<.12 for z in height(t)),('physical glyph height',h,height(t))
        counts=[]
        f,top,l,b,v=gs
        for fn,view in ((F,f),(P,top),(L,l),(Vv,v['full'])):
            c=0
            for line in view['sharp']+view['silhouette']:
                for a,b in zip(line,line[1:]):
                    assert exact(fn(a),fn(b),.6),('STEP actual contour',fn.__name__,a,b);c+=1
            counts.append(c)
        dims=[((90,245),(190,245),'50±0,1',(140,242.5)),((64,260),(64,340),'40±0,1',(61.3,300)),((235,110),(235,190),'40±0,1',(232.3,150)),((365,90),(365,190),'50±0,1',(362.3,140)),((258,170),(258,190),'10±0,1',(255.3,180)),((90,232),(114,232),'12',(102,228.9)),((114,232),(162,232),'24',(138,228.9))]
        for a,b,t,c in dims:
            assert exact(a,b,.22),'dimension line';arrow(a,sub(a,b));arrow(b,sub(b,a));hcheck(txt(t,c),3.5)
        for t,x in (('12',102),('24',138)):
            tx=txt(t,(x,228.9));x0,y0,x1,y1=[v/U for v in tx['bbox']]
            assert any(abs((r[0]+r[2])/2-x)<.05 and abs(r[1]-225.4)<.05 and abs(r[3]-230.8)<.05 and abs(w-.2)<.01 for r,w in rects),'TED frame missing'
        # Restricted datum line §6.7 Fig26a: phase, position, exact width and boundaries.
        for a,b in [(114,125),(128,129),(132,143),(146,147),(150,162)]:assert exact((a,193),(b,193),.4),'restricted datum stroke'
        for a,b in [((114,193),(114,234)),((162,193),(162,234)),((90,190),(90,234))]:assert exact(a,b,.22),'restricted datum TED end extension'
        assert exact((90,190),(190,190),.6),'underlying genuine bottom contour'
        def datum(bc,tangent,n,label):
            h=3.5;half=h/math.sqrt(3);a,b,ap=add(bc,tangent,-half),add(bc,tangent,half),add(bc,n,h)
            assert any(all(any(eq(q,v,.045) for v in tri) for q in (a,b,ap)) for tri in tris),'datum actual equilateral base, apex and height'
            end=(ap[0],ap[1]+(6 if n[1]>0 else -6));top=end[1] if n[1]>0 else end[1]-7
            assert exact(ap,end,.22),'datum stem apex frame address'
            assert rect((ap[0]-3.5,top,ap[0]+3.5,top+7),.24),'datum frame 2h square'
            hcheck(txt(label,(ap[0],top+4.4)),3.5)
        datum((119,193),(1,0),(0,1),'А')
        m=1/math.sqrt(2);datum((176,96),(m,m),(m,-m),'Б')
        assert exact((130,50),(190,110),.6),'datum Б actual surface contour'
        for bc,tangent,n in [((119,193),(1,0),(0,1)),((176,96),(m,m),(m,-m))]:
            c=fitz.Rect(*[v*U for v in (bc[0]-5,bc[1]-5,bc[0]+5,bc[1]+5)])
            px=p.get_pixmap(matrix=fitz.Matrix(6,6),clip=c,colorspace=fitz.csGRAY,alpha=False)
            for k in (-.5,.5):
                q=add(add(bc,n,1.3),tangent,k);ix=round(q[0]*U*6)-px.x;iy=round(q[1]*U*6)-px.y
                assert px.samples_mv[iy*px.stride+ix]<80,'actual datum interior ink'
        # Actual angularity and perpendicularity attachment normal to the declared planes.
        for tip,n,x,y,k,base in [(F((32,58)),(m,-m),176,53,'ang','А'),(Vv((0,50)),(math.sqrt(2/3),-1/math.sqrt(3)),494,72,'perp','Б')]:
            el=add(tip,n,24);assert exact(tip,el,.22) and exact(el,(x,y+3.5),.22),'GD&T actual addressed normal leader'
            arrow(tip,tuple(-v for v in n));assert rect((x,y,x+29,y+7),.24),'FCF height 2h'
            assert exact((x+7,y),(x+7,y+7),.24) and exact((x+22,y),(x+22,y+7),.24),'FCF cells'
            assert exact((x+.7,y+5.25),(x+6.3,y+5.25),.25),'symbol base width 1.6h'
            if k=='ang':assert exact((x+.7,y+5.25),(x+.7+3.5/math.tan(math.pi/6),y+1.75),.25),'symbol actual 30 degree'
            else:assert exact((x+3.5,y+1.75),(x+3.5,y+5.25),.25),'perpendicularity symbol height h'
            hcheck(txt('0,05',(x+14.5,y+4.35)),3.5);hcheck(txt(base,(x+25.5,y+4.35)),3.5)
        c=(190,110);pol=lambda r,a:(190+r*math.cos(math.radians(a)),110-r*math.sin(math.radians(a)))
        assert exact(c,pol(36,-45),.22) and exact(c,(237,110),.22),'true angle extension rays'
        arcs=[q for q,w in cubs if abs(w-.22)<.008 and all(abs(math.dist(v,c)-29)<.05 for v in (q[0],q[-1]))]
        assert arcs and eq(arcs[0][0],pol(29,-45)) and eq(arcs[-1][-1],pol(29,0)),'actual angle arc'
        for th,sgn in ((-45,-1),(0,1)):
            a=math.radians(th);arrow(pol(29,th),(-sgn*math.sin(a),-sgn*math.cos(a)))
        tx=txt('45°',(211.8,119.03));hcheck(tx,3.5)
        assert eq(tx['dir'],(math.cos(math.radians(67.5)),-math.sin(math.radians(67.5))),.002),'angle glyph direction'
        rt=pol(24.5,-22.5);axis=tx['dir'];up=(axis[1],-axis[0]);cands=[]
        for pp in polys:
            loc=[(dot(sub(q,rt),axis),dot(sub(q,rt),up)) for q in pp]
            if abs(min(q[1] for q in loc)+1)<.05 and abs(max(q[1] for q in loc)-4.4)<.05 and 5<max(q[0] for q in loc)-min(q[0] for q in loc)<12:
                assert all(math.dist(q,c)<28.8 for q in pp),'angle TED frame touches dimension arc'
                cands.append(loc)
        assert len(cands)==1,'rotated angle theoretical frame'
        # Section trace at the actual top-view intersection of the oblique plane.
        t=(m,m);n=(-m,m)
        for center in (add((90,280),t,-5),add((150,340),t,5)):
            assert exact(add(center,t,-3),add(center,t,3),.8),'oblique section trace';arrow(center,n)
        txt('В-В',(470,34.2))
        for tip,el,val in [(F((26,64)),(156,25),'Ra 1,6'),(Vv((10,50-10*math.sqrt(2))),(511,102),'Ra 1,6'),(F((46,0)),(218,222),'Ra 3,2')]:
            assert exact(tip,el,.22),'addressed Ra';arrow(tip,sub(tip,el))
            x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22) and exact((x+4.5,y-7.8),(x+24,y-7.8),.22),'Ra symbol'
            assert sum(''.join(chr(c[0]) for c in q['chars'])==val and eq(tuple(k/U for k in q['chars'][0][2]),(x+5,y-2.7),.06) for q in tr)==1,'Ra text address'
        for base,k in (((520,25),1.5),((574,23),1)):
            x,y=base;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k)
            assert exact(a,base,.22*k) and exact(base,b,.22*k),'physical general Ra scale'
            if k==1.5:assert exact(b,(x+24*k,y-7.8*k),.22*k),'general Ra shelf'
        for t0 in ('Ra 6,3','(',')','    по всей ширине детали.','4. Учебная геометрия. Не для производства.'):
            assert sum(''.join(chr(c[0]) for c in q['chars'])==t0 for q in tr)==1,('TT/general roughness',t0)
        notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм, углов ±1°.', '2. База А: участок нижней плоскости','    по всей ширине детали.','3. Материал и технология не заданы.','4. Учебная геометрия. Не для производства.']
        for j,t0 in enumerate(notes):
            q=[x for x in tr if ''.join(chr(c[0]) for c in x['chars'])==t0];assert len(q)==1,'TT content'
            r=tuple(v/U for v in q[0]['bbox']);assert r[0]>=404 and r[2]<=589 and r[3]<360 and abs(q[0]['chars'][0][2][1]/U-(304+8*j))<.08,'TT above stamp'
        # actual hatch, not only PDF clip geometry or generated array.
        clip=fitz.Rect(*[v*U for v in (423,43,517,193)]);pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        def black(x,y):
            ix,iy=round(x*U*5)-pix.x,round(y*U*5)-pix.y
            return min(pix.samples_mv[(iy+j)*pix.stride+ix+i] for i in (-1,0,1) for j in (-1,0,1))<160
        counts2=[0,0];hits=[0,0]
        for u in np.arange(-20,21,1.3):
            for z in np.arange(2,69,2.1):
                x,y=Vv((u,z));y=round((x+y)/4)*4-x;z=(190-y)/2
                top=min(75+u/math.sqrt(2),50-u*math.sqrt(2)) # actual z=min(90-(15-u/√2),50+x-y)
                if abs(z-top)<1.6 or z<1 or z>68:continue
                # Ignore behind-section outline at left roof from u=-21 to-11.8; sampled clear zones.
                j=int(z<top);counts2[j]+=1;hits[j]+=int(black(x,y))
        fractions=[hits[j]/counts2[j] for j in (0,1)]
        assert fractions[1]>.95 and fractions[0]<.10,('actual hatch material/void',counts2,fractions)
    res={'HLR_segments':counts,'addressed_dimensions':7,'actual_oblique_cut':True,'datum_h_mm':3.5,'datum_apex_deg':60,'datum_frames_mm':7,'GD_T_frame_height_mm':7,'TED_values':[12,24,45],'hatch_samples':counts2,'hatch_black_ratios':fractions,'manufacturing_release_allowed':False}
    if glyph:
        res['glyph_ink_audit']=review(path);assert res['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return res
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:250])
    raise AssertionError('accepted defective '+label)
def main():
    s=ROOT/'SPURV-0243.step';p=ROOT/'SPURV-0243.pdf';shape,gs,geo=check_model(s);e=check_pdf(p,shape,gs,True);neg=[]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('length','width','F1_shift','F2_shift','F2_tilt','mirror','false_datum_geometry'):
            q=t/(lab+'.step');make_model(q,lab)
            if lab=='mirror':assert abs(cq.importers.importStep(str(q)).val().Volume()-shape.Volume())<1e-6
            neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','missing_cut_mark','reverse_cut','wrong_length','missing_limited_dash','thin_dash','bad_A_tip','bad_A_gap','wrong_A','small_datum','wrong_ted','unboxed_TED','wrong_angle','angle_unboxed','bad_B_tip','swap_gdt','bad_arrow','wrong_ra','wrong_extent'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,gs),lab))
        for lab,rec in [('datum_A_masked',(117.9,194.1,120.1,194.8)),('datum_B_masked',(176.0,94.0,177.8,95.7))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,gs),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
