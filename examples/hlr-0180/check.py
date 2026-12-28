"""Independent geometry and PDF audit; educational nominal assembly only."""
import math,re,hashlib,json,tempfile,csv,itertools,io
from fontTools.ttLib import TTFont
from pathlib import Path
from collections import Counter
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES,POSES
from form2_layout import verify_form2
from drawing import render,specification,spec_csv,front,top,A,B,U,ROOTNAME,POS,NOTES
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
 root=roots.Value(1);assert name(root)=='SPURV_0180';seq=TDF_LabelSequence();tool.GetComponents_s(root,seq);result={}
 for i in range(1,seq.Length()+1):
  l=seq.Value(i);dst=TDF_Label();assert tool.GetReferredShape_s(l,dst) and not tool.IsAssembly_s(dst);n=name(l);assert n not in result
  t=tool.GetLocation_s(l).Transformation();result[n]={'address':[entry(root),entry(l)],'definition':entry(dst),'matrix':[[round(t.Value(i,j),9) for j in range(1,5)] for i in range(1,4)]}
 assert set(result)==set(NAMES) and len({r['definition'] for r in result.values()})==5,'distinct definition addresses'
 for n,xyz in zip(NAMES,POSES):
  assert [v[3] for v in result[n]['matrix']]==list(xyz),('XCAF address pose',n)
  assert [v[:3] for v in result[n]['matrix']]==[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]],('unexpected XCAF orientation',n)
 return result



