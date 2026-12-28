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
 root=roots.Value(1);assert name(root)=='SPURV_0124';seq=TDF_LabelSequence();tool.GetComponents_s(root,seq);result={}
 for i in range(1,seq.Length()+1):
  l=seq.Value(i);dst=TDF_Label();assert tool.GetReferredShape_s(l,dst) and not tool.IsAssembly_s(dst);n=name(l);assert n not in result
  t=tool.GetLocation_s(l).Transformation();result[n]={'address':[entry(root),entry(l)],'definition':entry(dst),'matrix':[[round(t.Value(i,j),9) for j in range(1,5)] for i in range(1,4)]}
 assert set(result)==set(NAMES) and len({r['definition'] for r in result.values()})==7
 assert result[NAMES[5]]['definition']==result[NAMES[6]]['definition'] and result[NAMES[7]]['definition']==result[NAMES[8]]['definition'],'shared key and pin definitions'
 for n,xyz in [(NAMES[5],[20,0,0]),(NAMES[6],[60,0,0]),(NAMES[7],[30,0,0]),(NAMES[8],[70,0,0])]:assert [v[3] for v in result[n]['matrix']]==xyz,('XCAF address pose',n)
 return result

def check_model(path):
 import numpy as np
 from OCP.BRepGProp import BRepGProp
 from OCP.GProp import GProp_GProps
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path);assert a.name=='SPURV_0124' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==9 and len(cq.importers.importStep(str(path)).val().Solids())==9,'flat count'
 address=xcaf_addresses(path);q=math.pi
 B=[(0,45,-10,10,-10,10),(55,100,-10,10,-10,10),(15,85,-24,24,-24,24),(15,45,-15,15,-15,15),(55,85,-17,17,-17,17),(20,40,-3,3,7,12),(60,80,-3,3,7,12),(26,34,-4,4,-28,-12),(66,74,-4,4,-28,-12)]
 # Independent radial-bore volume integral: y=h sin(theta), smooth Gauss-Legendre integral.
 nodes,weights=np.polynomial.legendre.leggauss(64);theta=nodes*q/2;h=2.25;ys=h*np.sin(theta)
 def bore_vol(radius,inner=None):
  thickness=np.sqrt(radius**2-ys**2)-(np.sqrt(inner**2-ys**2) if inner is not None else 12)
  return float(q*h*h*np.dot(weights,np.cos(theta)**2*thickness))
 strip=3*math.sqrt(100-9)+100*math.asin(.3)
 shaft_v=q*100*45-(strip-42)*20;bush_slot_area=78-strip
 V=[shaft_v,shaft_v,q*(24**2*70-15**2*30-12**2*10-17**2*30)-bore_vol(24,15)-bore_vol(24,17),q*(15**2-10**2)*30-bush_slot_area*20-bore_vol(15),q*(17**2-10**2)*30-bush_slot_area*20-bore_vol(17),600,600,q*(2**2*12+4**2*4),q*(2**2*12+4**2*4)]
 def X(r,a,b):return ('X',r,0,0,a,b)
 def Z(r,x,a,b):return ('Z',r,x,0,a,b)
 C=[[X(10,0,45)],[X(10,55,100)],[X(24,15,85),X(15,15,45),X(12,45,55),X(17,55,85),Z(h,30,-24,-math.sqrt(15**2-h**2)),Z(h,70,-24,-math.sqrt(17**2-h**2))],
    [X(15,15,45),X(10,15,45),Z(h,30,-15,-12)],[X(17,55,85),X(10,55,85),Z(h,70,-17,-12)],[],[],[Z(2,30,-24,-12),Z(4,30,-28,-24)],[Z(2,70,-24,-12),Z(4,70,-28,-24)]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid solid';assert eq(bounds(sh),B[i]),('bounds',n,bounds(sh),B[i])
  props=GProp_GProps();err=BRepGProp.VolumeProperties_s(sh.wrapped,props,1e-9,True,False);volume=props.Mass();assert near(volume,V[i],1e-4),('independent volume',n,volume,V[i])
  cy=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox();axis=c.Axis().Direction()
    if abs(axis.X())>.999999:cy.append(('X',c.Radius(),loc.Y(),loc.Z(),bb.xmin,bb.xmax))
    elif abs(axis.Z())>.999999:cy.append(('Z',c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
    else:raise AssertionError('unexpected cylinder axis')
   else:assert f.geomType()=='PLANE','non planar/cylinder face'
  assert len(cy)==len(C[i]) and all(x[0]==y[0] and eq(x[1:],y[1:]) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  def inside(x,y,z):return sh.isInside(cq.Vector(x,y,z),1e-7)
  if i in (0,1):
   x=20 if i==0 else 60
   assert not inside(x+.2,0,8) and inside(x-.2,0,8) and not inside(x+10,2.9,8) and inside(x+10,3.1,8) and inside(x+19.8,0,6.9) and inside(x+20.2,0,8),'shaft slot location/width/depth'
  if i in (3,4):
   x=20 if i==3 else 60;pinx=30 if i==3 else 70
   assert not inside(x+.2,0,12) and inside(x-.2,0,12) and not inside(x+10,2.9,12) and inside(x+10,3.1,12) and inside(x+10,0,13.1),'inner slot location/width/depth'
   assert not inside(pinx,0,-12.1) and inside(pinx,0,-11.9),'blind radial bore depth'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':volume,'occt_nonadaptive_volume_mm3':sh.Volume(),'occt_adaptive_error_estimate':err,'analytic_volume_mm3':V[i],'cylinders':cy,'position':(1,2,3,4,5,6,6,7,7)[i],'xcaf_address':address[n]['address'],'definition_xcaf':address[n]['definition']}
 for i,j,move in [(5,6,(40,0,0)),(7,8,(40,0,0))]:
  sh=d[NAMES[i]].translate(cq.Vector(*move));t=d[NAMES[j]];assert near(sh.cut(t).Volume(),0,1e-5) and near(t.cut(sh).Volume(),0,1e-5),'same repeat shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 gap=d[NAMES[1]].BoundingBox().xmin-d[NAMES[0]].BoundingBox().xmax;assert near(gap,10),'gap'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'xcaf_addresses':address,'repeated_keys_equal_shape':True,'repeated_pins_equal_shape':True,'nominal_shaft_gap_mm':gap,'radial_bore_volume_check':'64-node Gauss-Legendre independent cylindrical intersection integral'}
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
  for y in (20,28,36,44,52,60,68,76,84,92,100,108,116,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0124СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Валиклевый'),(68,2,'Валикправый'),(76,3,'Муфта'),(84,4,'Втулкалевая'),(92,5,'Втулкаправая'),(100,6,'Шпонка'),(108,7,'Штифтсголовкой')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0124.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(2 if pos in (6,7) else 1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0124.{pos:03d}','Штифт с головкой' if name=='Штифтсголовкой' else name.replace('Валик','Валик ').replace('Втулка','Втулка '),str(2 if pos in (6,7) else 1)] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'seven_positions':True,'nine_occurrences':True,'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','100*','70±0,1','⌀48±0,1','⌀20*','10*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','100*','70±0,1','⌀48±0,1','⌀20*','10*'},('font witnesses',result)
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
  for t in ('А-А','Б-Б','100*','70±0,1','⌀48±0,1','⌀20*','10*','Вылетваликовпо15мм.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
  assert abs(next(s for t,s in spans if t=='А-А')/next(s for t,s in spans if t=='100*')-2)<.01,'section label'
  assert abs(next(s for t,s in spans if t=='Б-Б')/next(s for t,s in spans if t=='100*')-2)<.01,'section label B'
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
  for t in [(390,43),(390,160)]:arrow_at(t,(-1,0))
  for t in [(115,43),(115,163)]:arrow_at(t,(1,0))
  anchors=[('P1_SHAFT_L',(65,100),(48,84),(34,84),1,'F'),('P2_SHAFT_R',(235,290),(267,280),(281,280),2,'A'),('P3_SLEEVE',(125,62),(106,46),(92,46),3,'F'),('P4_BUSH_L',(93,264),(70,237),(56,237),4,'A'),('P5_BUSH_R',(205,260),(230,237),(244,237),5,'A'),('P6_KEY_L',(105,268),(110,223),(124,223),6,'A'),('P6_KEY_R',(185,268),(185,223),(171,223),6,'A'),('P7_PIN_L',(115,344),(105,369),(91,369),7,'A'),('P7_PIN_R',(195,344),(205,369),(219,369),7,'A')]
  assert len(dots)==9,'nine occurrence dots'
  for n,t,b,e,k,view in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0];assert sh.isInside(cq.Vector((t[0]-55)/2,0,((290 if view=='A' else 100)-t[1])/2),1e-6),('position anchor not inside occurrence',n)
  dims=[((55,28),(255,28)),((85,182),(225,182)),((290,52),(290,148)),((305,270),(305,310)),((145,301),(165,301))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  crosses=[check_cross(p,xy) for xy in [(390,100),(380,285)]]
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
  for x,y in [(130,245),(87,261),(215,257),(350,270),(370,270),(375,263),(410,277)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(125,285),(200,280),(113,332)]:assert frac(x,y)<.055,('fastener or void hatched',x,y)
  for x in (110,190):
   assert sum(ink((x+i*.2,267+j*.2),0) for i in range(15) for j in range(10))/150<.03,'longitudinal key hatch'
  for n,t,b,e,k,view in anchors:assert ink(t),'masked dot'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':9,'dimension_lines':len(dims),'center_crosses':2,'section_hatching':True,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0124.step';pdf=ROOT/'SPURV-0124.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('keyway_shift','pin_hole_shift','bush_slot_shift','shaft_shift','bush_shift','key_missing','key_shift','key_swap','pin_missing','pin_shift','pin_swap'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_shaft','missing_bush_hatch','wrong_length','reverse_cut','wrong_position','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,101,181,106.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(104,267,106,269),lambda p:check_pdf(p,a,g),'dot masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='4b5e040ed669853cc63cd96cc775e8585d1ac55c9e24ffe80faee4611b00daf3'
if __name__=='__main__':main()
