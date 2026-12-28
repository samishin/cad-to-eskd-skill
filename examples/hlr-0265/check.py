from geometry import *
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,U,polar
from form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_contract import verify as verify_auxiliary
from pdf_glyph_collision_screen import review
from reportlab.pdfbase import pdfmetrics
from sheet_style import CAP
import fitz,numpy as np,tempfile,io,itertools,csv
from fontTools.ttLib import TTFont
REQHASH='8d104587671d67c7bb82a7bc66964faebaa373ff5415bd0f9cb3af29167962fb'
def eq(a,b,t=.04):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def bounds(s):b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'requirements authority'
 a,d0=read_occurrences(path);assert set(d0)=={'P1_BASE','P2_POST','P3_GUSSET'},'actual named assembly occurrence graph'
 d={n:q.Solids()[0] for n,q in d0.items()};assert all(len(q.Solids())==1 and q.isValid() for q in d0.values()),'actual valid separate bodies'
 b,p,g=[d[n] for n in ('P1_BASE','P2_POST','P3_GUSSET')]
 assert eq(bounds(b),(-50,50,-40,40,0,8),1e-6) and eq(bounds(p),(-18,18,-18,18,8,68),1e-6) and eq(bounds(g),(math.sqrt(315),44,-3,3,8,38),1e-6),'actual envelope/assembly location'
 volb=8*(8000-64*math.pi);volp=60*math.pi*(324-169)
 poly=[(26,8),(44,8),(26,38),(14,38),(14,23),(26,23)];area=abs(sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1])))/2
 trim=15*(3*math.sqrt(315)+324*math.asin(3/18)-14*6);volg=area*6-trim
 assert all(abs(q.Volume()-v)<1e-6 for q,v in [(b,volb),(p,volp),(g,volg)]),'independent three analytic volumes'
 assert [len(q.Faces()) for q in (b,p,g)]==[10,4,8],'analytic face counts'
 def cyl(q):
  out=[]
  for f in q.Faces():
   if f.geomType()=='CYLINDER':
    z=f._geomAdaptor().Cylinder();loc=z.Location();n=z.Axis().Direction();assert abs(n.Z())>.99999999;out.append((loc.X(),loc.Y(),z.Radius(),f.Area()))
   else:assert f.geomType()=='PLANE'
  return out
 for q,w in ((b,[(x,y,4,64*math.pi) for x in (-40,40) for y in (-30,30)]),(p,[(0,0,r,2*math.pi*r*60) for r in (13,18)]),(g,[(0,0,18,2*math.asin(3/18)*18*15)])):
  cc=cyl(q);assert len(cc)==len(w) and all(sum(eq(v,u,1e-6) for v in cc)==1 for u in w),'actual cylinder surface address/area'
 intersections=[]
 for (n,x),(m,y) in itertools.combinations(d.items(),2):
  v=x.intersect(y).Volume();assert abs(v)<1e-7,'forbidden volumetric overlap';intersections.append([n,m,v])
 for t in range(0,360,5):
  u=math.radians(t);x,y=math.cos(u),math.sin(u)
  assert b.isInside(V(18*x,18*y,7.99),1e-7) and p.isInside(V(17.99*x,17.99*y,8.01),1e-7) and not p.isInside(V(18.01*x,18.01*y,8.01),1e-7),'ring actual contact/seam-side'
  assert not g.isInside(V(18.01*x,18.01*y,8.01),1e-7),'gusset does not interrupt ring'
 for x in np.linspace(26.1,43.9,37):
  assert b.isInside(V(x,-3,7.99),1e-7) and g.isInside(V(x,-2.99,8.01),1e-7) and not g.isInside(V(x,-3.01,8.01),1e-7),'open seam real joint and face'
 for x in (25.9,44.1):assert not g.isInside(V(x,-2.99,8.01),1e-7),'open seam real endpoint bounds'
 for y in np.linspace(-2.9,2.9,7):
  x=math.sqrt(324-y*y)
  for z in (23.1,30,37.9):assert p.isInside(V(x-.01,y,z),1e-7) and g.isInside(V(x+.01,y,z),1e-7),'actual upper mating surface'
 gs=views(a,d0);sec=gs[2][1];assert [len(closed_loops(sec[n]['section'])) for n in ('P1_BASE','P2_POST','P3_GUSSET')]==[1,2,1],'actual section contour counts'
 return d,gs,{'actual_volumes_mm3':[q.Volume() for q in (b,p,g)],'analytic_volumes_mm3':[volb,volp,volg],'intersections_mm3':intersections,'ring_contact_probe_pairs':72,'open_contact_probe_pairs':37,'upper_nonweld_contact_probe_pairs':21,'real_nominal_seam_lengths_mm':[36*math.pi,18],'physical_bead_geometry':False}
