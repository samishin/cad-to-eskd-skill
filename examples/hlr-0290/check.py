from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def ismat(x,y,z):
    if not 0<x<82:return False
    r=18 if x<28 else 20 if x<60 else 24-(x-60)*10/22
    if y*y+z*z>=r*r:return False
    if x>58 and abs(y)<1.5:return False
    if x<18 and (y-4)**2+(z+6)**2<3.5**2:return False
    return True
def check_model(path):
    before=sha(path);s=cq.importers.importStep(str(path)).val()
    need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==15,'single true BRep body 15 faces')
    from collections import Counter
    types=Counter(f.geomType() for f in s.Faces());need(types=={'PLANE':10,'CONE':2,'CYLINDER':3},('analytic topology',types))
    def strip(r):return 2*(1.5*math.sqrt(r*r-1.5**2)+r*r*math.asin(1.5/r))
    q,w=np.polynomial.legendre.leggauss(64);lost=2*strip(20)+11*sum(v*strip(24-(11+11*t)*10/22) for t,v in zip(q,w))
    v=math.pi*(18**2*28+20**2*32+22*(24**2+24*14+14**2)/3-3.5**2*18)-lost
    need(abs(v-s.Volume())<1e-5,'independent analytical volume minus axial strip and eccentric hole')
    cones=[];cyls=[];slot=[];floors=[]
    for f in s.Faces():
        q=f.Center();n=f.normalAt();bb=f.BoundingBox()
        if f.geomType()=='CONE':
            c=BRepAdaptor_Surface(f.wrapped).Cone();p=c.Apex();a=c.Axis().Direction()
            need(eq(p.Coord(),(112.8,0,0)) and abs(a.X())>.999999 and abs(abs(c.SemiAngle())-math.atan(10/22))<1e-8,'actual cone axis/apex/semi-angle')
            need(eq((bb.xmin,bb.xmax),(60,82)),'actual axial cone endpoints')
            if q.y>0:need(eq((bb.ymin,bb.ymax),(1.5,24)),'positive conical branch ends on real slot wall');sg=1
            else:need(eq((bb.ymin,bb.ymax),(-24,-1.5)),'negative conical branch ends on real slot wall');sg=-1
            cones.append({'side':sg,'center':q.toTuple(),'angle_deg':math.degrees(abs(c.SemiAngle())),'apex':p.Coord()})
        elif f.geomType()=='CYLINDER':
            c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();a=c.Axis().Direction()
            need(abs(a.X())>.999999,'actual cylinder axis along X')
            cyls.append((c.Radius(),p.Y(),p.Z(),bb.xmin,bb.xmax))
        elif abs(n.y)>.999:
            need(eq((bb.xmin,bb.xmax),(58,82)) and abs(abs(q.y)-1.5)<1e-6 and q.y*n.y<0,'actual open slot independent planar walls')
            slot.append(q.y)
        elif abs(n.x)>.999 and abs(q.x-18)<1e-6:
            need(eq(q.toTuple(),(18,4,-6)) and abs(f.Area()-math.pi*3.5**2)<1e-6,'true eccentric flat blind floor')
            floors.append(q.toTuple())
    need(set(c['side'] for c in cones)=={-1,1} and len(cones)==2,'two independent true cone faces')
    need(len(cyls)==3 and all(any(eq(a,b) for a in cyls) for b in ((18,0,0,0,28),(20,0,0,28,60),(3.5,4,-6,0,18))),'actual concentric journals and eccentric blind hole address')
    need(eq(sorted(slot),[-1.5,1.5]) and len(floors)==1,'two slot walls and single real blind floor')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    def probe(q):
        nonlocal count
        classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
        need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==ismat(*q),('actual material/void witness',q));count+=1
    for x in (.1,17.9,18.1,27.9,28.1,57.9,58.1,59.9,60.1,64,72,80,81.9):
        rr=18 if x<28 else 20 if x<60 else 24-(x-60)*10/22
        for i in range(24):
            th=math.radians(15*i+2)
            for r in (rr-.08,rr+.08,rr/2):
                probe((x,r*math.cos(th),r*math.sin(th)))
        for y in (-1.6,-1.4,0,1.4,1.6):
            for z in (-10,0,10):probe((x,y,z))
    for x in (.1,9,17.9,18.1,20):
        for i in range(16):
            th=math.radians(i*22.5)
            for r in (0,3.4,3.6):
                probe((x,4+r*math.cos(th),-6+r*math.sin(th)))
    need(sha(path)==before,'unchanged source')
    return s,{'faces':15,'two_cones':cones,'cylinder_addresses':cyls,'slot_walls_y_mm':slot,'flat_blind_floor':floors,'material_void_probes':count,'independent_volume_mm3':v,'actual_volume_mm3':s.Volume()}
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0290',name='Вал ступенчатый',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0290');verify_aux(p,302)
    bins={};arrows=[]
    for dr in p.get_drawings():
        w=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]!='l':continue
            a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('arrow address',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(80+2*q[0],100-2*q[1]);Lf=lambda q:(130+2*q[0],320-2*q[1]);Rf=lambda q:(330+2*q[0],320-2*q[1]);A=lambda q:(350+2*q[0],100-2*q[1]);B=lambda q:(590+2*q[0],100-2*q[1]);C=lambda q:(570+2*q[0],320-2*q[1]);counts=[]
    from section_geometry import closed_loops
    need([len(closed_loops(g['section'])) for g in gs[3:]]==[1,1,2],'actual central/offset/2 disconnected transverse loops')
    for fn,g in zip((F,Lf,Rf,A,B,C),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),(dx,dy) in [((270,320),(0,1)),((390,320),(0,1)),((70,332),(0,1)),((190,332),(0,1)),((224,42),(-1,0)),((224,158),(-1,0))]:
        need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),(dx,dy),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((80,170),(244,170)),((80,184),(136,184)),((136,184),(200,184)),((200,184),(244,184)),((196,200),(244,200)),((56,64),(56,136)),((320,60),(320,140)),((530,52),(530,148)),((548,72),(548,128)),((590,174),(626,174)),((60,320),(60,332))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    for a,b,y in ((122,130,390),(567,573,390)):
        need(exact((a-5,y),(b+5,y),.30),'physical short external dimension');arr((a,y),(1,0));arr((b,y),(-1,0))
    y0=320+2*math.sqrt((24-(72-60)*10/22)**2-1.5**2)
    ext=[((80,136),(80,172)),((244,128),(244,172)),((80,136),(80,186)),((136,136),(136,186)),((200,148),(200,186)),((244,128),(244,186)),((196,103),(196,202)),((244,103),(244,202)),((80,64),(54,64)),((80,136),(54,136)),((406,60),(318,60)),((406,140),(318,140)),((470,52),(532,52)),((470,148),(532,148)),((514,72),(550,72)),((514,128),(550,128)),((590,99),(590,176)),((626,99),(626,176)),((130,320),(58,320)),((122,332),(58,332)),((122,332),(122,392)),((130,320),(130,392)),((567,y0),(567,392)),((573,y0),(573,392))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('82*',162,166),('28',108,180),('32',168,180),('22',222,180),('24',220,196),('⌀36',52,100),('⌀40',316,100),('⌀48',526,100),('⌀28',544,100),('18',608,170),('6',56,326),('4',126,386),('3',570,386),('А-А',432,35),('Б-Б',672,35),('В-В',570,249),('⌀7',178,369),('А',270,299),('А',390,299),('Б',70,311),('Б',190,311),('В',242,39),('В',238,148)]:
        trace(txt,x,y)
    # True eccentric cylinder and actual left-view centre/rim: independently check leader and arrow.
    pt=(129,332);el=(166,372);end=(190,372);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
    need(exact(pt,el,.30) and exact(el,end,.30),'actual blind hole diameter leader');arr(pt,vv)
    for tx in ('1. * Размеры для справок.','2. Полуугол конической поверхности* 24,444°.','3. Разрез Б-Б проходит через ось глухого','    отверстия. Разрез А-А — через ось вала.','4. В-В — полный разрез через щель.','5. Посадки, допуски, шероховатость, материал','    и рабочие требования не установлены.','6. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    need(round(math.degrees(math.atan(10/22)),3)==24.444,'true reference angle')
    # Verified planar cut faces and independent bore/slot voids.
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,5,10,8,12),density(A,66,70,6,9),density(A,66,70,-9,-6),density(B,5,10,10,13),density(B,19,23,2,6),density(C,6,9,5,8),density(C,-9,-6,5,8)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(B,4,10,1,2.4),density(B,4,10,5.5,6.8),density(A,68,74,.4,1),density(C,.4,1,7,10)]
    need(all(x<.012 for x in void),('true blind hole and split void',void))
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':13,'actual_extension_checks':len(ext),'section_arrows':6,'transverse_section_loops':2,'transverse_full_cut':True,'eccentric_hole_diameter_leader':1,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0290.step';pdf=ROOT/'SPURV-0290.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('left_diameter','mid_diameter','cone_root','cone_tip','shoulder','cone_start','total_length','slot_width','slot_start','slot_shift','slot_missing','one_cone_missing','hole_mirror_y','hole_mirror_z','hole_coaxial','hole_swap_xy','hole_depth','hole_radius','hole_through','hole_missing'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_depth','wrong_cut','reverse_B','reverse_C','wrong_hole_y','wrong_hole_z','wrong_hole_dia','wrong_slot','wrong_scope','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
