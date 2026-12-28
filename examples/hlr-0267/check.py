"""Independent XCAF/BRep/PDF and A4 specification audit, nominal assembly only."""
from geometry import ROOT,R,sha,make_model,read_occurrences,views,V
from drawing import render,specification,spec_csv,occurrences_csv,U,LEADS
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from field26 import check as field26
from locality import inspect as verify_aux
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
import cadquery as cq,math,fitz,numpy as np,json,tempfile,sys,itertools,csv,re
from collections import Counter
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def box(p,a,b):return all(a[i]<p[i]<b[i] for i in range(3))
def check_model(path):
    a,d=read_occurrences(path);need(a.name=='SPURV_0267','root name')
    ext={'P1_BASE':(-45,45,-35,35,0,32),'P2_LINK':(-20,20,-24,24,18,52),'P3_HEAD':(-9,9,-13,13,39,60),'P4_PIN_X':(-34,34,-5,5,19,29),'P5_PIN_Y':(-4,4,-26,26,40,48),
         'P6_SPACER_X_L':(-24,-20,-7,7,17,31),'P6_SPACER_X_R':(20,24,-7,7,17,31),'P7_SPACER_Y_F':(-6,6,-17,-13,38,50),'P7_SPACER_Y_B':(-6,6,13,17,38,50)}
    loc={'P1_BASE':(0,0,0),'P2_LINK':(0,0,0),'P3_HEAD':(0,0,0),'P4_PIN_X':(-34,0,24),'P5_PIN_Y':(0,-26,44),'P6_SPACER_X_L':(-24,0,24),'P6_SPACER_X_R':(20,0,24),'P7_SPACER_Y_F':(0,-17,44),'P7_SPACER_Y_B':(0,13,44)}
    vol={'P1_BASE':90*70*8+2*8*24*24-2*8*math.pi*25,'P2_LINK':40*24*18+20*48*4-20*24*2+2*20*7*14-40*math.pi*25-14*math.pi*16,'P3_HEAD':18*26*21-26*math.pi*16,
         'P4_PIN_X':68*math.pi*25,'P5_PIN_Y':52*math.pi*16}
    for n in ('P6_SPACER_X_L','P6_SPACER_X_R'):vol[n]=math.pi*(49-25)*4
    for n in ('P7_SPACER_Y_F','P7_SPACER_Y_B'):vol[n]=math.pi*(36-16)*4
    need(set(d)==set(ext) and len(d)==9 and len(cq.importers.importStep(str(path)).val().Solids())==9,'nine named and physical leaves')
    inv=read_inventory(path);need(inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==7 and inv['expanded_leaf_occurrence_count']==9 and not inv['warnings'],'native XCAF graph')
    leaves={o['occurrence_name_observed']:o for o in inv['occurrences'] if o['kind']=='leaf'};need(set(leaves)==set(ext),'native XCAF addresses')
    groups={int(n[1]):leaves[n]['definition_label'] for n in leaves};need(len(set(groups.values()))==7 and all(groups[int(n[1])]==leaves[n]['definition_label'] for n in leaves),'native definition grouping')
    need(len(set(tuple(o['address_xcaf']) for o in leaves.values()))==9,'distinct occurrence addresses')
    # Explicit oriented cylinder descriptors: radius, axis direction, transverse coordinates, axial endpoints.
    expected={'P1_BASE':[(5,0,0,24,-32,-24),(5,0,0,24,24,32)],'P2_LINK':[(5,0,0,24,-20,20),(4,1,0,44,-24,-17),(4,1,0,44,17,24)],'P3_HEAD':[(4,1,0,44,-13,13)],'P4_PIN_X':[(5,0,0,24,-34,34)],'P5_PIN_Y':[(4,1,0,44,-26,26)]}
    for n,x0,x1 in [('P6_SPACER_X_L',-24,-20),('P6_SPACER_X_R',20,24)]:expected[n]=[(r,0,0,24,x0,x1) for r in (5,7)]
    for n,y0,y1 in [('P7_SPACER_Y_F',-17,-13),('P7_SPACER_Y_B',13,17)]:expected[n]=[(r,1,0,44,y0,y1) for r in (4,6)]
    records={}
    for n,s in d.items():
        need(len(s.Solids())==1 and s.isValid() and eq(bbox(s),ext[n]),('occurrence physical placement',n,bbox(s)))
        need(abs(s.Volume()-vol[n])<1e-5,('independent volume',n,s.Volume(),vol[n]))
        M=leaves[n]['world_matrix_mm'];need(all(eq(M[i],[(1 if i==j else 0) for j in range(3)]+[loc[n][i]]) for i in range(3)),('native matrix',n))
        cyl=[]
        for f in s.Faces():
            if f.geomType()=='CYLINDER':
                cc=f._geomAdaptor().Cylinder();p=cc.Axis().Location();v=cc.Axis().Direction();b=f.BoundingBox()
                if abs(v.X())>.999999:cyl.append((cc.Radius(),0,p.Y(),p.Z(),b.xmin,b.xmax))
                elif abs(v.Y())>.999999:cyl.append((cc.Radius(),1,p.X(),p.Z(),b.ymin,b.ymax))
                else:raise AssertionError('unexpected cylinder axis')
            else:need(f.geomType()=='PLANE',('unexpected face',n))
        need(len(cyl)==len(expected[n]) and all(any(eq(a,b) for b in cyl) for a in expected[n]),('actual cylinder addresses',n,cyl))
        records[n]={'bbox_mm':bbox(s),'volume_mm3':s.Volume(),'analytical_volume_mm3':vol[n],'cylinder_axes':cyl,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
    for n,m in itertools.combinations(d,2):need(d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m))
    contacts=[]
    for lo,hi,x in [('P1_BASE','P6_SPACER_X_L',-24),('P6_SPACER_X_L','P2_LINK',-20),('P2_LINK','P6_SPACER_X_R',20),('P6_SPACER_X_R','P1_BASE',24)]:
        q=(x,6,24)
        need(d[lo].isInside(V(*q),1e-6) and d[hi].isInside(V(*q),1e-6),'actual face contact at X')
        need(d[lo].isInside(V(x-.1,6,24),1e-6) and not d[hi].isInside(V(x-.1,6,24),1e-6) and d[hi].isInside(V(x+.1,6,24),1e-6) and not d[lo].isInside(V(x+.1,6,24),1e-6),'opposed nominal material at X');contacts.append([lo,hi,q])
    for lo,hi,y in [('P2_LINK','P7_SPACER_Y_F',-17),('P7_SPACER_Y_F','P3_HEAD',-13),('P3_HEAD','P7_SPACER_Y_B',13),('P7_SPACER_Y_B','P2_LINK',17)]:
        q=(5,y,44)
        need(d[lo].isInside(V(*q),1e-6) and d[hi].isInside(V(*q),1e-6),'actual face contact at Y')
        need(d[lo].isInside(V(5,y-.1,44),1e-6) and not d[hi].isInside(V(5,y-.1,44),1e-6) and d[hi].isInside(V(5,y+.1,44),1e-6) and not d[lo].isInside(V(5,y+.1,44),1e-6),'opposed nominal material at Y');contacts.append([lo,hi,q])
    probes=[]
    for n,x0,x1 in [('P1_BASE',-32,-24),('P1_BASE',24,32),('P2_LINK',-20,20)]:
        for x in (x0+.2,(x0+x1)/2,x1-.2):
            for r in (4.8,5.2):
                probes.append((n,(x,r,24),r>5));probes.append(('P4_PIN_X',(x,r,24),r<5))
    for n,y0,y1 in [('P2_LINK',-24,-17),('P2_LINK',17,24),('P3_HEAD',-13,13)]:
        for y in (y0+.2,(y0+y1)/2,y1-.2):
            for r in (3.8,4.2):
                probes.append((n,(r,y,44),r>4));probes.append(('P5_PIN_Y',(r,y,44),r<4))
    for n,x in [('P6_SPACER_X_L',-22),('P6_SPACER_X_R',22)]:
        for r in (4.9,5.1,6.9,7.1):probes.append((n,(x,r,24),5<r<7))
    for n,y in [('P7_SPACER_Y_F',-15),('P7_SPACER_Y_B',15)]:
        for r in (3.9,4.1,5.9,6.1):probes.append((n,(r,y,44),4<r<6))
    for n,q,inside in probes:need(d[n].isInside(V(*q),1e-6)==inside,('actual material/void addresses',n,q))
    counts=Counter(int(n[1]) for n in d)
    need(counts=={1:1,2:1,3:1,4:1,5:1,6:2,7:2},'actual quantities')
    return a,d,{'occurrences':records,'quantities':dict(counts),'xcaf_unique_definitions':7,'xcaf_named_occurrences':9,'pairwise_nonoverlap_count':36,'nominal_face_contacts':contacts,'material_void_probes':len(probes),'xcaf_inventory':inv}