def check_pdf(path,d,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['drawing_designation'])
  lines=[];tris=[];circ=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[];cc=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in q) for q in it[1:]];pts.extend((a,b))
     if dr['type']=='s':lines.append((a,b,w))
    elif it[0]=='c':cc.append([tuple(v/U for v in q) for q in it[1:]])
   if dr['type']=='f' and pts:tris.append(pts)
   if cc:circ.append((tuple(v/U for v in dr['rect']),w,dr['type'],cc))
  def exact(a,b,w):return any(abs(z-w)<.008 and ((eq(a,x) and eq(b,y)) or (eq(b,x) and eq(a,y))) for x,y,z in lines)
  def arrow(t,d,half=False):
   n=unit(d);a=add(t,n,-(2.9 if half else 2.7));side=(-n[1],n[0]);want=[t,a,add(a,side,.85)] if half else [t,add(a,side,.55),add(a,side,-.55)]
   assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow',t,d,half)
   if half:assert not any(all(any(eq(q,v) for v in tri) for q in [t,a,add(a,side,-.85)]) for tri in tris),'weld must have one-sided arrow'
  tr=p.get_texttrace()
  def txt(t,x,y,tol=.08,left=False):
   q=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==t and abs((v['chars'][0][2][0] if left else (v['bbox'][0]+v['bbox'][2])/2)/U-x)<tol and abs(v['chars'][0][2][1]/U-y)<tol]
   assert len(q)==1,('addressed text',t,x,y);return q[0]
  font=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
  def height(q,h=3.5):
   for c in q['chars']:
    if chr(c[0]).isdigit():
     gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*q['size']/U/font['head'].unitsPerEm-h)<.12,'actual glyph physical height'
  counts=[]
  for fn,g in zip((F,T,A),(gs[0],gs[1],gs[2][0])):
   count=0
   for poly in g['sharp']+g['silhouette']:
    for a,b in zip(poly,poly[1:]):
     if math.dist(a,b)<1e-8:continue
     assert exact(fn(a),fn(b),.6),('native visible actual CAD line',fn.__name__,a,b);count+=1
   counts.append(count)
  for x in (34,246):assert exact((x-3,307),(x+3,307),.8) and exact((x,316),(x,307),.22);arrow((x,307),(0,-1));txt('А',x,324)
  txt('А-А',438,58)
  for tip,el,end,closed in [(F((-18,8)),(83,148),(30,148),True),(T((35,-3)),(286,245),(341,245),False)]:
   n=unit(sub(tip,el));h=unit(sub(end,el));arrow(tip,sub(tip,el),True)
   circles=[(r,w,c) for r,w,kind,c in circ if kind=='s' and math.dist(((r[0]+r[2])/2,(r[1]+r[3])/2),el)<.1]
   if closed:
    assert len(circles)==1 and eq(circles[0][0],(el[0]-2,el[1]-2,el[0]+2,el[1]+2)) and abs(circles[0][1]-.22)<.008 and len(circles[0][2])==4,'closed weld circle diameter 4 on shelf knee'
    assert exact(tip,add(el,n,2),.22) and exact(add(el,h,2),end,.22),'weld line stops at circle'
   else:assert not circles and exact(tip,el,.22) and exact(el,end,.22),'open weld actual edge, no closed symbol'
   x=min(el[0],end[0])+2;y=el[1]-1.5;label=txt('ГОСТ 5264-80-Т1-',x,y,left=True);height(label);symbol_x=label['bbox'][2]/U+1
   assert exact((symbol_x,y),(symbol_x,y-3.5),.22) and exact((symbol_x,y-3.5),(symbol_x+3.5,y),.22) and exact((symbol_x+3.5,y),(symbol_x,y),.22),'leg symbol physical outline';height(txt('5',symbol_x+4.5,y,left=True))
  assert sum(abs(w-.22)<.008 and kind=='s' for _,w,kind,_ in circ)==1,'one selected closed sign only'
  for a,b,y,t in [(40,240,405,'100*'),(60,220,397,'80±0,1'),(438,490,240,'26±0,1')]:
   assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));height(txt(t,(a+b)/2,y-1.6))
  assert exact((490,199),(490,242),.22),'assembly coordinate extension starts at actual gusset foot edge'
  for x,a,b,t in [(28,59,195,'68*'),(274,227,387,'80*'),(257,247,367,'60±0,1')]:
   assert exact((x,a),(x,b),.22);arrow((x,a),(0,-1));arrow((x,b),(0,1));q=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==t and abs(v['chars'][0][2][0]/U-(x-1.8))<.08 and abs((v['bbox'][1]+v['bbox'][3])/2/U-(a+b)/2)<.3];assert len(q)==1; height(q[0])
  tip=polar(T((-40,30)),8,135);assert exact(tip,(57,218),.22) and exact((57,218),(95,218),.22);arrow(tip,sub(tip,(57,218)));height(txt('4 отв. ⌀8±0,1',76,216.5))
  for tip,el,end,num in [(F((-35,3)),(57,207),(29,207),'1'),(F((-12,40)),(81,88),(52,88),'2'),(F((32,18)),(246,131),(269,131),'3')]:
   assert exact(tip,el,.22) and exact(el,end,.22),'assembly pos address'
   assert sum(kind=='f' and eq(r,(tip[0]-.6,tip[1]-.6,tip[0]+.6,tip[1]+.6)) for r,_,kind,_ in circ)==1,'actual position dot';height(txt(num,(el[0]+end[0])/2,el[1]-1.5),5)
  notes=['1. * Размеры для справок.','2. Отверстия симметричны относительно осей плиты.','3. Кольцевой шов — по наружной кромке стойки.','4. Короткий шов — по ближней кромке подошвы','    косынки (на виде сверху), длина 18 мм.','5. Ось стойки от центра плиты: ±0,1 мм по двум осям.','    Середина косынки по ширине плиты: ±0,1 мм.','6. Остальные кромки не сваривают по заданию.','7. Швы в STEP условно не смоделированы.','    Материал, технология, контроль не утверждены.','8. Деталировка не входит в комплект.','9. Учебная сборка. Не для производства.']
  for i,t in enumerate(notes):q=txt(t,405,260+7.5*i,left=True);b=tuple(v/U for v in q['bbox']);assert 404<=b[0] and b[2]<=589 and b[3]<360,'TT physical address, same width as stamp'
  pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (335,75,541,219)]),colorspace=fitz.csGRAY,alpha=False)
  def black(x,y):
   i=round(x*U*5)-pix.x;j=round(y*U*5)-pix.y;return min(pix.samples_mv[(j+b)*pix.stride+i+a] for a in (-1,0,1) for b in (-1,0,1))<150
  def witnesses(n,sg,pitch,domain):
   count=hit=0
   for x in np.arange(domain[0],domain[1],.8):
    X,Y=A((x,0));s=d[n]
    for k in range(-500,1200,pitch):
     y=(k-X)/sg;z=(215-y)/2
     if not domain[2]<z<domain[3]:continue
     if not all(s.isInside(V(x+dx,0,z+dz),1e-7) for dx in (-.35,.35) for dz in (-.35,.35)):continue
     count+=1;hit+=black(X,y)
   assert count>20 and hit/count>.96,('actual material hatch',n,hit,count);return [hit,count]
  hh=[witnesses('P1_BASE',1,4,(-47,47,1,7)),witnesses('P2_POST',-1,4,(-17.5,17.6,10,66)),witnesses('P3_GUSSET',1,3,(18.5,43.8,9,37))]
  void=[black(*A((x,z))) for x in np.arange(-12,12,1) for z in np.arange(10,66,2) if abs(x)>.8];assert sum(void)/len(void)<.03,'no hatch in actual open tube cavity'
  out={'actual_CAD_contour_segments':counts,'closed_sign_diameter_mm':4,'weld_half_arrows':2,'hatch_witnesses':hh,'hollow_bore_blank_samples':[sum(void),len(void)],'auxiliary':aux}
 if glyph:out['glyph']=review(path);assert out['glyph']['state']=='NO_SELECTED_INK_OVERLAP',out['glyph']
 return out
