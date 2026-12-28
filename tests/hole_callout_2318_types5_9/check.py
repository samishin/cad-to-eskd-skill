"""Independent final PDF vector/raster and reimported STEP address acceptance."""
from pathlib import Path
import hashlib,json,math,re,tempfile,io,subprocess,sys
from collections import Counter
import copy
from authority import audit_authority,validate
import fitz,numpy as np
from fontTools.ttLib import TTFont
from geometry import R,ROOT,make_model
from drawing import render
from inspect_geometry import audit_model
U=72/25.4
# Independently stated nominal text, not renderer's string builder.
CASES=[
 ('H5',(150,160),[9],10,'M10×1-6H',(90,215),(30,215)),
 ('H6',(210,160),[7],8,'M8×1-6H×10-14/1×45°',(210,224),(160,224)),
 ('H7',(270,160),[11],12,'M12×1-6H×12',(330,215),(390,215)),
 ('H8',(160,110),[9,14],10,'M10×1-6H/⌀14×90°',(80,55),(25,55)),
 ('H9',(260,110),[6,12],None,'⌀6/⌀12×2×90°',(340,55),(395,55))]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def audit_pdf(pdf,geometry):
 with fitz.open(str(pdf)) as doc:
  assert len(doc)==1;p=doc[0];assert abs(p.rect.width/U-420)<.03 and abs(p.rect.height/U-297)<.03
  paths=p.get_drawings()
  tr=p.get_texttrace()
  assert len(tr)==11,'extra/missing text'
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
  for a,b in [((120,80),(300,80)),((300,80),(300,190)),((300,190),(120,190)),((120,190),(120,80))]:assert exact(a,b,.6)==1,'plate boundary'
  # Independent raster around each projection, leader, dot and text glyph.
  scale=6;pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csGRAY,alpha=False);ar=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
  def black(x,y,r=2):
   c=round(x*U*scale);i=round(y*U*scale);return bool((ar[i-r:i+r+1,c-r:c+r+1]<140).any())
  fontref=next(q for q in p.get_fonts(full=True) if 'osifont-italic' in q[3]);f=TTFont(io.BytesIO(doc.extract_font(fontref[0])[3]));order=f.getGlyphOrder();upm=f['head'].unitsPerEm
  out=[]
  for id,center,radii,major,word,bend,end in CASES:
   q=next(q for q in geometry['holes'] if q['id']==id)
   assert near(center,(120+2*q['center_mm'][0],190-2*q['center_mm'][1]))
   x,y=center;Rmax=max(radii+[major or 0])
   for r in radii:
    assert circle(x,y,r,False)==1,('HLR projected circle',id,r)
    assert sum(black(x+r*math.cos(i*math.tau/36),y+r*math.sin(i*math.tau/36)) for i in range(36))==36,'masked circle'
   thread_arc=None
   if major:
    arcs=[]
    for d in paths:
     if abs((d.get('width') or 0)/U-.22)>.01 or len(d['items'])!=3 or any(it[0]!='c' for it in d['items']):continue
     vertices=[tuple(v/U for v in it[1]) for it in d['items']]+[tuple(v/U for v in d['items'][-1][-1])]
     if all(abs(math.dist(v,center)-major)<.04 for v in vertices):arcs.append(d)
    assert len(arcs)==1,('missing/incorrect 3/4 thin nominal-major arc',id)
    arc=arcs[0];endpoints=[tuple(v/U for v in it[1]) for it in arc['items']]+[tuple(v/U for v in arc['items'][-1][-1])]
    angles=[math.atan2(v[1]-y,v[0]-x) for v in endpoints];delta=[math.atan2(math.sin(b-a),math.cos(b-a)) for a,b in zip(angles,angles[1:])]
    assert all(abs(abs(d)-math.pi/2)<.01 for d in delta) and abs(abs(sum(delta))-3*math.pi/2)<.02,'arc extent not 270'
    assert 0.8<=major-min(radii)<=1.0001,'paper gap outside 2.311-68'
    for it in arc['items']:
     xy=[tuple(v/U for v in pt) for pt in it[1:]]
     for ii in range(1,12):
      t=ii/12;u=1-t;rr=[u**3*xy[0][j]+3*u*u*t*xy[1][j]+3*u*t*t*xy[2][j]+t**3*xy[3][j] for j in (0,1)]
      assert abs(math.dist(rr,center)-major)<.04 and black(*rr),'arc error or masked'
    thread_arc={'radius_mm_paper':major,'extent_deg':270,'stroke_mm':.22,'gap_mm_paper':major-min(radii),'geometry_not_thread_proof':True}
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
   out.append({'id':id,'text':word,'axis_mm':center,'shelf_mm':[bend,end],'actual_projected_radii_mm':radii,'raster_visible_glyphs':visible,'conditional_major_arc':thread_arc})
  # No extra visible or hidden hole symbols/dots on the top projection.
  assert sum(d['type']=='s' and len(d['items'])==4 and all(i[0]=='c' for i in d['items']) for d in paths)==7
  assert sum(d['type']=='f' and len(d['items'])==4 and all(i[0]=='c' for i in d['items']) for d in paths)==5
  assert sum(d['type']=='f' for d in paths)==5,'unexpected arrow or extra filled symbol'
  t=p.get_text();assert 'Продольные разрезы по осям отсутствуют.' in t and 'Не для производства.' in t
  return {'addressed_callouts':out,'visible_HLR_circles':7,'conditional_major_arcs':4,'axis_dots':5,'applicability':'§2: no longitudinal axial sections; top projection only','manufacturing_release_allowed':False}