def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path);assert a.name=='SPURV_0180' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==5 and len(cq.importers.importStep(str(path)).val().Solids())==5,'flat count'
 address=xcaf_addresses(path);q=math.pi
 bb=[(0,128,0,68,0,16),(14,48,8,60,10,40),(78,114,8,60,10,44),(26.5,35.5,11.5,20.5,0,44),(91,101,49.5,59.5,0,48)]
 volume=[128*68*10+116*24*6-q*(4*3.25**2+2.7**2+3.7**2)*10,
 34*52*30-34*24.4*6.3-34*24*12/2-q*2.8**2*30,
 36*52*34-36*24.4*6.3-36*30*10/2-q*3.8**2*34,
 q*(2.5**2*40+4.5**2*4),q*(3.5**2*44+5**2*4)]
 def c(r,x,y,z0,z1):return (r,x,y,z0,z1,2*q*r*(z1-z0))
 C=[[c(3.25,x,y,0,10) for x,y in [(6,8),(122,8),(6,60),(122,60)]]+[c(2.7,31,16,0,10),c(3.7,96,54.5,0,10)],
 [c(2.8,31,16,10,40)],[c(3.8,96,54.5,10,44)],[c(2.5,31,16,0,40),c(4.5,31,16,40,44)],[c(3.5,96,54.5,0,44),c(5,96,54.5,44,48)]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid body'
  assert eq(bounds(sh),bb[i]),('bounds',n,bounds(sh),bb[i]);assert near(sh.Volume(),volume[i],1e-4),('independent volume',n,sh.Volume(),volume[i])
  cy=[];slope=[];slot=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();b=f.BoundingBox();axis=cc.Axis().Direction()
    assert abs(axis.Z())>.999999,'unexpected cylinder axis'
    cy.append((cc.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,f.Area()))
   else:
    assert f.geomType()=='PLANE','unexpected surface'
    v=f.normalAt();bb0=f.BoundingBox()
    if abs(v.y)>1e-5 and abs(v.z)>1e-5:slope.append((*bounds(f),abs(v.y),abs(v.z),f.Area()))
    if i in (1,2) and near(bb0.zmin,16.3) and near(bb0.zmax,16.3):slot.append((*bounds(f),f.Area()))
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  if i in (1,2):
   x0,x1,y0,y1,z0,z1=(14,48,22,46,28,40) if i==1 else (78,114,19,49,34,44)
   w=(y1-y0)/2;h=z1-z0;length=math.hypot(w,h)
   exp=[(x0,x1,y0,34,z0,z1,h/length,w/length,(x1-x0)*length),(x0,x1,34,y1,z0,z1,h/length,w/length,(x1-x0)*length)]
   assert len(slope)==2 and all(eq(x,y) for x,y in zip(sorted(slope),sorted(exp))),('V slopes actual bounds, area and normal',n,slope)
   assert len(slot)==1 and eq(slot[0],(x0,x1,21.8,46.2,16.3,16.3,(x1-x0)*24.4)),('guide slot roof',n,slot)
  else:assert not slope,'unexpected inclined surfaces'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'analytic_volume_mm3':volume[i],'cylinders':cy,'V_planes':slope,'slot_roof':slot,'position':i+1,'xcaf_address':address[n]['address'],'definition_xcaf':address[n]['definition']}
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 # Distinct station wall/void probes and actual guide clearance at both stations.
 base=d[NAMES[0]].Solids()[0]
 for x,zap,zmax,yw in ((31,28,40,12),(96,34,44,15)):
  sh=d[NAMES[1] if x==31 else NAMES[2]].Solids()[0]
  assert not sh.isInside(cq.Vector(x,34,zap+.2),1e-6) and sh.isInside(cq.Vector(x,34,zap-.2),1e-6),'V apex'
  for y in (22.1,34,45.9):
   assert base.isInside(cq.Vector(x,y,15.9),1e-6) and not sh.isInside(cq.Vector(x,y,15.9),1e-6),'tongue occupied'
  assert not sh.isInside(cq.Vector(x,34,16.2),1e-6) and sh.isInside(cq.Vector(x,34,16.4),1e-6),'roof clearance'
  for y,material in ((21.7,True),(21.9,False),(46.1,False),(46.3,True)):
   assert sh.isInside(cq.Vector(x,y,14),1e-6)==material,'slot side clearance'
  for dz in (2,4,6):
   y=34+yw*dz/(zmax-zap)
   assert not sh.isInside(cq.Vector(x,y-.1,zap+dz),1e-6) and sh.isInside(cq.Vector(x,y+.1,zap+dz),1e-6),'V slope probe'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'xcaf_addresses':address,'nominal_guide_clearance_each_side_mm':.2,'nominal_guide_clearance_roof_mm':.3,'actual_fits_unassigned':True}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def glyph_witness(page,pix,rect,text=None):
 # Actual embedded glyph outlines prevent a nearby shelf or grid from making
 # a fully white-masked text bbox look nonblank. Horizontal text only here.
 chosen=[];buf=pix.samples_mv;scale=2
 fontref=[f for f in page.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
 font=TTFont(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
 for tr in page.get_texttrace():
  st=''.join(chr(c[0]) for c in tr['chars']);x0,y0,x1,y1=[v/U for v in tr['bbox']];cx=(x0+x1)/2;cy=(y0+y1)/2
  if rect[0]<cx<rect[2] and rect[1]<cy<rect[3] and (text is None or st==text):
   assert tr['dir']==(1.,0.)
   for c in tr['chars']:
    if chr(c[0]).strip():
     gl=font['glyf'][order[c[1]]];k=tr['size']/upm;ox,oy=c[2]
     aa,bb,dd,ee=(ox+gl.xMin*k,oy-gl.yMax*k,ox+gl.xMax*k,oy-gl.yMin*k)
     l,t,r,b=[round(v*scale) for v in (aa,bb,dd,ee)]
     assert l<r and t<b,('empty glyph',st,chr(c[0]))
     dark=sum(sum(v<145 for v in buf[j*pix.stride+l:j*pix.stride+r]) for j in range(t,b))
     assert dark/max(1,(r-l)*(b-t))>.015,('masked glyph',st,chr(c[0]))
   chosen.append(tr)
 return chosen
def check_spec(path,csvpath,g):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];assert not p.rotation and near(p.rect.width/U,210,.05) and near(p.rect.height/U,297,.05)
  ls=lines(p)
  for x in (26,32,40,110,173,183):assert exact((x,5),(x,252),ls),'spec columns'
  for y in (20,28,36,44,52,60,68,76,84,92,100,108,116,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0180СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60+8*i,i+1,re.sub(r'\s+','',r['name'])) for i,r in enumerate(R['parts'])]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect];return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(20.2,y,31.8,y+8))=='','unconfirmed format or zone'
   assert textclip(p,(183.1,y,204.9,y+8))=='Невыпущ.','unsupported detailing status'
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0180.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])=='1','spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
   for rect,txt in (((33,y,39,y+8),str(pos)),((41,y,109,y+8),f'СПУРВ.0180.{pos:03d}'),((111,y,172,y+8),R['parts'][pos-1]['name']),((174,y,182,y+8),str(g['quantities'][pos]))):
    assert len(glyph_witness(p,pix,rect,txt))==1,('missing actual BOM glyph',pos,txt)
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0180.{pos:03d}',name,'1'] for pos,name in enumerate([r['name'] for r in R['parts']],1)],'CSV'
 return {'separate_A4':True,'five_positions':True,'five_occurrences':True,'form2':check}
