"""Fixed educational actual pair verification, never production release."""
import hashlib,math,json,tempfile,subprocess,sys,re,csv
from pathlib import Path
import fitz,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,S,RA,NAMES,V,read_occurrences,make_model,views,radial
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,MARKS,RADS,POS,NOTES,segments
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='de8adfa01c2b9ae636cc2d4fa18a089ff5feeacef03f2e7bf7850825b5de868e'
SOURCEHASH='0d8e4d5d55a7158ac4a1ebb2be0093c5ba7dfdfa90bd078851e7b4c8808b5639'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact authority'
 assert r['designation']=='СПУРВ.0357' and r['drawing_designation']=='СПУРВ.0357 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and all(r[k]==o[k] for k in ('parts','shell','rail','assembly','section_loci','separate_specification','unverified_requirements'))
 assert all(v is None for v in r['unverified_requirements'].values()) and r['rail']['attachment_method'] is None
def check_model(path):
 auth(ROOT/'requirements.json');inv=read_inventory(Path(path));a,d=read_occurrences(path)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,2,2),'XCAF count'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==2 and len({q['definition_label'] for q in leaves.values()})==2,'XCAF identities'
 assert all(near(q['world_matrix_mm'][i][j],int(i==j)) for q in leaves.values() for i in range(4) for j in range(4)),'pose'
 shell,rail=[d[k] for k in NAMES]
 for sh,v in [(shell,28010.912738094336),(rail,4139.222854029752)]:
  assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v),'analytic volume'
 for sh,x,X in [(shell,0,150),(rail,20,130)]:
  b=sh.BoundingBox();assert near(b.xmin,x) and near(b.xmax,X),'axial nominal placement'
 arcs=[q for key in ('main_curve','left_outward_curve_traversed_reverse_from_main_start','right_outward_curve') for q in S[key] if q['type']=='circle_arc']
 def cylinders(sh):
  out=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=BRepAdaptor_Surface(f.wrapped).Cylinder();loc=c.Location();axis=c.Axis().Direction()
    assert abs(abs(axis.X())-1)<1e-8 and abs(axis.Y())<1e-8 and abs(axis.Z())<1e-8,'cylinder axes'
    out.append((c.Radius(),loc.Y(),loc.Z(),f.Area()))
  return out
 cyl=cylinders(shell);assert len(cyl)==10
 for q in arcs:
  for radius in q['physical_radius_pair']:
   cc=q['center_yz'];sw=abs(q['tangent_end_deg']-q['tangent_begin_deg']);rr=[v for v in cyl if near(v[0],radius) and near(v[1],cc[0]) and near(v[2],cc[1])]
   assert len(rr)==1 and near(rr[0][3],radius*math.radians(sw)*150,.001),'actual distinct circle radius/centre/sweep'
 rc=cylinders(rail);assert len(rc)==2
 for r in (75,79):
  rr=[v for v in rc if near(v[0],r) and near(v[1],RA['center_yz'][0]) and near(v[2],RA['center_yz'][1])]
  assert len(rr)==1 and near(rr[0][3],r*math.radians(7)*110,.001),'rail cylinder area/radius/centre'
 tests=[]
 def test(sh,n,x,yz,inside):
  assert sh.isInside(V(x,*yz),1e-7)==inside,('actual material/void',n,x,yz,inside);tests.append([n,x,yz,inside])
 for q in arcs:
  t0,t1=q['tangent_begin_deg'],q['tangent_end_deg'];C=q['center_yz'];r=q['mid_radius']
  for f in (.1,.5,.9):
   t=t0+(t1-t0)*f+(90 if t1<t0 else -90)
   for x in (10,75,140):
    for off in (-1.05,-.95,0,.95,1.05):test(shell,q['id'],x,radial(C,r+off,t),abs(off)<1)
 for key in ('left_outward_curve_traversed_reverse_from_main_start','right_outward_curve'):
  for q in S[key]:
   if q['type']!='line':continue
   p0,p1=q['start_yz'],q['end_yz'];dy,dz=[b-a for a,b in zip(p0,p1)];L=math.hypot(dy,dz)
   assert near(L,q['mid_length'])
   for f in (.2,.5,.8):
    for off in (-1.05,-.95,.95,1.05):
     yz=(p0[0]+f*dy-off*dz/L,p0[1]+f*dz+off*dy/L)
     test(shell,q['id'],75,yz,abs(off)<1)
 # independent rail angular and axial addresses including equal-volume mutations
 for x in (19.9,20.1,75,129.9,130.1):
  for t in (70.9,71.1,74.5,77.9,78.1):
   for r in (74.9,75.1,78.9,79.1):test(rail,'rail',x,radial(RA['center_yz'],r,t),20<x<130 and 71<t<78 and 75<r<79)
 assert shell.intersect(rail).Volume()<1e-7,'positive overlap'
 area=sum(f.intersect(h).Area() for f in shell.Faces() for h in rail.Faces());assert near(area,1061.6837839881507,.001),'exact curved contact'
 v=views(a,d)
 assert len(v[2])==1 and set(v[3])==set(NAMES)
 return a,d,{'actual_views':v,'XCAF_leaf_count':2,'XCAF_definition_count':2,'actual_occurrence_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'actual_shell_cylinders':cyl,'actual_rail_cylinders':rc,'material_void_probes':len(tests),'actual_nominal_contact_mm2':area,'positive_volume_intersection_mm3':0,'actual_volume_mm3':shell.Volume()+rail.Volume(),'no_joining_claim':True}
def check_pdf(path,a,d,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1
  verify_form1(p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
  from terminal_role_check import check_terminal
  terminal_proof=check_terminal(p,'0357')
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  # Same endpoint tolerance and actual physical widths, spatially indexed for dense exact arcs.
  from collections import defaultdict
  buckets=defaultdict(list)
  for a1,b1,w1 in lines:
   for c1,c2 in ((a1,b1),(b1,a1)):buckets[(round(c1[0]*10),round(c1[1]*10))].append((c1,c2,w1))
  def has(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10)
   return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in buckets.get((x+i,y+j),()))

  def raster(x,y,r=.1):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
  v=g['actual_views'];count=0
  for data,fn,keys in [(v[0],F,('sharp','silhouette')),(v[1],T,('sharp','silhouette'))]+[(q,fn,('section',)) for data,fn in [(v[2],A),(v[3],B)] for q in data.values()]:
   for aa,bb in segments(data,keys):
    aa,bb=fn(aa),fn(bb);assert has(aa,bb,.6),('actual CAD contour',aa,bb);count+=1
    if physical:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'masked CAD contour'
  assert len([q for q in paths if q.get('type')=='clip'])==3,'actual 3 section material loops'
  tr=p.get_texttrace()
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y)
  for t,x,y in [('А–А',225,244),('Б–Б',615,244),('(5:1)',225,254),('(5:1)',615,254),('В',592,69),('150*',230,228.4),('20',100,214.4),('110*',230,214.4)]:label(t,x,y)
  for anchor,elbow,end,n in POS:
   label(str(n),(elbow[0]+end[0])/2,elbow[1]-1.5);assert has(anchor,elbow,.3) and has(elbow,end,.3) and raster(*anchor)
  for anchor,elbow,end,t in RADS:
   label(t,(elbow[0]+end[0])/2,elbow[1]-1.5);assert has(anchor,elbow,.3) and has(elbow,end,.3)
  def tri(t,d,L,w):
   aa,bb=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa-w*d[1],bb+w*d[0]),(aa+w*d[1],bb-w*d[0]))
   assert any(g.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in g['items'] if it[0]=='l' for z in it[1:]) for v in expected) for g in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  for tip,d0,t0,lab,section in MARKS:tri(tip,d0,5.2,5.2*math.tan(math.radians(9)))
  for anchor,elbow,end,t in RADS:
   dx,dy=anchor[0]-elbow[0],anchor[1]-elbow[1];m=math.hypot(dx,dy);tri(anchor,(dx/m,dy/m),2.7,.55)
  for a1,b1,y in [(80,380,230),(80,120,216),(120,340,216)]:assert has((a1,y),(b1,y),.3);tri((a1,y),(-1,0),2.7,.55);tri((b1,y),(1,0),2.7,.55)
  # Thickness true 2mm between straight normal faces, scale5; arrowheads external.
  x0=A((-4.289899283371657,-9))[0];x1=A((-2.289899283371657,-9))[0];assert near(x1-x0,10)
  label('2*',(x0+x1)/2,396);tri((x0,398),(1,0),2.7,.55);tri((x1,398),(-1,0),2.7,.55)
  # Physical lengths of the three distinct straight source returns; scale 5:1.
  l0,l1=A((-4.289899283371657,-4.698463103929542)),A((-4.289899283371657,-12.69846310392954))
  r0,r1=A((52.76008625266545,-9.803695741335684)),A((52.76008625266545,-21.803695741335684))
  h0,h1=A((42.76008625266545,-25.803695741335684)),A((48.76008625266545,-25.803695741335684))
  for x,p0,p1,t,L in [(53,l0,l1,'8*',8),(406,r0,r1,'12*',12)]:
   assert near((p1[1]-p0[1])/5,L) and has((x,p0[1]),(x,p1[1]),.3)
   tri((x,p0[1]),(0,-1),2.7,.55);tri((x,p1[1]),(0,1),2.7,.55)
   found=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(p0[1]+p1[1])/2)<.6]
   assert len(found)==1,('vertical source length',t)
  assert near((h1[0]-h0[0])/5,6) and has((h0[0],477),(h1[0],477),.3)
  tri((h0[0],477),(-1,0),2.7,.55);tri((h1[0],477),(1,0),2.7,.55);label('6*',(h0[0]+h1[0])/2,475.4)
  assert 'R51 — 25°; R81 — 20°; R6 — 70°; R7 — 65°; R4 — 90°.' in p.get_text()
  for i,s in enumerate(NOTES):
   assert len([q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==s and abs(q['chars'][0][2][0]/U-652)<.02 and abs(q['chars'][0][2][1]/U-(457+8*i))<.02])==1,'technical note'
  assert sum(''.join(chr(c[0]) for c in q['chars'])==R['drawing_designation'] and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
  # Different hatching signs inspected in local actual material and corresponding void.
  for pt in [A(radial(S['main_curve'][0]['center_yz'],50,100)),B(radial(RA['center_yz'],77,74.5))]:
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.6,pt[1]-1.6,pt[0]+1.6,pt[1]+1.6)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples);assert 20<black<len(q.samples)*.5,'actual hatch material'
  assert not raster(*A(radial(RA['center_yz'],77,74.5)),.55),'rail false in x10 section'
  return {'terminal_role_proof':terminal_proof,'actual_CAD_contour_segments':count,'actual_raster_witnesses':count,'actual_component_hatch_clips':3,'actual_directed_arrows':25,'actual_straight_return_reference_dimensions':3,'actual_radius_addresses':6,'actual_position_addresses':2,'actual_shell_only_section_and_rail_contact_section':True,'scale_main_2_to_1_sections_5_to_1':True}
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,'СПУРВ.0357',R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)=='СПУРВ.0357 СБ' and txt(110,36,173,44)=='Сборочный чертёж'
  for i,row in enumerate(R['parts']):
   y=60+8*i
   for x,X,v in ((20,26,''),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Не выпущ.')):assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,84,205,252)=='','unexpected specification row'
  return r
def spec_physical(path,authority):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(authority,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(authority) as old,fitz.open(path) as act,fitz.open(x/'text.pdf') as glyph:
   p=act[0];g=glyph[0];tr=old[0].get_texttrace();now=p.get_texttrace()
   assert [''.join(chr(c[0]) for c in t['chars']) for t in now]==[''.join(chr(c[0]) for c in t['chars']) for t in tr],'spec glyph source text changed'
   count=0
   for t in tr:
    label=''.join(chr(c[0]) for c in t['chars']);x0,y0,x1,y1=[v/U for v in t['bbox']]
    if 60<y0<y1<84 and label.strip() and x0>=20 and x1<=205:
     box=fitz.Rect(t['bbox']);k,A=raster_layer(g,box,600);l,B=raster_layer(p,box,600);assert k==l
     ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),('spec physical row glyph hidden',label)
     count+=1
   assert count==10,('spec row glyph count',count)
   return count
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i+1),n,row['designation']] for i,row in enumerate(R['parts']) for n in [row['occurrence_id']]] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i+1),'Детали',row['designation'],row['name'],'1'] for i,row in enumerate(R['parts'])]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 p=ROOT/'SPURV-0357.step';a,d,g=check_model(p);print('CAD PASS',g['material_void_probes'],flush=True)
 f=ROOT/'SPURV-0357.pdf';sp=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);spec=check_spec(sp);spec['actual_row_glyph_masks']=spec_physical(sp,sp);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF PASS',pdf,flush=True)
 glyph=review(f);sg=review(sp);assert not glyph['findings'],glyph['findings'];assert not sg['findings'],sg['findings']
 if '--light' in sys.argv:sys.exit(0)
 neg=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['thin','rail_shift','rail_angle','rail_gap','rail_penetration','missing_rail','duplicate_rail','swapped_ids']:
   make_model(x/'m.step',mut);reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['old_terminal_tick','wrong_outside_tick','short_terminal_tick','short_sight_shaft','missing_rail_hatch','wrong_label','reverse_A','wrong_length','wrong_position','wrong_radius','wrong_return']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views']);reject(mut,lambda:check_pdf(x/'m.pdf',a,d,g))
  for mut in ['wrong_document','wrong_quantity','fake_release','fake_weld_part','form2_wrong_count']:
   specification(x/'m.pdf',mut);reject(mut,lambda:check_spec(x/'m.pdf'))
  for field,val in [('designation','СПУРВ.0358'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[field]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+field,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   x0,y0=MARKS[0][0];doc[0].draw_rect(fitz.Rect((x0-.5)*U,(y0-.6)*U,(x0+5)*U,(y0+.6)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask.pdf')
  reject('masked_actual_A_arrow',lambda:check_pdf(x/'mask.pdf',a,d,g))
  with fitz.open(sp) as doc:
   doc[0].draw_rect(fitz.Rect(174*U,61*U,182*U,67.9*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_spec.pdf')
  reject('masked_actual_spec_quantity',lambda:spec_physical(x/'mask_spec.pdf',sp))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  _,_,gg=check_model(x/'repeat.step');assert gg['actual_occurrence_addresses']==g['actual_occurrence_addresses']
  render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'drawing repeat'
  specification(x/'repeat_spec.pdf');assert sha(x/'repeat_spec.pdf')==sha(sp)
  spec_csv(x/'repeat.csv');assert sha(x/'repeat.csv')==sha(ROOT/'specification.csv')
  occurrences_csv(x/'repeat_occ.csv');assert sha(x/'repeat_occ.csv')==sha(ROOT/'occurrences.csv')
 glyph['pdf_sha256']=sha(f);sg['pdf_sha256']=sha(sp)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');(ROOT/'spec-glyph-audit.json').write_text(json.dumps(sg,ensure_ascii=False,indent=2)+'\n')
 g.pop('actual_views');report={'geometry':g,'pdf':pdf,'spec':spec,'glyph_audit':glyph,'spec_glyph_audit':sg,'negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'exact_XCAF_addresses_and_transforms':True,'exact_spec_csv_occurrence_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
