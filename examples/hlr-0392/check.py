import json,math,hashlib,sys,tempfile,csv,itertools
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import read_occurrences,views,make_model,write_details,detail_views,V,validate_authority,IDS,DEFS,POSES,DEF_BY_ID,ROOT_NAME
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,detail_render
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def pos(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
class Probe:
 def __init__(self,p):
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0
  for dr in self.paths:
   w=(dr.get('width')or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in((a,b),(b,a)):self.bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f':
    if pts:self.arrows.append(pts)
    elif all(it[0]=='c'for it in dr['items']):self.dots.append(tuple(v/U for v in dr['rect']))
  self.pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);self.im=np.frombuffer(self.pix.samples_mv,dtype=np.uint8).reshape((self.pix.height,self.pix.stride));self.tr=p.get_texttrace()
 def exact(self,q,r,w):
  xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03)and eq(r,b,.03)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in self.bins.get((xx+dx,yy+dy),[]))
 def black(self,q,r=1):
  x,y=[round(v*U*4)for v in q];return self.im[y-r:y+r+1,x-r:x+r+1].min()<140
 def arr(self,q,d,big=False):
  ll=math.hypot(*d);d=(d[0]/ll,d[1]/ll);h=5.5 if big else 2.7;b=pos(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
  need(any(all(any(eq(a,v,.045)for v in row)for a in(q,pos(b,n,w),pos(b,n,-w)))for row in self.arrows),'actual directed arrow fill');need(self.black(pos(q,d,-.7)),'actual arrow ink')
 def tx(self,t,x,y,base=False,rot=False):
  hs=[r for r in self.tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
  for c in hs[0]['chars']:
   if chr(c[0]).isspace():continue
   px=self.p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected glyph physical ink');self.checked+=1
 def contour(self,rows,fn):
  count=dense=0
  for row in rows:
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=fn(a),fn(b);need(self.exact(q,r,.6),('native contour exact address + physical scale',q,r));n=max(1,math.ceil(math.dist(q,r)));count+=1
    for j in range(n):need(self.black(pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),'actual black contour raster');dense+=1
  return count,dense
 def dim(self,q,r,t,rot=False):
  need(self.exact(q,r,.30),'actual dimension span');d=(r[0]-q[0],r[1]-q[1]);self.arr(q,(-d[0],-d[1]));self.arr(r,d)
  if rot:self.tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
  else:self.tx(t,(q[0]+r[0])/2,q[1]-1.6)
 def cut(self,q,out,d,t,xy):
  need(self.exact(pos(q,out,2.5),pos(q,out,-5.5),.8)and self.exact(pos(q,d,-13),q,.30),'actual cut stroke8 and outer offset2.5');self.arr(q,d,True);self.tx(t,*xy)
 def leader(self,q,el,end,t,dot=False):
  need(self.exact(q,el,.30)and self.exact(el,end,.30),'actual addressed leader')
  if dot:need(any(eq(v,(q[0]-.6,q[1]-.6,q[0]+.6,q[1]+.6),.04)for v in self.dots)and self.black(q),'actual position dot')
  else:self.arr(q,(q[0]-el[0],q[1]-el[1]))
  self.tx(t,(el[0]+end[0])/2,el[1]-1.5)
 def table(self,cols,y,rows,dy=11):
  for i in range(len(rows)+1):need(self.exact((cols[0],y+i*dy),(cols[-1],y+i*dy),.30),'actual table row')
  for x in cols:need(self.exact((x,y),(x,y+dy*len(rows)),.30),'actual table column')
  for i,row in enumerate(rows):
   for j,t in enumerate(row):self.tx(t,(cols[j]+cols[j+1])/2,y+8+dy*i)
 def axes(self,a,b,c):
  from centerlines import center_segments
  for q,r in center_segments(a,b,anchors=[c]):need(self.exact(q,r,.30),'actual addressed centreline')
def segdata(rows):
 a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
def md(q,dat):
 a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
def segs(rows):return[(a,b)for row in rows for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
def hatch_audit(z,g,fn,d,station,scale,span,height,axis):
 full,sec=g;fd=segdata(segs(full['sharp']+full['silhouette'])+sum([segs(h['section'])for h in sec.values()],[]));sd=segdata(sum([segs(h['section'])for h in sec.values()],[]));rr=[]
 for a,b in segs(full['sharp']+full['silhouette']):
  for t in(.25,.5,.75):
   q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
   if md(q,sd)>.4:rr.append(fn(q))
 need(all(z.black(q)for q in rr),'actual rear-only ink')
 counts={};ratios={}
 for i,n in enumerate(IDS):
  if n not in sec:continue
  cnt=[0,0];ink=[0,0]
  # Test each component's distinct hatch phase, opposite slope for both same-definition inserts.
  for x in np.arange(.3,span,.63):
   for zz in np.arange(.16,height,.31):
    X,Y=fn((x,zz))
    Y=round((X+Y)/4)*4-X if i==0 else round((Y-X+1)/5)*5+X-1
    zz=(fn((0,0))[1]-Y)/scale
    if not 0<zz<height or md((x,zz),fd)<.25:continue
    pt=V(station,x,zz)if axis==0 else V(x,station,zz)
    owners=[k for k in IDS if d[k].isInside(pt,1e-8)]
    if not owners:j=0
    elif owners==[n]:j=1
    else:continue
    cnt[j]+=1;ink[j]+=z.black((X,Y),0)
  ratio=[ink[j]/max(1,cnt[j])for j in(0,1)]
  need(cnt[1]>5 and ratio[1]>.95 and ratio[0]<.16,('actual own-direction component material hatch',n,cnt,ratio));counts[n]=cnt;ratios[n]=ratio
 return len(rr),counts,ratios
def check_spec(path,cc,oc):
 with fitz.open(str(path))as d:
  p=d[0];need(len(d)==1,'one separate specification');f=verify_form2(p,'СПУРВ.0392','Образец учебный с двумя перекрещёнными планками')
  need(not any(abs(q.get('width',0)/U-.48)<.01 and eq(tuple(v/U for v in q['rect']),(20,5,90,19),.04)for q in p.get_drawings()if q.get('width')),'no extra field26 in spec')
  def text(box):return ' '.join(v[4]for v in p.get_text('words',clip=fitz.Rect(*(v*U for v in box))))
  for i,(y,n)in enumerate(zip((60,76),('Планка продольная учебная','Планка поперечная учебная')),1):
   need(text((20,y,26,y+16))=='А2'and text((32,y,40,y+16))==str(i) and text((40,y,110,y+16))==f'СПУРВ.0392.00{i}'and text((110,y,173,y+16))==n and text((173,y,183,y+16))=='1','actual spec addressed format/position/designation/name/count')
  need(text((20,92,205,252))==''and text((40,36,110,44))=='СПУРВ.0392 СБ','no duplicate BOM and actual doc row');need(not text((20,5,90,10)),'no extra field26 text')
 with open(cc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 names=['Планка продольная учебная','Планка поперечная учебная'];need(rows==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',f'СПУРВ.0392.00{i}',n,'1']for i,n in enumerate(names,1)],'actual spec CSV only two definitions')
 with open(oc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 need(rows==[['Поз.','Вхождение XCAF','Определение','Обозначение','Кол.']]+[[str(i),n,DEF_BY_ID[n],f'СПУРВ.0392.00{i}','1']for i,n in enumerate(IDS,1)],'actual occurrence CSV only actual three')
 return f
def check_model(step):
 validate_authority();a,d=read_occurrences(step);need(set(d)==set(IDS),'occurrence identities')
 inv=read_inventory(Path(step));need(inv['status']=='observed_inventory'and not inv['warnings'],'XCAF actual hierarchy');need(tuple(inv[k]for k in('expanded_leaf_occurrence_count','unique_leaf_definition_count','unique_assembly_definition_count','local_usage_count','expanded_node_count'))==(2,2,1,2,3),'two distinct definitions and occurrences')
 names={n['occurrence_name_observed']:n for n in inv['occurrences']};need(set(names)==set(IDS)|{ROOT_NAME},'actual XCAF names');need(names[IDS[0]]['definition_label']!=names[IDS[1]]['definition_label'],'actual separate definitions')
 for n,m,bb,v,cy in zip(IDS,[((1,0,0,0),(0,1,0,25),(0,0,1,0),(0,0,0,1)),((0,-1,0,60),(1,0,0,0),(0,0,1,0),(0,0,0,1))],[(0,25,0,100,45,12),(40,0,0,60,70,12)],PROOF['predicted_definition_volumes_mm3'],[(15,35,3),(50,10,4)]):
  q=names[n];need(q['definition_name_observed']==DEF_BY_ID[n]and all(eq(r,t)for r,t in zip(q['world_matrix_mm'],m)),'independent definition transform')
  s=d[n];bb0=s.BoundingBox();need(s.isValid()and len(s.Solids())==1 and eq((bb0.xmin,bb0.ymin,bb0.zmin,bb0.xmax,bb0.ymax,bb0.zmax),bb)and abs(s.Volume()-v)<1e-5,'actual bounds/volume')
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'];need(len(fs)==1,'one bore');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();need(eq(c.Location().Coord()[:2],cy[:2])and abs(c.Radius()-cy[2])<1e-7 and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and abs(f.Area()-2*math.pi*cy[2]*12)<1e-5 and eq((f.BoundingBox().zmin,f.BoundingBox().zmax),(0,12)),'addressed true through bore')
 for q in PROOF['probes']:need([bool(d[n].isInside(V(*q['xyz']),1e-8))for n in IDS]==q['material'],('independent source occupancy',q['xyz']))
 s,t=[d[n]for n in IDS];need(s.intersect(t).Volume()<1e-6,'positive volume overlap')
 fs=[]
 for f in s.Faces():
  if f.geomType()!='PLANE':continue
  n=f.normalAt()
  for g in t.Faces():
   if g.geomType()!='PLANE'or n.dot(g.normalAt())>-.999999 or abs(n.dot(g.Center()-f.Center()))>1e-7:continue
   p=f.intersect(g);ar=p.Area()
   if ar<1e-6:continue
   fs.append((tuple(round(x,6)for x in n.toTuple()),tuple(round(x,6)for x in p.Center().toTuple()),round(ar,6)))
 need(sorted(fs)==sorted([((0,0,1),(50,35,6),400),((1,0,0),(40,35,9),120),((-1,0,0),(60,35,9),120),((0,-1,0),(50,25,3),120),((0,1,0),(50,45,3),120)]),'actual five addressed planar contact faces')
 sections=[]
 for coord,normal,ex in [((50,35,6),(0,1,0),(1008,120)),((50,35,6),(1,0,0),(120,624))]:
  plane=cq.Face.makePlane(400,400,V(*coord),V(*normal));actual=[d[n].intersect(plane).Area()for n in IDS];need(eq(actual,ex),'independent section areas');sections.append(actual)
 return d,views(a,d),{'actual_XCAF':inv,'actual_volumes':{n:d[n].Volume()for n in IDS},'source_probes':len(PROOF['probes']),'contacts':fs,'actual_volume_interference_zero':True,'actual_section_areas_by_occurrence_mm2':sections,'manufacturing_release_allowed':False}
def check_detail_model(step,d,i):
 s=cq.importers.importStep(str(step)).val();q=d[IDS[i-1]].translate(V(*[-x for x in POSES[i-1][:3]])).rotate(V(0,0,0),V(0,0,1),-POSES[i-1][3]);need(s.isValid()and len(s.Solids())==1 and abs(s.Volume()-q.Volume())<1e-6 and abs(s.intersect(q).Volume()-q.Volume())<1e-5,'linked local occurrence geometry');return s,detail_views(s,i)
F=lambda q:(100+2*q[0],245-2*q[1]);T=lambda q:(100+2*q[0],350-2*q[1]);D=lambda q:(100+2*q[0],45-2*q[1]);A=lambda q:(435+2*q[0],130-2*q[1]);B=lambda q:(470+2*q[0],280-2*q[1])
def check_pdf(path,d,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one assembly sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0392 СБ',name='Образец учебный с двумя перекрещёнными планками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0392 СБ');z=Probe(p)
  for q,r,t,rot in[((100,380),(300,380),'100*',False),((55,210),(55,350),'70*',True),((325,221),(325,245),'12*',True)]:z.dim(q,r,t,rot)
  for n,pt,fn,el,end,lab,zz in[(IDS[0],(25,35),T,(122,252),(80,252),'1',11.999),(IDS[1],(50,35),T,(240,270),(270,270),'2',11.999),(IDS[0],(50,35),D,(230,151),(270,151),'1',.001),(IDS[1],(50,60),D,(249,175),(286,175),'2',.001)]:
   need(d[n].isInside(V(*pt,zz),1e-8),'actual visible occurrence ownership');q=fn(pt if fn==T else (pt[0],-pt[1]));z.leader(q,el,end,lab,True)
  for q,out,xy in[((86,280),(-1,0),(75,298)),((314,280),(1,0),(327,298))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((200,197),(0,-1),(217,201)),((200,363),(0,1),(217,375))]:z.cut(q,out,(-1,0),'Б',xy)
  for fn,n in((T,1),(D,-1)):
   for cx,cy,r in[(15,35,3),(50,10,4)]:
    c=fn((cx,cy*n));sz=2*r+5;z.axes((c[0]-sz,c[1]),(c[0]+sz,c[1]),c);z.axes((c[0],c[1]-sz),(c[0],c[1]+sz),c)
  z.tx('А-А',535,83);z.tx('Б-Б',540,233)
  z.table((430,470,510,550,590,630),339,[('Поз.','X','Y','Z','Угол'),('1','0','25','0','0°'),('2','60','0','0','90°')])
  for i,t in enumerate(['1. * Размеры для справок.','2. Поз. 1 и 2 — раздельные планки.','   В пересечении верх — поз. 2,','   низ — поз. 1.','3. Геометрическое прилегание учебное;','   соединение, посадки и нагрузки','   не назначены.','4. Учебный лист. Не для производства.']):z.tx(t,652,420+9*i,True)
  counts=[];dense=0
  for i,(g,fn)in enumerate(zip(gs,(F,T,D,A,B))):
   if i<3:rows=g['sharp']+g['silhouette']
   else:
    full,sec=g;rows=full['sharp']+full['silhouette']+sum([x['section']for x in sec.values()],[])
   aa,b=z.contour(rows,fn);counts.append(aa);dense+=b
  h=[hatch_audit(z,g,fn,d,station,2,span,12,axis)for g,fn,station,span,axis in[(gs[3],A,35,100,1),(gs[4],B,50,70,0)]]
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':5,'actual_cut_arrows':4,'actual_position_dots':4,'selected_glyph_1200dpi':z.checked,'aux':aux}
def check_detail_pdf(path,s,gs,i):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one linked detail');p=doc[0];des=f'СПУРВ.0392.00{i}';name=['Планка продольная учебная','Планка поперечная учебная'][i-1];verify_form1(p,page_format='А2',designation=des,name=name,scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,des);z=Probe(p)
  X,st,hx,rad=(100,40,15,3)if i==1 else(70,25,10,4);en=st+20;XX=80+2*X
  F0=lambda q:(80+2*q[0],170-2*q[1]);T0=lambda q:(80+2*q[0],260-2*q[1]);D0=lambda q:(80+2*q[0],45-2*q[1]);A0=lambda q:(345+2*q[0],170-2*q[1])
  dy=286 if i==1 else 110
  for q,r,t,rot in[((80,126),(XX,126),str(X),False),((55,220),(55,260),'20',True),((XX+15,146),(XX+15,170),'12',True),((80,dy),(80+2*st,dy),str(st),False),((80+2*st,dy),(80+2*en,dy),'20',False),((445,146),(445,158),'6',True)if i==1 else((415,158),(415,170),'6',True)]:z.dim(q,r,t,rot)
  for q,out,xy in[((66,240),(-1,0),(60,258)),((XX+14,240),(1,0),(XX+26,258))]:z.cut(q,out,(0,-1),'А',xy)
  z.tx('А-А',345+X,110)
  for fn,n in((T0,1),(D0,-1)):
   c=fn((hx,10*n));sz=2*rad+5;z.axes((c[0]-sz,c[1]),(c[0]+sz,c[1]),c);z.axes((c[0],c[1]-sz),(c[0],c[1]+sz),c)
  c=T0((hx,10));u=(math.sqrt(.5),-math.sqrt(.5));q=pos(c,u,2*rad);el=pos(c,u,33);z.leader(q,el,(180,el[1]),'⌀6'if i==1 else'⌀8')
  z.table((350,400,445,490,570),229,[('Эл.','X','Y','Адрес'),('C',str(hx),'10','Сквозное')]);z.tx('Выемка открыта '+('сверху.'if i==1 else'снизу.'),350,300,True)
  for j,t in enumerate(['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']):z.tx(t,405,321+9*j,True)
  counts=[];dense=0
  for g,fn in zip(gs,(F0,T0,D0,A0)):
   gg=g.get('full',g);aa,b=z.contour(gg['sharp']+gg['silhouette']+g.get('section',[]),fn);counts.append(aa);dense+=b
  g=gs[-1];fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));cnt=[0,0];ink=[0,0]
  for x in np.arange(.3,X,.63):
   for zz in np.arange(.16,12,.31):
    xx,yy=A0((x,zz));yy=round((xx+yy)/4)*4-xx;zz=(170-yy)/2
    if not 0<zz<12 or md((x,zz),fd)<.25:continue
    j=int(s.isInside(V(x,10,zz),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
  rr=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and rr[1]>.95 and rr[0]<.16,'linked material hatch')
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'hatch_samples':cnt,'hatch_ratios':rr,'actual_mappings':4,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0392.step';pdf=ROOT/'SPURV-0392.pdf';spec=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv';d,g,m=check_model(step);p=check_pdf(pdf,d,g);sp=check_spec(spec,cc,oc);details=[]
 for i in range(1,3):
  s,gg=check_detail_model(ROOT/f'P{i}.step',d,i);r=check_detail_pdf(ROOT/f'P{i}.pdf',s,gg,i);details.append((s,gg,r))
 glyph=[review_layer_pair(v,v)for v in[pdf,spec,*[ROOT/f'P{i}.pdf'for i in range(1,3)]]];need(all(not z['overlap_cases']for z in glyph),'actual glyph overlap');print('LIGHT PASS',p,sp,[q[2]for q in details],glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('reverse_both','P1_reverse','P2_reverse','P1_notch_shift','P2_notch_shift','P1_notch_depth','P2_notch_depth','P1_notch_missing','P2_notch_missing','P1_length','P2_length','P1_hole_r','P2_hole_r','P1_hole_blind','P2_hole_blind','P1_hole_shift','P2_hole_shift','P1_hole_missing','P2_hole_missing','Y_shift','Y_rotate','Y_gap','Y_overlap','swap_names','missing_Y','extra_Y','fused'):
   f=td/'bad.step';make_model(f,mode)
   if mode in ('reverse_both','P1_hole_shift','P2_hole_shift'):
    _,q=read_occurrences(f);delta=[q[n].Volume()-d[n].Volume()for n in IDS];need(max(abs(x)for x in delta)<1e-5,'actual individually equal-volume address trap')
    key={'reverse_both':'swap_notch_orientation','P1_hole_shift':'shift_P1_hole','P2_hole_shift':'shift_P2_hole'}[mode]
    probes=PROOF['mutations'][key]['changed_address_probes']
    for w in probes:need([bool(q[n].isInside(V(*w['xyz']),1e-8))for n in IDS]==w['mutated'],'actual source addressed equal-volume mutant')
    same[mode]={'deltas':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  f=td/'duplicate.step';raw=step.read_text();new=raw.replace("NEXT_ASSEMBLY_USAGE_OCCURRENCE('2','Y_BAR'","NEXT_ASSEMBLY_USAGE_OCCURRENCE('2','X_BAR'");need(new!=raw,'actual occurrence duplicate mutation');f.write_text(new)
  reject('STEP.duplicate_occurrence',lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','unhatched_A','unhatched_B','same_hatch','reverse_А','reverse_Б','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_length','wrong_pos_A','wrong_pos_B','wrong_pos_address','wrong_pos_bottom','wrong_station','solid_axis','wrong_rotation','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,d,g))
  for mode in('missing_part','wrong_qty','extra_row','field26','form2_wrong_count','form2_wrong_designation'):
   f=td/'bad.pdf';specification(f,mode);reject('SPEC.'+mode,lambda:check_spec(f,cc,oc))
  for i,modes in[(1,('wrong_X','wrong_feature','wrong_depth','wrong_notch_station','wrong_notch_width','wrong_addr','wrong_note')),(2,('wrong_X','wrong_feature','wrong_depth','wrong_notch_station','wrong_notch_width','wrong_addr','bad_offset'))]:
   s,gg,_=details[i-1]
   for mode in modes:
    f=td/'bad.pdf';detail_render(ROOT/f'P{i}.step',f,i,mode);reject(f'DETAIL{i}.'+mode,lambda:check_detail_pdf(f,s,gg,i))
  reject('detail_wrong_local_step',lambda:check_detail_model(ROOT/'P2.step',d,1))
  for nm,i,bb in [('masked_field26',0,(22,6,88,18)),('masked_contour',0,(100,220,140,222)),('masked_position',0,(148,278,152,282)),('masked_cut',0,(85,278,88,282)),('masked_detail_depth',1,(443,146,447,158)),('masked_detail_radius',2,(99,232,101,248))]:
   src=pdf if i==0 else ROOT/f'P{i}.pdf';f=td/'bad.pdf'
   with fitz.open(str(src))as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   if i==0:reject(nm,lambda:check_pdf(f,d,g))
   else:s,gg,_=details[i-1];reject(nm,lambda:check_detail_pdf(f,s,gg,i))
  for mode,path in [('wrong_spec_csv',cc),('wrong_occurrence_csv',oc)]:
   f=td/'bad.csv';t=path.read_text(encoding='utf-8-sig');f.write_text(t.replace(';1',';2',1),encoding='utf-8-sig');reject(mode,lambda:check_spec(spec,f if mode=='wrong_spec_csv'else cc,oc if mode=='wrong_spec_csv'else f))
  for mode in('material_invent','tolerance_invent','roughness_invent','join_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material_each']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='join_invent':raw['unknown_fields']['joining_method']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact assembly PDF replay');specification(f);need(sha(f)==sha(spec),'exact spec PDF replay')
  for i in range(1,3):detail_render(ROOT/f'P{i}.step',f,i);need(sha(f)==sha(ROOT/f'P{i}.pdf'),'exact detail replay')
  f=td/'repeat.csv';spec_csv(f);need(sha(f)==sha(cc),'exact BOM CSV replay');occurrences_csv(f);need(sha(f)==sha(oc),'exact occurrence CSV replay')
 linked={x:sha(ROOT/x)for x in('specification.pdf','specification.csv','occurrences.csv',*[f'P{i}.{ext}'for i in range(1,3)for ext in('step','pdf')])}
 report={'status':'pass','designation':'СПУРВ.0392','cad':m,'pdf':p,'specification':sp,'details':[q[2]for q in details],'glyph':glyph,'linked_sha256':linked,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'exact_spec_csv_and_occurrence_csv_replay':True,'exact_linked_detail_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
