"""Independent geometry + conditional drawing audit; educational spring, not release."""
import sys,math,io,re,tempfile,json,time
from pathlib import Path
import fitz
from fontTools.ttLib import TTFont
from geometry import ROOT,R,sha,model
from check_model import check_model
from drawing import render,mainpoint,sectpoint,segments,U,ROOTNAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross

def near(a,b,t=.06):return abs(a-b)<t
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','37,50*','⌀22,5±0,1'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0])=='А':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals;result.setdefault(text,[]).append(vals)
 assert set(result)=={'А-А','37,50*','⌀22,5±0,1'},('font witnesses',result)
 for word,groups in result.items():
  expected=7 if word=='А-А' else 3.5
  assert all(abs(q-expected)<.08 for vals in groups for q in vals),('actual glyph cap height',word,groups)
 return {k:[[round(v,3) for v in group] for group in vals] for k,vals in result.items()}

def check_pdf(path,solid,g):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];assert not p.rotation and near(p.rect.width/U,594) and near(p.rect.height/U,420),'one A2 sheet'
  verify_form1(p,page_format='А2',designation=R['designation'],name=ROOTNAME,scale='5:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А-А','37,50*','⌀22,5±0,1','Условныйвид','Торцевоеусловноеизображение','Средниевиткиусловнонепоказаны','Навивкаправая.','Допускнаружногодиаметраучебный.','Учебнаягеометрия.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'СилаF' not in tx and '100Н' not in tx and 'Техническиетребования' not in tx,'invented force or TT title'
  assert textclip(p,(100,15,220,29))=='37,50*','free envelope dimension at actual line'
  assert textclip(p,(255,70,270,160))=='⌀22,5±0,1','outer diameter dimension at actual line'
  cap=font_check(d,p)
  thick=lines(p,.49,.62);thin=lines(p,.18,.3)
  rows=[('Диаметрпроволоки','d','2,5*'),('Диаметрнаружный','D1','22,5±0,1'),('Диаметрвнутренний','D2','17,5*'),('Диаметрсредний','D','20*'),('Длинасвободная','l0','37,50*'),('Числовитковполное','n1','6'),('Числорабочихвитков','n','Незадано'),('Шагкраёв','t','3,5*'),('Шагсреднейзоны','t','7,5*'),('Зоныперехода','—','по0,5витка'),('Направлениенавивки','—','Правая')]
  for i,(name,sym,value) in enumerate(rows):
   y=45+10*i
   assert textclip(p,(405.2,y+.2,502.9,y+9.9))==name,('table parameter',i)
   assert textclip(p,(503.2,y+.2,531.9,y+9.9))==sym,('table symbol',i,textclip(p,(503.2,y+.2,531.9,y+9.9)))
   assert textclip(p,(532.2,y+.2,579.9,y+9.9))==value,('table value',i)
  for x in (405,503,532,580):assert exact((x,35),(x,155),thin),'table column'
  for y in range(35,156,10):assert exact((405,y),(580,y),thin),'table row'
  arrows=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
  def arrow_at(t,direction):
   dx,dy=direction;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,direction)
  lo,hi=g['bbox_mm'][-2:];dims=[((mainpoint(lo,0)[0],29),(mainpoint(hi,0)[0],29)),((266,58.75),(266,171.25))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for t in ((335,48),(335,182)):arrow_at(t,(-1,0))
  for yy in (65,115,165,240,290,340):
   witness=[(a,b) for a,b in thin if abs(a[1]-yy)<.04 and abs(b[1]-yy)<.04 and min(a[0],b[0])>125 and max(a[0],b[0])<190]
   assert len(witness)>=4,('omitted coil center line',yy)
  # The middle of each conditional view is empty of visible outlines, not a collapsed solid.
  for y0,y1 in ((58,172),(233,347)):
   assert not any(min(a[0],b[0])<190 and max(a[0],b[0])>130 and min(a[1],b[1])<y1 and max(a[1],b[1])>y0 for a,b in thick),'middle coil outline must be omitted'
  # Both conditional groups derive from real measured centreline points.
  for _,a,b,poly in segments(g):
   for l,r in zip(poly,poly[1:]+poly[:1]):
    if math.dist(l,r)>.01:assert exact(l,r,thick),('conditional contour segment',a,b,l,r)
  # End-view conditional circles are not asserted to be HLR. Actual bounds/centre are tested.
  radii=[]
  for dr in p.get_drawings():
   if .49<=(dr.get('width') or 0)/U<=.62 and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
    b=dr['rect'];cx=(b.x0+b.x1)/(2*U);cy=(b.y0+b.y1)/(2*U)
    if near(cx,335) and near(cy,115):radii.append((b.width/(2*U),b.height/(2*U)))
  assert len(radii)==2 and all(near(x,y) and near(x,r) for (x,y),r in zip(sorted(radii),(43.75,56.25))),'conditional end circles'
  assert check_cross(p,(335,115));assert check_raster_cross(p,(335,115))
  # Actual x=0 CAD cut loops, eight shown out of twelve; exact physical sheet mapping.
  shown=[0,1,2,3,8,9,10,11];actual=g['actual_radial_section_loops'];assert len(actual)==12
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for i in shown:
   row=actual[i];points=[sectpoint(*p) for p in row['points']];assert all(exact(l,r,thick) for l,r in zip(points,points[1:])) ,('actual section contour',i)
   assert sum(map(ink,points))/len(points)>.97,('blanked section contour',i)
   cx,cy=sectpoint(*row['center_mm']);coords=[(cx+1.4+j*.25,cy+1.4+k*.25) for j in range(12) for k in range(12)]
   assert sum(ink(q,0) for q in coords)/len(coords)>.025,('section hatch missing',i)
  return {'conditional_view_groups':2,'actual_section_loops_measured':12,'actual_section_loops_drawn':8,'omitted_middle_loops':4,'dimension_lines':2,'table_rows':11,'native_end_hlr_claimed':False,'end_circle_center_verified':True,'embedded_glyph_heights_mm':cap,'release_allowed':False}

def reject(f,label):
 try:f()
 except (AssertionError,ValueError,RuntimeError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0129.step';pdf=ROOT/'SPURV-0129.pdf';solid,g=check_model(step);e=check_pdf(pdf,solid,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('mean_diameter','wire_diameter','end_pitch','middle_pitch','turn_count','left_hand','equal_pitch','pitch_redistribution','axial_shift'):
   p=t/(label+'.step');model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('wrong_length','wrong_od','wrong_count','wrong_pitch','wrong_wire','wrong_direction','missing_axis','extra_middle','reverse_cut','wrong_section_ref','small_section_label','missing_hatch','invent_force','fake_material'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,solid,g),label))
  p=t/'masked_section.pdf'
  with fitz.open(str(pdf)) as ds:
   cx,cy=sectpoint(*g['actual_radial_section_loops'][2]['center_mm']);ds[0].draw_rect(fitz.Rect(*[v*U for v in (cx+3,cy-5,cx+8,cy+5)]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
  neg.append(reject(lambda:check_pdf(p,solid,g),'masked section contour'))
  p=t/'repeat.pdf';render(step,p);assert sha(p)==sha(pdf),'PDF not repeatable'
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({**result,'geometry':{'summary':'full geometry in report.json'}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
