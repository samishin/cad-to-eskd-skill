"""Independent XCAF occurrences/contact, symbolic weld and actual PDF proof."""
import math,json,hashlib,tempfile,csv,copy
from pathlib import Path
from itertools import combinations
import fitz,cadquery as cq
from geometry import ROOT,R,read_occurrences,views,make_model,closed_loops,V
from drawing import render,specification,spec_csv,occurrences_csv,F,T,D,E,B
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U,CAP
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from sheet_style import FONT
pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
from pdf_view_arrows import view_arrow_at
from centerlines import check_raster_cross
from glyph_audit import review_layer_pair
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='3baf2dc89525577639291bd2189b94e45f90dd522272cc120180fb0dbca09aac'
def neq(a,b,t=.0004):return abs(a-b)<t
def groups_ok(r):
    assert not r['manufacturing_release_allowed']
    q=r['author_training_weld_conditions'];gs=q['groups']
    assert q['standard']=='ГОСТ 5264-80' and q['type']=='Т1' and q['leg_mm']==6 and q['no_bead_in_STEP'] and not q['manufacturing_approval']
    assert len(gs)==2 and len({g['number'] for g in gs})==2,'do not merge differing technical requirements even with same type/leg'
    assert [g['number'] for g in gs]==[1,2] and all(g['leg_mm']==6 and g['identical_joint_count']==2 for g in gs)
    assert [g['kind'] for g in gs]==['continuous','chain_intermittent']
    assert gs[0]['technical_requirements']!=gs[1]['technical_requirements']
    assert [g['face_direction'] for g in gs]==[[-1,0,1],[1,0,1]]
    assert gs[1]['length_mm']==30 and gs[1]['pitch_mm']==50
    assert [(j['id'],j['rail'],j['crossbar'],j['x'],j['z'],j['intervals']) for g in gs for j in g['joints']]==[
       ('W1a','P1_RAIL_NEAR','P2_CROSS_LEFT',42,6,[[0,100]]),('W1b','P1_RAIL_FAR','P2_CROSS_LEFT',42,6,[[160,260]]),
       ('W2a','P1_RAIL_NEAR','P2_CROSS_RIGHT',138,6,[[10,40],[60,90]]),('W2b','P1_RAIL_FAR','P2_CROSS_RIGHT',138,6,[[170,200],[220,250]])]
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision changed';groups_ok(R)
    inv=read_inventory(Path(path))
    assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,4,4),'XCAF hierarchy/count'
    a,d=read_occurrences(path)
    vals={'P1_RAIL_NEAR':(0,180,0,100,0,6),'P1_RAIL_FAR':(0,180,160,260,0,6),'P2_CROSS_LEFT':(42,48,0,260,6,40),'P2_CROSS_RIGHT':(132,138,0,260,6,40)}
    assert set(d)==set(vals)
    leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
    assert set(leaves)==set(vals) and len({tuple(q['address_xcaf']) for q in leaves.values()})==4
    defs={}
    for n,b in vals.items():
        sh=d[n];assert sh.isValid() and len(sh.Solids())==1
        rail=n.startswith('P1'); vol=180*100*6-2*math.pi*16*6 if rail else 6*260*34-2*math.pi*25*6
        assert neq(sh.Volume(),vol),'volume'
        bb=sh.BoundingBox();assert all(neq(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),b)),('occurrence address',n)
        mat=leaves[n]['world_matrix_mm'];assert all(neq(mat[i][j],(int(i==j) if j<3 or i==3 else (b[0],b[2],b[4])[i])) for i in range(4) for j in range(4))
        defs.setdefault(leaves[n]['definition_label'],[]).append(n[:2])
        cyl=[]
        for f in sh.Faces():
            if f.geomType()=='CYLINDER':
                c=f._geomAdaptor().Cylinder();p=c.Axis().Location();z=c.Axis().Direction();b0=f.BoundingBox()
                if rail:cyl.append((c.Radius(),p.X(),p.Y(),abs(z.Z()),b0.zmin,b0.zmax,f.Area()))
                else:cyl.append((c.Radius(),p.Y(),p.Z(),abs(z.X()),b0.xmin,b0.xmax,f.Area()))
        exp=[(4,x,b[2]+50,1,0,6,48*math.pi) for x in (15,165)] if rail else [(5,y,25,1,b[0],b[1],60*math.pi) for y in (50,210)]
        assert len(cyl)==2
        for row in exp:assert sum(all(neq(x,y) for x,y in zip(row,q)) for q in cyl)==1,('analytic hole',n,row)
    assert sorted(defs.values())==[['P1','P1'],['P2','P2']]
    contact=[]
    for n,m in combinations(vals,2):
        s,t=d[n],d[m];assert s.intersect(t).Volume()<1e-6,'solid overlap'
        if n[:2]!=m[:2]:
            a0=[f for f in s.Faces() if f.geomType()=='PLANE' and neq(f.BoundingBox().zmin,6) and neq(f.BoundingBox().zmax,6)]
            b0=[f for f in t.Faces() if f.geomType()=='PLANE' and neq(f.BoundingBox().zmin,6) and neq(f.BoundingBox().zmax,6)]
            area=sum(x.intersect(y).Area() for x in a0 for y in b0)
            assert neq(area,600),('nominal contact area',n,m,area);contact.append((n,m,area))
    probes=0
    for g in R['author_training_weld_conditions']['groups']:
        side=g['face_direction'][0]
        for j in g['joints']:
            rail,cross=d[j['rail']],d[j['crossbar']];x=j['x']
            for start,end in j['intervals']:
                for y in (start+.2,(start+end)/2,end-.2):
                    for sh,p,w in ((rail,(x,y,5.8),True),(cross,(x-side*.2,y,6.2),True),(cross,(x+side*.2,y,6.2),False),(rail,(x+side*.2,y,6.2),False),(rail,(x,y,3),True)):
                        assert sh.isInside(V(*p),1e-6)==w,('physical joint/access/back occlusion',j['id'],p,w);probes+=1
    v=views(a,d)
    assert len(v[4][1])==3 and set(v[4][1])=={'P1_RAIL_NEAR','P2_CROSS_LEFT','P2_CROSS_RIGHT'}
    return a,d,{'actual_views':v,'contacts':contact,'volume_mm3':sum(sh.Volume() for sh in d.values()),'XCAF_leaf_count':4,'XCAF_definition_count':2,'analytic_holes':8,'joint_probes':probes,'pair_count':6}
