"""Independent nominal B-rep, projection, annotation address and print audit."""
import math,re,hashlib,json,tempfile,io
from pathlib import Path
import cadquery as cq,fitz
from fontTools.ttLib import TTFont
from geometry import ROOT,R,views,make_model,closed_loops,slotxy
from drawing import render,F,T,A,B,U,mass_contract
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def bounds(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
 assert eq(bounds(s),(0,100,0,50,0,20)),'bounds'
 volume=(75*50+math.pi*25**2/2)*20-math.pi*(3.5**2+5**2+6**2)*20-math.pi*(9**2-6**2)*5-(24*8+math.pi*4**2)*6
 assert near(s.Volume(),volume,1e-4),'volume'
 cy=[];planes=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox()
   assert abs(c.Axis().Direction().Z())>.999999,'axis'
   cy.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
  else:
   assert f.geomType()=='PLANE','face type';planes.append(f)
 a,b,u,v=slotxy((38,15),30,24)
 exp=[(25,75,25,0,20),(3.5,12,12,0,20),(5,15,38,0,20),(6,82,25,0,15),(9,82,25,15,20),(4,*a,14,20),(4,*b,14,20)]
 assert len(cy)==7 and len(planes)==9 and all(eq(x,y) for x,y in zip(sorted(cy),sorted(exp))),'cylinder address'
 walls=[f for f in planes if near(f.BoundingBox().zmin,14) and near(f.BoundingBox().zmax,20)]
 assert len(walls)==2,'slot straight walls'
 offsets=[]
 for f in walls:
  n=f.normalAt();p=f.Center()
  assert near(abs(n.x*v[0]+n.y*v[1]),1) and near(f.Area(),24*6),'slot wall direction/length'
  offsets.append((p.x-a[0])*v[0]+(p.y-a[1])*v[1])
 assert eq(sorted(offsets),[-4,4]),'slot width/side'
 # Exact floor and counterbore annulus areas independently from projected slot profile.
 for z,area in [(14,24*8+math.pi*16),(15,math.pi*(9**2-6**2))]:
  ff=[f for f in planes if near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z)]
  assert len(ff)==1 and near(ff[0].Area(),area,1e-4),'floor area'
 assert s.isInside(cq.Vector(50,25,13),1e-6) and not s.isInside(cq.Vector(50,22,18),1e-6),'blind pocket'
 return s,{'bbox_mm':bounds(s),'volume_mm3':s.Volume(),'cylinders':cy,'plane_faces':len(planes),'slot_wall_offsets_mm':offsets,'slot_angle_deg':30,'counterbore_depth_mm':5}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):
 return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):
 return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','100±0,2','20±0,1','⌀18±0,1','⌀12±0,1','50*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','100±0,2','20±0,1','⌀18±0,1','⌀12±0,1','50*'},('font witnesses',result)
 for t,vals in result.items():
  expected=7 if t in ('А-А','Б-Б') else 3.5
  assert all(abs(q-expected)<.08 for q in vals),('actual glyph cap height',t,vals)
 return {k:[round(v,3) for v in vals] for k,vals in result.items()}
