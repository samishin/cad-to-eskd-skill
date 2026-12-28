import json,math,hashlib,copy,tempfile,re,sys
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from renderer import render,authority
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.025):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t

def cadcheck():
 expected={'external':{10,14},'blind':{13.835/2},'pipe':{18.631/2}};out={}
 for k,rs in expected.items():
  s=cq.importers.importStep(str(ROOT/(k+'.step'))).val();need(s.isValid() and len(s.Solids())==1,'actual smooth single carrier')
  cyl=[];co=[]
  for f in s.Faces():
   a=BRepAdaptor_Surface(f.wrapped)
   if f.geomType()=='CYLINDER':
    g=a.Cylinder();cyl.append((g.Radius(),g.Axis().Direction().Coord(),f.BoundingBox().xmin,f.BoundingBox().xmax))
   elif f.geomType()=='CONE':
    g=a.Cone();co.append((abs(g.SemiAngle()),f.BoundingBox().xmin,f.BoundingBox().xmax))
   else:need(f.geomType()=='PLANE','no claimed helical surface')
  need({round(q[0],6) for q in cyl}=={round(q,6) for q in rs} and all(abs(abs(q[1][0])-1)<1e-8 for q in cyl),'actual smooth cylinder axis/radius')
  if k=='external':need(any(eq((r,a,b),(10,1.5,45),1e-5) for r,n,a,b in cyl) and any(eq((r,a,b),(14,45,60),1e-5) for r,n,a,b in cyl) and len(co)==1 and eq(co[0],(math.pi/4,0,1.5),1e-5),'actual shaft chamfer and smooth lengths')
  if k=='blind':need(eq(cyl[0][2:],(1.5,34),1e-5) and any(eq(q,(math.radians(59),34,34+13.835/2/math.tan(math.radians(59))),1e-5) for q in co),'actual cylindrical depth and cone distinct from thread authority')
  if k=='pipe':need(eq(cyl[0][2:],(0,32),1e-5) and len(co)==0,'actual through bore')
  out[k]={'cylinders':cyl,'cones':co,'step_sha256':sha(ROOT/(k+'.step')),'helical_geometry_proved':False}
 return out