def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];m=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/m)) if m else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,a,d,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1 and not doc.is_repaired
        p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0247 СБ',name='Рама контрольная',scale='1:1',material='',revision='01')
        def txt(r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
        dr=p.get_drawings(extended=True);widths={};hatch={}
        for q in dr:
            if q['type'] not in ('s','fs') or q.get('color')!=(0.,0.,0.):continue
            w=round(q['width']/U,3);assert w>=.30,('paper minimum width',w);widths[w]=widths.get(w,0)+1
            if q['level']>0:assert w==.30;hatch[w]=hatch.get(w,0)+1
        assert hatch.get(.3,0)==363+2*359,'3 actual section hatches'
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for q in dr if lo<=(q.get('width') or 0)/U<=hi and q.get('color')==(0.,0.,0.) and q['level']==0 for it in q.get('items',[]) if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.295,.305);bold=lines(.79,.81)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for q in dr:
            if q['type']=='f' and q.get('fill')==(0.,0.,0.):
                pp=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in q['items'] if it[0]=='l']
                if pp:arrows.append([z for pair in pp for z in pair])
        def tri(pp):return sum(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;x,y=t[0]-dx*2.7,t[1]-dy*2.7
            assert tri([t,(x-.55*dy,y+.55*dx),(x+.55*dy,y-.55*dx)])==1,'dimension arrow shape'
        pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*1.5),round(y*U*1.5)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        v=g['actual_views'];counts=[]
        for view,fn in zip((*v[:4],v[4][0]),(F,T,D,E,B)):
            ps=[]
            for row in view['sharp']+view['silhouette']:
                for aa,bb in zip(row,row[1:]):
                    aa,bb=fn(aa),fn(bb);n=max(1,math.ceil(math.dist(aa,bb)/2));ps.extend((aa[0]+(bb[0]-aa[0])*(i+.5)/n,aa[1]+(bb[1]-aa[1])*(i+.5)/n) for i in range(n))
            assert all(any(pointdist(q,x,y)<.07 for x,y in thick) for q in ps),'actual HLR contour missing'
            assert sum(ink(*q) for q in ps)/len(ps)>.98,'raster HLR';counts.append(len(ps))
        for q in ((620,237),(645,214),(735,214)):
            assert any(ink(q[0]+dx/4,q[1]+dy/4) for dx in range(-5,6) for dy in range(-5,6)),('hatch point',q)
        for q in ((610,220),(680,220),(740,220)):assert not ink(*q),'hatch void'
        for tip,di in (((220,116),(0,-1)),((246,90),(-1,0))):view_arrow_at(p,tip,di)
        for tip in ((47,400),(253,400)):
            x,y=tip;assert exact((x-3,y),(x+3,y),bold) and exact((x,y+9),tip,thin);arrow_at(tip,(0,-1))
        for x in (15,165):
            for y in (50,210):
                for f,point in ((T,(x,y)),(D,(x,-y))):
                    cx,cy=f(point);assert exact((cx-7,cy),(cx+7,cy),thin) and exact((cx,cy-7),(cx,cy+7),thin)
        for y in (50,210):
            cx,cy=E((y,25));assert exact((cx-8,cy),(cx+8,cy),thin) and exact((cx,cy-8),(cx,cy+8),thin)
        for aa,bb,label,clip in [((60,145),(240,145),'180*',(120,136,180,146)),((45,70),(45,110),'40*',(37,79,46,99)),((35,165),(35,425),'260*',(27,275,36,315)),((60,53),(102,53),'42±0,1',(66,44,96,54)),((60,37),(192,37),'132±0,1',(111,28,141,38)),((261,265),(261,325),'60±0,1',(253,275,262,315))]:
            assert exact(aa,bb,thin) and txt(clip)==label,('dimension',label,txt(clip));arrow_at(aa,(aa[0]-bb[0],aa[1]-bb[1]));arrow_at(bb,(bb[0]-aa[0],bb[1]-aa[1]))
        # GOST 2.307-2011 5.10: each actual extension passes line by 2 mm. 5.11: four selected contour pairs plus adjacent dimension pair.
        for aa,bb in [((60,110),(60,147)),((240,110),(240,147)),((102,70),(43,70)),((60,110),(43,110)),((60,165),(33,165)),((60,425),(33,425)),((60,104),(60,51)),((102,70),(102,51)),((60,104),(60,35)),((192,70),(192,35)),((240,265),(263,265)),((240,325),(263,325))]:assert exact(aa,bb,thin),'actual extension'
        for aa,bb,rr,ss,gap in [((60,145),(240,145),(60,110),(240,110),35),((45,70),(45,110),(60,104),(60,110),15),((35,165),(35,425),(60,165),(60,265),25),((60,53),(102,53),(102,70),(108,70),17)]:
            axis=1 if aa[1]==bb[1] else 0
            assert exact(aa,bb,thin) and exact(rr,ss,thick) and abs(aa[axis]-rr[axis])==gap and gap>=10,'physical selected outer gap'
        assert exact((60,53),(102,53),thin) and exact((60,37),(192,37),thin),'adjacent dimension gap 16'
        for tip,bend,end,label,box in [((225+4/math.sqrt(2),375+4/math.sqrt(2)),(250,432),(321,432),'4отв.⌀8±0,1',(250,425,321,433)),((760+5/math.sqrt(2),85-5/math.sqrt(2)),(779,63),(826,63),'4отв.⌀10±0,1',(779,55,826,64))]:
            assert exact(tip,bend,thin) and exact(bend,end,thin) and txt(box)==label,('mount leader',label,txt(box));arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        # Conditional hidden seam segment lengths, exact gaps, no ghost stubs.
        for x,intervals in ((392,[(0,100),(160,260)]),(488,[(10,40),(60,90),(170,200),(220,250)])):
            act=sorted((min(a[1],b[1]),max(a[1],b[1])) for a,b in thin if abs(a[0]-x)<.05 and abs(b[0]-x)<.05 and 164.9<=min(a[1],b[1]) and max(a[1],b[1])<=425.1)
            exp=[]
            for l,r in intervals:
                n=6 if x==488 else round((r-l+1.5)/6);dd=(r-l-1.5*(n-1))/n
                exp.extend((165+l+i*(dd+1.5),165+l+i*(dd+1.5)+dd) for i in range(n))
            assert len(act)==len(exp) and all(neq(a,c,.05) and neq(b,d,.05) for (a,b),(c,d) in zip(act,exp)),('unbroken/hidden seam pattern',x,act)
        for x,y in [(102,335),(102,375),(102,250),(102,215),(198,400),(198,345)]:
            assert any(pointdist((x,y),a,b)<.06 for a,b in thick),'weld path not on actual feature'
        for tip,bend,end,number,reverse,full,inter,num_box in [
            ((102,375),(116,307),(190,307),1,False,True,False,(115,326,126,334)),
            ((102,215),(124,283),(157,283),1,False,False,False,(132,275,150,283)),
            ((198,400),(255,383),(335,383),2,False,True,True,(220,382,232,391)),
            ((488,350),(534,365),(555,365),2,True,False,False,(537,365,552,374))]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),'weld address/shelf'
            dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m;base=(tip[0]-2.9*dx,tip[1]-2.9*dy)
            assert tri([tip,base,(base[0]-.85*dy,base[1]+.85*dx)])==1 and tri([tip,base,(base[0]+.85*dy,base[1]-.85*dx)])==0,'one-sided leader arrow'
            assert txt(num_box)=='№'+str(number),('group no/side',number,txt(num_box))
            if full:
                y=bend[1]-1.5;x=bend[0]+2;tag='ГОСТ 5264-80-Т1-'
                assert txt((x-.3,y-5,end[0]+1,y+1))==('ГОСТ5264-80-Т1-6-3050' if inter else 'ГОСТ5264-80-Т1-6'),'full seam code'
                x+=pdfmetrics.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
                assert all(exact(aa,bb,thin) for aa,bb in [((x,y),(x,y-3.5)),((x,y-3.5),(x+3.5,y)),((x+3.5,y),(x,y))]),'leg symbol'
                x+=4.5+pdfmetrics.stringWidth('6','Drawing',3.5*U/CAP)/U
                if inter:
                    x+=pdfmetrics.stringWidth('-30','Drawing',3.5*U/CAP)/U+1
                    assert exact((x,y),(x+3.5/math.sqrt(3),y-3.5),thin),'chain intermittent slash'
        # Table cells and separately authorized technical conditions.
        for row,values in enumerate((('Поз. 1','Ø8','15±0,1','50±0,1'),('Поз. 1','Ø8','165±0,1','50±0,1'),('Поз. 1','Ø8','15±0,1','210±0,1'),('Поз. 1','Ø8','165±0,1','210±0,1')),1):
            for l,r,t in zip((45,90,160,230),(90,160,230,310),values):assert txt((l,458+9*row,r,458+9*(row+1)))==''.join(t.split())
        for row,values in enumerate((('2','10','50±0,1','25±0,1'),('2','10','210±0,1','25±0,1')),1):
            for l,r,t in zip((565,610,670,730),(610,670,730,830),values):assert txt((l,287+9*row,r,287+9*(row+1)))==t
        for row,values in enumerate((('1','42','0–100','0–100'),('1','42','160–260','160–260'),('2','138','0–100','10–40;60–90'),('2','138','160–260','170–200;220–250')),1):
            for l,r,t in zip((565,593,653,730),(593,653,730,830),values):assert txt((l,361+9*row,r,361+9*(row+1)))==t
        assert txt((650,457,835,466))=='3.№2—двапрерывистыхшва,сторона+X.'
        assert 'шаг50вкаждом' in txt((650,466,835,474))
        assert txt((650,521,835,529))=='8.X/Yотлевогонижнегоуглаплана;Zотниза.'
        assert txt((121,58,161,66))=='2'
        return {'contour_points':counts,'paper_widths_mm':widths,'section_hatch_groups':3,'physical_weld_shelf_addresses':4,'hidden_seam_dash_groups':6,'vector_single_half_arrows':4,'mount_centers':10,'dimension_labels':6,'mount_weld_table_cells':40,'extensions_mm':[2]*12,'selected_contour_and_dimension_gaps_mm':[35,15,25,17,16],'mount_leader_count':2}
