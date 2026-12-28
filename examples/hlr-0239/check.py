"""Verification of actual contour lines and address-qualified PDF annotations; educational only."""
import math,tempfile,json,re
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,R,sha,read,model,views,closed_loops
from check_model import check_model
from drawing import render,F,T,A,B,C,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def near(a,b,t=.04):return abs(a-b)<t
def eq(a,b,t=.04):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def verify_pdf(path,gs):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
  lines=[];arrows=[];widths=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];r=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((x,y,w) for x,y in zip(r,r[1:]+r[:1]))
   if dr['type']=='f' and pts:arrows.append(pts)
  assert min(widths)>=.299,'A1 ink-equivalent declared line minimum .3 mm'
  bins={}
  for a,b,w in lines:
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   i,j=round(a[0]*10),round(a[1]*10)
   return any(abs(ww-w)<.004 and eq(a,x) and eq(b,y) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,ww in bins.get((i+dx,j+dy),[]))
  def arrow(t,d):
   assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('physical arrow',t,d)
  f,t,a,b,c=gs;groups=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['section']),(C,c['section'])]
  # Five true CAD image contours (two views, full cut, two removed sections).
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv;P=2*U
  def black(q,rad=1):
   x,y=[round(z*P) for z in q];return any(buf[(y+dy)*pix.stride+x+dx]<150 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  cnt=[];raster=[]
  for fn,rows in groups:
   n=0;qs=[]
   for l in rows:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<.00001:continue
     z,k=fn(x),fn(y);assert exact(z,k,.6),('native contour missing',fn.__name__,z,k);n+=1
     qs.extend([z,((z[0]+k[0])/2,(z[1]+k[1])/2)])
   cnt.append(n);hit=sum(black(q,2) for q in qs);assert hit/len(qs)>.985,('masked actual contour',fn.__name__,hit,len(qs));raster.append([hit,len(qs)])
  # Removed sections are not full rear geometry, distinguish by rejecting extra thick rear paths in their exclusive region.
  counts=[]
  for fn,gg,box in [(B,b,(340,225,570,455)),(C,c,(660,285,770,395))]:
   expected=[]
   for l in gg['section']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)>.00001:expected.append((fn(x),fn(y)))
   # Count 0.6mm paths wholly inside section region. Duplicate paths allowed only when source has matching duplicates.
   observed=[(x,y) for x,y,w in lines if abs(w-.6)<.004 and all(box[0]<q[0]<box[2] and box[1]<q[1]<box[3] for q in (x,y))]
   assert len(observed)==len(expected),('removed section extra/missing rear lines',fn.__name__,len(observed),len(expected))
   counts.append(len(observed))
  spans=[((90,56),(134,56),'22±0,1',(94,48,130,56)),((90,43),(234,43),'72±0,1',(145,35,180,43)),((90,30),(290,30),'100±0,2',(170,22,210,30)),
   ((107,85),(107,165),'⌀40±0,1',(99,110,107,140)),((151,71),(151,179),'⌀54±0,1',(143,110,151,140)),((264,81),(264,169),'⌀44±0,1',(256,110,264,140)),
   ((90,407),(164,407),'37±0,1',(108,399,147,407)),((164,420),(212,420),'24±0,1',(172,412,204,420)),((455,62),(479,62),'12±0,1',(455,54,479,62)),
   ((439,222),(471,222),'8±0,1',(439,214,471,222)),((715,310),(715,370),'⌀24±0,1',(707,324,715,356))]
  for z,k,word,box in spans:
   assert exact(z,k,.3) and clip(p,box)==word,('dimension physical address',word,clip(p,box));v=(k[0]-z[0],k[1]-z[1]);m=math.hypot(*v);d=(v[0]/m,v[1]/m);arrow(z,(-d[0],-d[1]));arrow(k,d)
  # Current 2.307 §§5.10–11 on selected outside groups. Shaft baseline y30/43/56, nearest contour y71; slot baseline below outline, and separate cut dimension.
  for z,k in [((134,71),(134,54)),((234,71),(234,41)),((290,81),(290,28)),((164,343),(164,409)),((212,343),(212,422)),((439,235),(439,220)),((471,235),(471,220)),((455,85),(455,60)),((479,101),(479,60))]:assert exact(z,k,.3),'extension witness protrusion'
  assert 71-56>=10 and 56-43>=7 and 43-30>=7 and 407-389>=10 and 420-407>=7 and 233.19-222>=10
  # all actual paper cut marks, arrows directions, section labels.
  for x in (74,306):assert exact((x-3,335),(x+3,335),.8);arrow((x,335),(0,-1))
  for x in (188,102):
   for y in (65,185):assert exact((x,y-3),(x,y+3),.8);arrow((x,y),(-1,0))
  tx=re.sub(r'\s+','',p.get_text())
  for w in ('А–А','Б–Б(4:1)','В–В(2,5:1)','Насечениях+Yвправо,+Zвверх.','Е1—эллиптическийсквознойпроход,','П1—наружныйпаз,несообщаетсясЕ1.','Учебнаягеометрия.Недляпроизводства.'):assert w in tx,('label or authority',w)
  rows=[('Поз.','Параметр','Значение'),('Е1','Большаяось(Y)','16±0,05'),('Е1','Малаяось(Z)','10±0,05'),('Е1','ЦентрY','+3±0,1'),('Е1','ЦентрZ','-2±0,1'),('П1','Дно,Z','+23±0,1')]
  cc=[330,372,500,638]
  for i,row in enumerate(rows):
   for j,w in enumerate(row):assert clip(p,(cc[j],468+i*10,cc[j+1],478+i*10))==w,('parameter table cell',i,j)
  # Exact ellipse and slot leader addresses.
  tip=B((3+8/math.sqrt(2),-2+5/math.sqrt(2)));slot=B((0,23))
  for tip,bend,end,word,box in [(tip,(562,308),(584,308),'Е1',(560,300,585,308)),(slot,(553,237),(578,237),'П1',(550,229,580,237))]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and clip(p,box)==word,('feature label address',word)
   v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);arrow(tip,(v[0]/m,v[1]/m))
  # Independent actual roughness targets and parameter on symbol.
  for tip,bend,val in [(B((3-8/math.sqrt(2),-2-5/math.sqrt(2))),(420,460),'Ra1,6'),(A((52,23)),(630,65),'Ra3,2')]:
   assert exact(tip,bend,.3) and clip(p,(bend[0]+4,bend[1]-10,bend[0]+24,bend[1]-1))==val,('Ra target',val)
   x,y=bend
   for z,k in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:assert exact(z,k,.3),'Ra actual symbol stroke'
   v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);arrow(tip,(v[0]/m,v[1]/m))
  for axis in (0,1):
   axy=(467,348);found=False
   for x,y,w in lines:
    if abs(w-.3)>.004 or max(abs(x[1-axis]-axy[1-axis]),abs(y[1-axis]-axy[1-axis]))>.03:continue
    lo,hi=sorted([x[axis],y[axis]])
    if lo<axy[axis]-1 and hi>axy[axis]+1:found=True
   assert found,'actual eccentric ellipse centre long dash'
  assert check_raster_cross(p,(467,348))
  # No genuine vertical centreline is allowed to coincide with the V diameter line.
  assert not any(abs(x[0]-715)<.03 and abs(y[0]-715)<.03 and min(x[1],y[1])<369.95 and max(x[1],y[1])>310.05 and not (eq(x,(715,310)) and eq(y,(715,370))) for x,y,w in lines if abs(w-.3)<.004),'centerline shares dimension'
  # Paint probes on true material/void around hatch lines; avoid boundaries and annotation zones.
  def probe(fn,points):
   hits=[0,0];nn=[0,0]
   for xy,inside in points:
    x,y=fn(xy);y=round((x+y)/4)*4-x
    k=int(inside);nn[k]+=1;hits[k]+=black((x,y),1)
   assert all(nn) and hits[1]/nn[1]>.8 and hits[0]/nn[0]<.25,('hatch material/void',fn.__name__,hits,nn)
   return [hits,nn]
  bpts=[((y,z),True) for y in range(-20,21,4) for z in range(-20,21,4) if y*y+z*z<23**2 and ((y-3)/10)**2+((z+2)/7)**2>1 and abs(y)>3 and abs(z)>3]+[((y,z),False) for y in range(-2,9,2) for z in range(-5,2,2) if ((y-3)/6)**2+((z+2)/3.5)**2<1 and abs(y-3)>1 and abs(z+2)>1]
  cpts=[((y,z),True) for y in range(-16,17,4) for z in range(-16,17,4) if 14**2<y*y+z*z<18**2]+[((y,z),False) for y in range(-8,9,4) for z in range(-8,9,4) if y*y+z*z<10**2 and abs(y)>2 and abs(z)>2]
  apts=[((x,z),True) for x in range(5,99,5) for z in (-17,-14,12,16) if not(x<12 and abs(z)<=14) and not(x>35 and x<63 and z>20)]+[((x,z),False) for x in range(5,99,5) for z in (-4,-2,1) if abs(z)>1]
  hatch={'A':probe(A,apts),'B':probe(B,bpts),'V':probe(C,cpts)}
  return {'status':'educational_verified_only','native_segments':cnt,'raster_samples':raster,'removed_section_segments':counts,'addressed_dimensions':len(spans),'table_rows':len(rows)-1,'section_marks':6,'roughness_addresses':2,'hatch':hatch,'A1_min_stroke_mm':min(widths),'manufacturing_release_allowed':False}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError,RuntimeError) as e:return (label,str(e)[:230])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0239.step';pdf=ROOT/'SPURV-0239.pdf';s,g=check_model(step);gs=views(s);r=verify_pdf(pdf,gs);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  changed=t/'requirements.json';changed.write_bytes((ROOT/'requirements.json').read_bytes()+b' ')
  neg.append(reject(lambda:check_model(step,changed),'authority:changed requirements'))
  for m in ['step_x','step2_x','length','outer_d','ellipse_y','ellipse_z','ellipse_a','ellipse_b','ellipse_swap','round_depth','round_d','round_offset','slot_x','slot_width','slot_floor','slot_length','slot_offset']:
   p=t/(m+'.step');model(p,m);neg.append(reject(lambda:check_model(p),'STEP:'+m))
  for m in ['wrong_length','wrong_od','wrong_slot_x','wrong_slot_length','wrong_round_depth','wrong_round_d','wrong_slot_width','wrong_axis_a','wrong_axis_b','wrong_ellipse_y','wrong_slot_floor','wrong_section_label','reverse_A','swap_ellipse','swap_ra','missing_ra_symbol','thin_hatch','A_section_only','B_full_cut','A_unhatched','B_unhatched','C_unhatched']:
   p=t/(m+'.pdf');render(step,p,m);neg.append(reject(lambda:verify_pdf(p,gs),'PDF:'+m))
  p=t/'mask.pdf'
  with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (487,340,500,359)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
  neg.append(reject(lambda:verify_pdf(p,gs),'PDF:masked ellipse'))
  p=t/'old_ra_overlap.pdf';render(step,p,'old_ra_overlap')
  assert sha(p)=='1d737a3ac28c56a67867428dd5fd577b0823566e97468a489d3dd9544a4ab7af','old overlap must reproduce exact previous PDF'
  from glyph_audit import review_layer_pair
  bad=review_layer_pair(p,p)
  assert len(bad['overlap_cases'])==1 and bad['overlap_cases'][0]['text']=='Ra 1,6' and bad['overlap_cases'][0]['new_overlap_pixels']==156,('old actual collision',bad)
  neg.append(reject(lambda:verify_pdf(p,gs),'PDF:old_ra_overlap'))
  p=t/'repeat.pdf';render(step,p);assert sha(p)==sha(pdf),'PDF exact repeat'
 from glyph_audit import review_layer_pair
 ra=review_layer_pair(pdf,pdf);assert ra['all_text_runs']==81 and not ra['overlap_cases'],ra
 (ROOT/'glyph-audit.json').write_text(json.dumps(ra,ensure_ascii=False,indent=2)+'\n')
 r['glyph_raster']=ra;r['old_ra_negative_overlap_pixels']=156
 report={'status':'pass','geometry':g,'pdf':r,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),r);print(*neg,sep='\n')
if __name__=='__main__':main()