REQHASH='1538be64f0f3a72b0364942baae1f994e5467c9de9e655616d63a739ca9650cd'
def check_pdf(path,a,g,spec=None,csvpath=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А–А','Б–Б','128*','48*','68*','24*','30*','Учебныйлист.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);arrows=[];dots=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
    if len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
     b=dr['rect'];dots.append(((b.x0+b.x1)/2/U,(b.y0+b.y1)/2/U,b.width/U))
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for y in (176,328):
   arrow_at((102,y),(-1,0));assert exact((102,y-2.5),(102,y+2.5),lines(p,.79,.81))
   arrow_at((232,y),(1,0));assert exact((232,y-2.5),(232,y+2.5),lines(p,.79,.81))
  anchors=[('T',(64,299),(75,339),(90,339),1),('A',(389,73),(342,75),(328,75),2),
   ('B',(493,203),(542,198),(556,198),3),('A',(400,41),(372,29),(358,29),4),
   ('B',(409,171),(382,162),(368,162),5)]
  assert len(dots)==5,'five occurrences'
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  fontref=[f for f in p.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
  font=TTFont(io.BytesIO(d.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
  heights=[]
  for view,t,b,e,k in anchors:
   n=NAMES[k-1]
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-8,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
   if view=='T':point=cq.Vector((t[0]-40)/2,(320-t[1])/2,5)
   elif view=='A':point=cq.Vector(31,(t[0]-365)/2,(125-t[1])/2)
   else:point=cq.Vector(96,(515-t[0])/2,(263-t[1])/2)
   assert sh.isInside(point,1e-6),('position anchor not inside occurrence',n)
   assert ink(t),'masked dot';sp=glyph_witness(p,pix,(x0-.2,b[1]-8,x1+.2,b[1]-.5),str(k));assert len(sp)==1
   cc=sp[0]['chars'][0];gl=font['glyf'][order[cc[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-5)<.1;heights.append(round(h,3))
  dims=[((40,145),(296,145)),((309,30),(309,126)),((309,184),(309,320)),((409,29),(457,29)),((417,152),(477,152))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);dr=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-dr[0],-dr[1]));arrow_at(r,dr)
  assert textclip(p,(409,21,457,28))=='24*' and textclip(p,(417,144,477,151))=='30*','distinct addressed V mouth widths'
  # The thick V-apex edges must not be overdrawn by the guide centerline.
  assert not any(abs(l[1]-252)<.04 and abs(r[1]-252)<.04 and min(max(l[0],r[0]),136)-max(min(l[0],r[0]),68)>.1 for l,r in thin)
  assert not any(abs(l[1]-252)<.04 and abs(r[1]-252)<.04 and min(max(l[0],r[0]),268)-max(min(l[0],r[0]),196)>.1 for l,r in thin)
  crosses=[check_cross(p,top(xy)) for xy in [(6,8),(122,8),(6,60),(122,60),(31,16),(96,54.5)]]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  occ={ch.name:ch.toCompound() for ch in a.children};ff,tt,aa,bb,sa,sb=views(a,occ)
  assert set(sa)=={NAMES[0],NAMES[1]} and set(sb)=={NAMES[0],NAMES[2]},'actual material cuts or longitudinal uncut pins'
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for u,v in zip(row,row[1:]):
     u,v=fn(u),fn(v);n=max(1,int(math.dist(u,v)/.8));out += [(u[0]+(v[0]-u[0])*(k+.39)/n,u[1]+(v[1]-u[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa,bb),[front,top,A,B])]
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR',i)
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  for i,t0 in enumerate(NOTES):
   y=275+4.9*i;rect=(344,y-4.8,588,y+.6)
   sp=glyph_witness(p,pix,rect);assert len(sp)==1 and ''.join(chr(c[0]) for c in sp[0]['chars']).strip()==t0.strip(),('note address or raster',i)
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  # V-mouth voids, material and longitudinal pins from actual raster.
  for rect in ((372,111,10,8),(383,55,5,8),(465,57,8,12),(482,184,8,12),(425,248,10,8)):
   assert rectfrac(*rect)>.02,('material hatch missing',rect)
  for rect in ((426,51,14,4),(442,180,10,4),(393,60,3,10),(400,200,4,12)):
   assert rectfrac(*rect)<.025,('void or longitudinal pin hatched',rect)
  import numpy as np
  direction_proof=[]
  for rect,direction in (((372,111,10,8),-1),((383,55,5,8),1),((465,57,8,12),1),((482,184,8,12),1),((425,248,10,8),-1)):
   x,y,w,h=rect;im=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x,y,x+w,y+h)]),colorspace=fitz.csGRAY,alpha=False)
   mask=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width)<165;k=7
   c0=mask[k:-k,k:-k];plus=float((c0 & mask[2*k:,2*k:]).sum())/max(1,int(c0.sum()));minus=float((c0 & mask[:-2*k,2*k:]).sum())/max(1,int(c0.sum()))
   good,bad=(plus,minus) if direction>0 else (minus,plus)
   assert good>bad+.2 and good>.45,('hatch direction',rect,good,bad)
   direction_proof.append({'rect_mm':rect,'pdf_slope':direction,'aligned_ink_ratio':good,'opposite_ratio':bad})
  # Physical section letters at each trace and title.
  labels=[]
  for x,y,t0 in ((116,179,'А'),(116,331,'А'),(246,179,'Б'),(246,331,'Б'),(433,13,'А–А'),(447,141,'Б–Б')):
   sp=glyph_witness(p,pix,(x-12,y-10,x+12,y+3),t0);assert len(sp)==1,('section label',t0,x,y)
   for cc in sp[0]['chars']:
    if chr(cc[0]) not in 'АБ':continue
    gl=font['glyf'][order[cc[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-7)<.1;labels.append(round(h,3))
  # Physical dimension numerals; use actual embedded font outlines even for vertical dimensions.
  dimheights={}
  for tr in p.get_texttrace():
   st=''.join(chr(c[0]) for c in tr['chars'])
   if st not in ('128*','48*','68*','24*','30*'):continue
   hh=[]
   for cc in tr['chars']:
    if chr(cc[0]).isdigit():
     gl=font['glyf'][order[cc[1]]];hh.append((gl.yMax-gl.yMin)*tr['size']/upm/U)
   assert hh and all(abs(v-3.5)<.1 for v in hh),('dim physical height',st,hh)
   dimheights[st]=[round(v,3) for v in hh]
  assert set(dimheights)=={'128*','48*','68*','24*','30*'}
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':5,'dimension_lines':5,'center_crosses':6,'section_hatching':True,'physical_hatch_direction':direction_proof,'position_digit_heights_mm':heights,'trace_letter_heights_mm':labels,'dimension_digit_heights_mm':dimheights}
  e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0180.step';pdf=ROOT/'SPURV-0180.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[];same_volume={};same_words=[]
 def tokens(p):
  with fitz.open(str(p)) as d:return Counter(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('guide_height','mount_missing','mount_shift','base_pin_shift','v_shift','v_depth','slot_narrow','prism_hole_shift','prism_hole_missing','prism_bore','pin_missing','swap_prisms','swap_pins','prism_shift','pin_shift','swap_addresses'):
   p=t/(label+'.step');make_model(p,label)
   if label in ('mount_shift','base_pin_shift','v_shift','prism_hole_shift','swap_prisms','swap_pins','prism_shift','pin_shift','swap_addresses'):
    delta=cq.importers.importStep(str(p)).val().Volume()-a.toCompound().Volume();assert abs(delta)<1e-4; same_volume[label]=delta
   neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_pin','missing_prism_hatch','same_hatch','wrong_length','wrong_v_width','reverse_cut','wrong_position','wrong_position_anchor','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label)
   if label=='wrong_v_width':assert tokens(p)==tokens(pdf);same_words.append(label)
   neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','wrong_format','false_detail_release','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,93,181,98.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(63,298,65,300),lambda p:check_pdf(p,a,g),'dot masked'),(spec,(112,68.5,145,75.2),lambda p:check_spec(p,csvpath,g),'prism name masked'),(pdf,(79,332,86,338),lambda p:check_pdf(p,a,g),'position number masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'same_volume_negative_delta_mm3':same_volume,'same_text_multiset_rejected':same_words,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
