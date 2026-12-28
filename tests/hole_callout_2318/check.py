"""Independent final PDF vector/raster and reimported STEP address acceptance."""
from pathlib import Path
import hashlib,json,math,re,tempfile,io,subprocess,sys
from collections import Counter
import fitz,numpy as np
from fontTools.ttLib import TTFont
from geometry import R,ROOT,make_model
from drawing import render
from inspect_geometry import audit_model
U=72/25.4
# Independently stated nominal text, not renderer's string builder.
CASES=[
 ('H1',(110,110),[3],'⌀6',(70,150),(25,150)),
 ('H2',(175,110),[4],'⌀8×10',(220,150),(272,150)),
 ('H3',(110,70),[2.5,5],'⌀5/⌀10×4',(70,35),(25,35)),
 ('H4',(175,70),[3.5,6.5],'⌀7/⌀13×90°',(220,35),(272,35))]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def audit_pdf(pdf,geometry):
 with fitz.open(str(pdf)) as doc:
  assert len(doc)==1;p=doc[0];assert abs(p.rect.width/U-297)<.03 and abs(p.rect.height/U-210)<.03
  paths=p.get_drawings()
  tr=p.get_texttrace()
  assert len(tr)==9,'extra/missing text'
  def near(a,b,t=.04):return math.dist(a,b)<t
  def exact(a,b,w):
   return sum(abs((d.get('width') or 0)/U-w)<.01 and (near(a,tuple(x/U for x in it[1])) and near(b,tuple(x/U for x in it[2])) or near(a,tuple(x/U for x in it[2])) and near(b,tuple(x/U for x in it[1]))) for d in paths for it in d['items'] if it[0]=='l')
  def circle(cx,cy,r,fill):
   options=[]
   for d in paths:
    if len(d['items'])!=4 or any(i[0]!='c' for i in d['items']):continue
    if fill:
     if d['fill']!=(0.,0.,0.) or d['type']!='f':continue
    else:
     if abs((d.get('width') or 0)/U-.6)>.01 or d['type']!='s':continue
    if max(abs(x/U-y) for x,y in zip(d['rect'],(cx-r,cy-r,cx+r,cy+r)))<.04:options.append(d)
   return len(options)
  for a,b in [((85,50),(205,50)),((205,50),(205,130)),((205,130),(85,130)),((85,130),(85,50))]:assert exact(a,b,.6)==1,'plate boundary'
  # Independent raster around each projection, leader, dot and text glyph.
  scale=6;pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csGRAY,alpha=False);ar=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
  def black(x,y,r=2):
   c=round(x*U*scale);i=round(y*U*scale);return bool((ar[i-r:i+r+1,c-r:c+r+1]<140).any())
  fontref=next(q for q in p.get_fonts(full=True) if 'osifont-italic' in q[3]);f=TTFont(io.BytesIO(doc.extract_font(fontref[0])[3]));order=f.getGlyphOrder();upm=f['head'].unitsPerEm
  out=[]
  for id,center,radii,word,bend,end in CASES:
   q=next(q for q in geometry['holes'] if q['id']==id)
   assert near(center,(85+q['center_mm'][0],130-q['center_mm'][1]))
   x,y=center;Rmax=max(radii)
   for r in radii:
    assert circle(x,y,r,False)==1,('HLR projected circle',id,r)
    assert sum(black(x+r*math.cos(i*math.tau/36),y+r*math.sin(i*math.tau/36)) for i in range(36))==36,'masked circle'
   assert exact((x-Rmax-2,y),(x+Rmax+2,y),.22)==1 and exact((x,y-Rmax-2),(x,y+Rmax+2),.22)==1,'axis cross'
   assert circle(x,y,.35,True)==1,'axis dot not present'
   assert all(black(x+a,y+b,0) for a,b in ((0,0),(.15,.15),(-.15,-.15))), 'axis dot hidden'
   assert exact(center,bend,.22)==1 and exact(bend,end,.22)==1,('axis leader/shelf',id)
   for a,b in ((center,bend),(bend,end)):
    assert all(black(a[0]+(b[0]-a[0])*i/20,a[1]+(b[1]-a[1])*i/20) for i in range(1,20)),('leader masked',id)
   tt=[t for t in tr if ''.join(chr(c[0]) for c in t['chars'])==word and abs(t['chars'][0][2][1]/U-(bend[1]-1.5))<.04 and min(bend[0],end[0])<t['bbox'][0]/U<t['bbox'][2]/U<max(bend[0],end[0])]
   assert len(tt)==1,('addressed shelf text',id,word)
   t=tt[0];visible=[]
   for ch in t['chars']:
    gl=f['glyf'][order[ch[1]]];k=t['size']/upm;ox,oy=ch[2]
    box=[round(v*scale) for v in (ox+gl.xMin*k,oy-gl.yMax*k,ox+gl.xMax*k,oy-gl.yMin*k)]
    l,u,r,b=box;region=ar[u:b,l:r];assert region.size and (region<140).mean()>.035,('glyph masked',id,chr(ch[0]))
    visible.append(chr(ch[0]))
   out.append({'id':id,'text':word,'axis_mm':center,'shelf_mm':[bend,end],'actual_projected_radii_mm':radii,'raster_visible_glyphs':visible})
  # No extra visible or hidden hole symbols/dots on the top projection.
  assert sum(d['type']=='s' and len(d['items'])==4 and all(i[0]=='c' for i in d['items']) for d in paths)==6
  assert sum(d['type']=='f' and len(d['items'])==4 and all(i[0]=='c' for i in d['items']) for d in paths)==4
  assert sum(d['type']=='f' for d in paths)==4,'unexpected arrow or extra filled symbol'
  t=p.get_text();assert 'Продольные разрезы по осям отверстий отсутствуют.' in t and 'Не для производства.' in t
  return {'addressed_callouts':out,'visible_HLR_circles':6,'axis_dots':4,'applicability':'§2: no longitudinal axial sections; top projection only','manufacturing_release_allowed':False}