def verify(path):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation and eq((p.rect.width/U,p.rect.height/U),(594,420)),'actual one A2 proof sheet')
 P=p.get_drawings();L=[];A=[];K=[]
 for x in P:
  w=(x.get('width') or 0)/U;dash=x.get('dashes') or '[] 0';pts=[]
  for it in x['items']:
   if it[0]=='l':a,b=(tuple(q/U for q in v) for v in it[1:]);L.append((a,b,w,dash));pts.extend((a,b))
  if x['type']=='f' and pts:A.append(pts)
  if any(it[0]=='c' for it in x['items']):K.append((x,w))
 pix=p.get_pixmap(matrix=fitz.Matrix(6,6),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def ink(q,r=1):
  x,y=(round(v*U*6) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<110
 def exact(a,b,w,dash=False):
  return any(abs(v-w)<.004 and ((eq(a,x) and eq(b,y)) or (eq(a,y) and eq(b,x))) and ((ds!='[] 0')==dash) for x,y,v,ds in L)
 def line(a,b,w,dash=False):
  need(exact(a,b,w,dash),('physical vector line, width and type',a,b,w,dash));l=math.dist(a,b)
  if not dash:
   need(all(ink((a[0]+(b[0]-a[0])*i/(n+1),a[1]+(b[1]-a[1])*i/(n+1))) for n in [max(1,math.ceil(l/1.5))] for i in range(1,n+1)),('raster visible line',a,b))
  else:
   xs=[(a[0]+(b[0]-a[0])*i/l,a[1]+(b[1]-a[1])*i/l) for i in np.arange(.6,l-.6,.3)]
   need(sum(ink(z) for z in xs)/max(1,len(xs))<.96,'hidden physical gaps')
 def arrow(t,d):
  dx,dy=d;l=math.hypot(dx,dy);dx/=l;dy/=l;base=(t[0]-2.7*dx,t[1]-2.7*dy);expected=[t,(base[0]-.55*dy,base[1]+.55*dx),(base[0]+.55*dy,base[1]-.55*dx)]
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in A),('actual arrow address',t,d))
 def dim(a,b):
  line(a,b,.30);arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]))
 # Actual circle paths (Bezier points and independent angular coverage), not text inference.
 def point(c,r,ang):return(c[0]+r*math.cos(math.radians(ang)),c[1]-r*math.sin(math.radians(ang)))
 def circles(c,rfull,rthin,other=(),hatched=False):
  actual=[]
  for dr,w in K:
   cc=[]
   for it in dr['items']:
    if it[0]!='c':continue
    q=np.array([[v.x/U,v.y/U] for v in it[1:]])
    pts=np.array([(1-t)**3*q[0]+3*t*(1-t)**2*q[1]+3*t*t*(1-t)*q[2]+t**3*q[3] for t in np.linspace(0,1,65)])
    cc.extend(pts.tolist())
   if not cc:continue
   rr=np.linalg.norm(np.array(cc)-c,axis=1);r=float(np.median(rr))
   if r<2 or r>16 or np.max(np.abs(rr-r))>.025:continue
   ang=np.degrees(np.unwrap(np.arctan2(c[1]-np.array(cc)[:,1],np.array(cc)[:,0]-c[0])))
   span=float(np.sum(np.abs(np.diff(ang))));actual.append((r,w,span,np.mod(ang,360)))
  need(len(actual)==2+len(other),('no extra end circles, ordinary chamfer omitted',c,[(q[0],q[1],q[2]) for q in actual]))
  records=[]
  for radius,w,span in [(rfull,.60,360),(rthin,.30,270)]+[(r,.60,360) for r in other]:
   hits=[q for q in actual if abs(q[0]-radius)<.025 and abs(q[1]-w)<.004 and abs(q[2]-span)<1]
   need(len(hits)==1,('end actual radius, width, arc coverage',c,radius,w,span,[(q[0],q[1],q[2]) for q in actual]));angs=hits[0][3]
   visible=0;gap=0;rs=[]
   for z in range(10,360,10):
    if z%90 in (0,10,80):continue
    delta=float(np.min(np.abs((angs-z+180)%360-180)))
    if delta<1.6:
     need(ink(point(c,radius,z)),('visible actual arc ink',c,radius,z));visible+=1
     if not hatched:
      measured=sum(ink(point(c,radius+dr,z),0) for dr in np.arange(-.50,.501,.025))*.025;rs.append(measured)
    elif delta>7 and span==270 and not hatched:
     need(not ink(point(c,radius,z),0),('physical blank opening',c,radius,z));gap+=1
   if not hatched:need(rs and abs(float(np.median(rs))-w)<.15,('raster line width',c,radius,rs))
   if span==270 and not hatched:need(gap>=3,'physically visible gap')
   records.append({'radius_mm':radius,'width_mm':w,'actual_span_deg':hits[0][2],'visible_ink_probes':visible,'white_gap_probes':gap,'raster_median_width_mm':float(np.median(rs)) if rs else None})
  return records
 arcs={'external_end':circles((210,74),10,17.546/2,(14,)),'external_section':circles((310,74),10,17.546/2,hatched=True),'blind_end':circles((210,200),13.835/2,8),'pipe_end':circles((210,330),18.631/2,20.955/2)}
 # external actual main vs thin flank, boundary to major and true runout, overlap with chamfer.
 x,y=85,74;ri=17.546/2
 for sg in (-1,1):
  line((x+1.5,y+sg*10),(x+45,y+sg*10),.60);line((x,y+sg*8.5),(x+1.5,y+sg*10),.60)
  line((x,y+sg*ri),(x+28,y+sg*ri),.30);line((x+28,y+sg*ri),(x+31,y+sg*10),.30)
 line((113,64),(113,84),.60);dim((64,64),(64,84));dim((85,107),(113,107));line((108,96),(132,96),.30);arrow((113,96),(1,0));arrow((116,96),(-1,0))
 # blind true inner main, outer thin, full thread boundary and depth cone independent.
 x,y=85,200;ri=13.835/2;rm=8;ent=ri+1.5;start=x+ent-rm;tip=ri/math.tan(math.radians(59))
 for sg in (-1,1):
  line((x+1.5,y+sg*ri),(x+34,y+sg*ri),.60);line((x+34,y+sg*ri),(x+34+tip,y),.60);line((start,y+sg*rm),(x+22,y+sg*rm),.30)
 line((107,192),(107,208),.60);dim((63,192),(63,208));dim((85,239),(107,239));dim((85,250),(119,250))
 # hidden major/minor and boundary uniformly thin and dashed; inspect actual dash geometry and raster gaps.
 for sg in (-1,1):
  line((301.5,y+sg*ri),(334,y+sg*ri),.30,True);line((300+ent-rm,y+sg*rm),(322,y+sg*rm),.30,True)
 line((322,192),(322,208),.30,True)
 # G leader to thick visible minor contour, not diameter dimension or thin major line.
 ri=18.631/2;rm=20.955/2
 for sg in(-1,1):line((85,330+sg*ri),(117,330+sg*ri),.60);line((85,330+sg*rm),(117,330+sg*rm),.30)
 tip=(103,330-ri);line(tip,(135,332),.30);line((135,332),(180,332),.30);arrow(tip,(tip[0]-135,tip[1]-332))
 # Material hatch through the thin-to-thick gap, plus vacancy beyond main boundary.
 # Raster walks sample many points away from both outlines and dimension lines.
 external_hits=sum(ink(point((310,74),9.35,z),0) for z in np.arange(7,360,1) if min(z%90,90-z%90)>5)
 need(external_hits>25,'shaft hatch reaches major line, not thin minor')
 blind_hits=sum(ink((q,192.53),0) for q in np.arange(90,105,.10));need(blind_hits>8,'hole hatch reaches minor line through thin-major region')
 pipe_hits=sum(ink((q,320.05),0) for q in np.arange(88,100,.10));need(pipe_hits>5,'pipe hatch reaches minor line')
 for q in [(94,197),(97,203),(114,196),(114,204),(99,327),(99,333)]:need(not ink(q,0),('material hatch must not enter bore',q))
 tr=p.get_texttrace()
 for text,xy in [('M20×2-6g',(61.298,74)),('28',(99.001,104.498)),('3',(125,93.498)),('M16-6H-LH',(46.5,182.598)),('22',(96.001,236.498)),('34',(101.999,247.498)),('G1/2-A',(157.499,329.598))]:
  h=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])==text and eq(tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.32)];need(len(h)==1,('addressed designations and lengths',text,xy));x0,y0,x1,y1=[round(q*6) for q in h[0]['bbox']];need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'text physical ink')
 return {'arc_groups':arcs,'hatch_gap_ink_counts':[int(external_hits),int(blind_hits),int(pipe_hits)],'actual_hidden_equal_width_mm':.30,'addressed_dimension_count':7,'thread_parameters_from_step':False}

