"""Independent geometry and PDF audit; educational nominal assembly only."""
import math,re,hashlib,json,tempfile,csv,itertools,io
from fontTools.ttLib import TTFont
from pathlib import Path
from collections import Counter
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES,CHILD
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
 from OCP.TopLoc import TopLoc_Location
 doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'));tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());reader=STEPCAFControl_Reader();reader.SetNameMode(True)
 assert reader.ReadFile(str(path))==IFSelect_RetDone and reader.Transfer(doc),'XCAF transfer'
 def name(l):
  a=TDataStd_Name();assert l.FindAttribute(TDataStd_Name.GetID_s(),a),'unnamed XCAF';return a.Get().ToExtString()
 def entry(l):
  a=TCollection_AsciiString();TDF_Tool.Entry_s(l,a);return a.ToCString()
 def children(l):
  seq=TDF_LabelSequence();tool.GetComponents_s(l,seq);return [seq.Value(i) for i in range(1,seq.Length()+1)]
 def pose(l):
  t=l.Transformation();return [[round(t.Value(i,j),9) for j in range(1,5)] for i in range(1,4)]
 roots=TDF_LabelSequence();tool.GetFreeShapes(roots);assert roots.Length()==1
 root=roots.Value(1);assert name(root)=='SPURV_0117';result={}
 def walk(l,anc,path,world):
  dst=TDF_Label();assert tool.GetReferredShape_s(l,dst),'component missing definition';n=name(l);addr=anc+[entry(l)];key=path+[n];local=tool.GetLocation_s(l);glob=world.Multiplied(local)
  assert '/'.join(key) not in result;result['/'.join(key)]={'address':addr,'definition':entry(dst),'local_matrix':pose(local),'world_matrix':pose(glob),'assembly':bool(tool.IsAssembly_s(dst))}
  for c in children(dst):walk(c,addr,key,glob)
 for l in children(root):walk(l,[entry(root)],[],TopLoc_Location())
 direct={k for k in result if '/' not in k};assert direct==set(NAMES)
 child={k for k in result if '/' in k};assert child=={'P1_UNIT/'+n for n in CHILD}
 assert result['P1_UNIT']['assembly'] and sum(r['assembly'] for r in result.values())==1
 assert result['P3_STOP_L']['definition']==result['P3_STOP_R']['definition'] and result['P1_UNIT/PIN_L']['definition']==result['P1_UNIT/PIN_R']['definition']
 assert len({r['definition'] for r in result.values() if not r['assembly']})==6
 # Root/child address and known frame placement are not reconstructible from volume or name counts alone.
 for k,x,y,z in [('P1_UNIT',0,0,0),('P3_STOP_L',5,20,8),('P3_STOP_R',107,20,8),('P1_UNIT/PIN_L',50,24,0),('P1_UNIT/PIN_R',70,40,0)]:
  assert [r[3] for r in result[k]['world_matrix']]==[x,y,z],('XCAF address pose',k)
 return result

