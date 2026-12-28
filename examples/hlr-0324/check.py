"""Actual XCAF, true radial cuts, source-authorized curved contacts and PDF/Spec negative tests."""
import math,json,hashlib,tempfile,csv,itertools,re,sys
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,sha,make_model,read_occurrences,views,closed_loops
from check_model import check_model
from drawing import render,specification,spec_csv,occurrences_csv,U,CAP,F,T,A,B,MARKS,HD,VD,LEADS,BONDS,TABLE,NOTES,AXES,add,actual
from form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from centerlines import center_segments
NAMES=[p['name'] for p in R['parts']]
STEP=ROOT/'SPURV-0324.step';PDF=ROOT/'SPURV-0324.pdf'
SPEC=ROOT/'specification.pdf';CSV=ROOT/'specification.csv';OCC=ROOT/'occurrences.csv'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def text(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def vectors(p):
 lines=[];arrows=[];dots=[];rects=[];circles=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U
  if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
   q=[tuple(v/U for v in (pt.x,pt.y)) for i in dr['items'] if i[0]=='l' for pt in i[1:]]
   if q:arrows.append(q)
   if len(dr['items'])==4 and all(i[0]=='c' for i in dr['items']):
    r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
  if dr['type']=='s' and any(i[0]=='c' for i in dr['items']):circles.append(tuple(v/U for v in dr['rect']))
  for i in dr['items']:
   if i[0]=='l':pair=tuple((pt.x/U,pt.y/U) for pt in i[1:]);lines.append((*pair,w))
   elif i[0]=='re':
    r=[v/U for v in i[1]];rects.append(tuple(r));ps=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])];lines.extend((x,y,w) for x,y in zip(ps,ps[1:]+ps[:1]))
 return lines,arrows,dots,rects,circles