def vectors(p):
    bins={};arrows=[];dots=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        if dr['type']=='f' and len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']):
            r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
                for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,width))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w=None):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any((w is None or abs(width-w)<.004) and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('physical arrow',t,d))
    return exact,arr,dots
def txt(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def check_spec(path,cp,op,g):
    with fitz.open(str(path)) as doc:
        need(len(doc)==1,'separate A4 page');p=doc[0];stamp=verify_form2(p,R['designation'],R['name']);exact,_,_=vectors(p)
        for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'physical spec columns')
        for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'physical spec rows')
        need(txt(p,(20.2,36,26,44))=='А1' and txt(p,(40,36,110,44))=='СПУРВ.0267СБ' and txt(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
        need(txt(p,(110,28,173,36))=='Документация' and txt(p,(110,52,173,60))=='Детали','sections')
        for i,row in enumerate(R['parts']):
            y=60+i*8;k=i+1
            need(not txt(p,(20.2,y,26,y+8)),'unknown format not invented')
            need(txt(p,(32,y,40,y+8))==str(k),'position cell')
            need(txt(p,(40,y,110,y+8))==row['designation'] and txt(p,(110,y,173,y+8))==row['name'].replace(' ',''),'designation/name row')
            need(txt(p,(173,y,183,y+8))==str(g['quantities'][k]),'actual XCAF qty')
            need(txt(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer')
    with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
    expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',row['designation'],row['name'],str(g['quantities'][k])] for k,row in enumerate(R['parts'],1)]
    need(actual==expect,'CSV specification')
    with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
    need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==10,'occ CSV rows')
    need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0267.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
    return {'form2':stamp,'count_rows':7,'named_occurrences':9,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op)}
def check_pdf(path,a,d,g,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0267 СБ',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0267 СБ');verify_aux(p,302);exact,arr,dots=vectors(p)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(160+2*q[0],190-2*q[1]);T=lambda q:(160+2*q[0],350-2*q[1]);A=lambda q:(420+2*q[0],190-2*q[1]);B=lambda q:(680+2*q[0],190-2*q[1]);counts=[]
    f,t,ac,bc=gs
    for fn,gz in ((F,f),(T,t),(A,ac[0]),(B,bc[0])):
        n=0
        for row in gz['sharp']+gz['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),direction in [((62,350),(0,-1)),((258,350),(0,-1)),((160,272),(-1,0)),((160,428),(-1,0))]:
        dx,dy=direction;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),direction,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((70,212),(250,212)),((45,70),(45,190)),((45,280),(45,420)),((316,142),(316,190)),((590,102),(590,190))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((70,190),(70,214)),((250,190),(250,214)),((178,70),(43,70)),((70,190),(43,190)),((70,280),(43,280)),((70,420),(43,420)),((352,142),(314,142)),((330,190),(314,190)),((628,102),(588,102)),((610,190),(588,190))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for tx,x,y in [('90*',160,208),('60*',41,130),('70*',41,350),('24*',312,166),('44*',586,146),('А-А',420,33),('Б-Б',680,33)]:trace(tx,x,y)
    # Independent position addresses, not renderer's mutated input.
    lead=[('P1_BASE','A',(-40,4),(315,210),(294,210),1),('P2_LINK','A',(-15,30),(365,100),(345,100),2),('P3_HEAD','B',(0,56),(740,45),(762,45),3),('P4_PIN_X','A',(-6,24),(480,225),(505,225),4),('P5_PIN_Y','B',(0,44),(770,108),(790,108),5),('P6_SPACER_X_R','A',(22,30),(500,100),(525,100),6),('P7_SPACER_Y_B','B',(15,49),(748,72),(770,72),7)]
    for n,v,xy,el,end,k in lead:
        fn=A if v=='A' else B;pt=fn(xy)
        need(d[n].isInside(V(xy[0],0,xy[1]) if v=='A' else V(0,xy[0],xy[1]),1e-6),'position real BRep')
        need(exact(pt,el,.30) and exact(el,end,.30) and any(eq((x,y),pt,.04) and abs(w-1.2)<.04 for x,y,w in dots),'physical position dot and shelf')
        trace(str(k),(el[0]+end[0])/2,el[1]-3)
    for tx in ('1. * Размеры для справок.','2. Оси X и Y взаимно перпендикулярны.','    Поз. 4: палец X; поз. 5: палец Y.','3. Способ удержания пальцев не задан.','4. Материал, посадки и технология не утверждены.','5. Деталировки не входят в комплект.','6. Учебная сборка. Не для производства.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    # Painted hatch samples: material on genuine body sections, not longitudinal pins/voids.
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-42,-35,2,6),density(B,-30,-24,2,6),density(A,-18,-12,28,33),density(B,-8,-3,27,33),density(B,-7,-3,53,58),density(A,21,23,29.3,30.5),density(B,14,16,48.3,49.5),density(A,-23,-21,29.3,30.5),density(B,-16,-14,48.3,49.5),density(A,-23,-21,17.4,18.7),density(B,-16,-14,38.3,39.6)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    pin=[density(A,-18,-8,21,22.5),density(B,-10,-3,41,42.5)]
    need(all(x<.012 for x in pin),('longitudinal pins not hatched',pin))
    void=[density(A,-17,-7,10,15),density(B,-20,-14,10,15)]
    need(all(x<.012 for x in void),('true void not hatched',void))
    return {'native_vector_raster_segments':counts,'addressed_reference_dimensions':5,'actual_extension_checks':len(ext),'section_arrows':4,'position_leaders':7,'material_hatch_fractions':mat,'longitudinal_pin_ink_fractions':pin,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0267.step';pdf=ROOT/'SPURV-0267.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
    a,d,g=check_model(step);gs=views(a,d);p=check_pdf(pdf,a,d,g,gs);spec=check_spec(sp,cp,op,g)
    if '--light' in sys.argv:print(g['pairwise_nonoverlap_count'],p,spec);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('base_bore','upper_bore','head_height','pin_x_rad','pin_y_length','spacer_x_rad','head_shift','pin_x_axis','pin_y_axis','spacer_missing','swap_spacers','duplicate_definition','spacer_shift','extra_spacer'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_x_height','wrong_y_height','reverse_A','reverse_B','missing_position','wrong_spacer_tip','wrong_position','wrong_note','hatched_long_pin','base_unhatched','spacer_unhatched'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,a,d,g,gs),label)
        for label in ('wrong_section','false_BCH','wrong_position','wrong_quantity'):
            b=t/'bad-spec.pdf';specification(b,label);reject(lambda:check_spec(b,cp,op,g),label)
        b=t/'bad.csv';spec_csv(b,'wrong_quantity');reject(lambda:check_spec(sp,b,op,g),'wrong CSV quantity')
        b=t/'bad-occ.csv';occurrences_csv(b,'missing');reject(lambda:check_spec(sp,cp,b,g),'missing occurrence CSV')
        for orig,fn in [(pdf,lambda p:render(step,p)),(sp,specification),(cp,spec_csv),(op,occurrences_csv)]:
            b=t/orig.name;fn(b);need(sha(b)==sha(orig),'exact replay '+orig.name)
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'specification':spec,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,sp,cp,op,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
