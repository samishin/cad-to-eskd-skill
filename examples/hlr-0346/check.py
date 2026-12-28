"""Actual civil educational geometry, address-bound diagnostic map and exact specification."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,copy
from itertools import combinations
import fitz,cadquery as cq
from geometry import ROOT,R,read_occurrences,views,make_model,V
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,M,MARKS,POS,W1,W2,WCOLS,WROWS,PCOLS,PROWS,NOTES
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
import numpy as np,re
REQHASH='8e5c4639133314bded3c8bb760bef7015ecf4739bd8d45e764978a7768e65c7e'
SOURCEHASH='cd518642e2637c724e25dca449151c437d70367999b4866efc1c1c1c7645d5d8'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def require_clean(q):assert not q['findings'],q
def check_authority(path):
 r=json.loads(Path(path).read_text());assert sha(path)==REQHASH,'authority exact'
 assert sha(ROOT/'source-requirements.json')==SOURCEHASH and r['source_plan_provenance']['sha256']==SOURCEHASH
 assert r['revision']=='01' and r['manufacturing_release_allowed'] is False and r['profile']=='civil_stand_angle_channel_two_addressed_interrupted_location_groups_explicit_nonweld_contact'
 orig=json.loads((ROOT/'source-requirements.json').read_text())
 for k in ('parts','nominal_solids_axis_aligned_box_union','expected_analytic_observations','author_training_weld_location_schedule','assembly_nominals_mm'):assert orig[k]==r[k],'source geometry/schedule changed'
 a=r['author_training_weld_location_schedule'];assert not a['normative_weld_callout_release_allowed'] and all(a[k] is None for k in ('weld_type','weld_construction_standard','leg_or_throat_size','method','material_basis','strength_and_inspection_requirements'))
 assert a['explicit_nonweld_contact']=='C23'
def check_model(path):
 check_authority(ROOT/'requirements.json')
 inv=read_inventory(Path(path));assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,3,3,3),'XCAF hierarchy/count'
 a,d=read_occurrences(path)
 names=['P1_BASE','P2_ANGLE','P3_CHANNEL'];vols=[100800,18500,10560];boxes=[(0,140,0,90,0,8),(20,120,15,31,8,34),(60,88,31,75,8,28)];origins=[(0,0,0),(20,15,8),(60,31,8)]
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(names)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==3 and len({q['definition_label'] for q in leaves.values()})==3,'XCAF addresses/definitions'
 probes=[]
 def test(n,xyz,v):assert d[n].isInside(V(*xyz),1e-7)==v,('actual material/void',n,xyz,v);probes.append([n,xyz,v])
 for n,vol,bb,origin in zip(names,vols,boxes,origins):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1
  assert near(sh.Volume(),vol),('analytic volume',n,sh.Volume(),vol)
  b0=sh.BoundingBox();assert all(near(x,y) for x,y in zip((b0.xmin,b0.xmax,b0.ymin,b0.ymax,b0.zmin,b0.zmax),bb)),('occurrence address',n)
  mat=leaves[n]['world_matrix_mm'];assert all(near(mat[i][j],(int(i==j) if j<3 or i==3 else origin[i])) for i in range(4) for j in range(4)),('actual XCAF transform',n)
 for x in (20.1,70,119.9):
  for y in (15.1,25.9,26.1,30.9):
   for z in (8.1,12.9,13.1,33.9):
    test('P2_ANGLE',(x,y,z),z<13 or y>26)
 for y in (31.1,53,74.9):
  for x in (60.1,63.9,64.1,74,83.9,84.1,87.9):
   for z in (8.1,11.9,12.1,27.9):
    test('P3_CHANNEL',(x,y,z),z<12 or x<64 or x>84)
 expected={('P1_BASE','P2_ANGLE'):1600,('P1_BASE','P3_CHANNEL'):1232,('P2_ANGLE','P3_CHANNEL'):240};contacts=[]
 for n,m in combinations(names,2):
  s,t=d[n],d[m];assert s.intersect(t).Volume()<1e-6,'solid overlap'
  area=sum(f.intersect(h).Area() for f in s.Faces() for h in t.Faces());assert near(area,expected[n,m],.002),('actual surface contact area',n,m,area)
  contacts.append({'pair':[n,m],'actual_area_mm2':area,'weld_bead':False})
 # Independent directional contact witnesses; no tolerance inference.
 for x in (25,70,115):
  for y in (15.1,23,30.9):
   test('P1_BASE',(x,y,7.99),True);test('P2_ANGLE',(x,y,8.01),True)
 for x in (60.1,74,87.9):
  for y in (31.1,53,74.9):
   test('P1_BASE',(x,y,7.99),True);test('P3_CHANNEL',(x,y,8.01),True)
 for x in (60.1,63.9,64.1,74,83.9,84.1,87.9):
  for z in (8.1,11.9,12.1,27.9):
   test('P2_ANGLE',(x,30.99,z),True);test('P3_CHANNEL',(x,31.01,z),z<12 or x<64 or x>84)
 # W1/W2 independent edge geometry sample: one side body, opposite side empty at just above z8; base beneath.
 for group in R['author_training_weld_location_schedule']['groups']:
  for lo,hi in group['segments']:
   for q in (lo+.1,(lo+hi)/2,hi-.1):
    if group['id']=='W1':
     test('P2_ANGLE',(q,15.01,8.01),True);test('P2_ANGLE',(q,14.99,8.01),False);test('P1_BASE',(q,15,7.99),True)
    else:
     test('P3_CHANNEL',(87.99,q,8.01),True);test('P3_CHANNEL',(88.01,q,8.01),False);test('P1_BASE',(88,q,7.99),True)
 v=views(a,d)
 assert set(v[2][1])=={'P1_BASE','P2_ANGLE'} and set(v[3][1])=={'P1_BASE','P3_CHANNEL'}
 return a,d,{'actual_views':v,'XCAF_leaf_count':3,'XCAF_definition_count':3,'actual_occurrence_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'material_void_probes':len(probes),'pair_count':3,'actual_nominal_contacts':contacts,'analytic_total_volume_mm3':sum(vols),'no_weld_bead_modeled':True}
def check_pdf(path,a,d,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0346 СБ',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
  def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  def has(a,b,w):
   return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.025 for v in lines)
  def raster(x,y,r=.1):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
  v=g.get('actual_views') or views(a,d);count=0;rc=0
  for data,fn in zip((v[0],v[1],v[2][0],v[3][0]),(F,T,A,B)):
   seen=set()
   for l in data['sharp']+data['silhouette']:
    for aa,bb in zip(l,l[1:]):
     aa,bb=fn(aa),fn(bb);k=tuple(sorted((tuple(round(x,5) for x in aa),tuple(round(x,5) for x in bb))))
     if math.dist(aa,bb)<1e-8 or k in seen:continue
     seen.add(k);assert has(aa,bb,.6),('actual HLR',aa,bb);count+=1
     if physical:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'masked CAD contour';rc+=1
  assert len([q for q in paths if q.get('type')=='clip'])==4,'component hatch clips'
  tr=p.get_texttrace()
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y)
  for t,x,y in [('А–А',530,60),('Б–Б',580,175),('140*',220,363.4),('1',43.5,108.5),('2',125,43.5),('3',644.5,183.5),('W1',115,521.5),('W2',243,461.5),('C23 без сварки',251.5,484.5)]:label(t,x,y)
  assert has((80,365),(360,365),.3) and has((45,160),(45,340),.3) and has((390,67),(390,135),.3)
  for anchor,elbow,end,n in POS:
   assert has(anchor,elbow,.3) and has(elbow,end,.3) and (not physical or raster(*anchor)),('position locator',n)
  # Verify section arrows and directions via filled triangle vertex geometry and raster ink.
  def tri(t,d,L,w):
   aa,bb=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa-w*d[1],bb+w*d[0]),(aa+w*d[1],bb-w*d[0]))
   assert any(g.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in g['items'] if it[0]=='l' for z in it[1:]) for v in expected) for g in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  for tip,d0,t0,lab in MARKS:tri(tip,d0,5.2,5.2*math.tan(math.radians(9)))
  for tip,d0 in [((80,365),(-1,0)),((360,365),(1,0)),((45,160),(0,-1)),((45,340),(0,1)),((390,67),(0,-1)),((390,135),(0,1))]:tri(tip,d0,2.7,.55)
  # Diagnostic map: exact scheduled positions, gaps, no false C23 thick weld segment.
  for aa,bb in W1+W2:
   aa,bb=M(aa),M(bb);assert has(aa,bb,.6),('actual source scheduled segment',aa,bb)
   if physical:
    for j in (1,2,3,4,5,6,7,8,9):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'masked schedule segment'
  for pt in [(47.5,15),(77.5,15),(88,51)]:
   if physical:assert not raster(*M(pt),.12),'incorrect ink bridging open schedule gap'
  assert not has(M((60,31)),M((88,31)),.6),'C23 explicitly no weld'
  for cols,y,rows in ((WCOLS,320,WROWS),(PCOLS,365,PROWS)):
   for i,row in enumerate(rows):
    for j,val in enumerate(row):assert tx((cols[j]+.1,y+9*i+.1,cols[j+1]-.1,y+9*(i+1)-.1))==val,('actual table cell',i,j,val)
  for i,s in enumerate(NOTES):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==s and abs(q['chars'][0][2][0]/U-652)<.02 and abs(q['chars'][0][2][1]/U-(445+8*i))<.02]
   assert len(rr)==1,('technical requirement',i,s)
  alltext=p.get_text();assert 'ГОСТ 5264' not in alltext and 'катет 6' not in alltext and 'Учебная карта участков' in alltext
  assert sum(''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0346 СБ' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
  # Aux physical grid and actual section interior/void witness, source-selected not complete hatch scan.
  aux=0;hatch_probes=0
  if physical:
   for aa,bb in [((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))]+[((x,y0),(x,y1)) for y0,y1 in ((302,422),(444,589)) for x in (8,13,20)]:
    for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'masked auxiliary';aux+=1
   for x,y in [A((10,4)),A((28,25)),B((20,4)),B((62,20))]:
    q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-1.6,y-1.6,x+1.6,y+1.6)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples)
    assert 20<black<len(q.samples)*.5,('physical hatch material',x,y,black);hatch_probes+=1
   for x,y in [A((23,20)),B((74,20))]:assert not raster(x,y,.5),'hatched actual void';hatch_probes+=1
  return {'actual_HLR_segments':count,'actual_contour_raster_samples':rc,'actual_component_hatch_clips':4,'actual_directed_arrows':10,'position_leader_dots':3,'schedule_segments':5,'schedule_gap_witnesses':3,'schedule_raster_samples':45,'table_cells':35,'aux_grid_raster_witnesses':aux,'actual_material_void_hatch_crop_witnesses':hatch_probes,'normative_weld_callout':False}
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,'СПУРВ.0346',R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)=='СПУРВ.0346 СБ' and txt(110,36,173,44)=='Сборочный чертёж'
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
   assert count==15,('spec row glyph count',count)
   return count
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i+1),n,row['designation']] for i,row in enumerate(R['parts']) for n in row['occurrences']] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i+1),'Детали',row['designation'],row['name'],'1'] for i,row in enumerate(R['parts'])]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 import sys
 p=ROOT/'SPURV-0346.step';a,d,g=check_model(p);print('CAD PASS',g['pair_count'],g['material_void_probes'],flush=True)
 f=ROOT/'SPURV-0346.pdf';s=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);sp=check_spec(s);sp['actual_row_glyph_masks']=spec_physical(s,s);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF PASS',pdf,flush=True)
 if '--light' in sys.argv:sys.exit(0)
 neg=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['angle_mirror','channel_closed','missing_wall','thinner_angle','channel_shift','channel_overlap','channel_x_shift','angle_lift','missing_channel','swapped_ids']:
   make_model(x/'m.step',mut);reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['missing_hatch','wrong_section','reverse_A','wrong_gabarit','wrong_position','continuous_W1','missing_W2','shift_W1','false_C23_weld','swap_map_labels','swap_schedule','wrong_pitch','wrong_coord','invent_type','false_weld_note']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views']);reject(mut,lambda:check_pdf(x/'m.pdf',a,d,g))
  for mut in ['wrong_document','wrong_quantity','fake_release','fake_weld_part','form2_wrong_count']:
   specification(x/'m.pdf',mut);reject(mut,lambda:check_spec(x/'m.pdf'))
  # Physical white mask despite retained vector.
  with fitz.open(f) as doc:
   x0,y0=M((30,15));doc[0].draw_rect(fitz.Rect((x0-.6)*U,(y0-.6)*U,(x0+.6)*U,(y0+.6)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask.pdf')
  reject('masked_W1_actual',lambda:check_pdf(x/'mask.pdf',a,d,g))
  with fitz.open(s) as doc:
   doc[0].draw_rect(fitz.Rect(174*U,61*U,182*U,67.9*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_spec.pdf')
  # all-glyph mask test uses source-separated actual text layer
  reject('masked_spec_actual',lambda:spec_physical(x/'mask_spec.pdf',s))
  import subprocess
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized assembly STEP exact replay'
  _,_,gg=check_model(x/'repeat.step');assert gg['actual_occurrence_addresses']==g['actual_occurrence_addresses'],'fresh XCAF transform/definitions'
  render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'drawing exact fresh STEP replay'
  specification(x/'repeat_spec.pdf');assert sha(x/'repeat_spec.pdf')==sha(s),'spec exact replay'
  spec_csv(x/'repeat.csv');assert sha(x/'repeat.csv')==sha(ROOT/'specification.csv')
  occurrences_csv(x/'repeat_occ.csv');assert sha(x/'repeat_occ.csv')==sha(ROOT/'occurrences.csv')
 glyph=review(f);sg=review(s);require_clean(glyph);require_clean(sg)
 glyph['pdf_sha256']=sha(f);sg['pdf_sha256']=sha(s)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');(ROOT/'spec-glyph-audit.json').write_text(json.dumps(sg,ensure_ascii=False,indent=2)+'\n')
 g.pop('actual_views')
 report={'geometry':g,'pdf':pdf,'spec':sp,'glyph_audit':glyph,'spec_glyph_audit':sg,'negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'exact_XCAF_addresses_and_transforms':True,'exact_spec_csv_occurrence_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
