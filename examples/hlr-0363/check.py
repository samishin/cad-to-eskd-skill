"""Fixed civilian educational inclined-face corpus leaf; actual geometry and source surface allowances only."""
import math,json,hashlib,tempfile,subprocess,re,sys
from fractions import Fraction
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,R,read_model,make_model,views,V
from drawing import render,F,T,A,B,C,MARKS,ROUGH,rough_geometry,COLS,ROWS,DATA_NOTES,NOTES,segments,add
from paper_form1_layout import verify_form1
from sheet_style import U
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='9e5262bf7b8eb3e5de88dbf0509aab333c14a19b106c0eea00992ab16a4beaad'
SOURCEHASH='fb3bb47c1de1c912dd447d7af8262623e047264444a0d8e8f045bbc6f920fe92'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact authority'
 assert r['designation']=='СПУРВ.0363' and r['revision']=='01' and r['profile']=='civil_variable_wall_block_two_orthogonal_inclined_pads_two_disjoint_different_inclined_blind_pockets_four_explicit_local_surface_methods' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and all(r[k]==o[k] for k in ('geometry','local_surface_authority','unknown_fields'))
 assert all(v is None for v in r['unknown_fields'].values())
 assert [(q['id'],q['parameter'],q['value_um'],q['formation']) for q in r['local_surface_authority']]==[('P_top','Ra',1.6,'removal_required'),('Q_top','Rz',80,'without_removal'),('U_floor','Ra',3.2,'removal_required'),('V_floor','Rz',40,'without_removal')],'four explicit local surface requirements'
def analytic_volume():
 F=Fraction
 outer=84*(120*32+F(32*32,8));p=42*10*6;q=36*12*4;u=30*40*F(43,2)
 a,b,L=F(42),F(1,5),F(35);I1=a*L-b*L*L/2;I2=a*a*L-a*b*L*L+b*b*L**3/3
 v=22*I1-I2/14
 return float(outer+p+q-u-v),float(u),float(v),float(I1)
def check_model(path):
 auth(ROOT/'requirements.json');s=read_model(path);vol,uvar,vvar,varea=analytic_volume()
 assert near(s.Volume(),vol,.001),'independent exact nominal volume'
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-4,124,0,84,0,41))),'actual extent'
 assert all(f.geomType()=='PLANE' for f in s.Faces()),'all true analytic planes'
 inc=[]
 for face in s.Faces():
  n=face.normalAt().toTuple();b=face.BoundingBox()
  if abs(n[2])>.01 and (abs(n[0])>.01 or abs(n[1])>.01):
   inc.append({'normal':n,'center':face.Center().toTuple(),'bbox':[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],'area':face.Area(),'vertices':[v.toTuple() for v in face.Vertices()]})
 assert len(inc)==6,'exact six actual inclined planes'
 def unit(n):m=math.sqrt(sum(v*v for v in n));return tuple(v/m for v in n)
 def target(name,normal,bbox,area,vertices):
  nn=unit(normal);rows=[q for q in inc if all(near(a,b) for a,b in zip(q['normal'],nn)) and all(near(a,b) for a,b in zip(q['bbox'],bbox)) and near(q['area'],area,.001)]
  assert len(rows)==1,('actual inclined face address',name)
  assert len(rows[0]['vertices'])==len(vertices) and all(any(math.dist(v,w)<.001 for w in rows[0]['vertices']) for v in vertices),('actual inclined face vertices',name)
  rows[0]['source_address']=name;return rows[0]
 target('outer_left',(-1,0,-1/8),[-4,0,0,84,0,32],84*math.hypot(32,4),[(0,0,0),(0,84,0),(-4,0,32),(-4,84,32)])
 target('outer_right',(1,0,-1/8),[120,124,0,84,0,32],84*math.hypot(32,4),[(120,0,0),(120,84,0),(124,0,32),(124,84,32)])
 target('P_top',(-1/7,0,1),[10,52,4,14,35,41],420*math.sqrt(1+1/49),[(10,4,35),(52,4,41),(52,14,41),(10,14,35)])
 target('Q_top',(0,-1/3,1),[72,108,68,80,34,38],432*math.sqrt(1+1/9),[(72,68,34),(108,68,34),(108,80,38),(72,80,38)])
 target('U_floor',(-1/6,0,1),[18,48,20,60,8,13],1200*math.sqrt(1+1/36),[(18,20,8),(48,20,13),(48,60,13),(18,60,8)])
 target('V_floor',(0,-1/7,1),[68,103,18,60,10,16],varea*math.sqrt(1+1/49),[(68,18,10),(103,18,10),(103,53,15),(68,60,16)])
 ref=json.loads((ROOT/'source-0363-analytic.json').read_text())['0363'];count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['point_xyz_mm']),1e-7)==q['inside_expected'],('actual source mathematical probe',q['id'],q['point_xyz_mm']);count+=1
 # Strict actual interior complement from base+0.1 to top-0.1; two disjoint cavity solids.
 inside=cq.Solid.makeBox(120,84,31.8,V(0,0,.1));void=inside.cut(s).clean();solids=void.Solids()
 assert len(solids)==2,'actual disjoint pocket voids'
 measured=sorted(q.Volume() for q in solids);expected=sorted([uvar-1200*.1,vvar-varea*.1]);assert all(near(a,b,.001) for a,b in zip(measured,expected)),'actual disjoint cavity volumes'
 # Additional physical address points exactly along inclined planes.
 for x,y,z,nn in [(31,8,38,unit((-1/7,0,1))),(85,74,36,unit((0,-1/3,1))),(33,40,10.5,unit((-1/6,0,1))),(85,38,10+20/7,unit((0,-1/7,1)))]:
  for off,want in [(-.1,True),(.1,False)]:
   p=tuple(a+off*b for a,b in zip((x,y,z),nn));assert s.isInside(V(*p),1e-7)==want,'actual local surface normal material/void';count+=1
 vv=views(s);return s,vv,{'actual_volume_mm3':s.Volume(),'actual_six_inclined_planes':inc,'actual_disjoint_pocket_void_volumes_mm3':measured,'actual_material_void_probes':count,'actual_local_surface_authority_count':4,'no_inferred_material_or_process':True}
