"""Actual XCAF identity, analytic contact, full sections and independent spec evidence."""
from pathlib import Path
import math,json,hashlib,tempfile,csv
from itertools import combinations
import fitz,cadquery as cq
from geometry import ROOT,R,read_occurrences,views,make_model,closed_loops,V
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,C
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
REQHASH='dad8310df5bd410d54839c768749c4e15efba0974757fe1e83c25422c5385787'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0323' and r.get('drawing_designation')=='СПУРВ.0323 СБ' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def check_model(path):
 check_authority(ROOT/'requirements.json')
 inv=read_inventory(Path(path));assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,5,5,5),'XCAF hierarchy/count'
 a,d=read_occurrences(path)
 P={'P1_BASE':(0,0,0,110,80,14),'P2_X':(10,25,8,90,28,6),'P3_Y':(45,5,14,20,70,6)}
 J={'P4_A':(55,39,3,20),'P5_B':(85,48,4,14)}
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(P)|set(J)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==5 and len({q['definition_label'] for q in leaves.values()})==5,'actual named addresses/definitions'
 nprobes=holes=0;vols={}
 def test(sh,p,w):
  nonlocal nprobes
  assert sh.isInside(V(*p),1e-7)==w,('material/void',p,w);nprobes+=1
 def cylrows(sh):
  out=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();p=c.Axis().Location();z=c.Axis().Direction();b=f.BoundingBox()
    out.append((c.Radius(),p.X(),p.Y(),abs(z.Z()),b.zmin,b.zmax,f.Area()))
  return out
 for n,sh in d.items():
  assert sh.isValid() and len(sh.Solids())==1,'one solid per occurrence'
  cy=cylrows(sh)
  if n in P:
   x,y,z,dx,dy,dz=P[n];bb=(x,x+dx,y,y+dy,z,z+dz)
   wall=8 if n=='P1_BASE' else dz
   expected=[(rx,ry,r) for nn,(rx,ry,r,g) in J.items() if z+wall<=g]
   vol=(110*80*8+20*42*6 if n=='P1_BASE' else dx*dy*dz)-sum(math.pi*r*r*wall for _,_,r in expected);assert len(cy)==len(expected)
   for rx,ry,r in expected:
    row=(r,rx,ry,1,z,z+wall,2*math.pi*r*wall);assert sum(all(near(i,j) for i,j in zip(c,row)) for c in cy)==1,('true hole',n,row);holes+=1
    for theta in range(0,360,45):
     th=math.radians(theta)
     for rr,w in ((r-.05,False),(r+.05,True)):test(sh,(rx+rr*math.cos(th),ry+rr*math.sin(th),z+wall/2),w)
   if n=='P1_BASE':
    for xx in (45.1,55,64.9):
     for yy,w in ((5.1,True),(24.9,True),(25.1,False),(38,False),(52.9,False),(53.1,True),(74.9,True),(75.1,False)):
      for zz in (8.1,13.9):test(sh,(xx,yy,zz),w)
   origin=(x,y,z)
  else:
   x,y,r,g=J[n];bb=(x-r,x+r,y-r,y+r,0,g);vol=math.pi*r*r*g;origin=(x,y,0)
   row=(r,x,y,1,0,g,2*math.pi*r*g)
   assert len(cy)==1 and all(near(i,j) for i,j in zip(cy[0],row)),('actual pin cylinder',n)
   for z in (.1,g/2,g-.1):
    for theta in range(0,360,45):
     a0=math.radians(theta)
     for rr,w in ((r-.05,True),(r+.05,False)):test(sh,(x+rr*math.cos(a0),y+rr*math.sin(a0),z),w)
  b0=sh.BoundingBox();assert all(near(x,y) for x,y in zip((b0.xmin,b0.xmax,b0.ymin,b0.ymax,b0.zmin,b0.zmax),bb)),('occurrence bounding address',n)
  assert near(vol,sh.Volume()),('analytic volume',n);vols[n]=vol
  mat=leaves[n]['world_matrix_mm'];assert all(near(mat[i][j],(int(i==j) if j<3 or i==3 else origin[i])) for i in range(4) for j in range(4)),('actual XCAF transform',n)
 expected={('P1_BASE','P2_X'):90*28-math.pi*25+2*20*6,('P1_BASE','P3_Y'):20*42,('P2_X','P3_Y'):20*28-math.pi*9,
 ('P1_BASE','P4_A'):2*math.pi*3*8,('P2_X','P4_A'):2*math.pi*3*6,('P3_Y','P4_A'):2*math.pi*3*6,
 ('P1_BASE','P5_B'):2*math.pi*4*8,('P2_X','P5_B'):2*math.pi*4*6}
 contacts=[];noncontact=[]
 for n,m in combinations(sorted(d),2):
  s,t=d[n],d[m];assert s.intersect(t).Volume()<1e-6,('solid overlap',n,m)
  ex=expected.get((n,m))
  if ex:
   area=sum(f.intersect(h).Area() for f in s.Faces() for h in t.Faces());assert near(area,ex,.002),('actual surface contact area',n,m,area,ex);contacts.append({'pair':[n,m],'actual_area_mm2':area,'expected':ex})
  else:
   assert s.distance(t)>.01,('unexpected contact',n,m,s.distance(t));noncontact.append([n,m])
 assert len(contacts)==8 and len(noncontact)==2 and holes==5
 v=views(a,d)
 assert set(v[2][2])==set(P)|{'P4_A'} and set(v[3][2])=={'P1_BASE','P2_X','P5_B'}
 assert set(v[2][1])==set(P) and set(v[3][1])=={'P1_BASE','P2_X'} and set(v[4][1])==set(P) and set(v[4][2])==set(P)|{'P4_A'}
 return a,d,{'actual_views':v,'XCAF_leaf_count':5,'XCAF_definition_count':5,'actual_occurrence_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'analytic_holes':holes,'material_void_probes':nprobes,'pair_count':10,'actual_nominal_contacts':contacts,'noncontacts':noncontact,'analytic_total_volume_mm3':sum(vols.values())}
def check_pdf(path,a,d,g):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0323 СБ',name='Узел с планками',scale='2:1',material='',revision='01',blank_organization=True)
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 paths=p.get_drawings(extended=True);lines={}
 def key(a,b):return tuple(round((i+j)/.2) for i,j in zip(a,b))
 for q in paths:
  for it in q.get('items',[]):
   if it[0]=='l' and q.get('type') in ('s','fs'):
    a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
    lines.setdefault(key(a0,b0),[]).append((a0,b0,(q.get('width') or 0)/U))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 v=g.get('actual_views') or views(a,d);count=0
 for data,fn in zip((v[0],v[1],v[2][0],v[3][0],v[4][0]),(F,T,A,B,C)):
  for l in data['sharp']+data['silhouette']:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual HLR',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==8,'wrong component hatch convention'
 def dark(box):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[i*U for i in box]),colorspace=fitz.csGRAY,alpha=False)
  return sum(v<100 for v in q.samples)
 for q in ((91,437,115,449),(105,425,125,432),(172,413,183,420),(530,297,544,309),(574,285,583,292),(432,425,453,432),(530,425,565,432),(462,413,478,420)):assert dark(q)>15,('material hatch missing',q)
 for q in ((186,415,188,448),(611,285,613,308),(493,415,496,448)):assert dark(q)==0,('pin body hatched',q)
 tr=p.get_texttrace()
 def label(t,x,y,tol=.5):
  rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['bbox'][3]/U-y)<4]
  assert len(rr)==1,('address label',t,x,y)
 for t,x,y in [('А–А',190,395),('Б–Б',600,255),('В–В',500,395),('110*',190,348),('80*',45.3,240),('20*',317.3,90),('1',49.5,65),('2',103,65),('3',229,48),('4',255,389),('5',717,250)]:label(t,x,y)
 for aa,bb in (((80,350),(300,350)),((48,160),(48,320)),((320,70),(320,110)),((65,251),(65,242)),((315,251),(315,242)),((259,148),(250,148)),((259,332),(250,332)),((199,148),(190,148)),((199,332),(190,332))):assert has(aa,bb,.3),('dim/address',aa,bb)
 rows=[('4','55','39','1–3','⌀6','20'),('5','85','48','1, 2','⌀8','14')];cols=(455,495,560,625,690,760,828)
 for i,row in enumerate(rows):
  for j,q in enumerate(row):assert tx((cols[j]+.1,81+9*i,cols[j+1]-.1,90+9*i))==q,('group cell',i,j,q)
 cols2=(455,498,558,618,678,828)
 for i,row in enumerate([('1','0','0','0','110×80×14'),('2','10','25','8','90×28×6'),('3','45','5','14','20×70×6')]):
  for j,q in enumerate(row):assert tx((cols2[j]+.1,140+9*i,cols2[j+1]-.1,149+9*i))==q,('plate reference cell',i,j,q)
 assert sum(''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0323 СБ' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_segments':count,'actual_hatch_clips':8,'unhatched_pin_material_crops':3,'group_cells':12,'plate_reference_cells':15,'actual_positions':5}
