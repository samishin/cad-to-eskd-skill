from geometry import *
from drawing import render,F,T,A,B,C,D,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='c94b02c15dce7a1ebbb0e4f6bbb85acd3055db6c3c88125e9623a5ffdfdb4288'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,105,-5,60,-23,2),1e-6),'bounds'
    v=100*(120+4*math.pi)+2*(45*16+20*9+35*16)+45*(6*math.pi+16)+40*(4*math.pi+24)
    assert abs(s.Volume()-v)<1e-6,'analytic volume'
    cy=[]
    for f in s.Faces():
        if f.geomType()=='PLANE':continue
        assert f.geomType()=='CYLINDER','unexpected sheet face'
        c=f._geomAdaptor().Cylinder();n=c.Axis().Direction();loc=c.Location();b=f.BoundingBox();cy.append((c.Radius(),(n.X(),n.Y(),n.Z()),(loc.X(),loc.Y(),loc.Z()),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),f.Area()))
    assert len(cy)==6
    want=[(0,5,(0,0,-3),(0,100,-5,0,-3,2),100,90),(0,3,(0,0,-3),(0,100,-3,0,-3,0),100,90),(0,4,(0,-1,-19),(0,45,-5,3,-23,-19),45,180),(0,2,(0,-1,-19),(0,45,-3,1,-21,-19),45,180),(1,5,(100,10,-3),(100,105,10,50,-3,2),40,90),(1,3,(100,10,-3),(100,103,10,50,-3,0),40,90)]
    for axis,r,loc,bb,L,sweep in want:
        found=[f for f in cy if abs(f[0]-r)<1e-6 and abs(f[1][axis])>.99999999 and all(abs(f[2][k]-loc[k])<1e-6 for k in range(3) if k!=axis) and eq(f[3],bb,1e-6) and abs(math.degrees(f[4]/(r*L))-sweep)<1e-6]
        assert len(found)==1,'physical cylindrical bend radius/axis/extent/sweep'
    probes=0
    for x in (4,20,44.9,45.1,55,64.9,65.1,80,96):
        for th in (100,120,145,170):
            for r,inside in ((2.95,False),(3.05,True),(4.95,True),(5.05,False)):
                y,z=radial((0,-3),r,th);assert s.isInside(V(x,y,z),1e-7)==inside,'constant thickness normal front bend';probes+=1
        for y in (5,20,40,59.9):
            for z,inside in ((-.05,False),(.05,True),(1.95,True),(2.05,False)):
                assert s.isInside(V(x,y,z),1e-7)==inside,'constant base thickness';probes+=1
    for x in (4,20,44.9):
        for th in (195,225,270,315,345):
            for r,inside in ((1.95,False),(2.05,True),(3.95,True),(4.05,False)):
                y,z=radial((-1,-19),r,th);assert s.isInside(V(x,y,z),1e-7)==inside,'constant hem bend thickness';probes+=1
        for z in (-18.9,-16,-12,-11.1):
            for y,inside in ((-4.9,True),(-3.1,True),(-2.9,False),(0,False),(.9,False),(1.1,True),(2.9,True),(3.1,False)):
                assert s.isInside(V(x,y,z),1e-7)==inside,'true open air gap and return thickness';probes+=1
        assert not s.isInside(V(x,2,-10.9),1e-7),'true return end'
    for x,z0 in ((44.9,-19),(45.1,-12),(55,-12),(64.9,-12),(65.1,-19),(80,-19)):
        assert s.isInside(V(x,-4,z0+.05),1e-7) and (not s.isInside(V(x,-4,z0-.05),1e-7) if x>45 else True),'physical relieved/ordinary wall station'
        if x>45:assert not s.isInside(V(x,2,-16),1e-7),'hem absent outside addressed interval'
    for y in (10.1,20,30,49.9):
        for th in (10,30,55,80):
            for r,inside in ((2.95,False),(3.05,True),(4.95,True),(5.05,False)):
                x,z=radial((100,-3),r,th);assert s.isInside(V(x,y,z),1e-7)==inside,'side flange constant bend thickness';probes+=1
        assert s.isInside(V(104,y,-14.9),1e-7) and not s.isInside(V(104,y,-15.1),1e-7),'side flange end'
    for y in (9.9,50.1):assert not s.isInside(V(104,y,-10),1e-7),'side flange independent station'
    g=views(s);assert all(len(closed_loops(a['section']))==1 for a in g[2:])
    for fn,data,w in [('A',g[2],[(-5,-19),(-3,-19),(3,-11),(1,-11)]),('B',g[3],[(-5,-12),(-3,-12)]),('C',g[4],[(-5,-19),(-3,-19)]),('D',g[5],[(105,-15),(103,-15)])]:
        pts=[p for l in data['section'] for p in l];assert all(any(eq(a,b,1e-5) for b in pts) for a in w),'actual station section vertex'
    return s,g,{'one_valid_solid':True,'analytic_volume_mm3':v,'actual_volume_mm3':s.Volume(),'actual_faces':len(s.Faces()),'actual_cylindrical_bends':6,'normal_thickness_witnesses':probes,'hem_air_gap_mm':4,'hem_interval_mm':[0,45],'relief_interval_mm':[45,65],'side_flange_interval_mm':[10,50],'section_loops':[1,1,1,1]}