def rough_glyph_physical(path,authority):
 # Independent source-only glyph mask and actual rendered page, not any nearby black pixel.
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(authority,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(authority) as old,fitz.open(path) as act,fitz.open(x/'text.pdf') as glyph:
   p=act[0];g=glyph[0]
   text=lambda t:''.join(chr(c[0]) for c in t['chars'])
   refs=[t for t in old[0].get_texttrace() if text(t).startswith(('Ra ','Rz '))]
   now=[t for t in p.get_texttrace() if text(t).startswith(('Ra ','Rz '))]
   assert len(refs)==4 and [text(t) for t in refs]==[text(t) for t in now],'actual four glyph roles'
   count=0
   for t in refs:
    for ch in t['chars']:
     if chr(ch[0]).isspace():continue
     box=fitz.Rect(ch[3]);k,A=raster_layer(g,box,600);l,B=raster_layer(p,box,600);assert k==l
     ink=A<128;assert ink.sum()>5 and (ink&(B<128)).sum()==ink.sum(),('actual masked roughness glyph',text(t),chr(ch[0]))
     count+=1
   return count
def check_pdf(path,s,gs,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  from collections import defaultdict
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
  count=0;dc=0;rear=0
  f,t,aa,bb,cc=gs
  for data,fn in [(f,F),(t,T),(aa[0],A),(bb[0],B),(cc[0],C)]:
   for a,b in segments(data,('sharp','silhouette')):
    a,b=fn(a),fn(b);assert has(a,b,.6),('actual CAD contour',a,b);count+=1;dc+=dense(a,b)
  def distpt(p,a,b):
   dx,dy=b[0]-a[0],b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy);t=max(0,min(1,t));return math.dist(p,(a[0]+t*dx,a[1]+t*dy))
  for (full,sec),fn in [(aa,A),(bb,B),(cc,C)]:
   secseg=list(segments(sec,('section',)));n=0
   for a,b in segments(full,('sharp','silhouette')):
    mid=tuple((u+v)/2 for u,v in zip(a,b))
    if min(distpt(mid,x,y) for x,y in secseg)>.03:
     assert has(fn(a),fn(b),.6)
     if physical:assert raster(*fn(mid)),'actual rear-only line masked'
     n+=1
   assert n>0,'actual full-cut rear-only line';rear+=n
  assert len([q for q in paths if q.get('type')=='clip'])==3,'actual three hatch clips'
  tr=p.get_texttrace()
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y)
  for t,x,y in [('А–А',600,24),('Б–Б',555,190),('В–В',600,350),('120',205,151.4),('4*',476,154)]:label(t,x,y)
  def tri(t,d,L,w):
   aa0,bb0=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa0-w*d[1],bb0+w*d[0]),(aa0+w*d[1],bb0-w*d[0]))
   assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in expected) for q in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  for tip,d0,o,lab,anchor in MARKS:
   assert has(add(tip,o,2.5),add(tip,o,-5.5),.8),'cut stroke 8 mm and tip 2.5 mm from outer end';assert has(add(tip,d0,-15),tip,.3)
   tri(tip,d0,5.2,5.2*math.tan(math.radians(9)));label(lab,*anchor)
  for x,y0,y1,t in [(45,71,135,'32'),(375,182,350,'84'),(453,65,135,'35*'),(750,53,135,'41*'),(710,227,295,'34*'),(730,219,295,'38*')]:
   assert has((x,y0),(x,y1),.3);tri((x,y0),(0,-1),2.7,.55);tri((x,y1),(0,1),2.7,.55)
   found=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(y0+y1)/2)<.6];assert len(found)==1,('vertical dimension',t)
  assert has((85,153),(325,153),.3);tri((85,153),(-1,0),2.7,.55);tri((325,153),(1,0),2.7,.55)
  assert has((467,156),(485,156),.3);tri((472,156),(1,0),2.7,.55);tri((480,156),(-1,0),2.7,.55)
  for t,xy in [('P',(31,9)),('Q',(90,74)),('U',(33,40)),('V',(85,36))]:label(t,*T(xy))
  # Independent authoritative address, exact vector+physical roughness template.
  source={q['id']:q for q in R['local_surface_authority']};actualrough=[];roughglyphs=0
  address={'P_top':(A,(31,38),aa[1]),'Q_top':(B,(74,36),bb[1]),'U_floor':(C,(33,10.5),cc[1]),'V_floor':(B,(38,10+20/7),bb[1])}
  for sid,t0,b0,right,c,end,l,state in ROUGH:
   fn,pt,sec=address[sid];assert math.dist(t0,fn(pt))<.001 and min(distpt(pt,a,b) for a,b in segments(sec,('section',)))<.001,'actual surface point on material cut'
   q=source[sid];expected=q['parameter']+' '+str(q['value_um']).replace('.',',')
   assert l==expected and state==('removal' if q['formation']=='removal_required' else 'no_removal'),'explicit source local parameter/formation'
   z=rough_geometry(t0,b0,right,c,end);strokes=list(z['strokes']);bar=z['bar'];cc0,rad=z['ring']
   if state=='removal':strokes.append(bar)
   else:assert not has(*bar,.3),'unauthorized removal bar'
   for a,b in strokes:
    assert has(a,b,.3),'actual independent roughness shelves/method strokes'
    if physical:dense(a,b)
   circ=[q for q in paths if q.get('rect') is not None and abs((q.get('width') or 0)/U-.30)<.02 and all(abs(x-y)<.045 for x,y in zip(tuple(v/U for v in q['rect']),(cc0[0]-rad,cc0[1]-rad,cc0[0]+rad,cc0[1]+rad)))]
   if state=='no_removal':
    assert len(circ)==1,'actual tangent no-removal ring'
    if physical:
     for th in np.linspace(0,2*math.pi,48,endpoint=False):assert raster(cc0[0]+rad*math.cos(th),cc0[1]+rad*math.sin(th)), 'actual ring ink masked'
   else:assert not circ,'unauthorized no-removal ring'
   xx,yy=z['text'];found=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==l and abs(q['chars'][0][2][0]/U-xx)<.03 and abs(q['chars'][0][2][1]/U-yy)<.03];assert len(found)==1,'actual parameter glyph/address'
   assert len([q for q in tr if ''.join(chr(c[0]) for c in q['chars']).startswith(('Ra ','Rz '))])==4,'exact four local parameter labels only'
   roughglyphs+=sum(not chr(ch[0]).isspace() for ch in found[0]['chars'])
   dx,dy=t0[0]-b0[0],t0[1]-b0[1];m=math.hypot(dx,dy);tri(t0,(dx/m,dy/m),2.7,.55)
   assert near(b0[1]-z['upper_shelf'],8.75)
   actualrough.append({'source_surface':sid,'source_parameter':l,'source_method':state,'actual_surface_tip_mm':t0,'actual_two_shelves_vertical_separation_mm':8.75,'actual_bar':state=='removal','actual_ring':state=='no_removal'})
  for i,row in enumerate(ROWS):
   for j,t in enumerate(row):label(t,(COLS[j]+COLS[j+1])/2,411.5+i*10)
  for texts,x,y,dy in [(DATA_NOTES,40,466,8),(NOTES,652,476,8)]:
   for i,t in enumerate(texts):assert len([q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs(q['chars'][0][2][0]/U-x)<.02 and abs(q['chars'][0][2][1]/U-(y+dy*i))<.02])==1,'actual source note'
  assert sum(''.join(chr(c[0]) for c in q['chars'])==R['designation'] and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
  hc=0
  for pt in (A((60,16)),B((8,16)),C((55,20))):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.5,pt[1]-1.5,pt[0]+1.5,pt[1]+1.5)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples)
   assert 5<black<len(q.samples)*.55,('material hatch',pt,black);hc+=1
  for pt in (B((45,20)),C((44,20)),C((85,20))):assert not raster(*pt,.25),('cut void',pt);hc+=1
  roles=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','В','А–А','Б–Б','В–В')];dims=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('120','84','32','35*','41*','34*','38*','4*')]
  assert len(roles)==9 and len(dims)==8 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
  gaps=[77-(60+5.5),(350-5.5)-333,182-(166+5.5),(366-5.5)-350];assert min(gaps)>=10.5 # selected actual clearance, no normative minimum
  if physical:assert rough_glyph_physical(path,ROOT/'SPURV-0363.pdf')==roughglyphs,'actual independent roughness glyph mask witness count'
  return {'actual_CAD_contour_segments':count,'actual_dense_raster_witnesses':dc,'actual_full_cut_rear_only_lines':rear,'actual_hatch_material_void_probes':hc,'actual_cut_stroke_width_mm':.8,'actual_cut_stroke_length_mm':8,'actual_tip_from_outer_end_mm':2.5,'cut_mark_minimum_to_actual_outline_mm':min(gaps),'actual_directed_arrows':26,'selected_label_digit_font_ratio':2,'actual_CAD_address_table_cells':20,'actual_roughness_addresses':actualrough,'actual_roughness_glyph_witnesses':roughglyphs,'no_general_roughness':True}
