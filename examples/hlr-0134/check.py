"""Independent geometry and PDF audit; educational nominal assembly only."""
import math,re,hashlib,json,tempfile,csv,itertools,io
from fontTools.ttLib import TTFont
from pathlib import Path
from collections import Counter
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES
from form2_layout import verify_form2
from drawing import render,specification,spec_csv,front,top,A,B,U,ROOTNAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def bounds(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def xcaf_addresses(path):
 from OCP.IFSelect import IFSelect_RetDone
 from OCP.STEPCAFControl import STEPCAFControl_Reader
 from OCP.TCollection import TCollection_ExtendedString,TCollection_AsciiString
 from OCP.TDF import TDF_Label,TDF_LabelSequence,TDF_Tool
 from OCP.TDataStd import TDataStd_Name
 from OCP.TDocStd import TDocStd_Document
 from OCP.XCAFDoc import XCAFDoc_DocumentTool
 doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'));tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());reader=STEPCAFControl_Reader();reader.SetNameMode(True)
 assert reader.ReadFile(str(path))==IFSelect_RetDone and reader.Transfer(doc),'XCAF transfer'
 def name(l):
  a=TDataStd_Name();assert l.FindAttribute(TDataStd_Name.GetID_s(),a),'unnamed XCAF';return a.Get().ToExtString()
 def entry(l):
  a=TCollection_AsciiString();TDF_Tool.Entry_s(l,a);return a.ToCString()
 roots=TDF_LabelSequence();tool.GetFreeShapes(roots);assert roots.Length()==1
 root=roots.Value(1);assert name(root)=='SPURV_0134';seq=TDF_LabelSequence();tool.GetComponents_s(root,seq);result={}
 for i in range(1,seq.Length()+1):
  l=seq.Value(i);dst=TDF_Label();assert tool.GetReferredShape_s(l,dst) and not tool.IsAssembly_s(dst);n=name(l);assert n not in result
  t=tool.GetLocation_s(l).Transformation();result[n]={'address':[entry(root),entry(l)],'definition':entry(dst),'matrix':[[round(t.Value(i,j),9) for j in range(1,5)] for i in range(1,4)]}
 assert set(result)==set(NAMES) and len({r['definition'] for r in result.values()})==5
 assert result[NAMES[3]]['definition']==result[NAMES[4]]['definition'],'shared washer definition'
 for n,xyz in [(NAMES[3],[-2,0,0]),(NAMES[4],[99,0,0])]:assert [v[3] for v in result[n]['matrix']]==xyz,('XCAF address pose',n)
 return result

def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path);assert a.name=='SPURV_0134' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==6 and len(cq.importers.importStep(str(path)).val().Solids())==6,'flat count'
 address=xcaf_addresses(path);q=math.pi
 B=[(0,99,-6,35,-6,6),(5,94,-29,6,-6,6),(-6,103,-5,5,-5,5),(-2,0,-6,6,-6,6),(99,101,-6,6,-6,6),(101,103,-5,5,-5,5)]
 # Independent 2D cross section integration: annulus + bridge minus circle-segment overlap
 # and the bridge/leaf one-mm overlap. No dependence on source boolean order.
 F=lambda z:.5*(z*math.sqrt(max(0,36-z*z))+36*math.asin(z/6));overlap=F(6)-F(3.5);unit=q*(36-3.5**2)+8*2.5-1*2.5-overlap
 V=[99*28*2.5+57*unit-3*q*3**2*2.5,89*22*2.5+38*unit-2*q*2.75**2*2.5-(7*5+q*2.5**2)*2.5,q*(3**2*105+5**2*4),q*(6**2-3.1**2)*2,q*(6**2-3.1**2)*2,q*(5**2-3.1**2)*2]
 lost=q/2-math.asin(3.5/6)
 def X(r,a,b,area=None):return ('X',r,0,0,a,b,2*q*r*(b-a) if area is None else area)
 def Z(r,x,y,area=None):return ('Z',r,x,y,-6,-3.5,2*q*r*2.5 if area is None else area)
 C=[[Z(3,x,y) for x,y in R['leaf_a']['mount_xy']]+[X(r,a,b,(2*q-lost)*6*(b-a) if r==6 else None) for a,b in R['leaf_a']['knuckles_x'] for r in(6,3.5)],
    [Z(2.75,x,y) for x,y in R['leaf_b']['mount_xy']]+[Z(2.5,x,-20,q*2.5*2.5) for x in(46.5,53.5)]+[X(r,a,b,(2*q-lost)*6*(b-a) if r==6 else None) for a,b in R['leaf_b']['knuckles_x'] for r in(6,3.5)],
    [X(3,-2,103),X(5,-6,-2)],[X(r,-2,0) for r in(6,3.1)],[X(r,99,101) for r in(6,3.1)],[X(r,101,103) for r in(5,3.1)]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid body';assert eq(bounds(sh),B[i]),('bounds',n,bounds(sh),B[i]);assert near(sh.Volume(),V[i],1e-4),('independent section volume',n,sh.Volume(),V[i])
  cy=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox();axis=c.Axis().Direction()
    if abs(axis.X())>.999999:cy.append(('X',c.Radius(),loc.Y(),loc.Z(),bb.xmin,bb.xmax,f.Area()))
    elif abs(axis.Z())>.999999:cy.append(('Z',c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax,f.Area()))
    else:raise AssertionError('unexpected cylinder axis')
   else:assert f.geomType()=='PLANE','non planar or cylindrical face'
  assert len(cy)==len(C[i]) and all(x[0]==y[0] and eq(x[1:],y[1:]) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  if i in (0,1):
   intervals=R['leaf_a' if i==0 else 'leaf_b']['knuckles_x'];inside=lambda x,y,z:sh.isInside(cq.Vector(x,y,z),1e-7)
   for a0,b0 in intervals:
    x=(a0+b0)/2;assert not inside(x,0,0),'blocked knuckle bore'
    for k in range(8):
     th=k*q/4;assert inside(x,4.5*math.cos(th),4.5*math.sin(th)),('nonclosed tube wall',n,x,k)
   if i==1:assert not inside(50,-20,-4.75) and inside(50,-17.4,-4.75) and not inside(55.8,-20,-4.75) and inside(56.2,-20,-4.75),'slot length/width'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'analytic_volume_mm3':V[i],'cylinders':cy,'position':(1,2,3,4,4,5)[i],'xcaf_address':address[n]['address'],'definition_xcaf':address[n]['definition']}
 sh=d[NAMES[3]].translate(cq.Vector(101,0,0));t=d[NAMES[4]];assert near(sh.cut(t).Volume(),0,1e-5) and near(t.cut(sh).Volume(),0,1e-5),'same repeat shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 intervals=sorted(R['leaf_a']['knuckles_x']+R['leaf_b']['knuckles_x']);gaps=[intervals[i+1][0]-intervals[i][1] for i in range(len(intervals)-1)];assert gaps==[1]*4
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'xcaf_addresses':address,'repeated_washers_equal_shape':True,'nominal_interknuckle_gaps_mm':gaps,'knuckle_ids_mm':[7]*5,'knuckle_wall_mm':2.5,'analytical_bridge_overlap_mm2':overlap}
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
  for y in (20,28,36,44,52,60,68,76,84,92,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0134СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Карталевая'),(68,2,'Картаправая'),(76,3,'Ось'),(84,4,'Шайба'),(92,5,'Кольцокрайнее')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0134.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(2 if pos==4 else 1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0134.{pos:03d}',name.replace('Карта','Карта ').replace('Кольцо','Кольцо '),str(2 if pos==4 else 1)] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'five_positions':True,'six_occurrences':True,'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','109*','64*','⌀12*','2,5*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','109*','64*','⌀12*','2,5*'},('font witnesses',result)
 for t,vals in result.items():
  expected=7 if t in ('А-А','Б-Б') else 3.5
  assert all(abs(q-expected)<.08 for q in vals),('actual glyph cap height',t,vals)
 return {k:[round(v,3) for v in vals] for k,vals in result.items()}