def spec_check(path,glyph=False):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];q=verify_form2(p,R['designation'],R['name']);tr=p.get_texttrace()
  def row(t,x,y,left=False):
   a=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==t and abs((v['chars'][0][2][0] if left else (v['bbox'][0]+v['bbox'][2])/2)/U-x)<.08 and abs(v['chars'][0][2][1]/U-y)<.08];assert len(a)==1,('specification exact cell',t,x,y)
  row(R['drawing_designation'],42,41.6,True);row('А2',23,41.6)
  for i,r in enumerate(R['parts']):
   y=65.6+8*i;row(str(r['position']),36,y);row(r['designation'],42,y,True);row(r['name'],112,y,True);row('1',178,y);row('Не выпущ.',184,y,True)
  assert not any('Сварной шов' in ''.join(chr(c[0]) for c in r['chars']) for r in tr),'no fake weld bead as part'
 if glyph:q['glyph']=review(path);assert q['glyph']['state']=='NO_SELECTED_INK_OVERLAP'
 return q
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return(label,str(e)[:250])
 raise AssertionError('accepted wrong case '+label)
def main():
 s=ROOT/'SPURV-0265.step';p=ROOT/'SPURV-0265.pdf';sp=ROOT/'specification.pdf';d,g,ge=check_model(s);e=check_pdf(p,d,g,True);q=spec_check(sp,True);neg=[];same=[]
 def tokens(p):
  with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for l in ('hole_d','hole_shift','post_height','post_outer','post_inner','sole_shift','gus_width','trim_gap','mirror_gus','missing_gus','post_shift','post_lift','gus_y_shift','gus_lift','swapped_names','extra_bead'):
   x=t/(l+'.step');make_model(x,l);neg.append(reject(lambda:check_model(x),l))
  for l in ('missing_hatch','reverse_cut','wrong_pos','wrong_weld_address','wrong_open_address','missing_circle','extra_circle','swap_closed','wrong_circle_size','wrong_side','wrong_leg','wrong_type','double_arrow','wrong_tt_open','wrong_tt_side','old_sole_extension'):
   x=t/(l+'.pdf');render(s,x,l);neg.append(reject(lambda:check_pdf(x,d,g),l));
   if tokens(x)==tokens(p):same.append(l)
  for l in ('wrong_quantity','fake_bead','form2_wrong_count','form2_wrong_designation','form2_org_placeholder'):
   x=t/(l+'.pdf');specification(x,l);neg.append(reject(lambda:spec_check(x),l))
  x=t/'repeat.pdf';render(s,x);assert sha(x)==sha(p)
  x=t/'spec-repeat.pdf';specification(x);assert sha(x)==sha(sp)
  for file,func in (('specification.csv',spec_csv),('occurrences.csv',occurrences_csv)):
   x=t/file;func(x);assert sha(x)==sha(ROOT/file)
  with open(ROOT/'specification.csv',encoding='utf-8-sig',newline='') as f:
   rows=list(csv.DictReader(f,delimiter=';'));assert [(int(r['Поз.']),r['Обозначение'],int(r['Кол.'])) for r in rows]==[(v['position'],v['designation'],v['quantity']) for v in R['parts']]
  with open(ROOT/'occurrences.csv',encoding='utf-8-sig',newline='') as f:
   rows=list(csv.DictReader(f,delimiter=';'));assert set(r['Вхождение XCAF'] for r in rows)==set(d)
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':ge,'pdf':e,'specification':q,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{v.name:sha(v) for v in (s,p,sp,ROOT/'requirements.json',ROOT/'specification.csv',ROOT/'occurrences.csv')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