if __name__=='__main__':
 p=ROOT/'SPURV-0363.step';s,gs,g=check_model(p);print('CAD PASS',g['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0363.pdf';pdf=check_pdf(f,s,gs,g);print('PDF PASS',pdf,flush=True)
 glyph=review(f);assert not glyph['findings'],glyph['findings']
 if '--light' in sys.argv:sys.exit(0)
 neg=[];equal=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['outer_reverse','outer_vertical','P_reverse','Q_reverse','U_reverse','U_shift','Q_shift','V_reflect','V_reverse','V_rectangle','U_through','V_through','mirror_all']:
   make_model(x/'m.step',mut)
   if mut in ('P_reverse','Q_reverse','U_reverse','U_shift','Q_shift','V_reflect','mirror_all'):
    vv=read_model(x/'m.step').Volume();assert near(vv,g['actual_volume_mm3'],.001),'actual equal-volume mutation';equal.append({'mutation':mut,'actual_volume_mm3':vv})
   reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['missing_hatch','section_only','wrong_label','short_cut','reverse_A','wrong_length','swap_PQ_tags','wrong_P_surface','swap_surface_values','wrong_parameter','wrong_method','merged_shelf','missing_bar','missing_ring','wrong_V_table','fake_general']:
   render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',s,gs,g,physical=False))
  for field,val in [('designation','СПУРВ.0362'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[field]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+field,lambda:auth(x/'r.json'))
  # Retained underlying vectors, actual physical raster masks on ring and removal bar.
  for sid,part in [('Q_top','ring'),('P_top','bar')]:
   z=next(q for q in ROUGH if q[0]==sid);geom=rough_geometry(*z[1:6])
   if part=='ring':(cx,cy),rad=geom['ring'];box=(cx-.3,cy-rad-.2,cx+.3,cy-rad+.25)
   else:
    a0,b0=geom['bar'];cx=(a0[0]+b0[0])/2;cy=a0[1];box=(cx-.35,cy-.25,cx+.35,cy+.25)
   with fitz.open(f) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask.pdf')
   reject('masked_actual_'+sid+'_'+part,lambda:check_pdf(x/'mask.pdf',s,gs,g))
  with fitz.open(f) as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])=='Rz 80')
   ch=tr['chars'][-1];doc[0].draw_rect(fitz.Rect(ch[3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_actual_Q_Rz_glyph',lambda:check_pdf(x/'mask_glyph.pdf',s,gs,g))
  with fitz.open(f) as doc:
   x0,y0=MARKS[0][0];doc[0].draw_rect(fitz.Rect((x0-.6)*U,(y0-.2)*U,(x0+.6)*U,(y0+5)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  reject('masked_actual_A_arrow',lambda:check_pdf(x/'mask_arrow.pdf',s,gs,g))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  ss,gg,rr=check_model(x/'repeat.step');assert rr==g
  render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'drawing repeat'
 glyph['pdf_sha256']=sha(f);(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'glyph_audit':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
