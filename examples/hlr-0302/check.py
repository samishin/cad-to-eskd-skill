"""Actual XCAF, geometric contact surfaces, graphic solder symbols and specification."""
import math,json,hashlib,tempfile,csv
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,make_model,read_occurrences,views,closed_loops
from drawing import render,F,T,A,B,specification,spec_csv,occurrences_csv
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
REQHASH='8f46a1ba0191771b6a220b7a64c80824c042eb02b60f0638edd8c6d2b1698a72'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text())
 assert r.get('designation')=='СПУРВ.0302','authority designation'
 assert r.get('revision')=='01','authority revision'
 assert r.get('manufacturing_release_allowed') is False and r.get('production_release_allowed') is False,'authority release flag'
 assert sha(Path(path))==REQHASH,'authority changed'
 return r
def check_model(path):
 check_authority(ROOT/'requirements.json')
 a,d=read_occurrences(path);assert set(d)=={'P1_BASE','P2_RING','P3_BAR'},'XCAF ids'
 b,r,g=(d[n].Solids()[0] for n in ('P1_BASE','P2_RING','P3_BAR'))
 for s,box,v in ((b,(0,120,0,70,0,8),120*70*8),(r,(13,47,18,52,8,26),math.pi*(17**2-10**2)*18),(g,(65,106,25,45,8,24),41*20*16)):
  bb=s.BoundingBox();assert s.isValid() and all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),box)) and near(s.Volume(),v,.003),'actual occurrence bounds/volume'
 for m,n in ((b,r),(b,g),(r,g)):assert m.intersect(n).Volume()<1e-8,'overlap'
 def contact(s):
  ff=[f for f in s.Faces() if near(f.BoundingBox().zmin,8) and near(f.BoundingBox().zmax,8)]
  assert len(ff)==1;return ff[0]
 B0=contact(b);R0=contact(r);G0=contact(g)
 assert near(B0.intersect(R0).Area(),math.pi*(17**2-10**2),.003),'actual annular contact'
 assert near(B0.intersect(G0).Area(),41*20,.003),'actual rectangular contact'
 assert len(R0.Wires())==2 and len(G0.Wires())==1
 ce=[e for e in R0.Edges() if e.geomType()=='CIRCLE'];assert len(ce)==2
 for rad in (10,17):
  assert sum(near(e.radius(),rad) and math.dist((e.Center().x,e.Center().y,e.Center().z),(30,35,8))<.001 and near(e.Length(),2*math.pi*rad,.001) for e in ce)==1,'closed contact loop'
 edge=[e for e in G0.Edges() if e.geomType()=='LINE' and near(e.Length(),41) and near(e.Center().y,25)]
 assert len(edge)==1 and math.dist((edge[0].Center().x,edge[0].Center().y,edge[0].Center().z),(85.5,25,8))<.001,'actual open edge'
 count=0
 for theta in range(0,360,10):
  t=math.radians(theta)
  for rad in (9.9,10.1,16.9,17.1):
   for z in (8.1,16,25.9):
    p=cq.Vector(30+rad*math.cos(t),35+rad*math.sin(t),z);assert r.isInside(p,1e-7)==(10<rad<17);count+=1
 for x in (64.9,65.1,105.9,106.1):
  for y in (24.9,25.1,44.9,45.1):
   for z in (8.1,16,23.9):assert g.isInside(cq.Vector(x,y,z),1e-7)==(65<x<106 and 25<y<45);count+=1
 v=views(a,d)
 assert [len(closed_loops(q[1]['P2_RING']['section'])) for q in v[2:]]==[2,2]
 assert set(v[2][1])==set(d) and set(v[3][1])=={'P1_BASE','P2_RING'}
 return a,d,{'occurrence_count':3,'definition_count':3,'pair_count':3,'actual_contact_areas_mm2':[B0.intersect(R0).Area(),B0.intersect(G0).Area()],'actual_annular_boundary_lengths_mm':[2*math.pi*10,2*math.pi*17],'actual_open_edge_mm':edge[0].Length(),'actual_material_void_probes':count,'actual_ring_section_loops':[2,2],'actual_views':v}
