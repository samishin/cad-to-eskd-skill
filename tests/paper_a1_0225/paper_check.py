"""Reopened actual CAD and PDF: analytic tangent blends and exact enlarged HLR."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B
from sheet_style import U
from form1_layout import verify_form1
from centerlines import center_segments
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='3df5ee30227b228aada3c29b04d359e4b801ed3da6d9ec8d8c1c421cfe671d50'
def eq(a,b,e=.0003):return len(a)==len(b) and all(abs(x-y)<e for x,y in zip(a,b))
def matches(a,b):
    b=list(b)
    for row in a:
        i=next((i for i,q in enumerate(b) if eq(row,q)),None)
        if i is None:return False
        b.pop(i)
    return not b
def tangent(x,r,f,side):
    # Independent polar derivation, with the blend centre exactly f beyond the neck.
    a=math.asin((4+f)/(r+f));u=(r+f)*math.cos(a)
    c=(x+side*u,30+4+f);p=(x+side*r*math.cos(a),30+r*math.sin(a));q=(c[0],34)
    return {'angle':a,'c':c,'p':p,'q':q,'r':r,'f':f,'x':x,'side':side}
def area_profile(l,r):
    # Integrate the upper boundary analytically; symmetry doubles it.
    def I(R,t):
        t=min(R,max(-R,t));return (t*math.sqrt(max(0,R*R-t*t))+R*R*math.asin(t/R))/2
    lp,lq,lc=l['p'][0],l['q'][0],l['c'][0];rp,rq,rc=r['p'][0],r['q'][0],r['c'][0]
    upper=I(l['r'],lp-l['x'])-I(l['r'],-l['r'])+(4+l['f'])*(lq-lp)-(I(l['f'],0)-I(l['f'],lp-lc))+4*(rq-lq)+(4+r['f'])*(rp-rq)-(I(r['f'],rp-rc)-I(r['f'],0))+I(r['r'],r['r'])-I(r['r'],rp-r['x'])
    return 2*upper
def area_loop(row):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(row,row[1:]+row[:1])))/2
def has_line(rows,a,b):
    return any(len(row)==2 and ((math.dist(a,row[0])<1e-5 and math.dist(b,row[1])<1e-5) or (math.dist(a,row[1])<1e-5 and math.dist(b,row[0])<1e-5)) for row in rows)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,60,0,20)),'envelope'
    pi=math.pi;lo=tangent(24,12,.8,1);up=tangent(24,16,.8,1);ri=tangent(74,8,1.2,-1)
    al,au=area_profile(lo,ri),area_profile(up,ri);pa=[];cy=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':pa.append(rec)
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location()
            assert abs(d.Z())>.999999
            cy.append((c.Radius(),loc.X(),loc.Y(),*rec))
        else:raise AssertionError(kind)
    wallarea=(ri['q'][0]-lo['q'][0])*15+(ri['q'][0]-up['q'][0])*5
    e_p=[(0,0,0,60,0,20,1200),(100,100,0,60,0,20,1200),(0,100,0,0,0,20,2000),(0,100,60,60,0,20,2000),
         (0,100,0,60,0,0,6000-al-18*pi),(0,100,0,60,20,20,6000-au-18*pi),
         (8,up['q'][0],14,46,15,15,au-al),
         (lo['q'][0],ri['q'][0],26,26,0,20,wallarea),(lo['q'][0],ri['q'][0],34,34,0,20,wallarea)]
    e_c=[(3,10,10,7,13,7,13,0,20,2*pi*3*20),(3,90,50,87,93,47,53,0,20,2*pi*3*20)]
    for q,z0,z1 in ((lo,0,15),(up,15,20),(ri,0,20)):
        r=q['r'];f=q['f'];cx=q['x'];sg=q['side'];a=q['angle'];px,py=q['p'];qx,qy=q['q'];bx,by=q['c']
        x0,x1=(cx-r,px) if sg==1 else (px,cx+r)
        e_c.append((r,cx,30,x0,x1,30-r,30+r,z0,z1,r*(2*pi-2*a)*(z1-z0)))
        x0,x1=sorted((px,qx));ar=f*(pi/2-a)*(z1-z0)
        e_c.append((f,bx,by,x0,x1,34,py,z0,z1,ar))
        e_c.append((f,bx,60-by,x0,x1,60-py,26,z0,z1,ar))
    assert matches(pa,e_p),'plane bounds and analytically integrated areas'
    assert matches(cy,e_c),'true cylinder centers, radii, arc areas and independent axial extents'
    expected=6000*20-al*15-au*5-18*pi*20
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    tangent_edges=0
    for q,z0,z1 in ((lo,0,15),(up,15,20),(ri,0,20)):
        r=q['r'];f=q['f'];cx=q['x'];sg=q['side'];a=q['angle'];px,py=q['p'];qx,qy=q['q'];bx,by=q['c']
        assert abs(math.hypot(bx-cx,by-30)-(r+f))<1e-8
        assert abs(by-34-f)<1e-8
        for sign in (-1,1):
            # Real tangent-contact vertical edges: physical BRep, not a drawn join.
            for x,y in ((px,30+sign*(py-30)),(qx,30+sign*(qy-30))):
                assert any(e.geomType()=='LINE' and abs(e.BoundingBox().xmin-x)<.0001 and abs(e.BoundingBox().xmax-x)<.0001 and abs(e.BoundingBox().ymin-y)<.0001 and abs(e.BoundingBox().ymax-y)<.0001 and e.BoundingBox().zmin<=z0+.0001 and e.BoundingBox().zmax>=z1-.0001 for e in s.Edges()),('missing tangent-contact edge',x,y,z0,z1)
                tangent_edges+=1
            # On the concave blend, toward its circle centre is material.
            loang=math.pi+a if sg==1 else 1.5*pi
            hiang=1.5*pi if sg==1 else 2*pi-a
            for t in (.15,.35,.55,.75,.9):
                th=loang+t*(hiang-loang)
                for rr,m in ((f-.03,True),(f+.03,False)):
                    xx=bx+rr*math.cos(th);yy=by+rr*math.sin(th);probe(xx,30+sign*(yy-30),(z0+z1)/2,m)
        for t in (60,90,120,165,195,240,270,300):
            if (sg==1 and math.cos(math.radians(t))>.5) or (sg==-1 and math.cos(math.radians(t))<-.5):continue
            th=math.radians(t)
            for rr,m in ((r-.05,False),(r+.05,True)):probe(cx+rr*math.cos(th),30+rr*math.sin(th),(z0+z1)/2,m)
    for x in (45,55,64):
        for z in (.1,10,14.9,15.1,19.9):
            for y,m in ((25.9,True),(26.1,False),(33.9,False),(34.1,True)):probe(x,y,z,m)
    for th in (75,120,180,240,285):
        t=math.radians(th);x=24+14*math.cos(t);y=30+14*math.sin(t)
        probe(x,y,14.9,True);probe(x,y,15.1,False)
    for x,y in ((10,10),(90,50)):
        for t in range(0,360,45):
            a=math.radians(t)
            for r,m in ((2.95,False),(3.05,True)):probe(x+r*math.cos(a),y+r*math.sin(a),10,m)
    a,b=views(s)[2:];sec=[]
    for name,g,areas in [('A',a,[220,360]),('B',b,[340,340])]:
        vals=sorted(area_loop(row) for row in closed_loops(g['section']))
        assert eq(vals,areas,.0002),('cut loop areas',name,vals);assert g['remaining_solids']==1
        sec.append({'section':name,'independent_parts':len(vals),'areas_mm2':vals,'retained_solids':1})
    for g,lines in ((a,[((ri['q'][0],20),(up['q'][0],20)),((ri['q'][0],0),(lo['q'][0],0))]),(b,[((-26,0),(-26,15)),((-34,15),(-34,20))])):
        for l,r in lines:
            assert has_line(g['full']['sharp'],l,r),'missing true behind-plane feature'
            assert not has_line(g['section'],l,r),'not a cutting-plane edge'
    return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'planes':len(pa),'cylinders':len(cy),'keyhole_areas_mm2':[al,au],'tangent_contact_edges':tangent_edges,'cut_planes':sec,'behind_plane_witnesses':4}

def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def independent_clip(a,b,c,r):
    dx=b[0]-a[0];dy=b[1]-a[1];length=math.hypot(dx,dy)
    if length<1e-9:return None
    ux,uy=dx/length,dy/length
    t=(c[0]-a[0])*ux+(c[1]-a[1])*uy
    d2=(c[0]-a[0]-t*ux)**2+(c[1]-a[1]-t*uy)**2
    if d2>=r*r:return None
    h=math.sqrt(r*r-d2);u=max(0,t-h);v=min(length,t+h)
    if v-u<1e-7:return None
    return ((a[0]+u*ux,a[1]+u*uy),(a[0]+v*ux,a[1]+v*uy))
def grid_for(ss):
    grid={}
    for l,r in ss:
        for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
            for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
    def near(q):
        i,j=math.floor(q[0]/5),math.floor(q[1]/5)
        return any(pointdist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0225',name='Плита контрольная',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
        def txt(r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*(v*U for v in r))))
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.295,.305);bold=lines(.79,.81)
        # The unchanged digital replay gives the actual role-addresses of 97 center strokes. Verify exact presence on the new paper vector, rather than call all 0.30 lines centerlines.
        with fitz.open(str(ROOT/'SPURV-0225.pdf')) as old:
            ax=[tuple((v.x/U,v.y/U) for v in it[1:]) for dr in old[0].get_drawings() if .195<=(dr.get('width') or 0)/U<=.205 and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        center=[(a,b) for a,b in thin if any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ax)]
        assert len(center)==len(ax)==97,'centerline role strokes changed'
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in dr['items'] if it[0]=='l']
                if pts:arrows.append([q for pair in pts for q in pair])
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            pp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('arrow address',t,d)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        def dark(q,r=1.5):
            x,y=q;l,t,rr,bb=[round(v*U*2) for v in (x-r,y-r,x+r,y+r)]
            return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        lo=tangent(24,12,.8,1);up=tangent(24,16,.8,1);ri=tangent(74,8,1.2,-1)
        for a,b in [((440+2*ri['q'][0],140),(440+2*up['q'][0],140)),((440+2*ri['q'][0],180),(440+2*lo['q'][0],180)),((598,340),(598,310)),((582,310),(582,300))]:
            assert exact(a,b,thick),'full cut required (real behind-plane feature missing)'
        for q in ((449,155),(620,165),(539,320),(634,320)):assert dark(q,2)>5,('missing hatch',q)
        for q in ((480,160),(560,167),(600,321),(584,316)):assert dark(q,1)<5,('false hatch or collision in void',q)
        for x in (52,273):
            assert exact((x-3,345),(x+3,345),bold) and exact((x,354),(x,345),thin)
            arrow_at((x,345),(0,-1));assert txt((x-6,353,x+6,364))=='А'
        for y in (273,417):
            assert exact((113,y-3),(113,y+3),bold) and exact((104,y),(113,y),thin)
            arrow_at((113,y),(1,0));assert txt((91,y-6,105,y+5))=='Б'
        assert txt((525,101,555,112))=='А–А' and txt((575,261,605,272))=='Б–Б'
        dims=[((65,202),(265,202),(150,194,180,203),'100±0,2'),((43,140),(43,180),(36,148,44,174),'20±0,2'),((38,285),(38,405),(31,331,39,359),'60±0,2'),((440,218),(488,218),(451,210,478,219),'24±0,1'),((488,218),(588,218),(525,210,552,219),'50±0,1'),((590,358),(650,358),(606,350,634,359),'30±0,1'),((175,337),(175,353),(167,335,176,355),'8±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension line',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('dimension text',w,txt(box))
        assert exact((418,135),(418,155),thin) and exact((456,140),(416,140),thin) and exact((456,150),(416,150),thin)
        arrow_at((418,140),(0,1));arrow_at((418,150),(0,-1));assert txt((410,134,419,156))=='5±0,1'
        # Actual centreline break around the rotated neck-width dimension glyph.
        for a,b,anchors in [((78,345),(168,345),[(113,345)]),((176,345),(235,345),[(213,345)])]:
            for u,v in center_segments(a,b,anchors=anchors):assert exact(u,v,center)
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines',[]):
                for sp in ln['spans']:
                    if sp['text']=='8±0,1' and 160<sp['bbox'][0]/U<180:
                        x,y,a,z=[q/U for q in sp['bbox']]
                        for l,r in center:
                            assert max(l[0],r[0])<x-.14 or min(l[0],r[0])>a+.14 or max(l[1],r[1])<y-.14 or min(l[1],r[1])>z+.14,'axis crosses neck width glyph'
        q=32/math.sqrt(2);q2=16/math.sqrt(2);th=math.radians(210);yy=345+52/math.sqrt(3);hh=6/math.sqrt(2)
        for tip,bend,end,box,w in [((113-q,345-q),(68,300),(43,300),(44,292,67,301),'R16±0,1'),((113+24*math.cos(th),345-24*math.sin(th)),(61,yy),(43,yy),(44,yy-8,60,yy+1),'R12±0,1'),((213+q2,345+q2),(247,379),(265,379),(248,371,264,380),'R8±0,1'),((85-hh,385+hh),(63,402),(45,402),(46,394,62,403),'О1'),((245+hh,305-hh),(275,273),(298,273),(276,265,297,274),'О2')]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),'radial or hole leader';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(box)==w,('leader text',w,txt(box))
        f,t,a,b=views(s);near=grid_for(thick);counts=[];expected=[]
        for view,fn in zip((f,t,a,b),(F,T,A,B)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);expected.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.8))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        # Two closed thin source circles physically match the actual CAD blend centre.
        # Target curves are independent disk-clipped HLR samples at EXACT 10:1,
        # not a rescaled image or an invented smooth arc.
        detail_counts=[];source_marks=[];details=[]
        for q,orig,letter,bend,end in [(up,(420,405),'В',(145,310),(129,310)),(ri,(700,405),'Г',(208,310),(225,310))]:
            c=q['c'];x,y=T(c)
            matches_circle=[]
            for dr in p.get_drawings():
                if abs((dr.get('width') or 0)/U-.30)>.015 or len(dr['items'])!=4 or not all(it[0]=='c' for it in dr['items']):continue
                box=[v/U for v in dr['rect']]
                if eq(box,(x-7,y-7,x+7,y+7),.06):
                    cc=dr['items'];assert all(math.dist(tuple(cc[i][-1]),tuple(cc[(i+1)%4][1]))<.08 for i in range(4)),'source circle cubic ends not physically closed';matches_circle.append(dr)
            assert len(matches_circle)==1,('true source circle missing/misplaced',letter)
            assert exact((x,y-7),bend,thin) and exact(bend,end,thin),'detail source shelf'
            assert txt((min(bend[0],end[0])+.2,bend[1]-11,max(bend[0],end[0])-.2,bend[1]+1))==letter
            assert txt((orig[0]-30,351,orig[0]+30,362))==letter+'(10:1)'
            assert all(ink(x+7*math.cos(math.radians(k)),y+7*math.sin(math.radians(k))) for k in range(0,360,15)),'source circle raster missing'
            ss=[];points=[]
            for row in t['sharp']+t['silhouette']:
                for a,b in zip(row,row[1:]):
                    cr=independent_clip(a,b,c,3.5)
                    if cr:
                        a,b=[(orig[0]+10*(v[0]-c[0]),orig[1]-10*(v[1]-c[1])) for v in cr]
                        ss.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.4));points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert len(points)>100 and all(near(q) for q in points),'detail scale/source contour mismatch'
            assert sum(ink(*q) for q in points)/len(points)>.98,'detail raster occluded'
            ne=grid_for(ss)
            for a,b in thick:
                mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
                if math.dist(mid,orig)<35.2:assert ne(mid),'extra detail contour'
            detail_counts.append(len(points));source_marks.append([x,y,7]);details.append([orig[0],orig[1],35])
        # Exact enlargement of the tiny fillet and actual tangent radius arrow.
        for q,orig,letter,count,sg in [(up,(420,405),'В',4,1),(ri,(700,405),'Г',2,-1)]:
            theta=q['angle'];ang=5*math.pi/4+theta/2 if sg==1 else -math.pi/4-theta/2
            ux,uy=math.cos(ang),-math.sin(ang);tip=(orig[0]+10*q['f']*ux,orig[1]+10*q['f']*uy);bend=(orig[0]-35*ux,orig[1]-35*uy);end=(bend[0]+35*sg,bend[1])
            assert exact(tip,bend,thin) and exact(bend,end,thin) and near(tip),'actual tangent radius dimension'
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt((min(bend[0],end[0])+.2,bend[1]-8,max(bend[0],end[0])-.2,bend[1]+1))==f'{count}R{str(q["f"]).replace(".",",")}±0,05'
        # Both detail captions and their source letters remain twice the size
        # of ordinary dimension text, not ambiguous Roman numerals.
        labels={};numeric=None
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines',[]):
                for sp in ln['spans']:
                    w=sp['text'].strip()
                    if w in ('В','Г','В (10:1)','Г (10:1)'):labels[w]=sp['size']
                    if w=='100±0,2':numeric=sp['size']
        assert set(labels)=={'В','Г','В (10:1)','Г (10:1)'} and numeric and all(abs(v/numeric-2)<.01 for v in labels.values()),'detail font ratio'
        cols=(55,100,155,210,270);rows=[('Поз.','X,мм','Y,мм','⌀,мм'),('О1','10±0,1','10±0,1','6±0,1'),('О2','90±0,1','50±0,1','6±0,1')]
        for i,row in enumerate(rows):
            for j,w in enumerate(row):assert txt((cols[j]+.5,480+10*i+.5,cols[j+1]-.5,489+10*i+.5))==w,('hole table cell',i,j,w)
        for tip,bend,v in [((155,180),(160,192),'3,2'),((604,160),(660,200),'1,6'),((618,310),(665,285),'3,2')]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+v
        assert txt((766,20,799,29))=='Ra6,3'
        notes=('1. Координаты отверстий от левого и переднего торцов.','2. Составной проём и О1, О2 сквозные.','3. Левые переходы R0,8 на обоих уровнях, по 2.','Правые переходы R1,2 — сквозные, 2 шт.','Все переходы касательны к дугам и прямым.','4. Ra 1,6 — все вертикальные стенки составного проёма.','Ra 3,2 — цилиндрические стенки отверстий О1 и О2.','5. Остальные поверхности — по общему Ra.','6. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT clauses'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 651.8<x<a<835 and 447<y<z<529 and abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(455+8*i))<.08,'TT above Form 1'
        report={'form1_checked':True,'vector_raster_samples':counts,'detail_vector_raster_samples':detail_counts,'detail_source_circles_mm':source_marks,'detail_target_scope_mm':details,'dimension_lines':len(dims)+1,'radius_leaders':5,'hole_table_cells':12,'roughness_symbol_addresses':3,'cut_trace_addresses':4,'full_cut_behind_witnesses':4,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[65,202,265,202],[65,180,265,180]),('overall-W',[38,285,38,405],[65,285,65,405]),('base-H',[43,140,43,180],[65,140,65,180]),('left-X',[440,218,488,218],[440,180,464,180]),('center-Y',[590,358,650,358],[614,340,650,340])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0225.step';pdf=ROOT/'SPURV-0225.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','height','left_x','right_x','center_y','neck_width','left_low_r','left_upper_r','right_r','left_blend','right_blend','step_depth','missing_step','sharp_lower','sharp_upper','hole1_d','hole1_x','hole1_y','hole2_d','hole2_x','hole2_y'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch_A','no_hatch_B','section_only_A','section_only_B','wrong_section_label','reverse_A','wrong_length','wrong_bottom_ra','wrong_left_center','wrong_spacing','wrong_step_depth','wrong_neck','wrong_upper_radius','wrong_right_radius','swap_hole_id','wrong_wall_ra','wrong_source_circle','swap_detail_label','small_detail_label','wrong_scale_caption','missing_detail','wrong_detail_scale','wrong_left_blend_radius','wrong_right_blend_radius','wrong_hole_coordinate','wrong_tangent_note','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (390,370,450,440))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_detail'))
        out=qq/'axis-over-text.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_line((168*U,345*U),(176*U,345*U),width=.2*U,color=(0,0,0),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:axis_over_neck_dimension'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
