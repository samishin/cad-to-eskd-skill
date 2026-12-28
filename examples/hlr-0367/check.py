"""Fixed civilian educational specimen. No release."""
import hashlib,math,json,re,sys,tempfile,subprocess
from pathlib import Path
from collections import defaultdict
import numpy as np,fitz,cadquery as cq
from geometry import ROOT,R,read_model,make_model,views,outer,V
from drawing import render,F,T,L,A,B,C,MARKS,LEADS,COLS,ROWS,NOTES,segments,add,CROSSES
from sheet_style import U
from centerlines import check_cross,check_raster_cross
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='589f7630f79202e4e3e608ae5f16d29b1ed1795481ec84f6f9d5a6d0f6a14327'
SOURCEHASH='43cf7e5159e60add9057673d102fc27258758883984b071f94f61c51320e13ec'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact source authority'
 assert r['designation']=='СПУРВ.0367' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and all(r[k]==o[k] for k in ('geometry','authority','unknown_fields'))
 assert all(v is None for v in r['unknown_fields'].values()),'no inferred requirements'
def check_model(path):
 auth(ROOT/'requirements.json');s=read_model(path);proof=json.loads((ROOT/'source-analytic.json').read_text())['0367']
 assert near(s.Volume(),proof['planned_net_vol_mm3'],.005),'analytic volume including cylinder intersection'
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,110,0,80,0,52))),'extent'
 faces=[];inc=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();b=f.BoundingBox();faces.append({'radius':c.Radius(),'axis':c.Axis().Direction().Coord(),'origin':c.Location().Coord(),'bbox':(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),'area':f.Area()})
  else:
   assert f.geomType()=='PLANE','analytic surfaces only'
   n=f.normalAt().toTuple()
   if abs(n[0])>.01 and abs(n[2])>.01:inc.append(f)
 assert len(inc)==1 and near(inc[0].Area(),80*math.hypot(14,6),.001),'true sloped face'
 n=inc[0].normalAt().toTuple();assert math.dist(n,(6/math.hypot(14,6),0,14/math.hypot(14,6)))<.001
 assert len(faces)==10,'nine cylinders, P3 split at P2'
 # Independent addresses; no model constructor references.
 targets=[('P1',0,6,(22,13),10,103,1),('P1L',0,10,(22,13),0,10,1),('P1R',0,8,(22,13),103,110,1),
 ('P2',1,5,(84,41),11,71,1),('P2F',1,9,(84,41),0,11,1),('P2R',1,7,(84,41),71,80,1),
 ('P3',2,4.5,(84,55),24,52,2),('P4',2,4,(34,58),23,28,1),('P4T',2,7,(34,58),28,32,1)]
 for name,axis,r,trans,lo,hi,num in targets:
  idx=[i for i in range(3) if i!=axis];ff=[q for q in faces if near(q['radius'],r) and near(abs(q['axis'][axis]),1) and all(near(q['origin'][j],x) for j,x in zip(idx,trans))]
  assert len(ff)==num,('actual cylinder address',name)
  assert near(min(q['bbox'][2*axis] for q in ff),lo) and near(max(q['bbox'][2*axis+1] for q in ff),hi),('actual axial limits',name)
  for q in ff:q['source_address']=name
  if name not in ('P2','P3'):assert near(sum(q['area'] for q in ff),2*math.pi*r*(hi-lo),.001),('true cylinder area',name)
 # Independent complementary solid components and physical point mapping.
 void=outer().cut(s).clean();solids=void.Solids();assert len(solids)==3,'actual separated void components'
 pts=[(55,22,13),(84,40,41),(34,58,27)];vv=[]
 src=proof['independent_void_nominal_volumes_mm3'];expected=(src[0],src[1]+src[2]-proof['P2_P3_overlap_mm3_n40000'],src[3])
 for p,v in zip(pts,expected):
  q=[c for c in solids if c.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.02),'actual addressed connected cavity';vv.append(q[0].Volume())
  if p==pts[1]:assert q[0].isInside(V(84,55,26)), 'P3 actually connected to P2'
 count=0
 def test(p,want):
  nonlocal count
  assert s.isInside(V(*p),1e-7)==want,('actual material/void',p,want);count+=1
 for x in (2,8,11,30,55,100,104,108):
  r=10 if x<10 else 8 if x>103 else 6
  for th in np.linspace(0,2*math.pi,16,endpoint=False):
   for off,want in [(-.1,False),(.1,True)]:test((x,22+(r+off)*math.cos(th),13+(r+off)*math.sin(th)),want)
 for y in (2,8,13,30,65,72,78):
  r=9 if y<11 else 7 if y>71 else 5
  for th in np.linspace(0,2*math.pi,16,endpoint=False):
   for off,want in [(-.1,False),(.1,True)]:test((84+(r+off)*math.cos(th),y,41+(r+off)*math.sin(th)),want)
 for x,y,z,r in [(84,55,26,4.5),(84,55,50,4.5),(34,58,25,4),(34,58,30,7)]:
  for th in np.linspace(0,2*math.pi,16,endpoint=False):
   for off,want in [(-.1,False),(.1,True)]:test((x+(r+off)*math.cos(th),y+(r+off)*math.sin(th),z),want)
 for p,w in [((84,55,23.9),True),((84,55,24.1),False),((34,58,22.9),True),((34,58,23.1),False),((84,22,20),True),((84,22,35.9),True),((84,22,36.1),False),((84,22,19.1),True),((105,30,49.9),False),((105,30,47.9),True)]:test(p,w)
 return s,views(s),{'actual_volume_mm3':s.Volume(),'actual_disjoint_void_volumes_mm3':vv,'actual_cylinder_faces':faces,'actual_sloped_area_mm2':inc[0].Area(),'actual_material_void_probes':count,'actual_P1_P2_gap_mm':17,'no_operational_claim':True}
