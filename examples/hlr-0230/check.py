"""Addressed PDF and real STEP audit; not production release."""
import re,math,tempfile,json,time
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'scripts'))
import fitz
from geometry import ROOT,R,sha,build
from check_model import check_model
from drawing import render,sp,ep,sec,U,NAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def lines(p,lo=0,hi=100):
 out=[]
 for dr in p.get_drawings():
  if not lo<=(dr.get('width') or 0)/U<=hi:continue
  for it in dr['items']:
   if it[0]=='l':out.append(tuple((v.x/U,v.y/U) for v in it[1:]))
   if it[0]=='re':
    r=it[1];q=[(r.x0/U,r.y0/U),(r.x1/U,r.y0/U),(r.x1/U,r.y1/U),(r.x0/U,r.y1/U)];out.extend(zip(q,q[1:]+q[:1]))
 return out
def exact(a,b,ss):return any(math.dist(a,x)<.075 and math.dist(b,y)<.075 or math.dist(a,y)<.075 and math.dist(b,x)<.075 for x,y in ss)
def verify_pdf(path,g):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];assert abs(p.rect.width/U-594)<.02 and abs(p.rect.height/U-420)<.02 and p.rotation==0
  verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='5:1',material='',revision='01')
  tx=re.sub(r'\s+','',p.get_text())
  for w in ('А-А(10:1)','17,50*','⌀26,5±0,1','14*','21*','90°*','⌀2,5*','Витки,числополное3,25','Шагсреднейзоны5*','НаправлениенавивкиЛевая','Навивкалевая,концыпрямые.','Условныйбоковойвид','Условноеторцевоеизображение','Учебнаягеометрия.Недляпроизводства.'):assert w in tx,('physical text',w)
  assert 'Момент100Нм' not in tx
  dims=[((73.75,29),(161.25,29),'17,50*',(95,20,145,29)),((190,49.75),(190,182.25),'⌀26,5±0,1',(182,78,190,154)),((387,53),(387,123),'14*',(379,65,387,109)),((202,216),(307,216),'21*',(230,208,280,216)),((117.5,339),(142.5,339),'⌀2,5*',(110,329,150,339))]
  thin=lines(p,.17,.3);thick=lines(p,.49,.65)
  arrows=[]
  for dr in p.get_drawings():
   if dr.get('fill')==(0.,0.,0.):
    pts=[(v.x/U,v.y/U) for z in dr['items'] if z[0]=='l' for v in z[1:]]
    if pts:arrows.append(pts)
  def arrow(t,vec):
   dx,dy=vec;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.075 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,vec)
  for a,b,word,box in dims:
   assert exact(a,b,thin) and textclip(p,box)==word,('physical dimension/address',word,textclip(p,box));v=(b[0]-a[0],b[1]-a[1]);arrow(a,(-v[0],-v[1]));arrow(b,v)
  # Angular dimension: true 29 mm paper radius, tangent arrows, extension lines meet at virtual intersection.
  ic=ep(12,-12)
  assert exact(ic,ep(12,0),thin) and exact(ic,ep(0,-12),thin)
  assert textclip(p,(ic[0]-36,ic[1]-34,ic[0]-10,ic[1]-22))=='90°*'
  arrow((ic[0],ic[1]-29),(1,0));arrow((ic[0]-29,ic[1]),(0,1))
  assert any(.17<=(dr.get('width') or 0)/U<=.3 and any(i[0]=='c' for i in dr['items']) and abs(dr['rect'].x0/U-(ic[0]-29))<.1 and abs(dr['rect'].y0/U-(ic[1]-29))<.1 for dr in p.get_drawings()),'angular arc'
  # Genuine normal cut of upper leg, plane y13.5. Arrow and cut marks local to the selected wire.
  y=55.5
  for x in (351,383):arrow((x,y),(0,1))
  assert exact((354,y),(351,y),lines(p,.65,.75)) and exact((380,y),(383,y),lines(p,.65,.75))
  rows=[('Диаметрпроволоки','СечениеА-А'),('Диаметрнаружный','Боковойвид'),('Диаметрвнутренний','21,5*'),('Витки,числополное','3,25'),('Числорабочихвитков','Незадано'),('Шагсреднейзоны','5*'),('Плавныепереходы','по0,25витка'),('Направлениенавивки','Левая'),('Уголконцов','Торцевойвид')]
  for i,(a,b) in enumerate(rows):
   y=42+10*i;assert textclip(p,(405,y,521,y+10))==a and textclip(p,(521,y,579,y+10))==b,('table row',i)
  # Two conditional circles checked by measured actual coil radii.
  circs=[]
  for dr in p.get_drawings():
   if .49<=(dr.get('width') or 0)/U<=.65 and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
    r=dr['rect'];cx=(r.x0+r.x1)/2/U;cy=(r.y0+r.y1)/2/U
    if math.dist((cx,cy),ep(0,0))<.06:circs.append(r.width/(2*U))
  assert len(circs)==2 and all(abs(x-y)<.05 for x,y in zip(sorted(circs),[53.75,66.25]))
  # Actual straight ends projected; cap segments at their actual addresses.
  for a,b in [((360.75,53),(373.25,53)),((202,176.75),(202,189.25))]:assert exact(a,b,thick),('straight end cap',a,b)
  pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv;P=3*U
  def ink(q,rad=1):
   x,y=[round(v*P) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  # Every round-end extreme of the conditional profile must remain visible.
  anchors=[]
  for k in range(7):
   t=k/2;x=g['samples'][k*20]['center'];q=sp(x[2],x[0]);anchors.append((q[0],q[1]+(6.25 if k%2 else -6.25)))
  coil_paths=[dr for dr in p.get_drawings() if dr.get('fill')==(1.,1.,1.) and .49<=(dr.get('width') or 0)/U<=.65 and len(dr['items'])>=32 and 65<dr['rect'].x0/U<165 and dr['rect'].y0/U>=45 and dr['rect'].y1/U<190]
  assert len(coil_paths)==7,('conditional connecting contours',len(coil_paths))
  assert all(ink(q,2) for q in anchors),('missing conditional turn extreme',[(q,ink(q,2)) for q in anchors])
  pp=[sec(x,z) for x,y,z in g['actual_section']]
  assert all(exact(a,b,thick) for a,b in zip(pp,pp[1:])), 'actual CAD cut contour'
  assert sum(ink(q,2) for q in pp)/len(pp)>.98,'masked actual cut'
  witness=[(130+x*.3,305+y*.3) for x in range(-20,21) for y in range(-20,21) if abs(x)>4 and abs(y)>4]
  fill=sum(ink(q,0) for q in witness)/len(witness);assert fill>.035,'actual cut hatch'
  assert check_cross(p,(130,305)) and check_raster_cross(p,(130,305))
  return {'status':'educational_verified_only','actual_section_segments':len(pp)-1,'dimension_lines':5,'angular_dimension':1,'cut_arrow_count':2,'table_rows':9,'conditional_turn_extrema':len(anchors),'actual_section_hatch_ink_fraction':fill,'conditional_side_end_not_HLR':True}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError,RuntimeError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0230.step';pdf=ROOT/'SPURV-0230.pdf'
 s,g=check_model(step);e=verify_pdf(pdf,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m in ['radius','wire','turns','hand','pitch','ramp','leg1','leg2','redistributed']:
   p=t/(m+'.step');build(p,m);neg.append(reject(lambda:check_model(p,False),'STEP:'+m))
  for m in ['wrong_length','wrong_od','duplicate_dimension','swap_legs','wrong_angle','reverse_cut','wrong_section','wrong_wire','wrong_turns','wrong_hand','wrong_pitch','missing_hatch','missing_turn','invent_force','fake_material']:
   p=t/(m+'.pdf');render(step,p,m);neg.append(reject(lambda:verify_pdf(p,g),'PDF:'+m))
  p=t/'mask.pdf'
  with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in (138,294,144,316)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
  neg.append(reject(lambda:verify_pdf(p,g),'PDF:masked real section'))
  p=t/'repeat.pdf';render(step,p);assert sha(p)==sha(pdf),'PDF repeat'
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),e);print(*neg,sep='\n')
if __name__=='__main__':main()
