"""Independent XCAF identity, analytic pairwise contact, actual section convention, PDF/specification."""
import math,json,hashlib,tempfile,csv
from pathlib import Path
from itertools import combinations
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,R,read_occurrences,views,make_model,closed_loops,V
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
REQHASH='a3b05f7694be6f26a38ec4592feb14f40c34795a3f69bfd44566123c5dc444d6'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 inv=read_inventory(Path(path));assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,5,8,8),'XCAF hierarchy/count'
 a,d=read_occurrences(path)
 P={'P1_BASE':(0,0,0,160,70,4),'P2_MIDDLE':(10,10,4,140,50,3),'P3_TOP':(70,17,7,60,36,2)}
 J={'P4_A1':(35,20,3,7,4.5,2,4.5,2),'P4_A2':(35,50,3,7,4.5,2,4.5,2),'P5_B1':(95,30,4,9,6,2.5,5.5,3),'P5_B2':(95,44,4,9,6,2.5,5.5,3),'P5_B3':(112,37,4,9,6,2.5,5.5,3)}
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(P)|set(J)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==8,'actual named addresses'
 definitions={};nprobes=0;holes=0;vols={}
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
  definitions.setdefault(leaves[n]['definition_label'],[]).append(n[:2])
  cy=cylrows(sh)
  if n in P:
   x,y,z,dx,dy,dz=P[n];bb=(x,x+dx,y,y+dy,z,z+dz);expected=[(rx,ry,r) for nn,(rx,ry,r,g,*_) in J.items() if z+dz<=g]
   vol=dx*dy*dz-sum(math.pi*r*r*dz for _,_,r in expected);assert len(cy)==len(expected)
   for rx,ry,r in expected:
    row=(r,rx,ry,1,z,z+dz,2*math.pi*r*dz);assert sum(all(near(i,j) for i,j in zip(c,row)) for c in cy)==1,('true hole',n,row);holes+=1
    for theta in range(0,360,45):
     th=math.radians(theta)
     for rr,w in ((r-.05,False),(r+.05,True)):test(sh,(rx+rr*math.cos(th),ry+rr*math.sin(th),z+dz/2),w)
   origin=(x,y,z)
  else:
   x,y,r,g,rb,hb,rt,ht=J[n];M=max(rb,rt);bb=(x-M,x+M,y-M,y+M,-hb,g+ht);vol=math.pi*(r*r*g+rb*rb*hb+rt*rt*ht);origin=(x,y,0)
   rows=[(rad,x,y,1,z1,z2,2*math.pi*rad*(z2-z1)) for rad,z1,z2 in ((rb,-hb,0),(r,0,g),(rt,g,g+ht))]
   assert len(cy)==3 and all(sum(all(near(i,j) for i,j in zip(c,row)) for c in cy)==1 for row in rows),('actual head/shank dimensions',n)
   for rad,z1,z2,*_ in ((rb,-hb,0),(r,0,g),(rt,g,g+ht)):
    for theta in range(0,360,90):
     a0=math.radians(theta)
     for rr,w in ((rad-.05,True),(rad+.05,False)):test(sh,(x+rr*math.cos(a0),y+rr*math.sin(a0),(z1+z2)/2),w)
  b0=sh.BoundingBox();assert all(near(x,y) for x,y in zip((b0.xmin,b0.xmax,b0.ymin,b0.ymax,b0.zmin,b0.zmax),bb)),('occurrence bounding address',n)
  assert near(vol,sh.Volume()),('analytic volume',n);vols[n]=vol
  mat=leaves[n]['world_matrix_mm'];assert all(near(mat[i][j],(int(i==j) if j<3 or i==3 else origin[i])) for i in range(4) for j in range(4)),('actual XCAF transform',n)
 assert sorted(definitions.values())==[['P1'],['P2'],['P3'],['P4','P4'],['P5','P5','P5']],'definition sharing'
 contacts=[];noncontact=[]
 for n,m in combinations(d,2):
  s,t=d[n],d[m];assert s.intersect(t).Volume()<1e-6,('solid overlap',n,m)
  ex=0
  if n in P and m in P:
   if (n,m)==('P1_BASE','P2_MIDDLE'):ex=140*50-math.pi*(2*9+3*16)
   elif (n,m)==('P2_MIDDLE','P3_TOP'):ex=60*36-math.pi*3*16
  elif n in P and m in J:
   x,y,r,g,rb,hb,rt,ht=J[m];_,_,z,_,_,dz=P[n]
   if z+dz<=g and not (n=='P3_TOP' and m.startswith('P4')):
    ex=2*math.pi*r*dz
    if near(z,0):ex+=math.pi*(rb*rb-r*r)
    if near(z+dz,g):ex+=math.pi*(rt*rt-r*r)
  if ex:
   area=sum(f.intersect(h).Area() for f in s.Faces() for h in t.Faces());assert near(area,ex,.002),('actual surface contact area',n,m,area,ex);contacts.append({'pair':[n,m],'actual_area_mm2':area,'expected':ex})
  else:
   assert s.distance(t)>.01,('unexpected contact',n,m,s.distance(t));noncontact.append([n,m])
 assert len(contacts)==15 and len(noncontact)==13 and holes==13
 # Actual section raw geometry: two/three package passes, no rivet hatch convention.
 v=views(a,d)
 assert set(v[2][2])==set(P)|{'P4_A1'} and set(v[3][2])==set(P)|{'P5_B1','P5_B2'}
 assert set(v[2][1])==set(v[3][1])==set(P)
 return a,d,{'actual_views':v,'XCAF_leaf_count':8,'XCAF_definition_count':5,'actual_occurrence_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'analytic_holes':holes,'material_void_probes':nprobes,'pair_count':28,'actual_nominal_contacts':contacts,'noncontacts':noncontact,'analytic_total_volume_mm3':sum(vols.values())}
def check_pdf(path,a,d,g):
 doc=fitz.open(str(path));p=doc[0];assert len(doc)==1
 verify_form1(p,page_format='А1',designation='СПУРВ.0280 СБ',name='Узел установочный',scale='2:1',material='',revision='01',blank_organization=True)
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
 v=g.get('actual_views') or views(a,d);count=0;omitted=0
 for data,fn in zip((v[0],v[1],v[2][0],v[3][0]),(F,T,A,B)):
  for l in data['sharp']+data['silhouette']:
   hide=fn==T and all(math.dist(x,(112,37))<5.501 for x in l)
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    if hide:assert not has(fn(aa),fn(bb),.6),'third repeated head not conventionally omitted';omitted+=1
    else:assert has(fn(aa),fn(bb),.6),('actual HLR',fn(aa),fn(bb));count+=1
 assert omitted>30
 # Two true sections with separate plate hatching only. Physical crop probes for voids and material.
 assert len([q for q in paths if q.get('type')=='clip'])==6,'wrong component hatch convention'
 def dark(box):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[i*U for i in box]),colorspace=fitz.csGRAY,alpha=False)
  return sum(v<100 for v in q.samples)
 for q in ((91,403,115,409),(105,397,125,401),(225,393,245,395),(525,303,538,309),(542,297,550,301),(558,293,562,295)):assert dark(q)>15,('material hatch missing',q)
 # No hatch inside longitudinal rivet body, avoid central axis line.
 for q in ((146,398,148,408),(575,295,577,308),(603,295,605,308)):assert dark(q)==0,('rivet body hatched',q)
 # Coordinate table cells and group address labels independently checked.
 assert tx((214,363,266,377))=='А–А' and tx((565,256,615,270))=='Б–Б'
 assert tx((205,339,275,350))=='160*'
 rows=[('А','4','35±0,1','20±0,1','1, 2','⌀6*','7*'),('А','4','35±0,1','50±0,1','1, 2','⌀6*','7*'),('Б','5','95±0,1','30±0,1','1–3','⌀8*','9*'),('Б','5','95±0,1','44±0,1','1–3','⌀8*','9*'),('Б','5','112±0,1','37±0,1','1–3','⌀8*','9*')]
 cols=(502,540,585,630,675,720,774,828)
 for i,row in enumerate(rows):
  for j,q in enumerate(row):assert tx((cols[j]+.1,81+9*i,cols[j+1]-.1,90+9*i))==q,('group cell',i,j,q,tx((cols[j]+.1,81+9*i,cols[j+1]-.1,90+9*i)))
 tr=p.get_texttrace()
 def label(t,x,y,tol=.5):
  rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['bbox'][3]/U-y)<3]
  assert len(rr)==1,('address label',t,x,y)
 for x,y,t0 in ((35,20,'А'),(35,50,'А'),(95,30,'Б'),(95,44,'Б'),(112,37,'Б')):
  px,py=T((x,y));label(t0,px+(-15 if t0=='А' else 15),py-10)
 for n,t0,x,y in ((1,'1',46,141),(2,'2',114,128),(3,'3',211.5,139),(4,'4',185,190),(5,'5',310,203)):label(t0,x,y)
 for aa,bb in (((80,348),(400,348)),((45,170),(45,310)),((420,396),(420,410)),((680,292),(680,310)),((380,396),(422,396)),((626,292),(682,292))):assert has(aa,bb,.3),('dim/address',aa,bb)
 # Physical auxiliary glyph/registration & geometry checks from source-independent actual PDF crops.
 rows=((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.'))
 glyphs=0
 def gl(t,box,dir):
  nonlocal glyphs
  rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and math.dist(q['dir'],dir)<.001 and fitz.Rect(q['bbox']).intersects(fitz.Rect(*[v*U for v in box]))];assert len(rr)==1,('aux glyph label',t)
  for c in rr[0]['chars']:
   if chr(c[0]).isspace():continue
   pix=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(x<150 for x in pix.samples)>3,'aux glyph mask';glyphs+=1
 for y,z,t0 in rows:
  assert has((13,y),(13,z),.3) and dark((13.5,y+.5,19.5,z-.5))==0,'aux registration'
  gl(t0,(8,y,13,z),(0,-1))
 gl('СПУРВ.0280 СБ',(20,5,90,19),(-1,0))
 return {'actual_HLR_segments':count,'conventionally_omitted_repeated_head_segments':omitted,'actual_hatch_clips':6,'unhatched_rivet_material_crops':3,'group_cells':35,'aux_glyph_raster_witnesses':glyphs,'actual_positions':5}
def check_spec(path):
 doc=fitz.open(str(path));p=doc[0];assert len(doc)==1
 r=verify_form2(p,'СПУРВ.0280','Узел установочный')
 def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
 assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
 for i,(name,qty) in enumerate((('Плита нижняя',1),('Плита средняя',1),('Плита верхняя',1),('Заклёпка А',2),('Заклёпка Б',3)),1):
  y=60+8*(i-1)
  for x,X,v in ((32,40,str(i)),(40,110,'СПУРВ.0280.00'+str(i)),(110,173,name),(173,183,str(qty)),(183,205,'Не выпущ.')):
   assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
 assert txt(20,101,205,252)=='','unexpected specification row'
 return r
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i),n,'СПУРВ.0280.00'+str(i)] for i,names in ((1,['P1_BASE']),(2,['P2_MIDDLE']),(3,['P3_TOP']),(4,['P4_A1','P4_A2']),(5,['P5_B1','P5_B2','P5_B3'])) for n in names] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали','СПУРВ.0280.00'+str(i),n,str(q)] for i,(n,q) in enumerate((('Плита нижняя',1),('Плита средняя',1),('Плита верхняя',1),('Заклёпка А',2),('Заклёпка Б',3)),1)]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 p=ROOT/'SPURV-0280.step';a,d,g=check_model(p);print('CAD',g['pair_count'],g['material_void_probes'],flush=True)
 f=ROOT/'SPURV-0280.pdf';s=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);sp=check_spec(s);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF',pdf,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['missing_hole','misaligned_hole','hole_radius','B_grip','head_diameter','head_height','shank_radius','missing_plate','plate_shift','plate_gap','missing_rivet','swap_ids','wrong_rivet_type','rivet_shift','rivet_lift']:
   make_model(x/'m.step',mut)
   try:check_model(x/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted CAD mutation',mut))
  for mut in ['extra_repeated_head','missing_hatch','hatched_rivets','wrong_section','wrong_gabarit','swap_group','wrong_position','wrong_coordinate']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views'])
   try:check_pdf(x/'m.pdf',a,d,g)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted PDF mutation',mut))
  for mut in ['wrong_quantity','fake_rivet_standard','form2_wrong_count','form2_org_placeholder']:
   specification(x/'s.pdf',mut)
   try:check_spec(x/'s.pdf')
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted spec mutation',mut))
  render(p,x/'r.pdf',view_data=g['actual_views']);specification(x/'s.pdf');spec_csv(x/'s.csv');occurrences_csv(x/'o.csv')
  assert sha(x/'r.pdf')==sha(f) and sha(x/'s.pdf')==sha(s) and sha(x/'s.csv')==sha(ROOT/'specification.csv') and sha(x/'o.csv')==sha(ROOT/'occurrences.csv'),'exact replay'
 g.pop('actual_views');report={'cad':g,'pdf':pdf,'spec':sp,'negative_count':len(neg),'negatives':neg,'repeat_pdf_spec_csv_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'spec_sha256':sha(s),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('PASS',len(neg))
