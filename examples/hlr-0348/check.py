from terminal_tick import audit_pdf
import json,math,hashlib,sys,tempfile,csv,itertools
from pathlib import Path
import fitz,numpy as np
import cadquery as cq
from geometry import read_occurrences,views,make_model,V,validate_authority,IDS,DEFS
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
F=lambda q:(45+2*q[0],130-2*q[1]);T=lambda q:(45+2*q[0],330-2*q[1]);A=lambda q:(440+2*q[0],130-2*q[1]);K=lambda q:(440+2*q[0],250-2*q[1]);B=lambda q:(440+2*q[0],435-2*q[1]);
def state_check(path,state):
 validate_authority();a,d=read_occurrences(path);need(set(d)==set(IDS),'actual three occurrence identities')
 inv=read_inventory(Path(path));need(inv['status']=='observed_inventory'and not inv['warnings'],'XCAF actual hierarchy');need((inv['expanded_leaf_occurrence_count'],inv['unique_leaf_definition_count'],inv['unique_assembly_definition_count'],inv['local_usage_count'],inv['expanded_node_count'])==(3,3,1,3,4),'exact XCAF single BOM count')
 names={n['occurrence_name_observed']:n for n in inv['occurrences']};need(set(names)==set(IDS)|{'SPURV_0348'},'actual XCAF names');off=24 if state=='A' else 94;poses=((0,0,0),(off,18,10),(off+26,43,0));need(len({names[n]['definition_label']for n in IDS})==3,'distinct definitions')
 for n,de,pos in zip(IDS,DEFS,poses):
  q=names[n];M=((1,0,0,pos[0]),(0,1,0,pos[1]),(0,0,1,pos[2]),(0,0,0,1));need(q['definition_name_observed']==de and all(eq(r,t)for r,t in zip(q['world_matrix_mm'],M)),'independent state/definition rigid transform '+n)
 expect=[(0,0,0,160,70,10),(off,18,6,off+42,52,42),(off+19,36,0,off+33,50,25)];vol=[112000-384-320*math.pi,22088-192*math.pi,499*math.pi]
 for n,bb,v in zip(IDS,expect,vol):
  s=d[n];b=s.BoundingBox();need(s.isValid()and len(s.Solids())==1 and eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),bb) and abs(s.Volume()-v)<1e-5,'actual local bounds/volume '+n)
 # Actual local solid equivalence by independent analytical union/void classification plus physical normal stations.
 def pred(n,x,y,z):
  if n==IDS[0]:return 0<x<160 and 0<y<70 and 0<z<10 and not any((o+8<x<o+16 and 26<y<32 and 6<z)or((x-o-26)**2+(y-43)**2<16)for o in (24,94))
  if n==IDS[1]:
   x-=off;y-=18;z-=10
   return ((0<x<42 and 0<y<34 and 0<z<12)or(35<x<42 and 0<y<34 and 12<z<32)or(8<x<16 and 8<y<14 and -4<z<0))and not ((x-26)**2+(y-25)**2<16 and 0<z<12)
  r=(x-off-26)**2+(y-43)**2;return (r<16 and 0<z<22)or(r<49 and 22<z<25)
 probes=0
 for n,bb in zip(IDS,expect):
  for x in np.linspace(bb[0]+.13,bb[3]-.17,19):
   for y in np.linspace(bb[1]+.17,bb[4]-.11,13):
    for z in np.linspace(bb[2]+.11,bb[5]-.13,11):
     need(d[n].isInside(V(x,y,z),1e-7)==pred(n,x,y,z),('actual material/void',n,x,y,z));probes+=1
 # True addressed normal stations across both base holes/keys, and stop/pin cylinders.
 for n,x,y,zs,rad,want_inside in [(IDS[0],o+26,43,(1,5,9),4,False)for o in(24,94)]+[(IDS[1],off+26,43,(11,16,21),4,False),(IDS[2],off+26,43,(1,10,21),4,True),(IDS[2],off+26,43,(23,24),7,True)]:
  for z in zs:
   for th in range(0,360,45):
    t=math.radians(th)
    for rr in(rad-.15,rad+.15):
     q=(x+rr*math.cos(t),y+rr*math.sin(t),z);need(d[n].isInside(V(*q),1e-7)==(want_inside if rr<rad else not want_inside),'actual addressed cylindrical boundary');probes+=1
 for o in(24,94):
  for x,y,z in [(o+12,29,5.9),(o+12,29,6.1),(o+7.9,29,8),(o+8.1,29,8),(o+15.9,29,8),(o+16.1,29,8),(o+12,25.9,8),(o+12,26.1,8),(o+12,31.9,8),(o+12,32.1,8)]:need(d[IDS[0]].isInside(V(x,y,z),1e-7)==pred(IDS[0],x,y,z),'actual key pocket faces');probes+=1
 contacts=[]
 expected={('O1_BASE','O2_STOP'):[('PLANE',(off+12,29,6),48),('PLANE',(off+12,26,8),32),('PLANE',(off+12,32,8),32),('PLANE',(off+8,29,8),24),('PLANE',(off+16,29,8),24),('PLANE',None,1428-48-16*math.pi)],('O1_BASE','O3_PIN'):[('CYLINDER',(off+26,43,5),80*math.pi)],('O2_STOP','O3_PIN'):[('CYLINDER',(off+26,43,16),96*math.pi),('PLANE',(off+26,43,22),33*math.pi)]}
 for n,o in itertools.combinations(IDS,2):
  s,q=d[n],d[o];need(s.intersect(q).Volume()<1e-6,'positive volume interference');obs=[]
  for f in s.Faces():
   for g in q.Faces():
    if f.distance(g)>1e-7:continue
    w=f.intersect(g);ar=w.Area()
    if ar>1e-6:obs.append((f.geomType(),w.Center().toTuple(),ar,w.BoundingBox().zmin,w.BoundingBox().zmax))
  ex=expected[n,o];need(len(obs)==len(ex),'actual contact region count')
  for typ,pt,ar in ex:
   hit=[v for v in obs if v[0]==typ and abs(v[2]-ar)<1e-5 and (pt is None and abs(v[3]-10)<1e-6 and abs(v[4]-10)<1e-6 or pt is not None and eq(v[1],pt,1e-5))];need(len(hit)==1,('addressed actual contact face',n,o,typ,pt,ar,obs))
  contacts.append({'pair':[n,o],'actual_faces':obs})
 vacant=94 if state=='A' else 24
 for p in ((vacant+12,29,8),(vacant+26,43,5)):
  need(not any(s.isInside(V(*p),1e-7)for s in d.values()),'actual vacant station');probes+=1
 return a,d,{'state':state,'actual_XCAF':inv,'actual_volumes':{n:d[n].Volume()for n in IDS},'material_normal_witnesses':probes,'actual_contacts':contacts,'actual_bounds':expect,'pose_matrices':{n:names[n]['world_matrix_mm']for n in IDS}}
