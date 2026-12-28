"""Independent XCAF occurrences, seating/contact geometry and assembly PDF/spec checks."""
from pathlib import Path
import math,hashlib,json,tempfile,itertools,csv,re
from collections import Counter
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES
from drawing import render,specification,spec_csv,front,top,A,B,D,U,ROOTNAME
from form1_layout import verify_form1
from form2_layout import verify_form2
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
from assembly_intake import read_inventory
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bounds(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def polygon_area(p):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1])))/2
def check_model(path):
    a,d=read_occurrences(path)
    assert a.name=='SPURV_0135' and set(d)==set(NAMES),'actual XCAF occurrence names/count'
    assert len(a.toCompound().Solids())==3 and len(cq.importers.importStep(str(path)).val().Solids())==3,'flat count'
    inv=read_inventory(Path(path))
    assert inv['status']=='observed_inventory' and inv['root_count']==1 and inv['expanded_leaf_occurrence_count']==3 and inv['unique_leaf_definition_count']==3,'independent XCAF tree'
    occ=[q for q in inv['occurrences'] if q['kind']=='leaf'];assert len({tuple(q['address_xcaf']) for q in occ})==3 and len({q['definition_label'] for q in occ})==3
    addresses={}
    for n,p in zip(NAMES,[(0,0,0),(58,5,12),(69,10,6)]):
        q=next(q for q in occ if q['occurrence_name_observed']==n)
        assert q['definition_name_observed']==n and len(q['address_xcaf'])==2 and q['parent_address_xcaf']==q['address_xcaf'][:1],'actual XCAF occurrence vs definition'
        target=[[1,0,0,p[0]],[0,1,0,p[1]],[0,0,1,p[2]],[0,0,0,1]]
        for k in ('local_matrix_mm','world_matrix_mm'):assert all(eq(x,y) for x,y in zip(q[k],target)),('occurrence address/transform',n,k,q[k])
        addresses[n]={'address_xcaf':q['address_xcaf'],'definition_label':q['definition_label'],'world_matrix_mm':q['world_matrix_mm']}
    # Analytic independent polygon and cylindrical cut volumes.
    poly=[(58,5),(75,3),(83,8),(79,17),(58,17)];clipped=[(58,5),(75,3),(80,6.125),(80,14.75),(79,17),(58,17)]
    full=polygon_area(poly);pocket=polygon_area(clipped)
    V=[80*20*16-4*pocket-math.pi*2.1**2*7,5*full-math.pi*(2.2**2*2.5+4.1**2*2.5),math.pi*(2**2*8.5+4**2*2.5)-.8*quad(lambda y:2*math.sqrt(16-y*y),-.6,.6)[0]]
    B=[(0,80,0,20,0,16),(58,83,3,17,12,17),(65,73,6,14,6,17)]
    C=[[(2.1,69,10,5,12)],[(2.2,69,10,12,14.5),(4.1,69,10,14.5,17)],[(2,69,10,6,14.5),(4,69,10,14.5,17)]]
    faces=[14,10,9];records={};planes={}
    for j,n in enumerate(NAMES):
        sh=d[n];assert sh.isValid() and len(sh.Solids())==1 and len(sh.Faces())==faces[j],'one valid component solid'
        assert eq(bounds(sh),B[j]),('component bounds/address',n,bounds(sh),B[j])
        assert near(sh.Volume(),V[j],.0001),('independent volume',n,sh.Volume(),V[j])
        cy=[];planes[n]=[]
        for f in sh.Faces():
            if f.geomType()=='CYLINDER':
                c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox();assert abs(c.Axis().Direction().Z())>.999999,'actual vertical cylinder'
                cy.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
            else:assert f.geomType()=='PLANE','unexpected face type';planes[n].append(f)
        assert len(cy)==len(C[j]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[j]))),('actual blind, insert bore and screw geometry',n,cy)
        records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'analytic_volume_mm3':V[j],'cylinders':cy,'position':j+1,**addresses[n]}
    # Exact contact area of actual coincident planar surfaces.
    def face_at(n,z):
        f=[f for f in planes[n] if near(bounds(f)[4],z) and near(bounds(f)[5],z)]
        assert len(f)==1,('contact face address',n,z);return f[0]
    floor=face_at(NAMES[0],12).intersect(face_at(NAMES[1],12)).Area()
    assert near(floor,pocket-math.pi*2.2**2,.001),'insert actual seating floor contact area'
    side=[]
    for f in planes[NAMES[0]]:
        if abs(f.normalAt().z)>.01:continue
        for g in planes[NAMES[1]]:
            if abs(g.normalAt().z)>.01 or abs(f.normalAt().dot(g.normalAt())+1)>1e-6:continue
            if abs((f.Center()-g.Center()).dot(f.normalAt()))>1e-6:continue
            ar=f.intersect(g).Area()
            if ar>1e-5:side.append(ar)
    side_expected=[4*math.hypot(17,2),4*5/8*math.hypot(8,5),4/4*math.hypot(4,9),4*21,4*12]
    assert len(side)==5 and all(near(x,y,.001) for x,y in zip(sorted(side),sorted(side_expected))),('actual asymmetrical pocket side contacts',side)
    head=face_at(NAMES[1],14.5).intersect(face_at(NAMES[2],14.5)).Area()
    assert near(head,math.pi*(4**2-2.2**2),.001),'actual conditional screw head shoulder contact'
    overlaps={}
    for n,m in itertools.combinations(d,2):
        v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);overlaps[n+' '+m]=v
    clearance=bounds(d[NAMES[2]])[4]-min(c[3] for c in C[0]);assert near(clearance,1),'actual bottom clearance'
    # Actual floor of blind hole and screw slot address, no geometry of thread.
    bb=[bounds(f) for f in planes[NAMES[2]]]
    for e in [(65,73,9.4,10.6,16.2,16.2),(65,73,6,14,14.5,14.5)]:
        assert any(eq(x,e,.001) for x in bb),'drive slot floor/head shoulder'
    tests=[(0,(20,10,8),True),(0,(65,8,14),False),(0,(65,8,11.9),True),(0,(69,10,7),False),(0,(69,10,4.9),True),(0,(71.2,10,7),True),(1,(75,6,16),True),(1,(82,8,16),True),(1,(82,5,16),False),(1,(69,10,13),False),(1,(71.5,10,13),True),(1,(72,10,15),False),(1,(73.3,10,15),True),(2,(69,10,6.1),True),(2,(69,10,5.9),False),(2,(69,10,15),True),(2,(69,10,16.9),False),(2,(69,12,16.9),True),(2,(71.9,10,11),False)]
    for j,p,w in tests:assert bool(d[NAMES[j]].Solids()[0].isInside(cq.Vector(*p),1e-6))==w,('actual material/void witness',j,p)
    return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':overlaps,'actual_floor_contact_mm2':floor,'actual_side_contacts_mm2':side,'actual_head_contact_mm2':head,'nominal_bottom_clearance_mm':clearance,'material_witnesses':len(tests),'thread_confirmed':False}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def check_spec(path,csvpath,g):
 from form2_layout import verify_form2
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  assert not p.rotation and near(p.rect.width/U,210,.05) and near(p.rect.height/U,297,.05),'A4'
  ls=lines(p)
  for x in (26,32,40,110,173,183):assert exact((x,5),(x,252),ls),'spec columns'
  for y in (20,28,36,44,52,60,68,76,84,92,100,108,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0135СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Державка'),(68,2,'Пластинаучебная'),(76,3,'Винтусловный')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0135.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(1),'spec count'
   assert textclip(p,(183,y,205,y+8))=='Невыпущ.','unreleased detail'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0135.{pos:03d}',R['parts'][pos-1]['name'],'1'] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'three_positions':True,'three_occurrences':True,'form2':check}
def check_pdf(path,a,g,spec=None,csvpath=None):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
        assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
        assert not exact((559,395),(559,415),lines(p)),'field 9 divided'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('83*',(138,127.498)),('17*',(34.298,93.001)),('20*',(32.298,179.998)),('58*',(113,211.498)),('69*',(124,225.498)),('10*',(247.298,190)),('3*',(217.999,139.098)),('1*',(232.298,378.001)),('1',(62.5,62.212)),('2',(231,154.212)),('3',(161.5,144.212)),('(10:1)',(173.999,239.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('* Размеры для справок.',316),('1. Глухое отв. поз. 1: ⌀4,2*, глубина 7*.',322),('2. Отв. поз. 2: ⌀4,4*; цековка ⌀8,2*, гл. 2,5*.',328),('3. Винт условный; резьба не задана.',334),('4. Номинальные контакты; зазоры не утверждены.',340),('5. Деталировки и материалы не подтверждены.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(413,58)),('Б-Б',(400,157)),('В',(160,240)),('В',(504,130.5)),('А',(47,197)),('А',(262,197)),('Б',(208,74)),('Б',(208,119))],('83*',(138,128.4)),TT)
        thick=lines(p,.49,.68);thin=lines(p,.18,.3);arrows=[];dots=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
                if pts:arrows.append(pts)
                if len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
                    b=dr['rect'];dots.append(((b.x0+b.x1)/2/U,(b.y0+b.y1)/2/U,b.width/U))
        def arrow_at(t,d0):
            dx,dy=d0;m=math.hypot(dx,dy);dx/=m;dy/=m
            a0,b=t[0]-dx*2.7,t[1]-dy*2.7
            exp=[t,(a0-.55*dy,b+.55*dx),(a0+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d0)
        for t,d0 in [((47,180),(0,-1)),((262,180),(0,-1)),((193,72),(-1,0)),((193,117),(-1,0))]:arrow_at(t,d0)
        anchors=[(NAMES[0],(95,94),(73,65),(52,65),1,(20,0,8)),(NAMES[1],(205,188),(222,157),(240,157),2,(75,6,17)),(NAMES[2],(195,176),(170,147),(153,147),3,(70,12,17))]
        assert len(dots)==3,'three actual position markers'
        for n,t,b,e,k,xyz in anchors:
            assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'position dot'
            assert exact(t,b,thin) and exact(b,e,thin),'position leader'
            x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
            sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
            assert sh.isInside(cq.Vector(*xyz),1e-6),('position anchor outside actual occurrence',n)
        dims=[((55,130),(221,130)),((37,76),(37,110)),((35,160),(35,200)),((55,214),(171,214)),((55,228),(193,228)),((250,180),(250,200)),((235,373),(235,383))]
        for l,r in dims:
            assert exact(l,r,thin),('dimension',l,r)
            d0=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d0[0],-d0[1]));arrow_at(r,d0)
        assert exact((210,142),(226,142),thin),'actual short overhang dimension';arrow_at((215,142),(1,0));arrow_at((221,142),(-1,0))
        cx,cy=A((69,11));r=20;tip=(cx+r/math.sqrt(2),cy+r/math.sqrt(2))
        assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail source circle'
        assert exact(tip,(495,132),thin) and not any(any(math.dist(tip,v)<.065 for v in vv) for vv in arrows),'detail source leader without arrow'
        crosses=[check_cross(p,(193,180))];assert all(check_raster_cross(p,q['center_mm']) for q in crosses)
        occ={ch.name:ch.toCompound() for ch in a.children};ff,tt,aa,bb,sa,sb=views(a,occ)
        def sampled(ll,fn):
            out=[]
            for row in ll:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa,bb),[front,top,A,B])]
        allpts.append([q for q in sampled(aa['sharp']+aa['silhouette'],D) if 100.5<q[0]<219.5 and 253.5<q[1]<392.5])
        grid={}
        for l,r in thick:
            for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
                for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
        def candidates(q):
            i,j=map(lambda k:math.floor(k/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for i,pp in enumerate(allpts):assert pp and all(any(dist(q,a0,b0)<.07 for a0,b0 in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def crop(rect):return p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False)
        def direction(rect):
            z=crop(rect);b=z.samples_mv;score=[0,0];count=0
            for y in range(10,z.height-10):
                for x in range(10,z.width-10):
                    if b[y*z.stride+x]<130:
                        count+=1
                        for i,dy in enumerate((-8,8)):score[i]+=b[(y+dy)*z.stride+x+8]<145
            assert count>20,'insufficient hatch pixels'
            return [q/count for q in score]
        def darkness(rect):
            z=crop(rect);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_holder':(350,90,370,105),'A_insert':(450,79,456,84),'A_screw':(466,90,467.2,96),'B_holder':(385,185,390,198),'B_insert':(389,173,391.5,178),'B_screw':(397,184,398.5,190),'D_holder':(110,350,130,370),'D_insert':(110,292,130,310),'D_screw':(148,330,153,350),'D_clearance':(148,375,153,380)}.items()}
        assert all(dark[k]>.025 for k in ('A_holder','A_insert','B_holder','B_insert','D_holder','D_insert')) and all(dark[k]<.02 for k in ('A_screw','B_screw','D_screw','D_clearance')),('hatch or uncut screw/clearance',dark)
        dirs={'A_holder':direction((350,90,370,105)),'A_insert':direction((450,79,456,84)),'D_holder':direction((110,350,130,370)),'D_insert':direction((110,292,130,310))}
        assert dirs['A_holder'][0]>dirs['A_holder'][1]+.3 and dirs['A_insert'][1]>dirs['A_insert'][0]+.3 and dirs['D_holder'][0]>dirs['D_holder'][1]+.3 and dirs['D_insert'][1]>dirs['D_insert'][0]+.3,('distinct hatch direction',dirs)
        e={'HLR_sample_counts':[len(q) for q in allpts],'raster_dark_fractions':dark,'hatch_direction_scores':dirs,'dimension_lines':8,'actual_positions':3,'physical_text_layout':textnorm,'longitudinal_screw_uncut':True}
    if spec is not None:e['specification']=check_spec(spec,csvpath,g)
    return e
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0135.step';pdf=ROOT/'SPURV-0135.pdf';sp=ROOT/'specification.pdf';csvp=ROOT/'specification.csv';a,g=check_model(step);e=check_pdf(pdf,a,g,sp,csvp)
    neg=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('holder_length','pocket_floor','pocket_shape','blind_depth','blind_diameter','blind_x','blind_y','insert_corner','insert_thickness','insert_bore','insert_cb','insert_cb_depth','screw_shank','screw_head','screw_length','screw_slot','insert_x','insert_y','insert_gap','insert_rotated','screw_x','screw_y','screw_gap','screw_rotated','screw_missing','names_swap','wrong_definition','extra_insert'):
            p=tmp/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
        for label in ('no_holder_hatch','same_hatch','no_insert_hatch','small_label','wrong_caption','wrong_length','wrong_insert_x','wrong_screw_x','reverse_A','wrong_position_insert','wrong_position_screw','wrong_position_anchor','wrong_clearance','detail_missing','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
        for label in ('wrong_name','wrong_quantity'):
            p=tmp/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvp,g),label))
        q=tmp/'white-spec.pdf'
        with fitz.open(sp) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (174,68,182,76)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_spec(q,csvp,g),'spec quantity masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,sp,csvp,ROOT/'requirements.json',ROOT/'xcaf-inventory.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