def check_pdf(path,s,geo=None):
 from pdf_roughness_witness import check_general_finish
 check_general_finish(path,value='Ra 6,3')
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  assert textclip(p,(540,401,588,414))=='','unconfirmed org'
  text=re.sub(r'\s+','',p.get_text())
  for t in ('А-А','Б-Б','100±0,2','20±0,1','50*','R25±0,1','1⌀7±0,1скв.','2скв.⌀10H7','+0,015','⌀18±0,1','⌀12±0,1','5±0,1','6±0,1','Ra6,3','Ra3,2','Ra1,6','линейныхразмеров±0,2мм,угловых±0,5°.','Учебноезадание.Недляпроизводства.'):assert t in text,('text',t)
  assert text.count('Ra1,6')==2,'local Ra assignments'
  for box,want in [((150,97,170,105),'100±0,2'),((271,63,279,77),'20±0,1'),((32,190,40,200),'50*'),
                   ((289,246,308,254),'R25±0,1'),((486,37,502,45),'⌀18±0,1'),
                   ((486,116,502,124),'⌀12±0,1'),((545,59,553,71),'5±0,1'),
                   ((415,210,423,222),'6±0,1'),((116,176,129,184),'Ra1,6'),
                   ((349,116,363,124),'Ra3,2'),((380,178,394,186),'Ra1,6')]:
   assert textclip(p,box)==want,('addressed numeric annotation',want,textclip(p,box))
  assert 'Техническиетребования' not in text,'unnecessary heading'
  # Exact cells, including angular address and independent slot dimensions.
  cols=[40,58,102,146,193,236,277,312];ys=[299,309,319,329,339,349]
  rows=[('Об.','X, мм','Y, мм','φ, град','L, мм','b, мм','R, мм'),
          ('1','12±0,1','12±0,1','-','-','-','-'),('2','15±0,1','38±0,1','-','-','-','-'),
          ('3','82±0,1','25±0,1','-','-','-','-'),('П','38±0,1','15±0,1','30°±0,5°','24±0,1','8±0,1','4*')]
  for j,row in enumerate(rows):
   for i,txt in enumerate(row):
    rect=(cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3)
    assert textclip(p,rect)==re.sub(r'\s+','',txt),('table cell',i,j)
    crop=p.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(*[q*U for q in rect]),colorspace=fitz.csGRAY,alpha=False)
    assert min(crop.samples)<150,('masked table cell',i,j)
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);alllines=lines(p)
  for x in cols:assert exact((x,299),(x,349),alllines),'table column'
  for y in ys:assert exact((40,y),(312,y),alllines),'table row'
  arrows=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
   a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  dims=[((60,104),(260,104)),((278,50),(278,90)),((39,145),(39,245)),((476,44),(512,44)),((482,123),(506,123)),((552,60),(552,70)),((422,210),(422,222))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  a,b,u,v=slotxy((38,15),30,24)
  cutmarks=[((51,195),(0,-1)),((270,195),(0,-1))]
  by=a[0]*v[0]+a[1]*v[1]
  for q in (5,105):cutmarks.append((T((q*u[0]+by*v[0],q*u[1]+by*v[1])),(v[0],-v[1])))
  for t,d in cutmarks:arrow_at(t,d)
  rt=(75+25*math.cos(math.radians(-30)),25+25*math.sin(math.radians(-30)))
  mid=((a[0]+b[0])/2+4*v[0],(a[1]+b[1])/2+4*v[1])
  floorx=(a[0]*u[0]+a[1]*u[1])+7
  leaders=[(T(rt),(279,253)),(T((12+3.5/math.sqrt(2),12-3.5/math.sqrt(2))),(110,271)),(T((15-5/math.sqrt(2),38+5/math.sqrt(2))),(36,126)),(T((82+9/math.sqrt(2),25+9/math.sqrt(2))),(273,169)),(T(mid),(184,130)),(A((12,0)),(345,124)),(B((floorx,14)),(376,186)),(T((15+5/math.sqrt(2),38-5/math.sqrt(2))),(112,184))]
  for tip,el in leaders:
   assert exact(tip,el,thin),('leader',tip)
   arrow_at(tip,(tip[0]-el[0],tip[1]-el[1]))
  crosses=[check_cross(p,T(xy)) for xy in [(12,12),(15,38),(82,25)]]
  assert all(check_raster_cross(p,vv['center_mm']) for vv in crosses)
  def crossing(center,axis):
   def align(a,b):
    if max(abs((q[0]-center[0])*axis[1]-(q[1]-center[1])*axis[0]) for q in (a,b))>.04:return False
    vals=sorted((q[0]-center[0])*axis[0]+(q[1]-center[1])*axis[1] for q in (a,b))
    return vals[0]<-.95 and vals[1]>.95
   assert any(align(l,r) for l,r in thin),('center axis',center,axis)
  for q in (a,b):
   for axis in ((u[0],-u[1]),(v[0],-v[1])):crossing(T(q),axis)
  assert any(abs(l[0]-494)<.04 and abs(r[0]-494)<.04 and min(l[1],r[1])<62 for l,r in thin),'section hole axis'
  f,t,ac,bc=views(s)
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((f,t,ac['full']),(F,T,A))]
  allpts.append(sampled(closed_loops(bc['section']),B))
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR/section contour',i)
  # Removed B section must not include any additional thick outline behind the plane.
  b_lines=[(B(l),B(r)) for row in closed_loops(bc['section']) for l,r in zip(row,row[1:])]
  for l,r in thick:
   if not all(320<q[0]<520 and 208<q[1]<252 for q in (l,r)):continue
   assert all(any(dist(q,a,b)<.06 for a,b in b_lines) for q in (l,r,((l[0]+r[0])/2,(l[1]+r[1])/2))),'extra removed-section contour'
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  assert all(ink((60,y)) for y in range(51,90)),'front edge masked'
  for q in (a,b):
   for axis in ((u[0],-u[1]),(v[0],-v[1])):
    assert all(ink((T(q)[0]+axis[0]*k/5,T(q)[1]+axis[1]*k/5)) for k in range(-5,6)),'slot center raster'
  def frac(x,y):
   coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
   return sum(ink(q,0) for q in coords)/len(coords)
  for x,y in [(350,73),(455,85),(350,235),(465,235)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(490,76),(485,63),(399,214)]:assert frac(x,y)<.055,('cavity hatched',x,y)
  # A-H7 two-storey departures must have the lower zero below the upper value.
  sp=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
  upper=[v for v in sp if v['text']=='+0,015']
  lower=[v for v in sp if v['text']=='0' and 30<v['bbox'][0]/U<106 and 118<v['bbox'][1]/U<127]
  assert len(upper)==len(lower)==1 and upper[0]['origin'][1]<lower[0]['origin'][1],'stacked tolerance address'
  font=font_check(p.parent,p)
  return {'pdf_sha256':sha(path),'HLR_samples':[len(q) for q in allpts],'dimension_lines':len(dims),'leader_tips':len(leaders),'cut_arrows':len(cutmarks),'table_cells':35,'checked_crosses':5,'embedded_glyph_heights_mm':font,'form1':stamp,'stacked_fit_deviations':True,'section_hatching':True}
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0091.step';pdf=ROOT/'SPURV-0091.pdf'
 s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('hole_shift','hole_diameter','cb_depth','slot_shift','slot_angle','slot_length','slot_width','slot_depth'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('wrong_length','wrong_radius','wrong_hole_leader','wrong_fit','wrong_cb_depth','wrong_slot_depth','wrong_ra','wrong_hole_xy','wrong_angle','wrong_slot_spacing','wrong_tt','wrong_section_ref','wrong_label_font','reverse_cut','A_missing_outline','A_no_hatch','B_no_hatch','missing_axis','missing_cross','rough_general_unscaled','rough_bracket_oversized','rough_wrong_value'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
  for label,rect in [('masked_body',(59,62,61,80)),('masked_table',(147,340,192,348))]:
   p=t/(label+'.pdf')
   with fitz.open(pdf) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  p=t/'repeat.pdf';render(step,p);assert sha(p)==sha(pdf),'repeat PDF'
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='14b6ff107b970efab0487ea5d708343909a190b26b4aa01792544a41b9763a0f'
if __name__=='__main__':main()