def main():
 step=ROOT/'educational.step';pdf=ROOT/'educational.pdf';_,geo=audit_model(step);proof=audit_pdf(pdf,geo);negative=[]
 def reject(label,fn,p):
  try:fn()
  except (AssertionError,ValueError) as e:negative.append({'case':label,'rejected':True,'reason':str(e)[:220],'sha256':sha(p)})
  else:raise AssertionError(('accepted wrong scenario',label))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('move_axis','swap_holes','wrong_cb_d','wrong_cb_depth','wrong_cs_angle','wrong_blind_cyl','wrong_blind_tip','extra_hole'):
   q=t/(label+'.step');make_model(q,label);reject('STEP:'+label,lambda:audit_model(q),q)
  for label in ('swap_labels','wrong_blind_apex','wrong_cb_depth','wrong_angle','wrong_cs_depth_instead_angle','wrong_separator','edge_not_axis','missing_dot'):
   q=t/(label+'.pdf');render(step,q,label)
   if label=='swap_labels':
    with fitz.open(str(pdf)) as a,fitz.open(str(q)) as b:assert Counter(a[0].get_text().splitlines())==Counter(b[0].get_text().splitlines()),'not a same-token mutant'
   reject('PDF:'+label,lambda:audit_pdf(q,geo),q)
  for label,rect in (('masked_label',(44,143,52,149)),('masked_leader',(90,128,95,133)),('masked_dot',(174.5,109.5,175.5,110.5)),('masked_circle',(104.5,67,107,73))):
   q=t/(label+'.pdf')
   with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
   reject('PDF:'+label,lambda:audit_pdf(q,geo),q)
  q=t/'repeat.pdf';render(step,q);assert q.read_bytes()==pdf.read_bytes()
  q=t/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(q)],cwd=ROOT,check=True,timeout=60);audit_model(q)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(q)==norm(step),'STEP repeat except timestamp'
 report={'result':'pass','scope':'educational fragment only; not corpus sheet','manufacturing_release_allowed':False,'geometry':geo,'pdf':proof,'negative_count':len(negative),'negative':negative,'deterministic_pdf':True,'step_repeat_except_timestamp':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(negative),geo['material_void_probes'])
if __name__=='__main__':main()