def check_pdf(path,a,d,g=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0302 СБ',name='Опора сборная',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('120*','70*','26*','А–А','Б–Б','⌀34/⌀20×18','41×20×16','120×70×8','Замкнутая пайка: кольцевой','Открытая пайка: передняя','Марки припоя не заданы.'):assert q in txt,('missing text',q)
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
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
 v=(g or {}).get('actual_views') or views(a,d);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T)]+[(q[0]['sharp']+q[0]['silhouette'],fn) for q,fn in zip(v[2:],(A,B))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==5,'actual hatch clipping'
 for aa,bb in [(F((13,8)),F((47,8))),(F((65,8)),F((106,8)))]+[(fn((l,8)),fn((r,8))) for fn,c in ((A,30),(B,35)) for l,r in ((c-17,c-10),(c+10,c+17))]:assert has(aa,bb,1.2),'actual 2s seam'
 for tip,bend in ((F((19,8)),(115,132)),(F((88,8)),(270,132))):
  assert has(tip,bend,.3) and has(bend,(bend[0]+34,bend[1]),.3),'actual seam callout'
  # Curved sign is actual Bézier stroke of main width, not text or glue symbol.
  marks=[q for q in paths if q.get('type')=='s' and abs((q.get('width') or 0)/U-.6)<.015 and any(i[0]=='c' for i in q.get('items',[])) and abs(q['rect'].x0/U-(bend[0]+10))<.05 and abs(q['rect'].y0/U-(bend[1]-math.sqrt(12)))<.08]
  assert len(marks)==1,'actual solder sign'
  circles=[q for q in paths if q.get('type')=='s' and abs((q.get('width') or 0)/U-.3)<.015 and sum(i[0]=='c' for i in q.get('items',[]))==4 and math.dist((q['rect'].x0/U,q['rect'].y0/U),(bend[0]-2,bend[1]-2))<.05 and abs(q['rect'].width/U-4)<.05]
  assert len(circles)==(1 if bend[0]==115 else 0),'closed/open designation mismatch'
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 for i,row in enumerate([('1','0','0','0','120×70×8'),('2','30','35','8','⌀34/⌀20×18'),('3','65','25','8','41×20×16')],1):
  for j,q in enumerate(row):
   cols=(32,85,155,220,285,420);assert tx((cols[j]+.1,390+9*i,cols[j+1]-.1,399+9*i))==q,('coordinate table',i,j,q)
 for i,(tip,bend,end) in enumerate(((T((5,65)),(73,143),(49,143)),(T((30,49)),(190,181),(214,181)),(T((84,37)),(278,202),(303,202))),1):
  assert has(tip,bend,.3) and has(bend,end,.3)
  assert any(tstr(q)==str(i) and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.3 for q in tr),'actual position label'
 assert sum(tstr(q)=='СПУРВ.0302 СБ' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':5,'actual_solder_2s_segments':6,'actual_closed_open_solder_marks':2,'actual_position_leaders':3,'actual_table_cells':15}
def check_spec(path):
 doc=fitz.open(str(path));p=doc[0];assert len(doc)==1
 r=verify_form2(p,'СПУРВ.0302','Опора сборная')
 def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
 assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
 for i,(name,qty) in enumerate((('Плита',1),('Кольцо',1),('Планка',1)),1):
  y=60+8*(i-1)
  for x,X,v in ((32,40,str(i)),(40,110,'СПУРВ.0302.00'+str(i)),(110,173,name),(173,183,str(qty)),(183,205,'Не выпущ.')):
   assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
 assert txt(20,85,205,252)=='','unexpected specification row'
 return r
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i),n,'СПУРВ.0302.00'+str(i)] for i,names in ((1,['P1_BASE']),(2,['P2_RING']),(3,['P3_BAR'])) for n in names] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали','СПУРВ.0302.00'+str(i),n,str(q)] for i,(n,q) in enumerate((('Плита',1),('Кольцо',1),('Планка',1)),1)]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 p=ROOT/'SPURV-0302.step';a,d,g=check_model(p);print('CAD',g['pair_count'],g['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0302.pdf';s=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);sp=check_spec(s);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF',pdf,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for field,value in (('designation','СПУРВ.9999'),('revision','02'),('manufacturing_release_allowed',True),('production_release_allowed',True)):
   changed=json.loads((ROOT/'requirements.json').read_text());changed[field]=value
   f_bad=x/'bad-requirements.json';f_bad.write_text(json.dumps(changed,ensure_ascii=False))
   try:check_authority(f_bad)
   except AssertionError as e:neg.append({'mutation':'authority_'+field,'reason':str(e)});print('rejected authority',field,flush=True)
   else:raise AssertionError(('accepted wrong authority',field))
  for mut in ['base_l','base_w','base_t','ring_od','ring_id','ring_h','ring_shift','ring_gap','ring_overlap','bar_l','bar_w','bar_h','bar_shift','bar_cross_shift','bar_gap','missing_ring','missing_bar','swap_ids']:
   make_model(x/'m.step',mut)
   try:check_model(x/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted CAD mutation',mut))
  for mut in ['missing_hatch','wrong_section','wrong_gabarit','wrong_thickness','wrong_symbol','missing_circle','extra_circle','wrong_position','wrong_coordinate']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views'])
   try:check_pdf(x/'m.pdf',a,d,g)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted PDF mutation',mut))
  for mut in ['wrong_quantity','fake_solder_standard','form2_wrong_count','form2_org_placeholder']:
   specification(x/'s.pdf',mut)
   try:check_spec(x/'s.pdf')
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted spec mutation',mut))
  render(p,x/'r.pdf',view_data=g['actual_views']);specification(x/'s.pdf');spec_csv(x/'s.csv');occurrences_csv(x/'o.csv')
  assert sha(x/'r.pdf')==sha(f) and sha(x/'s.pdf')==sha(s) and sha(x/'s.csv')==sha(ROOT/'specification.csv') and sha(x/'o.csv')==sha(ROOT/'occurrences.csv'),'exact replay'
 g.pop('actual_views');report={'cad':g,'pdf':pdf,'spec':sp,'negative_count':len(neg),'negatives':neg,'repeat_pdf_spec_csv_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'spec_sha256':sha(s),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('PASS',len(neg))