def check_spec(path,cc,oc):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1
        p=doc[0];verify_form2(p,R['designation'],R['name'])
        def txt(r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
        for i,row in enumerate(R['parts']):
            y=60+8*i
            for l,r,t in ((32,40,str(row['position'])),(40,110,row['designation']),(110,173,''.join(row['name'].split())),(173,183,str(row['quantity']))):assert txt((l,y,r,y+8))==t,('spec row',i,t,txt((l,y,r,y+8)))
        assert not txt((32,76,183,244)),'phantom part rows'
    def read(q):return list(csv.reader(open(q,encoding='utf-8-sig'),delimiter=';'))
    assert read(cc)[1:]==[[str(p['position']),'Детали',p['designation'],p['name'],str(p['quantity'])] for p in R['parts']]
    assert read(oc)[1:]==[[str(p['position']),n,p['designation']] for p in R['parts'] for n in p['occurrences']]
def main(full=True):
    step=ROOT/'SPURV-0247.step';pdf=ROOT/'SPURV-0247.pdf';sp=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv'
    a,d,g=check_model(step);p=check_pdf(pdf,a,d,g);check_spec(sp,cc,oc)
    print('positive',p,flush=True)
    glyph={f.name:review_layer_pair(f,f) for f in (pdf,sp)};assert all(not q['overlap_cases'] for q in glyph.values());(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
    results=[]
    def negative(n,fn):
        try:fn()
        except (AssertionError,ValueError) as e:results.append({'test':n,'status':'rejected','reason':str(e)[:250]});print(n,'rejected',flush=True)
        else:raise AssertionError(('accepted negative',n))
    with tempfile.TemporaryDirectory() as td0:
        td=Path(td0);st=td/'x.step';pp=td/'x.pdf';ss=td/'s.pdf';ccc=td/'s.csv';occ=td/'o.csv'
        render(step,pp);specification(ss);spec_csv(ccc);occurrences_csv(occ)
        assert all(sha(a)==sha(b) for a,b in ((pdf,pp),(sp,ss),(cc,ccc),(oc,occ))),'exact replay'
        if full:
            for n in ('rail_hole_d','rail_hole_x','cross_hole_d','cross_hole_y','missing_rail','rail_shift','missing_crossbar','swap_crossbars','cross_shift','cross_lift','extra_bead'):
                make_model(st,n);negative('CAD_'+n,lambda:check_model(st))
            for n in ('wrong_weld_address','swap_weld_texts','merge_group','wrong_face_side','wrong_reverse_side','double_arrow','wrong_type','wrong_leg','wrong_pitch_length','wrong_chain_symbol','wrong_pitch','missing_segment','continuous_hidden','ghost_segment','wrong_tt_group','wrong_face_authority','wrong_gabarit','wrong_position','missing_hatch','wrong_origin'):
                render(step,pp,n);negative('PDF_'+n,lambda:check_pdf(pp,a,d,g))
            for n in ('wrong_quantity','fake_weld_part','form2_org_placeholder','form2_wrong_count'):
                specification(ss,n);negative('spec_'+n,lambda:check_spec(ss,cc,oc))
            req=copy.deepcopy(R);req['author_training_weld_conditions']['groups'][1]['number']=1
            negative('authority_merge_same_type_leg_different_TT',lambda:groups_ok(req))
    g={k:v for k,v in g.items() if k!='actual_views'}
    report={'status':'pass','model':g,'pdf':p,'specification':{'format':'A4','positions':2,'quantity':[2,2]},'glyph':glyph,'exact_pdf_spec_and_csv_replay':True,'negative_count':len(results),'negative_results':results,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results))
if __name__=='__main__':main('--light' not in __import__('sys').argv)