def main():
 step=ROOT/'educational.step';pdf=ROOT/'educational.pdf';auth=audit_authority();_,geo=audit_model(step);proof=audit_pdf(pdf,geo);negative=[]
 def reject(label,fn,p):
  try:fn()
  except (AssertionError,ValueError) as e:negative.append({'case':label,'rejected':True,'reason':str(e)[:220],'sha256':sha(p)})
  else:raise AssertionError(('accepted wrong scenario',label))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('move_axis','swap_holes','wrong_blind_cyl','wrong_blind_tip','wrong_chamfer','wrong_cs_angle','wrong_cs_d','wrong_cb_depth','wrong_compound_angle','wrong_minor','extra_hole'):
   q=t/(label+'.step');make_model(q,label);reject('STEP:'+label,lambda:audit_model(q),q)
  for label in ('swap_labels','swap_thread_drill','blind_vertex_depth','wrong_chamfer_text','missing_thread_class','wrong_cs_angle_text','wrong_compound_order','threaded_type9','edge_not_axis','missing_dot','reversed_dot','full_major_circle','thick_major_arc','missing_major_arc','show_ordinary_chamfer'):
   q=t/(label+'.pdf');render(step,q,label)
   if label=='swap_labels':
    with fitz.open(str(pdf)) as a,fitz.open(str(q)) as b:assert Counter(a[0].get_text().splitlines())==Counter(b[0].get_text().splitlines()),'not a same-token mutant'
   reject('PDF:'+label,lambda:audit_pdf(q,geo),q)
  for label,rect in (('masked_label',(51,209,70,214)),('masked_leader',(111,193,115,198)),('masked_dot',(209.5,159.5,210.5,160.5)),('masked_circle',(141,155,143,164)),('masked_major_arc',(149.6,149.7,150.4,150.3))):
   q=t/(label+'.pdf')
   with fitz.open(str(pdf)) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
   reject('PDF:'+label,lambda:audit_pdf(q,geo),q)
  # Independent semantics: corrupted requirements cannot be accepted by the PDF/geometry alone.
  for name,fn in [('wrong_role',lambda z:z['holes'][4].update(thread=z['holes'][0]['thread'])),('swap_l1_l2',lambda z:(z['holes'][1].update(l1_mm=10),z['holes'][1]['thread'].update(l2_full_mm=14))),('wrong_pitch',lambda z:z['holes'][1]['thread'].update(pitch_mm=1.5)),('missing_authority',lambda z:z.update(authority='')),('inferred_thread',lambda z:z.update(thread_representation='from_cad')),('wrong_hand',lambda z:z['holes'][0]['thread'].update(direction='left'))]:
   z=copy.deepcopy(R);fn(z);q=t/(name+'.json');q.write_text(json.dumps(z,ensure_ascii=False));reject('authority:'+name,lambda:validate(z),q)
  q=t/'repeat.pdf';render(step,q);assert q.read_bytes()==pdf.read_bytes()
  q=t/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(q)],cwd=ROOT,check=True,timeout=60);audit_model(q)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(q)==norm(step),'STEP repeat except timestamp'
 report={'result':'pass','scope':'educational fragment only; not corpus sheet','manufacturing_release_allowed':False,'geometry':geo,'pdf':proof,'thread_authority':auth,'negative_count':len(negative),'negative':negative,'deterministic_pdf':True,'step_repeat_except_timestamp':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(negative),geo['material_void_probes'])
if __name__=='__main__':main()