def check_spec(path):
 p=fitz.open(str(path))[0];r=verify_form2(p,'СПУРВ.0323','Узел с планками')
 def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
 assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
 assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)=='СПУРВ.0323 СБ' and txt(110,36,173,44)=='Сборочный чертёж','actual documentation row'
 for i,name in enumerate(('Основание','Планка X','Планка Y','Палец А','Палец Б'),1):
  y=60+8*(i-1)
  for x,X,v in ((32,40,str(i)),(40,110,'СПУРВ.0323.00'+str(i)),(110,173,name),(173,183,'1'),(183,205,'Не выпущ.')):
   assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
 assert txt(20,101,205,252)=='','unexpected specification row'
 return r
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i),n,'СПУРВ.0323.00'+str(i)] for i,n in enumerate(('P1_BASE','P2_X','P3_Y','P4_A','P5_B'),1)] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали','СПУРВ.0323.00'+str(i),n,'1'] for i,n in enumerate(('Основание','Планка X','Планка Y','Палец А','Палец Б'),1)]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 p=ROOT/'SPURV-0323.step';a,d,g=check_model(p);print('CAD',g['pair_count'],g['material_void_probes'],flush=True)
 f=ROOT/'SPURV-0323.pdf';s=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);sp=check_spec(s);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF',pdf,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['missing_pad','short_pad','missing_hole','misaligned_hole','hole_radius','pin_radius','pin_short','missing_plate','plate_shift','plate_gap','missing_pin','swap_ids','pin_shift','pin_lift']:
   make_model(x/'m.step',mut)
   try:check_model(x/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted CAD mutation',mut))
  for mut in ['missing_hatch','hatched_pins','wrong_section','wrong_gabarit','reverse_A','wrong_position','wrong_coordinate','wrong_plate_table']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views'])
   try:check_pdf(x/'m.pdf',a,d,g)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted PDF mutation',mut))
  for mut in ['wrong_quantity','fake_pin_standard','form2_wrong_count','form2_org_placeholder','wrong_document']:
   specification(x/'s.pdf',mut)
   try:check_spec(x/'s.pdf')
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted spec mutation',mut))
  for mut,fields in [('wrong_designation',{'designation':'BAD'}),('wrong_revision',{'revision':'02'}),('wrong_release',{'manufacturing_release_allowed':True})]:
   a0=json.loads((ROOT/'requirements.json').read_text());a0.update(fields);raw=x/'bad.json';raw.write_text(json.dumps(a0))
   try:check_authority(raw)
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)})
   else:raise AssertionError(('accepted wrong authority',mut))
  for mut,src,occ,col,wrong in [('csv_wrong_quantity','specification.csv',False,4,'2'),('csv_wrong_designation','specification.csv',False,2,'СПУРВ.0324.001'),('csv_wrong_occurrence','occurrences.csv',True,1,'P5_B')]:
   rr=list(csv.reader(open(ROOT/src,encoding='utf-8-sig'),delimiter=';'));rr[1][col]=wrong;tmp=x/'bad.csv'
   with open(tmp,'w',encoding='utf-8-sig',newline='') as f0:csv.writer(f0,delimiter=';').writerows(rr)
   try:check_csv(tmp,occ)
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)})
   else:raise AssertionError(('accepted wrong CSV',mut))
  render(p,x/'r.pdf',view_data=g['actual_views']);specification(x/'s.pdf');spec_csv(x/'s.csv');occurrences_csv(x/'o.csv')
  assert sha(x/'r.pdf')==sha(f) and sha(x/'s.pdf')==sha(s) and sha(x/'s.csv')==sha(ROOT/'specification.csv') and sha(x/'o.csv')==sha(ROOT/'occurrences.csv'),'exact replay'
 g.pop('actual_views');report={'cad':g,'pdf':pdf,'spec':sp,'negative_count':len(neg),'negatives':neg,'repeat_pdf_spec_csv_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'spec_sha256':sha(s),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('PASS',len(neg))