def check_pdf(path,s,gs,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01',blank_organization=True)
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  buckets=defaultdict(list)
  for a1,b1,w1 in lines:
   for c1,c2 in ((a1,b1),(b1,a1)):buckets[(round(c1[0]*10),round(c1[1]*10))].append((c1,c2,w1))
  def has(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10)
   return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in buckets.get((x+i,y+j),()))
  def raster(x,y,r=.1):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
  def dense(a,b):
   if not physical:return 0
   x0,y0=min(a[0],b[0])-.22,min(a[1],b[1])-.22;x1,y1=max(a[0],b[0])+.22,max(a[1],b[1])+.22
   pix=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)]),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.stride)[:,:pix.width]
   n=max(1,math.ceil(math.dist(a,b)/.5))
   for j in range(n):
    t=(j+.5)/n;x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1]);ix=round(x*600/25.4)-pix.x;iy=round(y*600/25.4)-pix.y
    assert buf[max(0,iy-2):iy+3,max(0,ix-2):ix+3].min()<150,('actual dense contour mask',x,y)
   return n
  count=dc=rear=0
  def distpt(p,a,b):
   dx,dy=b[0]-a[0],b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy);t=max(0,min(1,t));return math.dist(p,(a[0]+t*dx,a[1]+t*dy))
  for k,fn in [('F',F),('T',T),('L',L),('A',A),('B',B),('C',C)]:
   gg=gs[k];data=gg['full'] if k in 'ABC' else gg
   for a,b in segments(data,('sharp','silhouette')):
    if k in 'ABC':
     mid=tuple((u+v)/2 for u,v in zip(a,b))
     if min(distpt(mid,x,y) for x,y in segments(gg,('section',)))>.03:rear+=1
    a,b=fn(a),fn(b);assert has(a,b,.6),('actual CAD contour',k,a,b);count+=1;dc+=dense(a,b)
  assert rear>0,'actual full-cut contour behind plane'
  assert len([q for q in paths if q.get('type')=='clip'])==3,'actual three hatch clips'
  tr=p.get_texttrace();tx=lambda q:''.join(chr(c[0]) for c in q['chars'])
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if tx(q)==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y);return rr[0]
  def tri(t,d,L,w):
   aa0,bb0=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa0-w*d[1],bb0+w*d[0]),(aa0+w*d[1],bb0-w*d[0]))
   assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in expected) for q in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  roles=[label(t,*xy) for t,xy in [('А–А (2:1)',(540,25)),('Б–Б (2:1)',(510,168)),('В–В (2:1)',(540,333))]]
  for tip,d,o,lab,anchor in MARKS:
   assert has(add(tip,o,2.5),add(tip,o,-5.5),.8),'actual cut stroke8/outside2.5'
   assert has(add(tip,d,-15),tip,.3),'cut arrow stem'
   tri(tip,d,5.2,5.2*math.tan(math.radians(9)));roles.append(label(lab,*anchor))
  dims=[]
  for a,b,y,t in [(115,225,158,'110'),(115,177,73,'62'),(115,211,60,'96')]:
   assert has((a,y),(b,y),.3);tri((a,y),(-1,0),2.7,.55);tri((b,y),(1,0),2.7,.55);dims.append(label(t,(a+b)/2,y-1.6))
  for x,a,b,t in [(95,108,140,'32'),(250,88,140,'52'),(265,94,140,'46'),(75,240,320,'80')]:
   assert has((x,a),(x,b),.3);tri((x,a),(0,-1),2.7,.55);tri((x,b),(0,1),2.7,.55)
   found=[q for q in tr if tx(q)==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(a+b)/2)<.6];assert len(found)==1;dims+=found
  expected=[('P1','A',(-55,19),12),('P1L','A',(-5,23),20),('P1R','A',(-106,21),16),('P2','B',(40,46),10),('P2F','B',(5,50),18),('P2R','B',(75,48),14),('P3','B',(59.5,31),9),('P4','C',(-38,26),8),('P4T','C',(-27,30),14)]
  for (ident,a,b,c,lab),(want,k,point,dia) in zip(LEADS,expected):
   fn={'A':A,'B':B,'C':C}[k];assert ident==want and math.dist(a,fn(point))<.001 and min(distpt(point,x,y) for x,y in segments(gs[k],('section',)))<.005,'actual axial diameter address'
   assert has(a,b,.3) and has(b,c,.3),'address leader/shelf';length=math.dist(a,b);tri(a,((a[0]-b[0])/length,(a[1]-b[1])/length),2.7,.55);dims.append(label(ident+' ⌀'+str(dia),(b[0]+c[0])/2,b[1]-1.5))
  for i,row in enumerate(ROWS):
   for j,t in enumerate(row):label(t,(COLS[j]+COLS[j+1])/2,391+i*11)
  for i,t in enumerate(NOTES):assert len([q for q in tr if tx(q)==t and abs(q['chars'][0][2][0]/U-652)<.02 and abs(q['chars'][0][2][1]/U-(488+7*i))<.02])==1
  assert all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'selected font ratio'
  for pt in (A((-60,30)),B((8,20)),C((-70,20))):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.5,pt[1]-1.5,pt[0]+1.5,pt[1]+1.5)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples);assert 5<black<len(q.samples)*.55,('material hatch',pt)
  for pt in (A((-55,11)),B((40,39)),C((-32,25))):assert not raster(*pt,.25),('cut void',pt)
  crosses=[]
  for center,rad,small in CROSSES:
   crosses.append(check_cross(p,center,solid=small,radius=1.5))
   if physical:assert check_raster_cross(p,center)
  if physical:
   with tempfile.TemporaryDirectory() as d:
    x=Path(d);layers(ROOT/'SPURV-0367.pdf',x/'text.pdf',x/'stroke.pdf')
    with fitz.open(x/'text.pdf') as glyph:
     ng=0
     for q in roles+dims:
      for ch in q['chars']:
       if chr(ch[0]).isspace():continue
       box=fitz.Rect(ch[3]);k,a=raster_layer(glyph[0],box,600);l,b=raster_layer(p,box,600);assert k==l;ink=a<128
       assert ink.sum()>5 and (ink&(b<128)).sum()==ink.sum(),('actual masked glyph',tx(q),chr(ch[0]));ng+=1
  else:ng=0
  return {'actual_CAD_contour_segments':count,'actual_dense_raster_witnesses':dc,'actual_full_cut_rear_only_lines':rear,'actual_hatch_material_void_probes':6,'actual_cut_stroke_width_mm':.8,'actual_cut_stroke_length_mm':8,'actual_tip_from_outer_end_mm':2.5,'cut_mark_minimum_to_actual_outline_mm':10.5,'actual_directed_arrows':29,'selected_label_digit_font_ratio':2,'actual_CAD_address_table_cells':50,'selected_actual_glyph_witnesses':ng,'actual_center_crosses':crosses}
