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
 root=roots.Value(1);assert name(root)=='SPURV_0154';seq=TDF_LabelSequence();tool.GetComponents_s(root,seq);result={}
 for i in range(1,seq.Length()+1):
  l=seq.Value(i);dst=TDF_Label();assert tool.GetReferredShape_s(l,dst) and not tool.IsAssembly_s(dst);n=name(l);assert n not in result
  t=tool.GetLocation_s(l).Transformation();result[n]={'address':[entry(root),entry(l)],'definition':entry(dst),'matrix':[[round(t.Value(i,j),9) for j in range(1,5)] for i in range(1,4)]}
 assert set(result)==set(NAMES) and len({r['definition'] for r in result.values()})==5
 assert result[NAMES[4]]['definition']==result[NAMES[5]]['definition'],'shared tie definition'
 for n,xyz in zip(NAMES,([0,0,0],[32,37,0],[86,37,0],[0,0,0],[112,31,0],[112,43,0])):
  assert [v[3] for v in result[n]['matrix']]==xyz,('XCAF address pose',n)
  assert [v[:3] for v in result[n]['matrix']]==[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]],('unexpected XCAF orientation',n)
 return result
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path);assert a.name=='SPURV_0154' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==6 and len(cq.importers.importStep(str(path)).val().Solids())==6,'flat count'
 address=xcaf_addresses(path);q=math.pi
 bb=[(0,124,0,74,0,14),(19,45,24,50,0,17),(70,102,21,53,0,18),(104,120,27,47,14,29),(107,117,26,36,2,32),(107,117,38,48,2,32)]
 volume=[124*74*14-q*(4*3.5**2+9.1**2+12.1**2+2*3.2**2)*14,q*((9**2-4**2)*14+(13**2-4**2)*3),q*((12**2-6**2)*14+(16**2-6**2)*4),16*20*15-2*q*3.2**2*15,q*(3**2*27+5**2*3),q*(3**2*27+5**2*3)]
 def c(r,x,y,z0,z1):return (r,x,y,z0,z1,2*q*r*(z1-z0))
 C=[[c(3.5,x,y,0,14) for x,y in [(12,12),(112,12),(12,62),(112,62)]]+[c(r,x,37,0,14) for r,x in [(9.1,32),(12.1,86)]]+[c(3.2,112,y,0,14) for y in (31,43)],
    [c(r,32,37,z0,z1) for r,z0,z1 in [(9,0,14),(13,14,17),(4,0,17)]],
    [c(r,86,37,z0,z1) for r,z0,z1 in [(12,0,14),(16,14,18),(6,0,18)]],
    [c(3.2,112,y,14,29) for y in (31,43)],
    [c(r,112,31,z0,z1) for r,z0,z1 in [(3,2,29),(5,29,32)]],
    [c(r,112,43,z0,z1) for r,z0,z1 in [(3,2,29),(5,29,32)]]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid body'
  assert eq(bounds(sh),bb[i]),('bounds',n,bounds(sh),bb[i]);assert near(sh.Volume(),volume[i],1e-4),('independent volume',n,sh.Volume(),volume[i])
  cy=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();b=f.BoundingBox();axis=cc.Axis().Direction();assert abs(axis.Z())>.999999,'unexpected cylinder axis'
    cy.append((cc.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,f.Area()))
   else:assert f.geomType()=='PLANE','unexpected surface'
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'analytic_volume_mm3':volume[i],'cylinders':cy,'position':(1,2,3,4,5,5)[i],'xcaf_address':address[n]['address'],'definition_xcaf':address[n]['definition']}
 sh=d[NAMES[4]].translate(cq.Vector(0,12,0));t=d[NAMES[5]];assert near(sh.cut(t).Volume(),0,1e-5) and near(t.cut(sh).Volume(),0,1e-5),'same repeat shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 # Distinct nominal bush bores and seat pairs are not interchangeable with each other.
 for n,x,body,bore,seat in ((NAMES[1],32,9,4,9.1),(NAMES[2],86,12,6,12.1)):
  sh=d[n].Solids()[0];plate=d[NAMES[0]].Solids()[0]
  assert not sh.isInside(cq.Vector(x,37,7),1e-7),'blocked bush bore'
  for k in range(8):
   th=k*q/4
   assert sh.isInside(cq.Vector(x+(body+bore)/2*math.cos(th),37+(body+bore)/2*math.sin(th),7),1e-7),'bush wall'
   assert not plate.isInside(cq.Vector(x+(body+seat)/2*math.cos(th),37+(body+seat)/2*math.sin(th),7),1e-7),'nominal clearance occupied'
 assert abs(d[NAMES[1]].Volume()-d[NAMES[2]].Volume())>100,'distinct bushing definition'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'xcaf_addresses':address,'repeated_ties_equal_shape':True,'nominal_diametral_clearance_mm':[.2,.2],'actual_fits_unassigned':True}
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
  for y in (20,28,36,44,52,60,68,76,84,92,100,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0154СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Плита'),(68,2,'Втулкамалая'),(76,3,'Втулкабольшая'),(84,4,'Упорбоковой'),(92,5,'Стяжнойэлемент')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect];return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(20.2,y,31.8,y+8))=='','unconfirmed format or zone'
   assert textclip(p,(183.1,y,204.9,y+8))=='Невыпущ.','unsupported detailing status'
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0154.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(2 if pos==5 else 1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
   for rect,txt in (((33,y,39,y+8),str(pos)),((41,y,109,y+8),f'СПУРВ.0154.{pos:03d}'),((111,y,172,y+8),R['parts'][pos-1]['name']),((174,y,182,y+8),str(g['quantities'][pos]))):
    assert len(glyph_witness(p,pix,rect,txt))==1,('missing actual BOM glyph',pos,txt)
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0154.{pos:03d}',name,str(2 if pos==5 else 1)] for pos,name in enumerate(('Плита','Втулка малая','Втулка большая','Упор боковой','Стяжной элемент'),1)],'CSV'
 return {'separate_A4':True,'five_positions':True,'six_occurrences':True,'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А–А','Б–Б','124*','74*','32*','⌀8*','⌀12*','14*','4 отв. ⌀7*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals;result[text]=vals
 assert set(result)=={'А–А','Б–Б','124*','74*','32*','⌀8*','⌀12*','14*','4 отв. ⌀7*'}
 for t,vals in result.items():
  expected=7 if t in ('А–А','Б–Б') else 3.5
  assert all(abs(q-expected)<.09 for q in vals),('actual glyph cap height',t,vals)
 return {k:[round(v,3) for v in vals] for k,vals in result.items()}
def check_pdf(path,a,g,spec=None,csvpath=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А–А','Б–Б','124*','74*','32*','⌀8*','⌀12*','14*','4отв.⌀7*','⌀18,2/18и⌀24,2/24.','Резьба,стандартиспособкреплениянезаданы.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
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
  for x in (29,299):
   arrow_at((x,241),(0,-1));assert exact((x-2.5,241),(x+2.5,241),lines(p,.79,.81))
  for y in (157,325):
   arrow_at((264,y),(1,0));assert exact((264,y-2.5),(264,y+2.5),lines(p,.79,.81))
  anchors=[(NAMES[0],(80,183),(57,153),(43,153),1,'T',7),(NAMES[1],(119,251),(117,331),(103,331),2,'T',15),(NAMES[2],(230,259),(240,331),(254,331),3,'T',16),(NAMES[3],(275,241),(292,269),(304,269),4,'T',20),(NAMES[4],(438,199),(451,183),(465,183),5,'B',None),(NAMES[5],(414,199),(402,183),(388,183),5,'B',None)]
  assert len(dots)==6,'six occurrence dots'
  for n,t,b,e,k,view,z in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-8,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0];point=cq.Vector((t[0]-40)/2,(315-t[1])/2,z) if view=='T' else cq.Vector(112,(500-t[0])/2,(260-t[1])/2);assert sh.isInside(point,1e-6),('position anchor not inside occurrence',n)
  dims=[((40,348),(288,348)),((310,167),(310,315)),((302,46),(302,110)),((321,82),(321,110))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);dr=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-dr[0],-dr[1]));arrow_at(r,dr)
  for l,r,ya in ((386,402,76),(490,514,74)):
   assert exact((l-5,59),(r+5,59),thin) and exact((l,ya),(l,57),thin) and exact((r,ya),(r,57),thin)
   arrow_at((l,59),(1,0));arrow_at((r,59),(-1,0))
  assert textclip(p,(380,51,410,58))=='⌀8*' and textclip(p,(484,51,520,58))=='⌀12*','distinct addressed bore diameters'
  h=7/math.sqrt(2);tip=(64-h,191+h);elbow=(48,212);assert exact(tip,elbow,thin);arrow_at(tip,(tip[0]-elbow[0],tip[1]-elbow[1]))
  crosses=[check_cross(p,top(xy)) for xy in [(12,12),(112,12),(12,62),(112,62),(32,37),(86,37),(112,31),(112,43)]]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  occ={ch.name:ch.toCompound() for ch in a.children};ff,tt,aa,bb,sa,sb=views(a,occ)
  assert set(sa)==set(NAMES[:4]) and set(sb)=={NAMES[0],NAMES[3]},'actual material cuts or longitudinal uncut ties'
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
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  note_texts=['1. * Размеры для справок.','2. Оси втулок: x = 32 и 86 мм, y = 37 мм.','Пары номиналов: ⌀18,2/18 и ⌀24,2/24.','Поля допусков и способ удержания не заданы.','3. Оси отв. ⌀7: x = 12, 112 мм; y = 12, 62 мм.','Отсчёт x, y от левого и нижнего торцов вида.','4. Упор: x = 104–120 мм; y = 27–47 мм.','Оси крепежа: x = 112 мм; y = 31, 43 мм.','5. Элемент 5 — условный гладкий габарит.','Резьба, стандарт и способ крепления не заданы.','6. Материал, масса, нагрузки, Ra не назначены.','7. Деталировки не выпущены.','8. Учебное задание. Не для производства.']
  for i,t0 in enumerate(note_texts):
   y=284+5.4*i;rect=(404,y-4.9,588,y+.6)
   sp=glyph_witness(p,pix,rect);assert len(sp)==1 and ''.join(chr(c[0]) for c in sp[0]['chars']).strip()==t0,('technical note address or raster',i)
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  for rect in ((340,90,8,12),(379,94,4,8),(482,93,4,8),(547,66,8,7),(360,238,5,8),(423,212,5,8)):
   assert rectfrac(*rect)>.025,('material hatch missing',rect)
  for rect in ((389,84,3,16),(495,83,4,18),(409,215,3,18),(433,215,3,18)):
   assert rectfrac(*rect)<.025,('fastener or void hatched',rect)
  # Independent physical hatch-direction correlation in compact material-only rectangles.
  # A +45° line in CAD appears slope -1 in top-left PDF coordinates.
  import numpy as np
  direction_proof=[]
  for rect,direction in (((340,90,8,12),-1),((379,94,4,8),1),((482,93,4,8),1),((547,66,8,7),1),((360,238,5,8),-1),((423,212,5,8),1)):
   x,y,w,h=rect;im=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x,y,x+w,y+h)]),colorspace=fitz.csGRAY,alpha=False)
   mask=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width)<165;k=10
   c0=mask[k:-k,k:-k];plus=float((c0 & mask[2*k:,2*k:]).sum())/max(1,int(c0.sum()));minus=float((c0 & mask[:-2*k,2*k:]).sum())/max(1,int(c0.sum()))
   good,bad=(plus,minus) if direction>0 else (minus,plus)
   assert good>bad+.25 and good>.55,('hatch direction',rect,good,bad)
   direction_proof.append({'rect_mm':rect,'pdf_slope':direction,'aligned_ink_ratio':good,'opposite_ratio':bad})
  # Physical position label heights and visibility, not only PDF text extraction.
  fontref=[f for f in p.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
  font=TTFont(io.BytesIO(d.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
  heights=[]
  for n,t,b,e,k,view,z in anchors:
   assert ink(t),'masked dot';x0,x1=sorted((b[0],e[0]));sp=glyph_witness(p,pix,(x0-.2,b[1]-8,x1+.2,b[1]-.5),str(k));assert len(sp)==1
   c=sp[0]['chars'][0];gl=font['glyf'][order[c[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-5)<.1;heights.append(round(h,3))
  trace_heights=[]
  for x,y,t0 in ((29,258,'А'),(299,258,'А'),(277,160,'Б'),(277,328,'Б')):
   sp=glyph_witness(p,pix,(x-7,y-10,x+7,y+3),t0);assert len(sp)==1
   c=sp[0]['chars'][0];gl=font['glyf'][order[c[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-7)<.1;trace_heights.append(round(h,3))
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':6,'dimension_lines':6,'center_crosses':8,'section_hatching':True,'physical_hatch_direction':direction_proof,'position_digit_heights_mm':heights,'trace_letter_heights_mm':trace_heights,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0154.step';pdf=ROOT/'SPURV-0154.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[];same_volume={};same_words=[]
 def tokens(p):
  with fitz.open(str(p)) as d:return Counter(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('mount_shift','seat_shift','seat_wrong_diameter','swap_bush','bush_shift','bush_lift','bore_wrong','stop_shift','stop_missing_hole','stop_hole_shift','tie_missing','tie_shift','tie_swap_address'):
   p=t/(label+'.step');make_model(p,label)
   if label in ('mount_shift','seat_shift','swap_bush','bush_shift','bush_lift','stop_shift','stop_hole_shift','tie_shift','tie_swap_address'):
    delta=cq.importers.importStep(str(p)).val().Volume()-a.toCompound().Volume();assert abs(delta)<1e-4; same_volume[label]=delta
   neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_fastener','missing_bush_hatch','same_hatch','wrong_length','wrong_bore','reverse_cut','wrong_position','wrong_position_anchor','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label)
   if label=='wrong_bore':assert tokens(p)==tokens(pdf);same_words.append(label)
   neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','wrong_format','false_detail_release','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,93,181,98.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(118,250,120,252),lambda p:check_pdf(p,a,g),'dot masked'),(spec,(112,68.5,145,75.2),lambda p:check_spec(p,csvpath,g),'bush name masked'),(pdf,(108,323,115,330),lambda p:check_pdf(p,a,g),'position number masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'same_volume_negative_delta_mm3':same_volume,'same_text_multiset_rejected':same_words,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='a7895e3eb102a49693575f9f55d5bb1e68b37bf995223acf620b510c49650644'
if __name__=='__main__':main()
