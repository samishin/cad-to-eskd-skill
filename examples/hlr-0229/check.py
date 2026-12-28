"""Independent nominal CAD and address-physical sheet validation."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,views,make,closed_loops,SCRIPTS
from drawing import render,F,T,C,A,B,D
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect
from pdf_view_arrows import view_arrow_at
from collections import Counter
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def approx(a,b,t=.0004):return abs(a-b)<t
def check_model(path):
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    v=(96*70-36+(4-math.pi))*2+56*(math.pi/4*(36-16)+48)+78*(math.pi/6*(49-25)+60)-2*(math.pi*(16+9+20.25)+60+9*math.pi)
    assert approx(s.Volume(),v),'analytic material volume'
    b=s.BoundingBox()
    assert all(approx(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,102,0,70+7*math.sin(math.pi/3)+15,-5+5*.5-30*math.sqrt(3)/2,30))),'bounding box'
    expected=[(6,(96,64,6),(0,1,0),56*6*math.pi/2),(4,(96,64,6),(0,1,0),56*4*math.pi/2),(5,(12,70,-5),(1,0,0),78*5*math.pi/3),(7,(12,70,-5),(1,0,0),78*7*math.pi/3),(2,(92,66,0),(0,0,1),2*2*math.pi/2),(4,(22,24,0),(0,0,1),16*math.pi),(3,(100,31,18),(1,0,0),6*math.pi),(3,(100,41,18),(1,0,0),6*math.pi)]
    n=cq.Vector(0,math.sqrt(3)/2,.5);d=cq.Vector(0,.5,-math.sqrt(3)/2)
    for x,k,r in ((32,16,3),(68,22,4.5)):
        p=cq.Vector(x,70,-5)+5*n+k*d;expected.append((r,p.toTuple(),n.toTuple(),4*math.pi*r))
    cyl=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            c=f._geomAdaptor().Cylinder();p=c.Axis().Location();a=c.Axis().Direction();cyl.append((c.Radius(),cq.Vector(p.X(),p.Y(),p.Z()),cq.Vector(a.X(),a.Y(),a.Z()),f.Area()))
    assert len(cyl)==len(expected)
    for r,p,a,area in expected:
        p=cq.Vector(*p);a=cq.Vector(*a)
        ids=[i for i,(r0,p0,a0,ar) in enumerate(cyl) if approx(r,r0) and approx(area,ar) and approx(abs(a.dot(a0)),1) and (p-p0).cross(a0).Length<.0004]
        assert len(ids)==1,('addressed cylindrical feature',r,p)
        cyl.pop(ids[0])
    probes=0
    def inside(p,want):
        nonlocal probes
        assert s.isInside(cq.Vector(*p),1e-6)==want,('normal thickness/material/void',p,want);probes+=1
    for yy in (9,18,55,63):
        for deg in (8,20,40,60,82):
            a=math.radians(deg)
            for r,w in ((3.8,False),(4.2,True),(5.8,True),(6.2,False)):inside((96+r*math.sin(a),yy,6-r*math.cos(a)),w)
    for xx in (13,24,55,89):
        for deg in (8,20,35,50,58):
            a=math.radians(deg)
            for r,w in ((4.8,False),(5.2,True),(6.8,True),(7.2,False)):inside((xx,70+r*math.sin(a),-5+r*math.cos(a)),w)
    for x in (4,40,85):
        for y in (4,40,62):
            for z,w in ((-.2,False),(.2,True),(1.8,True),(2.2,False)):inside((x,y,z),w)
    for x,y,z in ((22,24,1),(101,36,18),(95,68,1)):
        inside((x,y,z),False)
    for x,k,r in ((32,16,3),(68,22,4.5)):
        for t in (5.2,6,6.8):
            p=cq.Vector(x,70,-5)+t*n+k*d;inside(p.toTuple(),False);inside((p+cq.Vector(r+.4,0,0)).toTuple(),True)
    g=views(s);assert [len(closed_loops(g[i]['section'])) for i in (3,4)]==[2,2]
    return s,{'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'cylinder_addresses':len(expected),'normal_probes':probes,'section_loops':[2,2],'manufacturing_release_allowed':False}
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
        return any(pointdist(q,a,b)<.075 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
    return near
def spacing_pairs(mut=None):
    """Selected physically overlapping external orthogonal pairs. Old geometry addresses are preserved for negatives."""
    bx=46 if mut=='old_base_spacing' else 44; sy=46 if mut=='old_slot_spacing' else 38
    rows=[
      ('base_L_adjacent','dimension',[55,417,247,417],[55,405,99,405]),
      ('base_hole_X_contour','contour',[55,405,99,405],[55,393,247,393]),
      ('base_W_adjacent','dimension',[35,253,35,393],[bx,345,bx,393]),
      ('base_hole_Y_contour','contour',[bx,345,bx,393],[55,253,55,393]),
      ('rear_flange_X_start_contour','contour',[55,240,79,240],[55,253,79,253]),
      ('rear_flange_width_contour','contour',[79,190,235,190],[79,210.876,235,210.876]),
      ('relief_X_reference_contour','contour',[239,232,247,232],[239,265,247,265]),
      ('right_flange_width_contour','contour',[280,265,280,377],[259,265,259,377]),
      ('right_flange_Y_start_contour','contour',[297,377,297,393],[247,377,247,393]),
      ('relief_Y_reference_contour','contour',[314,253,314,265],[235,253,235,261]),
      ('upright_length_contour_lower','contour',[558,185,558,233],[544,215,544,233]),
      ('upright_length_contour_upper','contour',[558,185,558,233],[544,185,544,203]),
      ('thickness_contour','contour',[327,241,327,245],[340,241,340,245]),
      ('slot_long_dimension_contour','contour',[432,sy,464,sy],[392,50,504,50]),
      ('slot_center_Y_contour','contour',[448,153,504,153],[380,110,520,110]),
      ('slot_center_height_contour','contour',[535,74,535,98],[504,50,504,98])]
    return [dict(id=i,against=k,dimension=a,reference=b) for i,k,a,b in rows]
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0229',name='Кронштейн датчика',scale='2:1',material='',revision='01')
        def txt(r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.215,.225);bold=lines(.79,.81)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*1.5),round(y*U*1.5)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        near=grid_for(thick);counts=[]
        for view,fn in zip(views(s),(F,T,C,A,B,D)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/.8));points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        # Hatching actual 4 mm-thick paper sections, check interior ink while excluding opposite flange projection.
        for x,y in ((361,243),(395,243),(516,243),(594,243),(632,243),(674,243)):
            assert sum(ink(x+dx,y+dy,0) for dx in (-1,-.5,0,.5,1) for dy in (-.7,0,.7))>=1,('hatch missing',x,y)
        for x in (43,271):
            y=321;assert exact((x-3,y),(x+3,y),bold) and exact((x,y+9),(x,y),thin)
        for y in (197,407):assert exact((119,y-3),(119,y+3),bold) and exact((128,y),(119,y),thin)
        arrows=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in dr['items'] if it[0]=='l']
                if pts:arrows.append([q for pair in pts for q in pair])
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            pp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('arrow address',t,d)
        for t,d in [((43,321),(0,-1)),((271,321),(0,-1)),((119,197),(-1,0)),((119,407),(-1,0)),((55,417),(-1,0)),((247,417),(1,0)),((35,253),(0,-1)),((35,393),(0,1))]:arrow_at(t,d)
        for tip,bend,end,center in [(T((92-math.sqrt(2),66-math.sqrt(2))),(212,288),(181,288),T((92,66))),(A((96+4/math.sqrt(2),6-4/math.sqrt(2))),(555,256),(576,256),A((96,6))),(B((72.5,-5+5*math.sqrt(3)/2)),(735,229.019237886),(762,229.019237886),B((70,-5)))]:
            assert near(tip) and exact(tip,bend,thin) and exact(bend,end,thin),'radial arrow must touch actual feature'
            assert abs((tip[0]-center[0])*(bend[1]-tip[1])-(tip[1]-center[1])*(bend[0]-tip[0]))<.001,'not radial'
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        regions=[((140,408,165,419),'96±0,2'),((28,315,38,331),'70±0,2'),((95,180,180,191),'78±0,2'),((60,230,78,241),'12±0,2'),((274,279,282,360),'56±0,2'),((290,374,300,395),'8±0,2'),((180,279,215,289),'R2±0,2'),((550,247,579,257),'R4±0,2'),((733,220,765,231),'R5±0,2'),((503,203,522,213),'90°±1°'),((672,262,711,273),'120°±1°'),((545,197,560,224),'24±0,2'),((404,167,478,181),'А–А'),((640,167,710,181),'Б–Б'),((410,315,470,328),'В(2:1)'),((765,20,792,31),'Ra6,3')]
        for box,w in regions:assert txt(box)==w,('addressed text',w,txt(box))
        # The coordinate extension at y=74 must not run through the rotated width number.
        slot_text=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text']=='6±0,1' and sp['bbox'][1]/U<100]
        assert len(slot_text)==1
        x1,y1,x2,y2=[q/U for q in slot_text[0]['bbox']]
        assert exact((464,74),(537,74),thin),'slot coordinate extension missing'
        assert (x2<464-.3 or x1>537+.3 or y2<74-.3 or y1>74+.3),'slot width text envelope intersects coordinate extension'
        assert 410<x1<x2<421 and exact((420,68),(420,80),thin),'slot width placement'
        # The thickness label shall not intersect either perpendicular extension.
        # Selected texttrace envelope plus physical extension address, not inferred OCR.
        thickness=[tr for tr in p.get_texttrace() if ''.join(chr(c[0]) for c in tr['chars'])=='2±0,1']
        assert len(thickness)==1 and thickness[0]['bbox'][2]/U < 324.7, 'thickness dimension number crosses extension'
        assert exact((340,241),(325,241),thin) and exact((340,245),(325,245),thin),'thickness extension address'
        assert txt((438,30,458,40))=='16±0,1'
        assert txt((477,83,494,92))=='2R3*'
        alltext=p.get_text()
        assert '30±0,2' in alltext and 'Ra 3,2 — стенки отверстий и паза.' in alltext and '* Размеры для справок.' in alltext
        cols=(340,379,424,469,515)
        for i,row in enumerate((('Поз.','X,мм','s,мм','⌀,мм'),('О1','20±0,1','16±0,1','6±0,1'),('О2','56±0,1','22±0,1','9±0,1'))):
            for j,w in enumerate(row):assert txt((cols[j]+.5,502+9*i+.5,cols[j+1]-.5,511+9*i-.5))==w,('table',i,j,w)
        assert txt((445,346,467,356))=='О1' and txt((520,336,536,345))=='О2','hole labels address'
        notes=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if 458<=sp['origin'][1]/U<=524 and 650<sp['origin'][0]/U<654]
        assert len(notes)==9 and all(sp['bbox'][2]/U<835 for sp in notes),'TT placement'
        bx,by=B((85,-15));view_proof=view_arrow_at(p,(bx+6,by-3.5),(-math.sqrt(3)/2,.5))
        result={'view_arrow_fig14':view_proof,'form1_checked':True,'arrow_addresses':11,'radial_leader_proofs':3,'vector_raster_samples':counts,'section_hatch_samples':6,'addressed_text_regions':len(regions),'hole_table_cells':12,'tt_lines':len(notes),'manufacturing_release_allowed':False}
        # ГОСТ 2.307-2011 §5.10: addressed extension lines project 1…5 mm
        # beyond their dimension crossing. In this renderer the nominal projection is 2 mm.
        extension_rows=[
            ('L96',(55,393),(55,419),(55,417)),('L96',(247,393),(247,419),(247,417)),
            ('W70',(55,253),(33,253),(35,253)),('W70',(55,393),(33,393),(35,393)),
            ('baseX',(55,393),(55,407),(55,405)),('baseX',(99,348),(99,407),(99,405)),
            ('baseY',(90,345),(42,345),(44,345)),('baseY',(55,393),(42,393),(44,393)),
            ('startX',(55,253),(55,238),(55,240)),('startX',(79,253),(79,238),(79,240)),
            ('rear78',(79,211),(79,188),(79,190)),('rear78',(235,211),(235,188),(235,190)),
            ('width56',(259,265),(282,265),(280,265)),('width56',(259,377),(282,377),(280,377)),
            ('startY',(259,377),(299,377),(297,377)),('startY',(247,393),(299,393),(297,393)),
            ('thick',(340,241),(325,241),(327,241)),('thick',(340,245),(325,245),(327,245)),
            ('leg24',(544,185),(560,185),(558,185)),('leg24',(544,233),(560,233),(558,233)),
            ('slotL',(432,74),(432,36),(432,38)),('slotL',(464,74),(464,36),(464,38)),
            ('slotW',(438,68),(418,68),(420,68)),('slotW',(438,80),(418,80),(420,80)),
            ('slotY',(448,74),(448,155),(448,153)),('slotY',(504,110),(504,155),(504,153)),
            ('slotHeight',(464,74),(537,74),(535,74)),('slotHeight',(520,98),(537,98),(535,98)),
            ('reliefX',(235,253),(235,230),(235,232)),('reliefX',(247,265),(247,230),(247,232)),
            ('reliefY',(235,253),(316,253),(314,253)),('reliefY',(247,265),(316,265),(314,265)),
            ('inclined30',(728.6602540378,250),(707.875644347,262),(709.6076951546,261)),
            ('inclined30',(758.6602540378,301.961524227),(737.875644347,313.961524227),(739.6076951546,312.961524227))]
        if physical_spacing:
            extensions=[]
            for id,a,b,c in extension_rows:
                assert exact(a,b,thin),('extension line address',id,a,b)
                gap=math.dist(b,c);assert 1<=gap<=5
                extensions.append({'id':id,'projection_mm':round(gap,4)})
            result['extension_projections']=extensions
        if physical_spacing:
            checks=spacing_inspect(p,spacing_pairs())
            assert all(q['state']=='selected_pair_ok' for q in checks),checks
            # Explicit sloped ordinary dimension is not supported by the orthogonal helper;
            # mathematically compare true printed parallel segments after vector presence proof.
            d0=(709.6076951546,261.);d1=(739.6076951546,312.9615242271)
            c0=(728.6602540378,250.);c1=(741.6602540378,272.5166604984)
            assert exact(d0,d1,thin) and exact(c0,c1,thick)
            assert all(ink(d0[0]+(d1[0]-d0[0])*i/20,d0[1]+(d1[1]-d0[1])*i/20) for i in range(1,20))
            slope=(d1[0]-d0[0],d1[1]-d0[1]);sl=math.hypot(*slope)
            gap=abs(slope[0]*(c0[1]-d0[1])-slope[1]*(c0[0]-d0[0]))/sl
            assert abs(gap-22)<.015 and gap>10
            checks.append({'id':'inclined_leg_contour','against':'contour','minimum_mm':10,'centerline_gap_mm':round(gap,4),'both_visible':True,'state':'selected_pair_ok','method':'true parallel oblique vector and raster'})
            result['paper_spacing']=checks
        return result
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'reason':str(e)[:300]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0229.step';pdf=ROOT/'SPURV-0229.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('thickness','base_length','relief','up_angle','down_angle','up_radius','up_run','up_width','down_radius','down_run','down_width','base_hole_x','slot_y','slot_z','down_hole_x','down_hole_s','down_hole_r'):
            out=qq/(label+'.step')
            try:make(out,label)
            except Exception as e:neg.append({'case':'STEP:'+label,'reason':'geometry mutation cannot create valid body: '+str(e)[:300]});continue
            neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_A_hatch','no_B_hatch','wrong_A_label','wrong_view_label','wrong_L','wrong_relief','wrong_up_run','wrong_up_R','wrong_up_angle','wrong_down_run','wrong_down_angle','swap_O','wrong_ra','missing_ra','old_slot_width_cross','old_view_arrow','old_thickness_text_overlap'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        for label,id,gap in [('old_base_spacing','base_hole_Y_contour',9),('old_slot_spacing','slot_long_dimension_contour',4)]:
            out=qq/(label+'.pdf');render(step,out,label)
            with fitz.open(str(out)) as doc:
                q=spacing_inspect(doc[0],[r for r in spacing_pairs(label) if r['id']==id])[0]
                assert q['both_visible'] and q['state']=='below_minimum' and abs(q['centerline_gap_mm']-gap)<.015,q
            result=reject(lambda:check_pdf(out,s,g),'PDF:'+label);result['physical_spacing_witness']=q;neg.append(result)
        out=qq/'repeat.pdf';render(step,out);assert sha(out)==sha(pdf),'PDF exact repeat'
    res={'status':'pass','model':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in res.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':main()