def check_model(step,alternate):
 a,d,r=state_check(step,'A');b,e,t=state_check(alternate,'B')
 for i,n in enumerate(IDS):
  q=e[n].translate(V(0 if i==0 else -70,0,0));need(abs(d[n].intersect(q).Volume()-d[n].Volume())<1e-5,'local shape equivalence A/B not just equal volume')
 return d,e,views(a,d,b,e),{'A':r,'B':t,'shared_local_geometry':True,'one_bom_three_occurrences':True,'manufacturing_release_allowed':False}
def vectors(p):
 lines=[];arrows=[];dots=[];rects=[]
 for dr in p.get_drawings():
  w=(dr.get('width')or 0)/U;pts=[]
  need(not (dr.get('fill') and all(q>.9 for q in dr['fill'])),'white overpaint')
  for it in dr['items']:
   if it[0]=='l':a,b=(tuple(v/U for v in x)for x in it[1:]);lines.append((a,b,w));pts.extend((a,b))
   if it[0]=='re':
    x,y,X,Y=[q/U for q in it[1]];rects.append((x,y,X,Y));q=[(x,y),(X,y),(X,Y),(x,Y),(x,y)];lines.extend((a,b,w)for a,b in zip(q,q[1:]))
  if dr['type']=='f':
   if pts:arrows.append(pts)
   elif all(it[0]=='c'for it in dr['items']):dots.append(tuple(q/U for q in dr['rect']))
 return lines,arrows,dots,rects