def index(lines):
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w=None):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any((w is None or abs(width-w)<.004) and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 return exact
def check_spec(path,cp,op,g):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one specification page');p=doc[0];stamp=verify_form2(p,'СПУРВ.0324','Блок склеиваемый')
  lines,_,_,rects,_=vectors(p);exact=index(lines)
  for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'spec column')
  for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'spec row')
  need(not any(eq(r,(20,5,90,19),.03) for r in rects),'no field26 on textual specification')
  need(not any(t['dir']==(-1.,0.) for t in p.get_texttrace()),'no rotated designation on specification')
  need(text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0324СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
  need(text(p,(110,28,173,36))=='Документация' and text(p,(110,52,173,60))=='Детали','section heads')
  pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def ink(box):
   x0,y0,x1,y1=[round(v*U*5) for v in box];return int((im[y0:y1,x0:x1]<90).sum())
  ic=0
  for i,name in enumerate(NAMES):
   y=60+i*8;k=i+1
   need(text(p,(32,y,40,y+8))==str(k),'position cell')
   need(text(p,(40,y,110,y+8))==f'СПУРВ.0324.{k:03d}' and text(p,(110,y,173,y+8))==name.replace(' ',''),'detail row')
   need(text(p,(173,y,183,y+8))==str(g['quantities'][k]),'quantity tied to XCAF')
   need(text(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer')
   for x0,x1 in ((32,40),(40,110),(110,173),(173,183),(183,205)):
    need(ink((x0+.7,y+.7,x1-.7,y+7.3))>12,'physically visible specification cell');ic+=1
  need(text(p,(20,92,205,252))=='','no invented adhesive material or extra row')
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',f'СПУРВ.0324.{k:03d}',name,str(g['quantities'][k])] for k,name in enumerate(NAMES,1)]
 need(actual==expect,'CSV specification')
 with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==5,'occurrence CSV rows')
 need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0324.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
 return {'form2':stamp,'count_rows':4,'named_occurrences':4,'physical_spec_cells':ic,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op),'field26_absent':True,'adhesive_material_not_invented':True}
class Poly:
 def __init__(self,l):self.a=np.array(l[:-1]);self.b=np.array(l[1:])
 def distance(self,x,y):
  v=self.b-self.a;d=np.array([x,y])-self.a;t=np.clip(np.sum(d*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(d-t[:,None]*v,axis=1)))
 def contains(self,x,y):
  a,b=self.a,self.b;t=((a[:,1]<=y)&(b[:,1]>y))|((b[:,1]<=y)&(a[:,1]>y));aa,bb=a[t],b[t];xx=aa[:,0]+(y-aa[:,1])*(bb[:,0]-aa[:,0])/(bb[:,1]-aa[:,1])
  return bool(np.sum(xx>x)%2)
def verify_pdf(path,a,d,g,heavy=True,contours=True):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one assembly page');p=doc[0]
  verify_form1(p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01')
  aux=verify_auxiliary(p,R['drawing_designation']);lines,arrows,dots,rects,circles=vectors(p);exact=index(lines)
  curves=[];widths=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='c':curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),w))
  need(min(widths)>=.299,'A1 declared conservative ink minimum')
  if heavy:
   pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def black(q,r=2):
   if not heavy:return True
   x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;b=(t[0]-dx*2.7,t[1]-dy*2.7);exp=[t,(b[0]-.55*dy,b[1]+.55*dx),(b[0]+.55*dy,b[1]-.55*dx)]
   need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
  def trace_at(tx,x,y,tol=1.2):
   rr=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])==tx and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs(r['chars'][0][2][1]/U-y)<.2]
   need(len(rr)==1,('addressed label',tx,x,y))
   return rr[0]
  for tip,d0,o,lab,pos in MARKS:
   need(exact(add(tip,o,2.5),add(tip,o,-5.5),.8) and exact(add(tip,d0,-15),tip,.30),'section stroke/shaft');arrow(tip,d0);trace_at(lab,*pos)
  trace_at('А–А',550,60);trace_at('Б–Б',550,240)
  for a0,b0,y,ya,yb,lab in HD:
   need(exact((a0,y),(b0,y),.30),'actual horizontal size');arrow((a0,y),(-1,0));arrow((b0,y),(1,0))
   need(exact((a0,ya),(a0,y+(2 if y>ya else -2)),.30) and exact((b0,yb),(b0,y+(2 if y>yb else -2)),.30),'dimension extensions')
   need(text(p,((a0+b0)/2-12,y-8,(a0+b0)/2+12,y+.5))==lab,'dimension label')
  for x,a0,b0,xa,xb,lab in VD:
   need(exact((x,a0),(x,b0),.30),'actual vertical size');arrow((x,a0),(0,-1));arrow((x,b0),(0,1))
   need(exact((xa,a0),(x+(2 if x>xa else -2),a0),.30) and exact((xb,b0),(x+(2 if x>xb else -2),b0),.30),'dimension extensions')
   m=(a0+b0)/2;need(text(p,(x-8,m-11,x+.5,m+11))==lab,'dimension label')
  for (tip,el,end,n),world in zip(LEADS,[(10,.5,4),(18.6,34,26),(102,37,24),(103,51,21)]):
   name=R['parts'][n-1]['occurrences'][0];need(d[name].isInside(cq.Vector(*world),1e-6),'position owner actual')
   need(exact(tip,el,.30) and exact(el,end,.30) and any(eq((x,y),tip,.03) and abs(w-1.2)<.03 for x,y,w in dots),'position dot/shelf');trace_at(str(n),(el[0]+end[0])/2,el[1]-1.5)
  axis_strokes=0
  for q,r,anchors in AXES:
   for x,y in center_segments(q,r,anchors=anchors):
    need(exact(x,y,.30) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual centerline stroke',x,y));axis_strokes+=1
  # Exact physical arc coverage and raster width on open cylindrical interfaces.
  def ang(q,c):
   t=math.degrees(math.atan2(c[1]-q[1],q[0]-c[0]))%360;return 0. if abs(t-360)<.001 else t
  def ray(c,r,a):
   t=math.radians(a);return (c[0]+r*math.cos(t),c[1]-r*math.sin(t))
  def cubic(pp,t):
   a=np.array(pp);u=1-t;return u**3*a[0]+3*u*u*t*a[1]+3*u*t*t*a[2]+t**3*a[3]
  def normal_ink(c,r,t):
   if not heavy:return 1.2
   p0=ray(c,r,t);v=np.array(ray((0,0),1,t));samples=[]
   for off in np.linspace(-1.5,1.5,61):
    q=np.array(p0)+v*off;samples.append(black(q,0))
   mid=30;need(samples[mid],'actual glued ink');lo=hi=mid
   while lo>0 and samples[lo-1]:lo-=1
   while hi<60 and samples[hi+1]:hi+=1
   return (hi-lo+1)*.05
  rows=[]
  all_thick_curves=[(pp,w) for pp,w in curves if abs(w-1.2)<.004];assigned=0
  for tag,c,r,a0,b0,q0,q1,tip,el,end,label in BONDS:
   cc=[]
   for pp,w in all_thick_curves:
    if not all(abs(math.dist(x,c)-r)<.04 for x in (pp[0],pp[3])):continue
    ends=sorted((ang(pp[0],c),ang(pp[3],c)));need(a0-.02<=ends[0]<ends[1]<=b0+.02,'no false closed/extended arc')
    need(all(abs(math.dist(cubic(pp,t),c)-r)<.1 for t in np.linspace(0,1,13)),'true physical circular arc');cc.append(tuple(ends));assigned+=1
   cc.sort();need(bool(cc) and abs(cc[0][0]-a0)<.02,'arc start')
   end0=cc[0][1]
   for lo,hi in cc[1:]:need(abs(lo-end0)<.02,'no gap/overlap in conditional arc');end0=hi
   need(abs(end0-b0)<.02,'arc end')
   need(exact(q0,q1,1.20),'actual radial section bond line');need(all(black(add(q0,(q1[0]-q0[0],q1[1]-q0[1]),f)) for f in (.2,.5,.8)),'visible section bond ink')
   widths0=[normal_ink(c,r,t) for t in np.linspace(a0+15,b0-15,5)]
   need(all(1.0<w<1.4 for w in widths0),'physical glued 2s ink')
   need(exact(tip,el,.30) and exact(el,end,.30),'real adhesive bond leader');arrow(tip,(tip[0]-el[0],tip[1]-el[1]))
   L=math.dist(tip,el);u=((el[0]-tip[0])/L,(el[1]-tip[1])/L);v=(-u[1],u[0]);mid=add(tip,u,L*.65)
   def q(x,y):return add(add(mid,u,x),v,y)
   for x,y in ((q(0,-3),q(0,3)),(q(0,0),q(3,3)),(q(0,0),q(3,-3))):
    need(exact(x,y,.60),'actual K symbol, not solder C')
    need(all(black(add(x,(y[0]-x[0],y[1]-x[1]),f)) for f in (.2,.5,.8)),'actual K ink')
   trace_at(label,(el[0]+end[0])/2,el[1]-1.5)
   rows.append({'id':tag,'physical_arc_deg':[a0,b0],'paper_radius_mm':r,'physical_ink_widths_mm':widths0,'section_bond_endpoints_mm':[q0,q1],'closed_line':False})
  need(assigned==len(all_thick_curves) and len([(x,y) for x,y,w in lines if abs(w-1.2)<.004])==2,'exact two open arcs and two section bonds')
  need(not any(435<r[0]<450 and (70<r[1]<85 or 260<r[1]<275) for r in circles),'no unsupported closed seam circle')
  f,t,ac,bc=views(a,d);counts=[]
  if contours:
   for fn,geom in ((F,f),(T,t),(A,ac[0]),(B,bc[0])):
    n=0
    for row in geom['sharp']+geom['silhouette']:
     for q,r in zip(row,row[1:]):
      if math.dist(q,r)<1e-8:continue
      x,y=fn(q),fn(r);need(exact(x,y,.6),('native contour',x,y));need(black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('visible native contour',x,y));n+=1
    counts.append(n)
  # Actual cut polygons hatching and cross-check that all visible cut material is represented.
  hc={}
  if heavy:
   for tag,fn,cut in [('A',A,ac),('B',B,bc)]:
    for n,z in cut[1].items():
     k=int(n[1]);sg=1 if k in (1,4) else -1;sp=4 if k in (1,2) else 6
     ps=[Poly([fn(v) for v in row]) for row in closed_loops(z['section'])]
     count=0
     for xx in np.linspace(471,629,100):
      for yy0 in np.linspace(fn((0,30))[1],fn((0,0))[1],45):
       yy=sp*round((xx+yy0)/sp)-xx if sg==1 else xx-(-594+sp*round((xx-yy0+594)/sp))
       if not any(poly.contains(xx,yy) for poly in ps) or min(poly.distance(xx,yy) for poly in ps)<1:continue
       need(black((xx,yy)),('actual hatch material',tag,n,xx,yy));count+=1
     need(count>10,('hatch address count',tag,n,count));hc[tag+':'+n]=count
  cols=[400,430,470,517,545,600,652]
  for i,row in enumerate(TABLE):
   for j,tx in enumerate(row):trace_at(tx,(cols[j]+cols[j+1])/2,417+12*i)
  for i in range(4):need(exact((400,409+12*i),(652,409+12*i),.30),'table row')
  for x in cols:need(exact((x,409),(x,445),.30),'table column')
  for i,tx in enumerate(NOTES):
   rr=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])==tx];need(len(rr)==1,'TT '+tx)
   r=rr[0];need(eq(tuple(v/U for v in r['chars'][0][2]),(718,451+i*6.5),.03) and r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT bound above Form1')
  return {'pdf_sha256':sha(path),'actual_axis_strokes':axis_strokes,'actual_native_contours':counts,'section_hatch_witnesses':hc,'position_dots':4,'addressed_reference_dimensions':3,'actual_open_bond_regions':rows,'actual_glue_K_symbols':2,'addressed_table_cells':18,'auxiliary':aux,'manufacturing_release_allowed':False}
def neg(f,key,results):
 try:f()
 except (AssertionError,ValueError) as e:
  results[key]=str(e)[:250] or 'assertion';print('REJECT',key,results[key],flush=True);return
 raise AssertionError('accepted negative '+key)
if __name__=='__main__':
 a,d,g=check_model(STEP);v=verify_pdf(PDF,a,d,g);sv=check_spec(SPEC,CSV,OCC,g);print('LIGHT PASS',v,sv,flush=True)
 if '--pdf-only' in sys.argv:sys.exit(0)
 glyph=review_layer_pair(PDF,PDF);need(not glyph['overlap_cases'],'glyph stroke overlap');glyph['pdf_sha256']=sha(PDF)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 results={}
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for key in ['base_length','post_radius','wrap_gap','wrap_overlap','wrap_start','wrap_end','wrap_close','wrap_shift','wrap_z','missing_wrap','missing_support','support_gap','support_overlap','sector_gap','sector_overlap','sector_start','sector_end','sector_shift','sector_z','missing_sector','swap_names','extra_sector']:
   q=t/(key+'.step');make_model(q,key);need(sha(q)!=sha(STEP),'no-op STEP');neg(lambda:check_model(q),key,results)
  for key in ['base_unhatched_A','insert_unhatched_B','wrong_labels','reverse_A','missing_axes','missing_glue_E1','missing_glue_E2','closed_glue_arc','short_glue_arc','wrong_glue_width','wrong_glue_leader','swap_glue_refs','offset_glue_sign','solder_sign','spurious_closed_circle','missing_glue_sign_E1','missing_glue_sign_E2','wrong_length','vd0','vd1','missing_position','wrong_position','swap_table_owners','wrong_note','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']:
   q=t/(key+'.pdf');render(STEP,q,key);need(sha(q)!=sha(PDF),'no-op PDF '+key);neg(lambda:verify_pdf(q,a,d,g,heavy='unhatched' in key,contours='section_only' in key),key,results)
  for key in ['wrong_doc','missing_row','wrong_quantity','invented_material','spec_field26','form2_wrong_count','form2_old_height','form2_litera_missing','form2_org_split','form2_missing_count','form2_wrong_designation']:
   q=t/(key+'.pdf');specification(q,key);need(sha(q)!=sha(SPEC),'no-op spec '+key);neg(lambda:check_spec(q,CSV,OCC,g),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);need(sha(q)==sha(PDF),'byte repeat PDF')
  q=t/'repeat-spec.pdf';specification(q);need(sha(q)==sha(SPEC),'byte repeat spec')
  q=t/'repeat.csv';spec_csv(q);need(sha(q)==sha(CSV),'byte repeat CSV')
  q=t/'repeat-occ.csv';occurrences_csv(q);need(sha(q)==sha(OCC),'byte repeat occurrence CSV')
 report={'geometry':g,'pdf':v,'specification':sv,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_spec_csv_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)
