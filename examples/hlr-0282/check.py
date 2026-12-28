"""Independent XCAF/BRep/PDF and A4 specification audit, nominal assembly only."""
from geometry import ROOT,R,sha,make_model,read_occurrences,views,V
from drawing import render,specification,spec_csv,occurrences_csv,U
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
    before=sha(path);a,d=read_occurrences(path);need(a.name=='SPURV_0282','root name')
    names=['P1_BASE','P2_POST_L','P3_POST_R','P4_POST_BACK','P5_SPACER_L','P6_SPACER_BACK','P7_TOP']
    ext=[(-55,55,-40,40,0,8),(-42,-24,-26,-10,8,42),(24,42,-27,-9,8,50),(-8,8,14,34,8,46),(-42,-24,-26,-10,42,50),(-8,8,14,34,46,50),(-50,50,-32.5,32.5,50,70.6)]
    loc=[(0,0,0),(-33,-18,8),(33,-18,8),(0,24,8),(-33,-18,42),(0,24,46),(0,0,50)]
    vol=[110*80*8,18*16*34,math.pi*81*42,16*20*38,18*16*8,16*20*4,100*65*15]
    need(set(d)==set(names) and len(d)==7 and len(cq.importers.importStep(str(path)).val().Solids())==7,'seven named and physical leaves')
    inv=read_inventory(path);need(inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==7 and inv['expanded_leaf_occurrence_count']==7 and not inv['warnings'],'native XCAF graph')
    leaves={o['occurrence_name_observed']:o for o in inv['occurrences'] if o['kind']=='leaf'};need(set(leaves)==set(names),'native XCAF addresses')
    need(len(set(o['definition_label'] for o in leaves.values()))==7 and len(set(tuple(o['address_xcaf']) for o in leaves.values()))==7,'unique physical definitions and addresses')
    records={}
    for i,n in enumerate(names):
        s=d[n];need(len(s.Solids())==1 and s.isValid() and eq(bbox(s),ext[i]),('actual physical placement',n,bbox(s)))
        need(abs(s.Volume()-vol[i])<1e-5,('independent volume',n,s.Volume(),vol[i]))
        M=leaves[n]['world_matrix_mm'];need(all(eq(M[j],[(1 if j==k else 0) for k in range(3)]+[loc[i][j]]) for j in range(3)),('native matrix',n))
        ty=sorted(f.geomType() for f in s.Faces());need(ty==(['CYLINDER','PLANE','PLANE'] if i==2 else ['PLANE']*6),('native topology',n,ty))
        records[n]={'bbox_mm':bbox(s),'volume_mm3':s.Volume(),'analytic_volume_mm3':vol[i],'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
    cylinder=next(f for f in d[names[2]].Faces() if f.geomType()=='CYLINDER')._geomAdaptor().Cylinder();q=cylinder.Axis().Location();v=cylinder.Axis().Direction()
    need(abs(cylinder.Radius()-9)<1e-6 and abs(v.Z())>.999999 and abs(q.X()-33)<1e-6 and abs(q.Y()+18)<1e-6,'true cylinder centre and radius')
    top=d[names[6]]
    corners=[(-50,-32.5,59.4),(50,-32.5,65.4),(50,32.5,70.6),(-50,32.5,64.6)]
    vs=[v.Center().toTuple() for v in top.Vertices()]
    need(all(any(eq(q,v) for v in vs) for q in corners),'four true unequal corner heights')
    # Mat/void samples check not just bounding box, and independent plane coefficients.
    tests=[]
    for x in (-40,-10,20,40):
        for y in (-25,0,25):
            z=65+.06*x+.08*y
            tests.extend([(names[6],(x,y,z-.05),True),(names[6],(x,y,z+.05),False)])
    planes=[f for f in top.Faces() if abs(f.normalAt().z)>.95 and abs(f.normalAt().x)>.01]
    need(len(planes)==1,'one doubly sloped plane');normal=planes[0].normalAt();need(abs(normal.x/normal.z+.06)<1e-8 and abs(normal.y/normal.z+.08)<1e-8,'two true directional slopes')
    for n,m in itertools.combinations(d,2):need(d[n].intersect(d[m]).Volume()<1e-5,('positive overlap',n,m))
    pairs=[(0,1,-33,-18,8),(0,2,33,-18,8),(0,3,0,24,8),(1,4,-33,-18,42),(3,5,0,24,46),(4,6,-33,-18,50),(2,6,33,-18,50),(5,6,0,24,50)]
    contacts=[]
    for lo,hi,x,y,z in pairs:
        for xx,yy in ((x,y),(x+3,y),(x,y+3),(x-3,y-3)):
            q=(xx,yy,z);a0,b0=d[names[lo]],d[names[hi]]
            need(a0.isInside(V(*q),1e-6) and b0.isInside(V(*q),1e-6),'actual face contact')
            need(a0.isInside(V(xx,yy,z-.1),1e-6) and not b0.isInside(V(xx,yy,z-.1),1e-6) and b0.isInside(V(xx,yy,z+.1),1e-6) and not a0.isInside(V(xx,yy,z+.1),1e-6),'opposed material at contact')
            contacts.append([names[lo],names[hi],q])
    for n,q,b in tests:need(d[n].isInside(V(*q),1e-6)==b,('actual inclined material or void',q))
    # Three support centres in horizontal section, not collinear; these are spatial observations only.
    centres=[(-33,-18),(33,-18),(0,24)]
    need(abs((centres[1][0]-centres[0][0])*(centres[2][1]-centres[0][1]))==2772,'noncollinear support centres')
    need(before==sha(path),'unchanged STEP')
    return a,d,{'occurrences':records,'quantities':{i+1:1 for i in range(7)},'xcaf_unique_definitions':7,'xcaf_named_occurrences':7,'pairwise_nonoverlap_count':21,'nominal_contact_pairs':8,'nominal_contact_points':contacts,'inclined_plane_probes':len(tests),'actual_corner_heights':corners,'support_centres_xy':centres,'xcaf_inventory':inv}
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
        need(txt(p,(20.2,36,26,44))=='А1' and txt(p,(40,36,110,44))=='СПУРВ.0282СБ' and txt(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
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
    need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==8,'occ CSV rows')
    need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0282.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
    return {'form2':stamp,'count_rows':7,'named_occurrences':7,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op)}
def check_pdf(path,a,d,g,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0282 СБ',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0282 СБ');verify_aux(p,302);exact,arr,dots=vectors(p)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(155+2*q[0],205-2*q[1]);T=lambda q:(155+2*q[0],350-2*q[1]);A=lambda q:(420+2*q[0],205-2*q[1]);B=lambda q:(680+2*q[0],205-2*q[1]);C=lambda q:(420+2*q[0],404-2*q[1]);counts=[]
    f,t,ac,bc,cc=gs
    need(set(ac[1])=={'P1_BASE','P2_POST_L','P3_POST_R','P5_SPACER_L','P7_TOP'},'true A cut leaves')
    need(set(bc[1])=={'P1_BASE','P4_POST_BACK','P6_SPACER_BACK','P7_TOP'},'true B cut leaves')
    need(set(cc[1])=={'P2_POST_L','P3_POST_R','P4_POST_BACK'},'true C cut leaves')
    for fn,gz in ((F,f),(T,t),(A,ac[0]),(B,bc[0]),(C,cc[0])):
        n=0
        for row in gz['sharp']+gz['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for (x,y),direction in [((37,386),(0,-1)),((273,386),(0,-1)),((155,262),(-1,0)),((155,438),(-1,0)),((37,155),(0,1)),((273,155),(0,1))]:
        dx,dy=direction;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),direction,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((45,228),(265,228)),((32,63.8),(32,205)),((32,270),(32,430)),((298,121),(298,189)),((550,105),(550,189)),((775,113),(775,189)),((354,500),(486,500)),((354,310),(420,310)),((555,356),(555,440))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((45,205),(45,230)),((265,205),(265,230)),((255,63.8),(30,63.8)),((45,205),(30,205)),((45,270),(30,270)),((45,430),(30,430)),((336,121),(296,121)),((336,189),(296,189)),((504,105),(552,105)),((504,189),(552,189)),((744,113),(777,113)),((744,189),(777,189)),((354,440),(354,502)),((486,440),(486,502)),((354,440),(354,308)),((420,356),(420,308)),((420,356),(557,356)),((486,440),(557,440))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for tx,x,y in [('110*',155,224),('70,6*',28,134.4),('80*',28,350),('34*',294,155),('42*',546,147),('38*',771,151),('66*',420,496),('33*',387,306),('42*',551,398),('А-А',420,33),('Б-Б',680,33),('В-В',420,293)]:trace(tx,x,y)
    lead=[('P1_BASE','A',(-40,4),(345,249),(365,249),1),('P2_POST_L','A',(-33,25),(385,145),(405,145),2),('P3_POST_R','A',(33,32),(455,150),(435,150),3),('P4_POST_BACK','B',(24,25),(693,139),(673,139),4),('P5_SPACER_L','A',(-33,46),(380,122),(401,122),5),('P6_SPACER_BACK','B',(24,48),(770,113),(790,113),6),('P7_TOP','A',(0,58),(427,48),(448,48),7)]
    for n,v,xy,el,end,k in lead:
        fn=A if v=='A' else B;pt=fn(xy)
        need(d[n].isInside(V(xy[0],-18,xy[1]) if v=='A' else V(0,xy[0],xy[1]),1e-6),'position real BRep')
        need(exact(pt,el,.30) and exact(el,end,.30) and any(eq((x,y),pt,.04) and abs(w-1.2)<.04 for x,y,w in dots),'physical position dot and shelf')
        trace(str(k),(el[0]+end[0])/2,el[1]-3)
    for i,xy,el,end in [(1,(-50,-32.5),(70,400),(90,400)),(2,(50,-32.5),(240,400),(220,400)),(3,(50,32.5),(240,300),(220,300)),(4,(-50,32.5),(70,300),(90,300))]:
        pt=T(xy);m=math.dist(pt,el);vv=((pt[0]-el[0])/m,(pt[1]-el[1])/m)
        need(exact(pt,el,.30) and exact(el,end,.30),'actual top corner address');arr(pt,vv);trace('К'+str(i),(el[0]+end[0])/2,el[1]-4)
    tab=[('Параметр','мм'),('Высота угла К1 от низа основания*','59,4'),('Высота угла К2 от низа основания*','65,4'),('Высота угла К3 от низа основания*','70,6'),('Высота угла К4 от низа основания*','64,6'),('Высота проставки поз. 5*','8'),('Высота проставки поз. 6*','4'),('Высота низа поз. 7 от низа основания*','50')]
    trace('Справочные размеры',706,270)
    for x in (600,780,815):need(exact((x,280),(x,360),.30),'table columns')
    for i in range(9):need(exact((600,280+10*i),(815,280+10*i),.30),'table rows')
    for i,row in enumerate(tab):
        for tx,x in zip(row,(690,797.5)):trace(tx,x,286+10*i)
    for tx in ('1. * Размеры для справок.','2. Под площадкой три неколлинеарные опоры.','3. Поз. 5 и 6 — две различные проставки.','4. Способ крепления, материал, допуски,','    технология и рабочая точность не заданы.','5. Деталировки не входят в комплект.','6. Учебная сборка. Не для производства.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-50,-45,2,6),density(A,-40,-36,15,20),density(A,28,32,14,20),density(A,-40,-36,44,48),density(A,-10,0,54,57),density(B,20,24,20,24),density(B,17,20,47,49),density(B,-5,0,54,57),density(C,-39,-36,-23,-20),density(C,28,31,-22,-19),density(C,-5,-2,18,21)]
    need(all(x>.018 for x in mat),('actual material hatch',mat))
    void=[density(A,-20,-12,14,20),density(B,-8,0,14,20),density(C,-15,-9,5,10)]
    need(all(x<.012 for x in void),('true void not hatched',void))
    return {'native_vector_raster_segments':counts,'addressed_reference_dimensions':9,'actual_extension_checks':len(ext),'section_arrows':6,'position_leaders':7,'corner_addresses':4,'table_cells':16,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0282.step';pdf=ROOT/'SPURV-0282.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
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
        for label in ('base_width','post_l_height','right_post_radius','spacer_l_height','spacer_back_height','post_back_shift','spacer_l_shift','top_gap','top_overlap','swap_spacers','missing_spacer','swap_names','extra_post','top_x_slope','top_y_slope'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_length','wrong_l_height','wrong_b_height','reverse_A','reverse_B','reverse_C','missing_position','wrong_spacer_tip','wrong_position','wrong_note','wrong_support_spacing','wrong_top_corner','base_unhatched','spacer_unhatched'):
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