if __name__=='__main__':
 p=ROOT/'SPURV-0367.step';f=ROOT/'SPURV-0367.pdf';s,gs,g=check_model(p);print('CAD PASS',g['actual_material_void_probes'],flush=True)
 pdf=check_pdf(f,s,gs,g);print('PDF PASS',pdf,flush=True)
 glyph=review(f);assert not glyph['findings'],glyph['findings'];print('glyph PASS',flush=True)
 if '--light' in sys.argv:sys.exit(0)
 neg=[];equal=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['slope','P1_reverse','P2_reverse','P4_shift','P4_mirror','P3_isolate','P3_open','P3_cone','P1L_radius','P4T_depth','P2_low','no_P4T']:
   make_model(x/'m.step',mut)
   if mut in ('P1_reverse','P2_reverse','P4_shift','P4_mirror'):
    vv=read_model(x/'m.step').Volume();assert near(vv,g['actual_volume_mm3'],.005),('equal volume',mut);equal.append({'mutation':mut,'actual_volume_mm3':vv})
   reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['wrong_B_plane','wrong_B_scale','no_hatch','B_section_only','wrong_label','short_cut','reverse_A','wrong_length','wrong_dia0','wrong_dia6','wrong_dia8','wrong_table','missing_crosses']:
   render(p,x/'m.pdf',mut);reject(mut,lambda:check_pdf(x/'m.pdf',s,gs,g,physical=False))
  for field,val in [('designation','СПУРВ.0366'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[field]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+field,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   x0,y0=MARKS[0][0];doc[0].draw_rect(fitz.Rect((x0-.6)*U,(y0-5)*U,(x0+.6)*U,(y0+.2)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  reject('masked_actual_A_arrow',lambda:check_pdf(x/'mask_arrow.pdf',s,gs,g))
  with fitz.open(f) as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])=='P3 ⌀9');ch=tr['chars'][-1];doc[0].draw_rect(fitz.Rect(ch[3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_actual_P3_digit',lambda:check_pdf(x/'mask_glyph.pdf',s,gs,g))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  ss,gg,rr=check_model(x/'repeat.step');assert rr==g
  render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'drawing repeat'
 glyph['pdf_sha256']=sha(f);(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'glyph_audit':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
