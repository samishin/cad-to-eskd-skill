"""Independent true cone/slot CAD and actual vector/raster A1 witnesses."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,views,model,closed_loops
from drawing import render,F,T,D,A,B,C
from sheet_style import U
from paper_form1_layout import verify_form1
from centerlines import check_raster_cross
from pdf_dimension_spacing import inspect as spacing_inspect
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='b43a798975545a3c95a7330d973520bbef0ad457595dca7b1dd752e5915e66ca'
def near(a,b,t=.0004):return abs(a-b)<t
_VIEW_CACHE=None
def cached_views(s):
    global _VIEW_CACHE
    if _VIEW_CACHE is None or _VIEW_CACHE[0] is not s:_VIEW_CACHE=(s,views(s))
    return _VIEW_CACHE[1]
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    R,r,h=12,5,7;Q,q,k=15,6,9/math.sqrt(3);a=9
    overlap=(R**3*math.acos(a/R)-2*a*R*math.sqrt(R**2-a*a)+a**3*math.log((R+math.sqrt(R**2-a*a))/a))/3
    slot=(65*10+math.pi*25/2)*10
    v1=math.pi*r*r*24+math.pi*h*(R*R+R*r+r*r)/3-math.pi*r*r*h
    v2=math.pi*q*q*24+math.pi*k*(Q*Q+Q*q+q*q)/3-math.pi*q*q*k
    vol=126*80*24-slot-v1-v2+overlap
    assert near(s.Volume(),vol),'analytic independent intersection volume'
    bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,126,0,80,0,24))),'bounding box'
    area1=math.pi*(R+r)*math.hypot(h,R-r)-math.sqrt(2)*(R*R*math.acos(a/R)-a*math.sqrt(R*R-a*a))
    area2=math.pi*(Q+q)*math.hypot(k,Q-q)
    cone=[];cyl=[]
    for f in s.Faces():
        b=f.BoundingBox();g=f._geomAdaptor()
        if f.geomType()=='CONE':
            c=g.Cone();p=c.Axis().Location();d=c.Axis().Direction();cone.append((c.SemiAngle(),c.RefRadius(),p.X(),p.Y(),p.Z(),d.Z(),b.zmin,b.zmax,f.Area()))
        if f.geomType()=='CYLINDER':
            c=g.Cylinder();p=c.Axis().Location();d=c.Axis().Direction();cyl.append((c.Radius(),p.X(),p.Y(),abs(d.Z()),b.zmin,b.zmax,f.Area()))
    ce=[(math.pi/4,5,42,28,17,1,17,24,area1),(math.pi/3,15,94,57,0,-1,0,k,area2)]
    cy=[(5,42,28,1,0,17,math.pi*10*17),(6,94,57,1,k,24,math.pi*12*(24-k)),(5,65,42,1,14,24,math.pi*5*10)]
    for actual,exp in ((cone,ce),(cyl,cy)):
        assert len(actual)==len(exp),('exact analytic surface types',len(actual),len(exp))
        for row in exp:
            ix=[i for i,x in enumerate(actual) if all(near(a,b) for a,b in zip(row,x))]
            assert len(ix)==1,('addressed analytic surface',row);actual.pop(ix[0])
    count=0
    def inside(p,want):
        nonlocal count
        assert s.isInside(cq.Vector(*p),1e-6)==want,('material/void',p,want);count+=1
    for z in (.2,5,10,16.8,17.2,20.8,21.2,23.8):
        rr=5 if z<=17 else z-12
        for ang in (0,45,90,135,180,225,270,315):
            t=math.radians(ang)
            for rad in (rr-.15,rr+.15):
                x,y=42+rad*math.cos(t),28+rad*math.sin(t)
                inside((x,y,z),rad>rr and not (z>14 and 37<y<47 and x<65))
    for z in (.2,2,5,k-.15,k+.15,12,23.8):
        rr=15-z*math.sqrt(3) if z<k else 6
        for ang in (0,45,90,135,180,225,270,315):
            t=math.radians(ang)
            for rad in (rr-.15,rr+.15):inside((94+rad*math.cos(t),57+rad*math.sin(t),z),rad>rr)
    for x in (4,20,60):
        for y in (37.2,42,46.8):
            inside((x,y,13.8),True);inside((x,y,14.2),False)
    for ang in (-85,-45,0,45,85):
        t=math.radians(ang)
        for rad in (4.8,5.2):
            inside((65+rad*math.cos(t),42+rad*math.sin(t),20),rad>5)
    for z,w in ((20.8,True),(21.2,False)):inside((42,36.9,z),w)
    inside((42,37.1,13.8),True);inside((42,37.1,14.2),False)
    g=cached_views(s);assert [len(closed_loops(v['section'])) for v in g[3:]]==[2,2,2]
    return s,{'volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'cone_slot_overlap_mm3':overlap,'cone1_clipped_area_mm2':area1,'cone2_area_mm2':area2,'actual_analytic_surfaces':5,'material_void_probes':count,'section_loops':[2,2,2],'manufacturing_release_allowed':False}
def pointdist(q,a,b):
    x,y=q;dx=b[0]-a[0];dy=b[1]-a[1];m=dx*dx+dy*dy
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/m)) if m else 0
    return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)
def grid_for(ss):
    grid={}
    for l,r in ss:
        for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
            for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
    def near(q):
        i,j=math.floor(q[0]/5),math.floor(q[1]/5)
        return any(pointdist(q,a,b)<.07 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0244',name='Плита контрольная',scale='2:1',material='',revision='01')
        def txt(r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
        dr=p.get_drawings(extended=True);widths={};hatch={}
        for q in dr:
            if q['type'] not in ('s','fs') or q.get('color')!=(0.,0.,0.):continue
            w=round(q['width']/U,3);assert w>=.30,('paper minimum width',w);widths[w]=widths.get(w,0)+1
            if q['level']>0:assert w==.30,'hatch width';hatch[w]=hatch.get(w,0)+1
        assert hatch.get(.3,0)==1089,'3 actual clip hatch groups'
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for q in dr if lo<=(q.get('width') or 0)/U<=hi and q.get('color')==(0.,0.,0.) for it in q.get('items',[]) if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.295,.305);bold=lines(.79,.81);rough_main=lines(.445,.455)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for q in dr:
            if q['type']=='f' and q.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in q['items'] if it[0]=='l']
                if pts:arrows.append([z for pair in pts for z in pair])
        def triangle(pp):assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('physical arrow/datum triangle',pp)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;triangle([t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)])
        pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*1.5),round(y*U*1.5);return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        nearline=grid_for(thick);counts=[]
        for view,fn in zip(cached_views(s),(F,T,D,A,B,C)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/.8));points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(nearline(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        def dark(q,r=1.5):
            x,y=q;l,t,rr,bb=[round(v*U*1.5) for v in (x-r,y-r,x+r,y+r)];return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        for q in ((380,120),(570,120),(380,260),(475,260),(380,380),(500,380)):assert dark(q)>3,('missing hatch',q)
        for q in ((438,135),(430,242),(410,262),(469,380)):assert dark(q,.5)==0,('hatch in void',q)
        for tip,di in [(q,(0,-1)) for q in ((39,433),(313,433))]+[(q,(-1,0)) for q in ((134,317),(134,500),(238,317),(238,500))]:
            x,y=tip;dx,dy=di;assert exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),bold) and exact((x-9*dx,y-9*dy),tip,thin)
            arrow_at(tip,di)
        dims=[((50,306),(302,306),'126±0,2',(150,296,210,307)),((35,235),(35,283),'24±0,2',(28,243,37,275)),((35,44),(35,204),'80±0,2',(28,105,37,145)),((50,514),(190,514),'70±0,1',(100,505,140,515)),((35,405),(35,489),'42±0,1',(28,430,35.5,465)),((208,395),(208,415),'10±0,1',(201,394,210,417)),((436,232),(436,252),'10±0,1',(429,230,438,254)),((410,82),(458,82),'⌀24±0,1',(418,74,451,83)),((424,170),(444,170),'⌀10±0,1',(418,161,450,171)),((434,445),(494,445),'⌀30±0,1',(445,437,485,446)),((452,347),(476,347),'⌀12±0,1',(447,338,482,348))]
        for a,b,label,r in dims:
            assert exact(a,b,thin) and txt(r)==label,('dimension physical',label,txt(r));arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        # Actual angular arcs and their two tangent arrows are measured from true cone apex.
        angle_proofs=[]
        for ctr,start,sweep,region,label in [((434,126),45,90,(419,86,450,97),'90°±0,5°'),((464,410-2*15/math.sqrt(3)),210,120,(448,422,481,433),'120°±0,5°')]:
            x,y=ctr;pts=[]
            for a0,sign in ((start,-1),(start+sweep,1)):
                a=math.radians(a0);tip=(x+28*math.cos(a),y-28*math.sin(a));pts.append(tip);arrow_at(tip,(-sign*math.sin(a),-sign*math.cos(a)))
                assert nearline(tip),'angle arrow must touch actual generator'
            candidates=[]
            for q in dr:
                if abs((q.get('width') or 0)/U-.30)>.01:continue
                items=q.get('items',[])
                if items and all(i[0]=='c' for i in items):
                    st=tuple(z/U for z in items[0][1]);en=tuple(z/U for z in items[-1][-1])
                    if math.dist(st,pts[0])<.08 and math.dist(en,pts[1])<.08:candidates.append(q)
            assert len(candidates)==1 and txt(region)==label,('true included angle',label,txt(region),len(candidates))
            for a0 in range(start,start+sweep+1,5):a=math.radians(a0);assert ink(x+28*math.cos(a),y-28*math.sin(a))
            angle_proofs.append({'apex_mm':[x,y],'included_angle_deg':sweep,'actual_arc_radius_mm':28})
        # The upper drawing must contain actual clipped rim endpoints but no thick virtual arc inside the top slot.
        for theta in (15,180,225,270,315):
            a=math.radians(theta);assert nearline(T((42+12*math.cos(a),28+12*math.sin(a)))),'preserved O1 mouth'
        for theta in (60,90,120):
            a=math.radians(theta);assert not nearline(T((42+12*math.cos(a),28+12*math.sin(a)))),'invented O1 rim in slot'
        for tip,bend,end,label,r in [(T((42-12/math.sqrt(2),28-12/math.sqrt(2))),(91,464),(69,464),'О1',(68,456,92,465)),(D((94+15/math.sqrt(2),-57-15/math.sqrt(2))),(284,185),(308,185),'О2',(283,177,309,186))]:
            assert nearline(tip) and exact(tip,bend,thin) and exact(bend,end,thin) and txt(r)==label,'actual hole address';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for c in ((134,433),(238,375),(134,100),(238,158),(180,405)):
            for ux,uy in ((1,0),(0,1)):
                hits=[]
                for a,b in thin:
                    if max(abs((v[0]-c[0])*uy-(v[1]-c[1])*ux) for v in (a,b))>.035:continue
                    l,r=sorted(((v[0]-c[0])*ux+(v[1]-c[1])*uy for v in (a,b)))
                    if l<=-.97 and r>=.97:hits.append((l,r))
                assert hits,('center crossing at actual address',c,ux,uy)
            check_raster_cross(p,c)
        triangle([(373,150),(377,150),(375,153)]);assert exact((375,153),(375,159),thin) and txt((371,159,379,167))=='Г'
        triangle([(50,220),(50,224),(47,222)]);assert exact((50,235),(50,219),thin) and exact((47,222),(41,222),thin) and txt((33,218,41,226))=='Д'
        triangle([(278,489),(282,489),(280,492)]);assert exact((280,492),(280,498),thin) and txt((276,498,284,506))=='Е'
        for tip,bend,label in (((416,108),(393,169),'Ra1,6'),((442,252),(467,214),'Ra3,2')):
            assert nearline(tip) and exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));x,y=bend
            assert exact((x-2.5,y-4),(x,y),thin) and exact((x,y),(x+4.5,y-7.8),thin)
            assert txt((x+4,y-8,x+25,y-1))==label
        assert exact((756.25,24),(760,30),rough_main) and exact((760,30),(766.75,18.3),rough_main) and txt((765,19,792,29))=='Ra6,3'
        cols=(642,679,729,779,833);yy=338
        for i,row in enumerate((('Поз.','X,мм','Y,мм','Вход'),('О1','42±0,1','28±0,1','Верх'),('О2','94±0,1','57±0,1','Низ'))):
            for j,label in enumerate(row):assert txt((cols[j]+.4,yy+9*i+.4,cols[j+1]-.4,yy+9*(i+1)-.4))==label
        whole=p.get_text()
        assert 'Верхний паз сообщается только с конусом О1.' in whole and 'Ra 1,6 — обе конические поверхности.' in whole and 'Ra 3,2 — цилиндрические стенки отверстий,' in whole
        for r,label in [((458,57,495,70),'А–А'),((412,201,450,212),'Б–Б'),((412,321,450,333),'В–В')]:assert txt(r)==label
        notes=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if 442<=sp['origin'][1]/U<=524 and 650<sp['origin'][0]/U<654]
        assert len(notes)==11 and all(sp['bbox'][2]/U<835 for sp in notes),'TT above stamp'
        result={'form1_checked':True,'paper_width_histogram':widths,'hatch_width_mm':.30,'hatch_paths':hatch[.3],'hatch_material_witnesses':6,'hatch_void_witnesses':4,'vector_raster_samples':counts,'section_traces':6,'dimension_lines':11,'angle_arcs':angle_proofs,'preserved_partial_rim_witnesses':5,'missing_virtual_rim_witnesses':3,'datum_addresses':3,'actual_center_crosses':5,'coordinate_table_cells':12,'roughness_symbol_addresses':2,'tt_lines':11,'manufacturing_release_allowed':False}
        if physical_spacing:
            rows=[('L126',[50,306,302,306],[50,283,302,283]),('baseH',[35,235,35,283],[50,235,50,283]),('baseW',[35,44,35,204],[50,44,50,204]),('slotL',[50,514,190,514],[50,489,302,489]),('slotY',[35,405,35,489],[50,415,50,489]),('cone1major',[410,82,458,82],[350,102,410,102]),('cone1minor',[424,170,444,170],[350,150,424,150]),('cone2minor',[452,347,476,347],[350,362,452,362]),('cone2major',[434,445,494,445],[350,410,434,410])]
            # Diameter dimensions over voids have no overlapping parallel material contour;
            # verify actual 22/20/15/35 mm dimension extensions separately, not false pairs.
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in rows[:5]])
            assert all(q['state']=='selected_pair_ok' for q in checks),checks
            extensions=[((50,283),(50,308),(50,306)),((302,283),(302,308),(302,306)),((50,235),(33,235),(35,235)),((50,283),(33,283),(35,283)),((50,44),(33,44),(35,44)),((50,204),(33,204),(35,204)),((50,489),(50,516),(50,514)),((190,405),(190,516),(190,514)),((50,405),(33,405),(35,405)),((50,489),(33,489),(35,489)),((180,395),(210,395),(208,395)),((180,415),(210,415),(208,415)),((444,232),(434,232),(436,232)),((444,252),(434,252),(436,252)),((410,102),(410,80),(410,82)),((458,102),(458,80),(458,82)),((424,150),(424,172),(424,170)),((444,150),(444,172),(444,170)),((434,410),(434,447),(434,445)),((494,410),(494,447),(494,445)),((452,362),(452,345),(452,347)),((476,362),(476,345),(476,347))]
            assert all(exact(a,b,thin) and 1<=math.dist(b,c)<=5 for a,b,c in extensions),'extension projection'
            result['paper_spacing']=checks;result['extension_projections_mm']=[math.dist(b,c) for a,b,c in extensions]
        return result
def hatch_raster_widths(path):
    with fitz.open(str(path)) as d:
        p=d[0];scale=1200/72;rows=[]
        for x,y in ((380,120),(570,122),(380,260),(475,261),(380,380),(500,380)):
            q=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=fitz.Rect((x-1)*U,(y-1)*U,(x+1)*U,(y+1)*U),colorspace=fitz.csGRAY,alpha=False);buf=q.samples
            def ink(t):
                xx=round((x+t/math.sqrt(2))*U*scale-q.x);yy=round((y+t/math.sqrt(2))*U*scale-q.y)
                return buf[yy*q.stride+xx]<128
            off=[i*.01 for i in range(-50,51) if ink(i*.01)]
            assert off and not ink(-.8) and not ink(.8)
            width=max(off)-min(off)+.01;assert abs(width-.3)<.055
            rows.append({'point_mm':[x,y],'dpi':1200,'raster_normal_width_mm':round(width,3),'white_gap_both_sides_at_0_8_mm':True})
        return rows
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:280]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0244.step';pdf=ROOT/'SPURV-0244.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','thickness','O1_x','O1_y','O2_x','O2_y','O1_minor','O2_minor','O1_major','O2_major','O1_angle','O2_angle','no_O1_cone','no_O2_cone','O1_reverse','O2_reverse','slot_y','slot_no_overlap','slot_width','slot_length','slot_depth','slot_square'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('old_width','no_A_hatch','no_B_hatch','no_C_hatch','wrong_C_label','wrong_length','reverse_C','swap_O1','wrong_slot_length','wrong_slot_y','wrong_slot_width','wrong_slot_depth','wrong_O1_major','wrong_O1_minor','wrong_O1_angle','wrong_O2_major','wrong_O2_minor','wrong_O2_angle','wrong_datum','wrong_ra','wrong_O2_y','wrong_scope','missing_ra'):
            out=qq/(label+'.pdf');render(step,out,label,body=s,view_data=cached_views(s));neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'repeat.pdf';render(step,out,body=s,view_data=cached_views(s));assert sha(out)==sha(pdf),'PDF exact repeat'
    p['hatch_raster_width_witnesses']=hatch_raster_widths(pdf)
    from glyph_audit import review_layer_pair
    glyph=review_layer_pair(pdf,pdf);assert not glyph['overlap_cases'],glyph
    (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');p['glyph_raster']=glyph
    res={'status':'pass','model':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in res.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':main()
