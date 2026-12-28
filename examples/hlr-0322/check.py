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
    before=sha(path);a,d=read_occurrences(path)
    names=['P1_BASE','P2_PAD_L','P3_SLEEVE_L','P4_INSERT_L','P5_PAD_R','P6_TUBE_R','P7_RING_LOW','P8_RING_UP']
    ext=[(-60,60,-40,40,0,10),(-48,-10,-28,8,10,15),(-47,-11,-28,8,0,33),(-39,-19,-20,0,17,33),(11,45,-6,30,10,17),(19,37,3,21,0,40),(13,43,-3,27,17,21),(15,41,-1,25,21,27)]
    loc=[(0,0,0),(-29,-10,10),(-29,-10,0),(-29,-10,17),(28,12,10),(28,12,0),(28,12,17),(28,12,21)]
    pi=math.pi
    vol=[120*80*10-pi*(144+81)*10,(38*36-pi*144)*5,pi*(144*29+324*4-64*23-100*10),pi*(64*6+100*10-25*16),(34*36-pi*81)*7,pi*(81-20.25)*40,pi*(225-81)*4,pi*(169-81)*6]
    cy=[[(12,-29,-10,0,10),(9,28,12,0,10)],[(12,-29,-10,10,15)],[(12,-29,-10,0,15),(18,-29,-10,15,19),(12,-29,-10,19,33),(8,-29,-10,0,23),(10,-29,-10,23,33)],[(8,-29,-10,17,23),(10,-29,-10,23,33),(5,-29,-10,17,33)],[(9,28,12,10,17)],[(9,28,12,0,40),(4.5,28,12,0,40)],[(15,28,12,17,21),(9,28,12,17,21)],[(13,28,12,21,27),(9,28,12,21,27)]]
    need(a.name=='SPURV_0322' and set(d)==set(names) and len(cq.importers.importStep(str(path)).val().Solids())==8,'physical leaves')
    inv=read_inventory(path);need(inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==8 and inv['expanded_leaf_occurrence_count']==8 and not inv['warnings'],'XCAF graph')
    leaves={o['occurrence_name_observed']:o for o in inv['occurrences'] if o['kind']=='leaf'};need(set(leaves)==set(names),'XCAF names')
    need(len(set(o['definition_label'] for o in leaves.values()))==8 and len(set(tuple(o['address_xcaf']) for o in leaves.values()))==8,'unique defs/address')
    records={}
    for i,n in enumerate(names):
        s=d[n];need(len(s.Solids())==1 and s.isValid() and eq(bbox(s),ext[i]),('BRep placement',n,bbox(s)))
        need(abs(s.Volume()-vol[i])<1e-5,('analytic volume',n,s.Volume(),vol[i]))
        M=leaves[n]['world_matrix_mm'];need(all(eq(M[j],[(1 if j==k else 0) for k in range(3)]+[loc[i][j]]) for j in range(3)),('native transform',n))
        faces=[]
        for f in s.Faces():
            if f.geomType()=='CYLINDER':
                c=f._geomAdaptor().Cylinder();q=c.Axis().Location();v=c.Axis().Direction();b=f.BoundingBox()
                need(abs(v.Z())>.999999,'vertical axis');faces.append((c.Radius(),q.X(),q.Y(),b.zmin,b.zmax))
        need(len(faces)==len(cy[i]) and all(any(eq(q,v) for v in faces) for q in cy[i]),('exact cylindrical surface addresses',n,faces))
        need(sum(f.geomType()=='PLANE' for f in s.Faces())==[6,6,5,3,6,2,2,2][i],'plane count')
        records[n]={'bbox_mm':bbox(s),'volume_mm3':s.Volume(),'analytic_volume_mm3':vol[i],'cylinder_faces':faces,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
    for n,m in itertools.combinations(d,2):need(d[n].intersect(d[m]).Volume()<1e-5,('positive overlap',n,m))
    contacts=[]
    def witness(i,j,q,v):
        aa,bb=d[names[i-1]],d[names[j-1]]
        need(aa.isInside(V(*q),1e-6) and bb.isInside(V(*q),1e-6),('contact',names[i-1],names[j-1],q))
        plus=V(*(q[k]+.05*v[k] for k in range(3)));minus=V(*(q[k]-.05*v[k] for k in range(3)))
        need(aa.isInside(minus,1e-6) and not bb.isInside(minus,1e-6) and bb.isInside(plus,1e-6) and not aa.isInside(plus,1e-6),('opposed contact materials',i,j,q))
        contacts.append([i,j,q])
    for i,j,x,y,r,z in [(1,2,-29,-10,15,10),(2,3,-29,-10,15,15),(4,3,-29,-10,9,23),(1,5,28,12,12,10),(5,7,28,12,12,17),(7,8,28,12,11,21)]:
        for t in (0,90,180,270):
            h=math.radians(t);witness(i,j,(x+r*math.cos(h),y+r*math.sin(h),z),(0,0,-1 if (i,j)==(4,3) else 1))
    for i,j,x,y,r,z in [(3,1,-29,-10,12,5),(3,2,-29,-10,12,12),(4,3,-29,-10,8,20),(4,3,-29,-10,10,27),(6,1,28,12,9,5),(6,5,28,12,9,14),(6,7,28,12,9,19),(6,8,28,12,9,24)]:
        for t in (0,90,180,270):
            h=math.radians(t);witness(i,j,(x+r*math.cos(h),y+r*math.sin(h),z),(math.cos(h),math.sin(h),0))
    need(before==sha(path),'unchanged STEP')
    return a,d,{'occurrences':records,'quantities':{i+1:1 for i in range(8)},'xcaf_unique_definitions':8,'xcaf_named_occurrences':8,'pairwise_nonoverlap_count':28,'nominal_contact_points':contacts,'xcaf_inventory':inv}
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
        need(txt(p,(20.2,36,26,44))=='А1' and txt(p,(40,36,110,44))=='СПУРВ.0322СБ' and txt(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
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
    need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==9,'occ CSV rows')
    need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0322.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
    return {'form2':stamp,'count_rows':8,'named_occurrences':8,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op)}
def check_pdf(path,a,d,g,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0322 СБ',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0322 СБ');verify_aux(p,302);exact,arr,dots=vectors(p)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(160+2*q[0],145-2*q[1]);T=lambda q:(160+2*q[0],350-2*q[1]);A=lambda q:(430+2*q[0],145-2*q[1]);B=lambda q:(690+2*q[0],145-2*q[1]);counts=[]
    f,t,ac,bc=gs
    need(set(ac[1])=={'P1_BASE','P2_PAD_L','P3_SLEEVE_L','P4_INSERT_L'},'true A cut leaves')
    need(set(bc[1])=={'P1_BASE','P5_PAD_R','P6_TUBE_R','P7_RING_LOW','P8_RING_UP'},'true B cut leaves')
    dense=0
    for fn,gz in ((F,f),(T,t),(A,ac[0]),(B,bc[0])):
        n=0
        for row in gz['sharp']+gz['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));k=max(1,math.ceil(math.dist(q,r)/.5))
                for i in range(k):
                    alpha=(i+.5)/k;v=tuple(q[j]+alpha*(r[j]-q[j]) for j in (0,1))
                    need(black(v),('masked native contour',v));dense+=1
                n+=1
        counts.append(n)
    for (x,y),direction in [((32,370),(0,-1)),((288,370),(0,-1)),((32,326),(0,1)),((288,326),(0,1))]:
        dx,dy=direction;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),direction,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((40,167),(280,167)),((293,65),(293,145)),((29,270),(29,430)),((40,448),(102,448)),((102,448),(216,448)),((294,326),(294,370)),((294,370),(294,430))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((40,145),(40,169)),((280,145),(280,169)),((234,65),(295,65)),((280,145),(295,145)),((40,270),(27,270)),((40,430),(27,430)),((40,430),(40,450)),((102,410),(102,450)),((216,360),(216,450)),((250,326),(296,326)),((142,370),(296,370)),((280,430),(296,430))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));r=rr[0];b=r['bbox'];z=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(b),colorspace=fitz.csGRAY);need(min(z.samples)<130,('masked text',txt));return r
    for tx,x,y in [('120*',160,163),('40*',289,105),('80*',25,350),('31*',71,444),('57*',159,444),('22*',290,348),('30*',290,400),('А-А',430,27),('Б-Б',690,27)]:trace(tx,x,y)
    lead=[('P1_BASE','A',(-50,5),(328,176),(350,176),1),('P2_PAD_L','A',(-45,12.5),(320,101),(300,101),2),('P3_SLEEVE_L','A',(-44,17),(354,61),(376,61),3),('P4_INSERT_L','A',(-22,29),(410,62),(432,62),4),('P5_PAD_R','B',(-43,14),(584,105),(563,105),5),('P6_TUBE_R','B',(-20.8,34),(680,51),(702,51),6),('P7_RING_LOW','B',(-40,19),(588,80),(566,80),7),('P8_RING_UP','B',(-17,24),(681,93),(702,93),8)]
    for n,v,xy,el,end,k in lead:
        fn=A if v=='A' else B;pt=fn(xy)
        need(d[n].isInside(V(xy[0],-10,xy[1]) if v=='A' else V(-xy[0],12,xy[1]),1e-6),'position real BRep')
        need(exact(pt,el,.30) and exact(el,end,.30) and any(eq((x,y),pt,.04) and abs(w-1.2)<.04 for x,y,w in dots) and black(pt),'physical position dot and shelf')
        trace(str(k),(el[0]+end[0])/2,el[1]-3)
    tab=[('Параметр*','Левая группа','Правая группа'),('X оси от левого края, мм','31','88'),('Y оси от переднего края, мм','30','52'),('Высота верхней плоскости местной плиты, мм','15','17'),('Высота втулки от низа основания, мм','33','40'),('Диаметр нижней номинальной поверхности втулки, мм','24','18'),('Минимальный диаметр прохода, мм','10','9'),('Высота ступени вложенной втулки, мм','23','—'),('Высота кольца поз. 7 / поз. 8, мм','—','4 / 6'),('Наружный диаметр колец поз. 7 / поз. 8, мм','—','30 / 26')]
    trace('Справочные размеры и адреса групп',598,221)
    for x in (380,655,733,815):need(exact((x,229),(x,329),.30),'table columns')
    for i in range(11):need(exact((380,229+10*i),(815,229+10*i),.30),'table rows')
    for i,row in enumerate(tab):
        for tx,x in zip(row,(517.5,694,774)):trace(tx,x,234+10*i)
    for tx in ('1. * Размеры для справок.','2. Поз. 2-4 — левая группа, поз. 5-8 — правая.','3. Поз. 7 и 8 — два самостоятельных кольца.','4. Материал, посадки, способ крепления, нагрузки,','    допуски и технология не заданы.','5. Деталировки не входят в комплект.','6. Учебная сборка. Не для производства.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-55,-50,2,7),density(A,-46,-43,11,14),density(A,-44,-41,16,18),density(A,-37,-35,26,30),density(B,-44,-40,11,16),density(B,-35,-33,30,37),density(B,-41,-38,18,20),density(B,-40,-38,22,26)]
    need(all(x>.060 for x in mat),('actual material hatch',mat))
    void=[density(A,-31,-27,20,30),density(B,-30,-26,20,35)]
    need(all(x<.012 for x in void),('true void not hatched',void))
    return {'native_vector_raster_segments':counts,'dense_raster_points':dense,'addressed_reference_dimensions':7,'actual_extension_checks':len(ext),'section_arrows':4,'position_leaders':8,'table_cells':30,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0322.step';pdf=ROOT/'SPURV-0322.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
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
        for label in ('base_length','base_left_bore','base_right_bore','left_pad_height','sleeve_flange','sleeve_step','insert_step','inner_bore','right_pad_height','tube_outside','tube_height','ring_low_height','ring_up_dia','ring_up_height','equal_rings','insert_gap','insert_overlap','ring_gap','ring_overlap','swap_rings','tube_shift','group_swap','pad_left_shift','missing_ring','swap_ring_names','extra_ring'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('base_unhatched','ring_unhatched','removed_sections','wrong_length','wrong_spacing','wrong_y_spacing','wrong_cut_A_station','wrong_cut_B_station','reverse_A','reverse_B','missing_position','wrong_ring_tip','wrong_position','wrong_table','false_fit_table','false_authority'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,a,d,g,gs),label)
        for label in ('wrong_section','false_BCH','wrong_position','wrong_quantity'):
            b=t/'bad-spec.pdf';specification(b,label);reject(lambda:check_spec(b,cp,op,g),label)
        b=t/'bad.csv';spec_csv(b,'wrong_quantity');reject(lambda:check_spec(sp,b,op,g),'wrong CSV quantity')
        b=t/'bad-occ.csv';occurrences_csv(b,'missing');reject(lambda:check_spec(sp,cp,b,g),'missing occurrence CSV')
        # Actual masked contour, hatch and position dot (not metadata).
        for label,clip in [('masked contour',(79,144,86,146)),('masked ring hatch',(609,92,615,102)),('masked position dot',(655,96,657,98))]:
            b=t/'physical-mask.pdf';q=fitz.open(pdf); pg=q[0]; pg.draw_rect(fitz.Rect(*(v*U for v in clip)),color=None,fill=(1,1,1),overlay=True);q.save(b);q.close();reject(lambda:check_pdf(b,a,d,g,gs),label)
        for orig,fn in [(pdf,lambda p:render(step,p)),(sp,specification),(cp,spec_csv),(op,occurrences_csv)]:
            b=t/orig.name;fn(b);need(sha(b)==sha(orig),'exact replay '+orig.name)
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'specification':spec,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,sp,cp,op,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
