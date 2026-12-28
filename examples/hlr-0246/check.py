"""Independent XCAF/BRep/PDF/specification audit; nominal assembly only."""
from geometry import *
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,U,LEADS
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from centerlines import check_cross,check_raster_cross
from pdf_glyph_collision_screen import screen as glyph_screen
from pdf_paper_line_width_screen import screen as paper_screen
import fitz,numpy as np,tempfile,itertools,csv,re
from collections import Counter
REQHASH='4732fe76c6fac14cc6048b5572b6f5735056a10b72a75f5daf4e9a3547036745'
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    a,d=read_occurrences(path);assert a.name=='SPURV_0246'
    pincenters=[(38,0),(-19,19*math.sqrt(3)),(-19,-19*math.sqrt(3))]
    pos={'P1_BASE':(0,0,0),'P2_COVER':(0,0,18),'P3_RING':(0,0,14),'P4_KEY':(-3,35,15)}
    ext={'P1_BASE':(-50,50,-50,50,0,18),'P2_COVER':(-48,48,-48,48,18,26),'P3_RING':(-30.8,30.8,-30.8,30.8,14,20),'P4_KEY':(-3,3,35,43,15,21)}
    vol={'P1_BASE':math.pi*(50**2*18-16**2*10-(31**2-20**2)*4-3*3.2**2*10)-6.4*8.4*3,
         'P2_COVER':math.pi*(48**2*8-16**2*8-(31**2-20**2)*2-3*3.2**2*8)-6.4*8.4*3,
         'P3_RING':math.pi*(30.8**2-20.2**2)*6,'P4_KEY':288}
    cylinders={'P1_BASE':[(50,0,0,0,18),(16,0,0,8,18),(20,0,0,14,18),(31,0,0,14,18)],'P2_COVER':[(48,0,0,18,26),(16,0,0,18,26),(20,0,0,18,20),(31,0,0,18,20)],'P3_RING':[(20.2,0,0,14,20),(30.8,0,0,14,20)],'P4_KEY':[]}
    for ns,(x,y) in zip('ABC',pincenters):
        n='P5_PIN_'+ns;pos[n]=(x,y,9);ext[n]=(x-5,x+5,y-5,y+5,9,30);vol[n]=math.pi*(9*17+25*4);cylinders[n]=[(3,x,y,9,26),(5,x,y,26,30)]
        cylinders['P1_BASE'].append((3.2,x,y,8,18));cylinders['P2_COVER'].append((3.2,x,y,18,26))
    assert set(d)==set(ext) and len(d)==7,'named occurrence count and identity'
    assert len(cq.importers.importStep(str(path)).val().Solids())==7,'flattened solid count'
    inv=read_inventory(Path(path))
    assert inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==5 and inv['expanded_leaf_occurrence_count']==7 and not inv['warnings'],'XCAF native tree'
    leaves={v['occurrence_name_observed']:v for v in inv['occurrences'] if v['kind']=='leaf'}
    assert set(leaves)==set(ext),'native XCAF addresses'
    groups={int(n[1]):leaves[n]['definition_label'] for n in leaves}
    assert len(set(groups.values()))==5 and all(groups[int(n[1])]==leaves[n]['definition_label'] for n in leaves),'native XCAF definition grouping'
    assert len(set(tuple(o['address_xcaf']) for o in leaves.values()))==7,'distinct native XCAF occurrence addresses'
    records={}
    for n,ss in d.items():
        assert len(ss.Solids())==1 and ss.isValid(),'valid single solid'
        assert eq(bbox(ss),ext[n]),('occurrence physical placement',n,bbox(ss))
        assert abs(ss.Volume()-vol[n])<1e-4,('independent volume',n)
        M=leaves[n]['world_matrix_mm']
        assert all(eq(M[i],[(1 if i==j else 0) for j in range(3)]+[pos[n][i]]) for i in range(3)),'actual native XCAF matrix'
        act=[]
        for f in ss.Faces():
            if f.geomType()=='CYLINDER':
                cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();bb=f.BoundingBox()
                assert abs(cc.Axis().Direction().Z())>.999999,'actual vertical cylinder'
                act.append((cc.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
            else:assert f.geomType()=='PLANE',('unexpected geometry',n)
        assert len(act)==len(cylinders[n]) and all(eq(x,y) for x,y in zip(sorted(act),sorted(cylinders[n]))),('actual cylindrical address',n,act)
        records[n]={'bbox_mm':bbox(ss),'volume_mm3':ss.Volume(),'analytical_volume_mm3':vol[n],'cylinders':act,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
    # Actual planar rectangular pockets, exact wall positions and depth.
    for n,z in (('P1_BASE',15),('P2_COVER',21)):
        faces=[f for f in d[n].Faces() if f.geomType()=='PLANE']
        assert sum(eq(bbox(f),(-3.2,3.2,34.8,43.2,z,z)) and abs(f.Area()-6.4*8.4)<1e-5 for f in faces)==1,'key pocket planar floor/ceiling'
    for n,m in itertools.combinations(d,2):assert d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m)
    contacts=[('P1_BASE','P2_COVER',(0,46,18)),('P1_BASE','P3_RING',(25,0,14)),('P3_RING','P2_COVER',(25,0,20)),('P1_BASE','P4_KEY',(0,39,15)),('P4_KEY','P2_COVER',(0,39,21))]
    for ns,(x,y) in zip('ABC',pincenters):contacts.append(('P2_COVER','P5_PIN_'+ns,(x+4,y,26)))
    for lo,hi,(x,y,z) in contacts:
        assert d[lo].isInside(V(x,y,z),1e-6) and d[hi].isInside(V(x,y,z),1e-6),'actual nominal contact'
        assert d[lo].isInside(V(x,y,z-.1),1e-6) and d[hi].isInside(V(x,y,z+.1),1e-6)
        assert not d[hi].isInside(V(x,y,z-.1),1e-6) and not d[lo].isInside(V(x,y,z+.1),1e-6)
    # Check actual material and vacancy on each side of nominal radial,
    # peripheral and axial clearances; global collision-free is insufficient.
    probes=[]
    for n,z in (('P1_BASE',16),('P2_COVER',19)):
        for r in (19.9,20.1,20.3,30.7,30.9,31.1):
            probes.append((n,(r,0,z),r<20 or r>31))
            probes.append(('P3_RING',(r,0,z),20.2<r<30.8))
        for x,y,material in ((-3.3,39,True),(-3.1,39,False),(3.1,39,False),(3.3,39,True),(0,34.7,True),(0,34.9,False),(0,43.1,False),(0,43.3,True)):
            probes.append((n,(x,y,z),material))
            probes.append(('P4_KEY',(x,y,z),False))
    for ns,(x,y) in zip('ABC',pincenters):
        pn='P5_PIN_'+ns
        for n,z in (('P1_BASE',12),('P2_COVER',23)):
            for r in (2.9,3.1,3.3):
                probes.append((n,(x+r,y,z),r>3.2));probes.append((pn,(x+r,y,z),r<3))
        probes += [('P1_BASE',(x,y,7.9),True),('P1_BASE',(x,y,8.5),False),(pn,(x,y,8.5),False),(pn,(x,y,9.1),True)]
    assert all(d[n].isInside(V(*p),1e-6)==inside for n,p,inside in probes),'actual nominal clearance probes'
    counts=Counter(int(n[1]) for n in records);assert counts=={1:1,2:1,3:1,4:1,5:3}
    return a,d,{'occurrences':records,'quantities':dict(counts),'xcaf_unique_definitions':5,'xcaf_named_occurrences':7,'pairwise_nonoverlap_count':21,'nominal_contact_witnesses':contacts,'clearance_probes':len(probes),'xcaf_inventory':inv}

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
    def arr(t,d):
        assert any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('physical arrow direction',t,d)
    return exact,arr,dots
def txt(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def check_spec(path,cp,op,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];stamp=verify_form2(p,R['designation'],R['name']);exact,_,_=vectors(p)
        for x in (26,32,40,110,173,183):assert exact((x,5),(x,252)),'physical spec columns'
        for y in [20]+list(range(28,253,8)):assert exact((20,y),(205,y)),'physical spec rows'
        assert txt(p,(20.2,36,26,44))=='А1' and txt(p,(40,36,110,44))=='СПУРВ.0246СБ' and txt(p,(110,36,173,44))=='Сборочныйчертёж','documentation row'
        assert txt(p,(110,28,173,36))=='Документация' and txt(p,(110,52,173,60))=='Детали','sections'
        for i,row in enumerate(R['parts']):
            y=60+i*8;k=i+1
            assert not txt(p,(20.2,y,26,y+8)),'unknown format not invented'
            assert txt(p,(32,y,40,y+8))==str(k),'position cell'
            assert txt(p,(40,y,110,y+8))==row['designation'] and txt(p,(110,y,173,y+8))==row['name'].replace(' ',''),'designation/name row'
            assert txt(p,(173,y,183,y+8))==str(g['quantities'][k]),'actual XCAF qty'
            assert txt(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer'
    with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
    expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',row['designation'],row['name'],str(g['quantities'][k])] for k,row in enumerate(R['parts'],1)]
    assert actual==expect,'CSV specification'
    with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
    assert actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==8
    assert set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0246.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch'
    return {'form2':stamp,'count_rows':5,'named_occurrences':7,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op)}
_CACHE={}
def cv(a,d):
    if id(a) not in _CACHE:_CACHE[id(a)]=views(a,d)
    return _CACHE[id(a)]
def check_pdf(path,a,d,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А1',designation='СПУРВ.0246 СБ',name=R['name'],scale='2:1',material='',revision='01');exact,arr,dots=vectors(p)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def black(x,y):
            a,b=round(x*U*3),round(y*U*3);v=pix.samples_mv
            return min(v[(b+j)*pix.stride+a+i] for i in (-1,0,1) for j in (-1,0,1))<190
        f,t,ac,bc=cv(a,d);counts=[]
        for fn,z in ((F,f),(T,t),(A,ac[0]),(B,bc[0])):
            c=0
            for line in z['sharp']+z['silhouette']:
                for u,v in zip(line,line[1:]):
                    if math.dist(u,v)>1e-8:
                        m,n=fn(u),fn(v);assert exact(m,n,.6),('native full view/section',fn.__name__,u,v)
                        assert black((m[0]+n[0])/2,(m[1]+n[1])/2),'printed native outline';c+=1
            counts.append(c)
        for x in (45,275):
            assert exact((x-3,340),(x+3,340),.8),'A trace';arr((x,340),(0,-1))
        for y in (225,455):
            assert exact((160,y-3),(160,y+3),.8),'B trace';arr((160,y),(-1,0))
        for c in [T((0,0))]+[T((x,y)) for x,y in R['pin']['centres']]:
            assert check_cross(p,c) and check_raster_cross(p,c),'centre cross'
        traces=p.get_texttrace()
        def addr(t,xy):
            assert sum(''.join(chr(c[0]) for c in r['chars'])==t and eq(((r['bbox'][0]+r['bbox'][2])/2/U,(r['bbox'][1]+r['bbox'][3])/2/U),xy,.25) for r in traces)==1,('addressed text',t,xy)
        for n,view,xy,el,end,k in LEADS:
            fn=A if view=='A' else B;pt=fn(xy)
            assert d[n].isInside(V(xy[0],0,xy[1]) if view=='A' else V(0,xy[0],xy[1]),1e-6),'component leader actual BRep'
            assert exact(pt,el,.30) and exact(el,end,.30) and any(eq((x,y),pt,.04) and abs(w-1.2)<.04 for x,y,w in dots),'physical position dot and shelf'
            assert txt(p,((el[0]+end[0])/2-5,el[1]-9,(el[0]+end[0])/2+5,el[1]-0.2))==str(k),'position number'
        # Physical reference circle, 3 named pins, reference gabarit arrows.
        for aa,bb in [((60,158),(260,158)),((38,75),(38,135)),((605,414),(761,414))]:
            assert exact(aa,bb,.30),'dimension line';m=math.dist(aa,bb);u=((aa[0]-bb[0])/m,(aa[1]-bb[1])/m);arr(aa,u);arr(bb,(-u[0],-u[1]))
        assert txt(p,(100,145,220,158))=='⌀100*' and txt(p,(28,80,38,130))=='30*' and txt(p,(650,401,720,414))=='39*','reference dimensions'
        for radius,theta,label,distance in ((48,140,'⌀96*',14),(16,220,'⌀32*',22),(38,45,'⌀76*',35)):
            q=math.radians(theta);pt=T((radius*math.cos(q),radius*math.sin(q)));u=(math.cos(q),-math.sin(q));el=(pt[0]+distance*u[0],pt[1]+distance*u[1]);end=(el[0]+(-28 if u[0]<0 else 28),el[1])
            assert exact(pt,el,.30) and exact(el,end,.30),'radial reference leader';arr(pt,(-u[0],-u[1]));addr(label,((el[0]+end[0])/2,el[1]-2.4))
        circ=[dr for dr in p.get_drawings() if eq(tuple(v/U for v in dr['rect']),(84,264,236,416),.002) and abs((dr.get('width') or 0)/U-.30)<.002 and all(it[0]=='c' for it in dr['items'])]
        assert len(circ)==1 and eq([float(v)/U for v in circ[0]['dashes'].split('[')[1].split(']')[0].split()],(8,2,1,2),.002),'physical pitch circle dash'
        assert any('Три оси пальцев' in ''.join(chr(c[0]) for c in r['chars']) for r in traces),'quantity TT'
        # Independent actual painted section masks, distinguish each component.
        def component(x,z,w):
            r=abs(x)
            slot=(w=='A' and abs(x-38)<3.2)
            key=(w=='B' and 34.8<x<43.2)
            if 14<z<20 and 20.2<r<30.8:return 3
            if w=='B' and 15<z<21 and 35<x<43:return 4
            if w=='A' and (9<z<26 and abs(x-38)<3 or 26<z<30 and abs(x-38)<5):return 5
            if 0<z<18 and r<50 and not (r<16 and z>8 or 20<r<31 and z>14 or key and z>15 or slot and z>8):return 1
            if 18<z<26 and r<48 and not(r<16 or 20<r<31 and z<20 or slot or key and z<21):return 2
            return 0
        h={}
        for w,fn in [('A',A),('B',B)]:
            for k,sg,pitch in ((1,1,4),(2,-1,4),(3,1,6),(4,1,4),(5,1,4),(0,1,4)):
                hits=0;number=0
                for x in np.arange(-49,49,.9):
                    for z in np.arange(.8,29.3,.7):
                        px,py=fn((x,z));py=(round((px+py)/pitch)*pitch-px) if sg==1 else (px-(round((px-py+594)/pitch)*pitch-594));z=(fn((0,0))[1]-py)/4
                        if not .6<z<29.4:continue
                        if {component(x+dx,z+dz,w) for dx in (-.35,0,.35) for dz in (-.35,0,.35)}!={k}:continue
                        hits+=black(px,py);number+=1
                if k in ((4,) if w=='A' else (5,)):assert number==0;continue
                assert number>5,('nonvacuous hatch region',w,k,number)
                ratio=hits/number
                assert ratio>.95 if k in (1,2,3) else ratio<.16,('actual hatch role',w,k,number,ratio)
                h[w+str(k)]={'samples':number,'black_ratio':ratio}
        return {'form1':stamp,'native_HLR_segment_counts':counts,'position_leaders':5,'hatch':h,'manufacturing_release_allowed':False}

def main():
    step=ROOT/'SPURV-0246.step';pdf=ROOT/'SPURV-0246.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
    a,d,g=check_model(step);out=check_pdf(pdf,a,d,g);spec=check_spec(sp,cp,op,g);cases=[]
    for src,stem in ((pdf,'assembly'),(sp,'specification')):
        gly=glyph_screen(src,600);assert gly['state']=='NO_SELECTED_INK_OVERLAP' and not gly['findings'],gly
        paper=paper_screen(src);assert paper['pages'][0]['candidate_paths_below']==0,paper
        (ROOT/(stem+'-glyph-audit.json')).write_text(json.dumps(gly,ensure_ascii=False,indent=2)+'\n')
        (ROOT/(stem+'-paper-audit.json')).write_text(json.dumps(paper,ensure_ascii=False,indent=2)+'\n')
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for m in ['key_pocket_shift','socket_floor','cover_bore_shift','ring_radius','ring_height','ring_shift','key_clearance_shift','key_interference','key_wrong_sector','pin_missing','swap_pins','pin_shift','pin_lift','extra_pin','duplicate_definition']:
            q=tmp/'neg.step';make_model(q,m)
            try:check_model(q)
            except Exception as e:cases.append({'case':'STEP '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED STEP '+m)
        for m in ['hatched_pin','hatched_key','base_unhatched','ring_unhatched','same_hatch','section_only','wrong_gabarit','wrong_pitch','reverse_cut','reverse_B','missing_position','wrong_ring_tip','wrong_position','wrong_note']:
            q=tmp/'neg.pdf';render(step,q,m)
            try:check_pdf(q,a,d,g)
            except Exception as e:cases.append({'case':'PDF '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED PDF '+m)
        for m in ('wrong_section','wrong_position','wrong_quantity','false_BCH','form2_old_height'):
            q=tmp/'spec.pdf';specification(q,m)
            try:check_spec(q,cp,op,g)
            except Exception as e:cases.append({'case':'SPEC '+m,'rejected':True,'reason':str(e)})
            else:raise AssertionError('ACCEPTED SPEC '+m)
        q=tmp/'bad.csv';spec_csv(q,'wrong_quantity')
        try:check_spec(sp,q,op,g)
        except Exception as e:cases.append({'case':'CSV wrong qty','rejected':True,'reason':str(e)})
        else:raise AssertionError('ACCEPTED CSV')
        q=tmp/'occ.csv';occurrences_csv(q,'missing')
        try:check_spec(sp,cp,q,g)
        except Exception as e:cases.append({'case':'CSV missing occurrence','rejected':True,'reason':str(e)})
        else:raise AssertionError('ACCEPTED CSV occurrence')
        for q,src,gen in [(tmp/'repeat.pdf',pdf,lambda p:render(step,p)),(tmp/'repeat-spec.pdf',sp,specification),(tmp/'repeat.csv',cp,spec_csv),(tmp/'repeat-occ.csv',op,occurrences_csv)]:gen(q);assert sha(q)==sha(src),'exact replay'
    report={'status':'pass','geometry':g,'pdf':out,'specification':spec,'negatives':cases,'negative_count':len(cases),'exact_pdf_repeat':True,'exact_spec_csv_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(cases))
if __name__=='__main__':main()