def material(k,x,z):
    if k==3:
        return (0<x<100 and 0<z<2) or (x>=100 and z>=-3 and 3<math.hypot(x-100,z+3)<5) or (103<x<105 and -15<z<-3)
    wall=(16,9,16)[k];lo=-3-wall
    return (0<x<60 and 0<z<2) or (x<0 and z>=-3 and 3<math.hypot(x,z+3)<5) or (-5<x<-3 and lo<z<-3) or (k==0 and ((z<=-19 and 2<math.hypot(x+1,z+19)<4) or (1<x<3 and -19<z<-11)))
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
        lines=[];tris=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
            if dr['type']=='f' and pts:tris.append(pts)
        bins={}
        for i,(a,b,w) in enumerate(lines):
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w,i))
        def exact(a,b,w):
            k,l=round(a[0]*10),round(a[1]*10)
            return [i for di in (-1,0,1) for dj in (-1,0,1) for x,y,v,i in bins.get((k+di,l+dj),[]) if abs(v-w)<.008 and eq(a,x) and eq(b,y)]
        def arrow(t,d):
            n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
            assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow',t,d)
        tr=p.get_texttrace();font=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
        def txt(t,x,y,tol=.08):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq(((r['bbox'][0]+r['bbox'][2])/2/U,r['chars'][0][2][1]/U),(x,y),tol)]
            assert len(q)==1,('addressed text',t,x,y);return q[0]
        def txtv(t,x,y):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq((r['chars'][0][2][0]/U,(r['bbox'][1]+r['bbox'][3])/2/U),(x,y),.13)]
            assert len(q)==1,('vertical text',t,x,y);return q[0]
        def hcheck(r):
            for c in r['chars']:
                if chr(c[0]).isdigit():
                    gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*r['size']/U/font['head'].unitsPerEm-3.5)<.12,'actual dimensional glyph height'
        count=[]
        for fn,view in zip((F,T,A,B,C,D),gs):
            k=0;used=set()
            for l in view.get('section',view.get('sharp',[])+view.get('silhouette',[])):
                for a,b in zip(l,l[1:]):
                    if math.dist(a,b)<1e-8:continue
                    ids=exact(fn(a),fn(b),.6);assert ids,('native CAD contour',fn.__name__,a,b);used.update(ids);k+=1
            if fn in (A,B,C,D):
                box={A:(428,757,133,262),B:(443,577,324,356),C:(638,772,324,370),D:(98,312,474,512)}[fn]
                loc={i for i,(a,b,w) in enumerate(lines) if abs(w-.6)<.008 and all(box[0]<x<box[1] and box[2]<y<box[3] for x,y in (a,b))}
                assert used==loc,'removed section no projected background'
            count.append(k)
        def mark(c,t,d,lab):
            assert exact(add(c,t,-3),add(c,t,3),.8) and exact(add(c,d,-10),c,.22),'cut stroke and arrow line'
            arrow(c,d);x,y=add(c,d,-19);txt(lab,x,y+3)
        for x,lab in ((140,'А'),(210,'Б'),(260,'В')):
            for y in (184,340):mark((x,y),(0,1),(-1,0),lab)
        for x in (88,322):mark((x,258),(1,0),(0,-1),'Г')
        for t,x,y in [('А-А (5:1)',600,95),('Б-Б',515,290),('В-В',710,290),('Г-Г',200,425)]:txt(t,x,y)
        for a,b,y,ya,yb,t in [(100,190,170,156,156,'45±0,1'),(190,230,170,134,134,'20±0,1'),(455,755,119,135,135,'60±0,1'),(100,300,462,476,476,'100±0,1')]:
            assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));hcheck(txt(t,(a+b)/2,y-1.6))
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(350,198,218,300,310,'10±0,1'),(350,218,298,310,310,'40±0,1'),(408,160,240,430,430,'16±0,1'),(486,200,240,470,470,'8±0,1'),(425,336,354,445,445,'9±0,1'),(620,336,368,640,640,'16±0,1'),(330,486,510,310,310,'12±0,1')]:
            assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));hcheck(txtv(t,x-1.8,(a+b)/2))
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        assert exact((440,218),(460,218),.22);arrow((440,218),(-1,0));arrow((460,218),(1,0));hcheck(txt('4*',450,216.4))
        for tip,el,end,t in [(A(radial((0,-3),3,135)),(392,125),(354,125),'R3±0,1'),(A(radial((-1,-19),2,270)),(500,266),(540,266),'R2±0,1'),(D(radial((100,-3),3,45)),(352,447),(392,447),'R3±0,1')]:
            assert exact(tip,el,.22) and exact(el,end,.22),'physical radius leader';arrow(tip,sub(tip,el));hcheck(txt(t,(el[0]+end[0])/2,el[1]-1.5))
        for a,b in [((755,135),(777,135)),((755,145),(777,145)),((775,126),(775,154)),((775,154),(812,154))]:assert exact(a,b,.22)
        arrow((775,135),(0,1));arrow((775,145),(0,-1));hcheck(txt('2±0,1',793.5,152.5))
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Загибы основания к стенкам —','    90°±0,5°; возврат А-А — 180°±0,5°.','2. Возврат открыт, 4* — зазор.','    * Размер для справок.','3. Размеры сформированной детали.','    Развертка и технология не заданы.','4. Материал не задан.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(459+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        hatch=[]
        for k,fn,sc,lim,low in [(0,A,5,60,-23),(1,B,2,60,-12),(2,C,2,60,-19),(3,D,2,105,-15)]:
            hit=[0,0];cnt=[0,0]
            for x in np.arange(-5 if k<3 else 0,lim,.85):
                for z in np.arange(low,2,.8):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/sc
                    i=int(material(k,x,z))
                    if any(int(material(k,x+dx,z+dz))!=i for dx,dz in ((.3,0),(-.3,0),(0,.3),(0,-.3))):continue
                    if z<low+.3 or z>1.7:continue
                    cnt[i]+=1;hit[i]+=black((X,Y))
            ratios=[hit[i]/cnt[i] for i in range(2)];assert ratios[1]>.95 and ratios[0]<.16,('actual hatch',fn.__name__,cnt,ratios);hatch.append((cnt,ratios))
        for q in [F((20,-23)),F((55,-12)),F((80,-19)),T((105,30)),A(radial((-1,-19),2,270)),B((-4,-12)),C((-4,-19)),D((104,-15))]:assert black(q),'visible physical contour raster'
    out={'native_contour_segments':count,'hatch':hatch,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0276.step';p=ROOT/'SPURV-0276.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('thickness','radius1','gap','closed_hem','width','hem_interval','relief_interval','relief_depth','return_length','no_side','side_shift','side_height'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','swap_sections','wrong_gap','wrong_note'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_hem',(138,154,142,158)),('masked_TT',(653,452,720,460))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