def check_pdf(path,a,g,spec=None,csvpath=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  assert not exact((559,395),(559,415),lines(p)),'field 9 divided'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А-А','Б-Б','109*','64*','⌀12*','2,5*','3отв.⌀6±0,1','2отв.⌀5,5±0,1','Паз12×5','осевойзазормеждузавитками1мм.','(4:1)','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
  assert abs(next(s for t,s in spans if t=='А-А')/next(s for t,s in spans if t=='109*')-2)<.01,'section label'
  assert abs(next(s for t,s in spans if t=='Б-Б')/next(s for t,s in spans if t=='109*')-2)<.01,'section label B'
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);arrows=[];dots=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
    if len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
     b=dr['rect'];dots.append(((b.x0+b.x1)/2/U,(b.y0+b.y1)/2/U,b.width/U))
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
   a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for t in [(38,280),(269,280)]:arrow_at(t,(0,-1))
  for t in [(155,198),(155,356)]:arrow_at(t,(1,0))
  anchors=[('P1_LEAF_A',(115,230),(102,202),(88,202),1,'T'),('P2_LEAF_B',(185,310),(205,347),(219,347),2,'T'),('P3_PIN',(360,110),(353,136),(339,136),3,'A'),('P4_WASHER_L',(318,102),(304,77),(290,77),4,'A'),('P4_WASHER_R',(520,102),(533,77),(547,77),4,'A'),('P5_END_RING',(524,102),(545,136),(559,136),5,'A')]
  assert len(dots)==6,'six occurrence dots'
  for n,t,b,e,k,view in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0];point=cq.Vector((t[0]-55)/2,(280-t[1])/2,-4.75) if view=='T' else cq.Vector((t[0]-320)/2,0,(110-t[1])/2);assert sh.isInside(point,1e-6),('position anchor not inside occurrence',n)
  dims=[((43,67),(261,67)),((27,210),(27,338)),((575,226),(575,274)),((289,264),(289,274))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  for tip,elbow in [((233+6/math.sqrt(2),236-6/math.sqrt(2)),(250,220)),((105-5.5/math.sqrt(2),320+5.5/math.sqrt(2)),(82,345)),((167,320),(171,347))]:
   assert exact(tip,elbow,thin),'feature leader';arrow_at(tip,(tip[0]-elbow[0],tip[1]-elbow[1]))
  crosses=[check_cross(p,xy) for xy in [(55+2*x,280-2*y) for x,y in R['leaf_a']['mount_xy']+R['leaf_b']['mount_xy']+[[46.5,-20],[53.5,-20]]]+[(440,250)]]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  occ={ch.name:ch.toCompound() for ch in a.children};ff,tt,aa,bb,sa,sb=views(a,occ)
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa,bb),[front,top,A,B])]
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def frac(x,y):
   coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
   return sum(ink(q,0) for q in coords)/len(coords)
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  for x in (325,365,405,445,485):assert rectfrac(x,99.3,12,2.4)>.045,('actual knuckle hatch missing',x)
  for x,y in [(310,267),(480,267),(540,267),(420,245),(435,245)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x in (316.8,518.8):assert rectfrac(x,118,1.5,2.4)<.025,('longitudinal washer hatched',x)
  for x,y in [(365,106),(405,112)]:assert frac(x,y)<.055,('fastener or void hatched',x,y)
  for n,t,b,e,k,view in anchors:assert ink(t),'masked dot'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':6,'dimension_lines':len(dims),'center_crosses':8,'section_hatching':True,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0134.step';pdf=ROOT/'SPURV-0134.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('mount_shift','slot_shift','knuckle_shift','knuckle_bore','knuckle_missing','leaf_shift','pin_shift','washer_missing','washer_shift','washer_swap','ring_shift'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_pin','hatched_washer','missing_leaf_hatch','wrong_length','reverse_cut','wrong_position','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,85,181,90.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(523,101,525,103),lambda p:check_pdf(p,a,g),'dot masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='61cf1678544c46493607f0b0f54cdf40178bf31aa2bf210c149764e1483d21b4'
if __name__=='__main__':main()