def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path);keys=['P2_GUIDE']+['P1_UNIT/'+n for n in CHILD]+['P3_STOP_L','P3_STOP_R']
 assert a.name=='SPURV_0117' and set(d)==set(keys),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==8 and len(cq.importers.importStep(str(path)).val().Solids())==8,'flat count'
 address=xcaf_addresses(path);q=math.pi
 B=[(0,120,0,64,0,24),(30,90,12,52,10,28),(35,85,20,28,8,10),(40,80,36,44,8,10),(46,54,20,28,8,32),(66,74,36,44,8,32),(5,13,20,44,8,16),(107,115,20,44,8,16)]
 V=[120*64*8+120*10*26-4*q*3**2*8,60*40*10+60*28*8-2*q*2.25**2*18,(50*8-q*2.25**2)*2,(40*8-4*2-q*2.25**2)*2,q*2**2*20+q*4**2*4,q*2**2*20+q*4**2*4,8*24*8,8*24*8]
 C=[[(3,x,y,0,8,2*q*3*8) for x,y in R['guide']['mount_xy']],[(2.25,x,y,10,28,2*q*2.25*18) for x,y in R['carriage']['pin_xy']],[(2.25,50,24,8,10,2*q*2.25*2)],[(2.25,70,40,8,10,2*q*2.25*2)],[(2,50,24,8,28,2*q*2*20),(4,50,24,28,32,2*q*4*4)],[(2,70,40,8,28,2*q*2*20),(4,70,40,28,32,2*q*4*4)],[],[]]
 records={}
 for i,n in enumerate(keys):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid solid';assert eq(bounds(sh),B[i]),('bounds',n,bounds(sh),B[i]);assert near(sh.Volume(),V[i],1e-4),('volume',n)
  cy=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox();assert abs(c.Axis().Direction().Z())>.999999,'unexpected axis';cy.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax,f.Area()))
   else:assert f.geomType()=='PLANE','non planar or cylindrical face'
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  if i==3:assert not sh.isInside(cq.Vector(78,43,9),1e-7),'missing right notch'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'cylinders':cy,'address_xcaf':address[n]['address'],'definition_xcaf':address[n]['definition']}
 for i,j,move in [(4,5,(20,16,0)),(6,7,(102,0,0))]:
  sh=d[keys[i]].translate(cq.Vector(*move));t=d[keys[j]];assert near(sh.cut(t).Volume(),0,1e-5) and near(t.cut(sh).Volume(),0,1e-5),'same repeat shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 body=d['P1_UNIT/BODY'].BoundingBox();clear={'left_stop':body.xmin-d['P3_STOP_L'].BoundingBox().xmax,'right_stop':d['P3_STOP_R'].BoundingBox().xmin-body.xmax,'front_upper':body.ymin-10,'rear_upper':54-body.ymax}
 assert list(clear.values())==[17,17,2,2],'clearances'
 return a,{'occurrences':records,'xcaf_addresses':address,'quantities':{1:1,2:1,3:2},'subassembly_quantities':{1:1,2:1,3:1,4:2},'pairwise_overlap_mm3':inter,'nominal_clearances_mm':clear,'repeated_pins_equal_shape':True,'repeated_stops_equal_shape':True}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def check_spec(path,csvpath,g,child=False):
 from form2_layout import verify_form2
 designation='СПУРВ.0117.100' if child else R['designation'];name='Каретка в сборе' if child else ROOTNAME
 source=R['subassembly_parts'] if child else R['parts'];quant=g['subassembly_quantities'] if child else g['quantities']
 starts=[36,44,52,60] if child else [60,84,92]
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];assert not p.rotation and near(p.rect.width/U,210,.05) and near(p.rect.height/U,297,.05),'A4';ls=lines(p)
  for x in (26,32,40,110,173,183):assert exact((x,5),(x,252),ls),'spec columns'
  for y in [20]+list(range(28,253,8)):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,designation,name)
  if child:assert textclip(p,(110,28,173,36))=='Детали','child section'
  else:
   assert textclip(p,(40,36,110,44))=='СПУРВ.0117СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
   assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
   assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Сборочныеединицы' and textclip(p,(110,76,173,84))=='Детали','sections'
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect];return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,row in zip(starts,source):
   pos=row['position'];assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==row['designation'] and textclip(p,(111,y,172,y+8))==re.sub(r'\s+','',row['name']),'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(quant[pos])==str(row['quantity']),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
  # All remaining body rows must be empty: no nested child promoted to root.
  for y in range(starts[-1]+8,252,8):assert not textclip(p,(20.2,y+.2,204.8,y+7.8)),'extra spec row'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(row['position']),row['section'],row['designation'],row['name'],str(row['quantity'])] for row in source],'CSV'
 return {'separate_A4':True,'designation':designation,'positions':len(source),'occurrences':sum(quant.values()),'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','120*','32*','64*','30±0,1','60*','17*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','120*','32*','64*','30±0,1','60*','17*'},('font witnesses',result)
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
  for t in ('А-А','Б-Б','120*','32*','64*','30±0,1','60*','17*','4отв.⌀6±0,1','Зазорыдоупоровпо17мм;боковые','16и48ммотпереднейграни.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
  assert abs(next(s for t,s in spans if t=='А-А')/next(s for t,s in spans if t=='120*')-2)<.01,'section label'
  assert abs(next(s for t,s in spans if t=='Б-Б')/next(s for t,s in spans if t=='120*')-2)<.01,'section label B'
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
  for t in [(43,267),(303,267)]:arrow_at(t,(0,-1))
  for t in [(195,174),(195,320)]:arrow_at(t,(1,0))
  anchors=[('P1_UNIT/BODY',(440,91),(462,66),(476,66),1,'A'),('P2_GUIDE',(330,127),(310,149),(296,149),2,'A'),('P3_STOP_L',(73,251),(47,234),(33,234),3,'T'),('P3_STOP_R',(277,251),(305,234),(319,234),3,'T')]
  assert len(dots)==4,'four immediate occurrence dots'
  occ={}
  for c in a.children:
   if c.name=='P1_UNIT':
    for e in c.children:occ[c.name+'/'+e.name]=e.toCompound().moved(c.loc)
   else:occ[c.name]=c.toCompound()
  for n,t,b,e,k,view in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=occ[n].Solids()[0]
   point=cq.Vector((t[0]-320)/2,24,(135-t[1])/2) if view=='A' else cq.Vector((t[0]-55)/2,(315-t[1])/2,12)
   assert sh.isInside(point,1e-6),('position anchor not inside occurrence',n)
  dims=[((55,41),(295,41)),((30,66),(30,130)),((27,187),(27,315)),((55,346),(115,346)),((115,358),(235,358)),((81,335),(115,335)),((235,335),(269,335))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  tip=(275+6/math.sqrt(2),283+6/math.sqrt(2))
  assert exact(tip,(304,289),thin),'mount diameter target';arrow_at(tip,(tip[0]-304,tip[1]-289))
  crosses=[check_cross(p,xy) for xy in [(75,283),(275,283),(75,219),(275,219),(155,267),(195,235)]]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  ff,tt,aa,bb,sa,sb=views(a,occ)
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
  for x,y in [(330,123),(440,88),(335,107),(415,270),(475,240)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  for x,y,w,h in [(417,85,1.8,25),(421,85,1.8,25),(457,225,1.8,30),(461,225,1.8,30)]:assert rectfrac(x,y,w,h)<.03,('longitudinal pin hatch',x,y)
  for x,y,w,h in [(396,115.5,4,2.4),(452.5,262.5,2.4,2.6),(465,262.5,2.4,2.6)]:assert rectfrac(x,y,w,h)>.025,('thin insert hatch missing',x,y)
  for n,t,b,e,k,view in anchors:assert ink(t),'masked dot'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':4,'dimension_lines':len(dims),'center_crosses':6,'section_hatching':True,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e['top_specification']=check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g); e['inner_specification']=check_spec(ROOT/'subassembly-specification.pdf',ROOT/'subassembly-specification.csv',g,True);return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0117.step';pdf=ROOT/'SPURV-0117.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('mount_shift','body_bore_shift','notch_shift','insert_shift','pin_missing','pin_swap','pin_shift','unit_shift','unit_name_missing','stop_missing','stop_swap','stop_shift'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_pin','missing_insert_hatch','wrong_length','reverse_cut','wrong_position','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for label in ('sub_wrong_quantity','wrong_name','form2_wrong_designation','form2_org_split'):
   p=t/('inner-'+label+'.pdf');specification(p,label,child=True);neg.append(reject(lambda:check_spec(p,ROOT/'subassembly-specification.csv',g,True),'inner-'+label))
  for src,rect,check,label in [(spec,(175,93,181,98.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(439,90,441,92),lambda p:check_pdf(p,a,g),'dot masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath),('inner-spec',lambda p:specification(p,child=True),ROOT/'subassembly-specification.pdf'),('inner-csv',lambda p:spec_csv(p,child=True),ROOT/'subassembly-specification.csv')]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'subassembly-specification.pdf',ROOT/'subassembly-specification.csv',ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='a9cd05877136395bcb61d83521bdc868ede7c81b01dd3c157284e6ddc6b4370b'
if __name__=='__main__':main()