def main():
 pdf=ROOT/'thread-proof.pdf';c=cadcheck();p=verify(pdf);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'glyph physical overlap');print('LIGHT',p,g,flush=True)
 if '--light' in sys.argv:return
 neg={};positives=[]
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);f=td/'test.pdf';render(f,'alternate_gap');positives.append({'alternate_gap':verify(f)})
  for mode in ('external_full_arc','external_half_arc','external_short_arc','external_missing_arc','external_swap_end','external_swap_width','external_chamfer_end','external_wrong_flank_radius','external_no_chamfer_cross','external_flank_thick','external_full_includes_runout','missing_runout','external_missing_boundary','external_boundary_minor','external_boundary_thin','metric_to_minor_external','external_section_swap_end','external_hatch_to_minor','blind_full_arc','blind_swap_end','blind_swap_width','blind_chamfer_end','blind_minor_thin','blind_major_thick','blind_thread_to_drill','blind_missing_boundary','blind_boundary_minor','metric_to_minor_internal','blind_depth_to_tip','blind_hatch_to_major','hidden_swapped_width','hidden_missing_major','hidden_solid_major','hidden_missing_boundary','pipe_full_arc','pipe_swap_end','pipe_major_thick','pipe_wrong_diameter_label','pipe_wrong_anchor'):
   render(f,mode)
   try:verify(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
   print('rejected',mode,flush=True)
  for mode,bb in [('masked_arc',(201,65,205,69)),('masked_boundary',(106.7,196,107.3,198)),('masked_g_label',(145,326,169,333))]:
   doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(v*U for v in bb)),fill=(1,1,1),color=None,overlay=True);mf=td/(mode+'.pdf');doc.save(mf);doc.close()
   try:verify(mf)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  auth=json.loads((ROOT/'requirements.json').read_text());an={}
  for mode in ('missing_authority','wrong_edition','wrong_hash','wrong_designation','unknown_field','duplicate_record','wrong_pitch','manufacturing_true'):
   a=copy.deepcopy(auth)
   if mode=='missing_authority':a.pop('authority')
   elif mode=='wrong_edition':a['edition']='ГОСТ Р 2.311-2026'
   elif mode=='wrong_hash':a['records'][0]['step_sha256']='0'*64
   elif mode=='wrong_designation':a['records'][0]['designation']='M20-6g'
   elif mode=='unknown_field':a['records'][0]['suggested_pitch']=2
   elif mode=='duplicate_record':a['records'][1]=a['records'][0]
   elif mode=='wrong_pitch':a['records'][1]['pitch_mm']=1.5
   elif mode=='manufacturing_true':a['manufacturing_release_allowed']=True
   out=td/(mode+'.pdf')
   try:render(out,req=a)
   except AssertionError:need(not out.exists(),'no PDF on absent authority');an[mode]='rejected before output'
   else:raise AssertionError('authority FALSE PASS '+mode)
  render(f);need(sha(f)==sha(pdf),'PDF exact repeat')
 report={'status':'passed','cad':c,'pdf':p,'glyph':g,'positive_alternate_gap':True,'pdf_negatives':neg,'pdf_negative_count':len(neg),'authority_negatives':an,'authority_negative_count':len(an),'exact_pdf_replay':True,'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'counts_toward_target':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),len(an),report['pdf_sha256'])
if __name__=='__main__':main()