def check_pdf(path,d,e,gs):
 audit_pdf(path,'0348')
 with fitz.open(path)as doc:
  p=doc[0];need(len(doc)==1,'one actual assembly sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0348 СБ',name='Упор переставной учебный',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0348 СБ');lines,arrows,dots,_=vectors(p);bins={}
  for a,b,w in lines:
   for x,y in((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   xx,yy=round(a[0]*10),round(a[1]*10);return any(abs(v-w)<.004 and eq(a,x,.03)and eq(b,y,.03)for dx in(-1,0,1)for dy in(-1,0,1)for x,y,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def black(q,r=1):
   x,y=(round(v*U*4)for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
  def arrow(t,d,big=False):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;h=5.5 if big else 2.7;w=.85 if big else.55;base=(t[0]-dx*h,t[1]-dy*h);exp=[t,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)]
   need(any(all(any(math.dist(q,v)<.065 for v in vv)for q in exp)for vv in arrows)and black((t[0]-.6*dx,t[1]-.6*dy)),'actual role arrow')
  for a,b in [((45,350),(365,350)),((390,190),(390,330)),((390,46),(390,130)),((145,180),(285,180))]:need(exact(a,b,.30),'dimension actual span');arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]))
  for y in(244,272):
   for x in(35,375):need(exact((x,y+13),(x,y),.30),'actual cut trace');arrow((x,y),(0,-1),True)
  for tip,el,end in[(F((75,5)),(245,150),(270,150)),(F((64,34)),(205,62),(230,62)),(F((50,23.5)),(110,72),(85,72)),(B((133,35)),(783,341),(809,341)),(B((120,43)),(783,306),(809,306))]:
   need(exact(tip,el,.30)and exact(el,end,.30)and any(eq(q,(tip[0]-.6,tip[1]-.6,tip[0]+.6,tip[1]+.6),.04)for q in dots)and black(tip),'actual position shelf/owner')
  counts=[];dense=0
  for g,fn,roi in zip((gs[0],gs[1],gs[2][0],gs[3][0],gs[4]),(F,T,A,K,B),((45,46,365,130),(45,190,365,330),(440,46,760,130),(440,166,760,250),(440,295,760,435))):
   c=0;expected=[]
   for row in g['sharp']+g['silhouette']:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     aa,bb=fn(a),fn(b);need(exact(aa,bb,.60),'true HLR segment');c+=1;expected.append((aa,bb))
     for k in range(max(1,math.ceil(math.dist(aa,bb)))):
      n=max(1,math.ceil(math.dist(aa,bb)));t=(k+.5)/n;need(black((aa[0]+t*(bb[0]-aa[0]),aa[1]+t*(bb[1]-aa[1]))),'actual visible HLR raster');dense+=1
   x,y,X,Y=roi;actual=[(aa,bb)for aa,bb,w in lines if abs(w-.60)<.004 and all(x-.035<=q[0]<=X+.035 and y-.035<=q[1]<=Y+.035 for q in(aa,bb))];need(len(actual)==len(expected) and all(any(eq(a,c,.03)and eq(b,d,.03)or eq(a,d,.03)and eq(b,c,.03)for c,d in expected)for a,b in actual),'no extra actual outline or duplicate occurrence');counts.append(c)
  # Separate clipped hatch slopes; sampled in true material and pin/void regions away from contours.
  def frac(fn,x,y):return sum(black(fn((x+i*.12,y+j*.12)),0)for i in range(-5,6)for j in range(-5,6))/121
  for fn,x,y in[(A,20,5),(A,30,16),(K,20,5),(K,32,16)]:need(frac(fn,x,y)>.025,'actual material hatch')
  for fn,x,y in[(A,52,6),(A,122,5),(K,106,8)]:need(frac(fn,x,y)<.04,'actual unhatched longitudinal pin or vacant hole/pocket')
  tr=p.get_texttrace()
  def text(t,x,y,base=False):
   q=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15];need(len(q)==1,('actual addressed text',t,x,y))
   for c in q[0]['chars']:
    if chr(c[0]).isspace():continue
    bb=fitz.Rect(c[3]);px=p.get_pixmap(dpi=1200,clip=bb,colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected small physical glyph ink')
  for t,x,y in [('Положение А',205,35),('А-А',602,35),('Б-Б',602,155),('Положение Б. Те же поз. 2, 3',602,285),('160*',205,348.4),('70*',215,178.4),('1',257.5,148.5),('2',217.5,60.5),('3',97.5,70.5),('2',796,339.5),('3',796,304.5)]:text(t,x,y)
  for t,x,y in [('А',35,265),('А',375,265),('Б',35,293),('Б',375,293)]:text(t,x,y)
  for i,row in enumerate([('Положение','X упора','Y упора','X пальца','Y пальца','X торца'),('А','24','18','50','43','66'),('Б','94','18','120','43','136')]):
   for j,t in enumerate(row):text(t,(45,97,145,193,241,289,337)[j]/2+(45,97,145,193,241,289,337)[j+1]/2,408+11*i)
  for i,t in enumerate(['1. * Размеры для справок.','2. Положения А и Б — отдельные состояния','   перестановки одних и тех же поз. 2 и 3.','3. Состав изделия в спецификации один.','4. Траектория, посадки, удержание, нагрузки','   и технология не утверждены.','5. Учебный лист. Не для производства.']):text(t,652,450+9*i,True)
  # Rotated dimensions independently observed.
  for t,xy in [('70*',(388.2,260)),('42*',(388.2,88))]:
   q=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-xy[1])<1.5];need(len(q)==1,'vertical assembly dimension value')
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_mappings_2_to_1':5,'nominal_cut_arrows':4,'actual_position_leaders':5,'addressed_table_cells':18,'small_glyph_1200dpi':True,'aux':aux}
def check_spec(path,cc,oc):
 with fitz.open(path)as d:
  p=d[0];need(len(d)==1,'one separate specification');f=verify_form2(p,'СПУРВ.0348','Упор переставной учебный');_,_,_,rects=vectors(p);need(not any(eq(q,(20,5,90,19),.04)for q in rects),'no extra Form1 field26 in spec')
  def text(box):return ' '.join(p.get_text('words',clip=fitz.Rect(*(v*U for v in box)))[i][4]for i in range(len(p.get_text('words',clip=fitz.Rect(*(v*U for v in box))))))
  for i,(y,n)in enumerate(zip((60,76,92),('Плита с двумя установочными местами','Упор с интегральным установочным выступом','Палец со ступенью')),1):
   need(text((32,y,40,y+16))==str(i) and text((40,y,110,y+16))==f'СПУРВ.0348.00{i}'and text((110,y,173,y+16))==n and text((173,y,183,y+16))=='1','actual spec addressed position/designation/name/count')
  need(text((20,108,205,252))==''and text((40,36,110,44))=='СПУРВ.0348 СБ','no duplicate alternate BOM and actual doc row');need(not text((20,5,90,10)),'no extra field26 text')
 with open(cc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 names=['Плита с двумя установочными местами','Упор с интегральным установочным выступом','Палец со ступенью'];need(rows==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',f'СПУРВ.0348.00{i}',n,'1']for i,n in enumerate(names,1)],'actual spec CSV only three')
 with open(oc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 need(rows==[['Поз.','Вхождение XCAF','Определение','Обозначение','Кол.']]+[[str(i),n,de,f'СПУРВ.0348.00{i}','1']for i,(n,de)in enumerate(zip(IDS,DEFS),1)],'actual occurrence CSV only actual A')
 return f
def main():
 step=ROOT/'SPURV-0348.step';alt=ROOT/'alternate-B.step';pdf=ROOT/'SPURV-0348.pdf';spec=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv';d,e,g,m=check_model(step,alt);p=check_pdf(pdf,d,e,g);s=check_spec(spec,cc,oc);glyph=[review_layer_pair(v,v)for v in(pdf,spec)];need(all(not z['overlap_cases']for z in glyph),'actual glyph overlap');print('LIGHT PASS',p,s,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as ex:neg[name]=str(ex)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for state,mode in [('A','extra_stop'),('A','missing_pin'),('A','stop_shift'),('A','pin_shift'),('A','stop_rotate'),('A','base_shift'),('A','stop_bore_shift'),('A','stop_key_short'),('A','pin_long'),('A','key_depth'),('A','base_key_shift'),('A','base_bore_shift'),('B','stop_shift'),('B','pin_shift')]:
   f=td/'bad.step';make_model(f,state,mode);reject(state+'.STEP.'+mode,lambda:state_check(f,state))
  reject('alternate_A_as_B',lambda:state_check(step,'B'));reject('alternate_B_as_A',lambda:state_check(alt,'A'))
  for mode in ('base_unhatched_A','base_unhatched_K','pin_hatched','section_only_A','section_only_K','missing_A','reverse_A','missing_K','reverse_K','alternate_actual_A','both_B_main','wrong_alternate_caption','wrong_length','wrong_spacing','wrong_pos','wrong_B_table','wrong_note'):
   f=td/'bad.pdf';render(step,alt,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,d,e,g))
  for mode in('missing_part','duplicate_B_qty','duplicate_B_row','form2_wrong_designation','form2_org_placeholder','field26'):
   f=td/'bad.pdf';specification(f,mode);reject('SPEC.'+mode,lambda:check_spec(f,cc,oc))
  for tag,base,bb,fun in [('masked_cut',pdf,(437,108,475,131),lambda f:check_pdf(f,d,e,g)),('masked_B_label',pdf,(575,280,630,287),lambda f:check_pdf(f,d,e,g)),('masked_qty',spec,(175,78,181,83),lambda f:check_spec(f,cc,oc))]:
   f=td/'bad.pdf'
   with fitz.open(base)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(tag,lambda:fun(f))
  for tag,file,fn in [('BOM_duplicate_qty',cc,lambda f:check_spec(spec,f,oc)),('occurrence_duplicate_B',oc,lambda f:check_spec(spec,cc,f))]:
   f=td/'bad.csv';f.write_bytes(file.read_bytes()+file.read_bytes().splitlines()[-1]+b'\n');reject(tag,lambda:fn(f))
  raw=json.loads((ROOT/'requirements.json').read_text());raw['state_contract']['transforms_world_mm']['B']['O3_PIN'][0]=119;f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject('authority_B_mismatch',lambda:render(step,alt,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  for name,fn,src in [('repeat.pdf',lambda v:render(step,alt,v),pdf),('repeat-spec.pdf',specification,spec),('repeat.csv',spec_csv,cc),('repeat-occ.csv',occurrences_csv,oc)]:
   q=td/name;fn(q);need(sha(q)==sha(src),'exact replay '+name)
 report={'status':'pass','designation':'СПУРВ.0348','geometry':m,'pdf':p,'specification':s,'glyph':glyph,'negative_count':len(neg),'rejected_negatives':neg,'exact_pdf_replay':True,'exact_spec_csv_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'linked_sha256':{q.name:sha(q)for q in(alt,spec,cc,oc)},'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
