"""Bounded third migration: actual cut roles, not universal drawing normcontrol."""
from pathlib import Path
import hashlib,json,math,tempfile,io
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
import fitz,numpy as np
from live_cut_terminal import key,xy,textkey,band,tri,rect_crop,raster_diff_outside,need,sha,U,HEAD,ANGLE,SHAFT,STEM,inspect
from live_cut_geometry import CutTerminal
POLICY='source-addressed-cut-terminal-mixed-a2-v1'
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def expected(profile,g):
 out=[]
 def put(label,tip,u,d,edge,shift=0):
  z=CutTerminal(label+':'+str(len(out)),tip,u,d,shift,.8);p=z.paper()['tip'];a=add(p,d,-23 if d[1]<-.1 else -17 if d[1]>.1 else -21)
  if abs(d[0])>.1:a=add(a,(0,1),2.)
  out.append((z,label,a,edge))
 if profile=='bearing_cup':
  for s in (-1,1):put('А',(128+s*(2*g['front']+(7 if s>0 else 8)),141),(s,0),(0,1),(128+s*2*g['front'],141))
 elif profile=='dovetail_guide':
  L=g['size']['length'];w=g['size']['base'];bx=63+2*g['B_station_mm']
  for s,x in [(-1,63),(1,63+2*L)]:put('А',(x+12*s,103),(s,0),(0,1),(x,103))
  for s in (-1,1):put('Б',(bx,103+s*(w+7)),(0,s),(1,0),(bx,103+s*w))
 elif profile=='arc_slot_plate':
  r=g['size_mm']['outer_dia'];fx=2*g['size_mm']['flat_x'];cx,cy=145,235
  for port,lab in zip(g['ports'],('А','Б')):
   yy=-2*port['y'];xx=math.sqrt(r*r-yy*yy)
   for s,x,edge_x in [(-1,28,cx-xx),(1,267,cx+min(xx,fx))]:put(lab,(x,cy+yy),(s,0),(0,-1),(edge_x,cy+yy))
  th=math.radians(g['theta_section_deg']);u=(math.cos(th),-math.sin(th));d=(-math.sin(th),-math.cos(th))
  for s,shift in [(-1,6),(1,4)]:
   v=tuple(s*a for a in u);reach=min(r,fx/v[0]) if v[0]>0 else r;put('В',add((cx,cy),v,r+9),v,d,add((cx,cy),v,reach),shift)
 else:raise ValueError('unsupported profile')
 return out
def draw_roles(s,g,profile,mutation=''):
 for z,label,a,edge in expected(profile,g):
  p=z.paper();q=p['tip'];u=p['outward'];d=p['look'];bad=mutation if z.address.endswith(':0')else ''
  if bad in ('cut','reverse_cut','wrong_role'):d=tuple(-x for x in d)
  if bad=='wrong_plane':q=add(q,d,1);p=dict(p,outer=add(p['outer'],d,1),inner=add(p['inner'],d,1))
  if bad=='short':p=dict(p,inner=add(q,u,-3))
  if bad=='wrong_offset':p=dict(p,outer=add(q,u,4),inner=add(q,u,-4.2))
  s.line(p['outer'],p['inner'],.8);tail=add(q,d,-SHAFT);s.line(tail,q,STEM);b=add(q,d,-HEAD);h=HEAD*math.tan(math.radians(ANGLE/2));n=(-d[1],d[0]);s.poly([q,add(b,n,h),add(b,n,-h)],fill=1);s.text(*a,label,7)
def dist(p,a,b):
 v=tuple(y-x for x,y in zip(a,b));m=dot(v,v)
 t=max(0,min(1,dot(tuple(x-y for x,y in zip(p,a)),v)/m))if m else 0
 return math.dist(p,add(a,v,t))
def contour_witness(page,profile,g,edge):
 if profile=='bearing_cup':
  c=(128,141);r=2*g['front'];want=(c[0]-r,c[1]-r,c[0]+r,c[1]+r);hits=[]
  for i,p in enumerate(page.get_drawings()):
   if p.get('color')==(0.,0.,0.) and abs((p.get('width')or 0)/U-.6)<.004 and len(p['items'])==4 and all(k[0]=='c' for k in p['items']) and max(abs(x/U-y)for x,y in zip(p['rect'],want))<.035:hits.append(i)
  need(len(hits)==1,'actual end view contour circle');return hits
 hits=[]
 for i,p in enumerate(page.get_drawings()):
  if p.get('color')!=(0.,0.,0.) or abs((p.get('width')or 0)/U-.6)>.004:continue
  for obj in p['items']:
   if obj[0]=='l':a,b=map(xy,obj[1:]);segments=[(a,b)]
   elif obj[0]=='re':q=obj[1];r=[xy(q.tl),xy(q.tr),xy(q.br),xy(q.bl)];segments=list(zip(r,r[1:]+r[:1]))
   else:continue
   if any(dist(edge,a,b)<.08 for a,b in segments):hits.append(i)
 need(hits,('actual same-view outer contour at addressed plane',profile,edge));return sorted(set(hits))
def render_args(profile,path,step,g,r,**kw):
 if profile=='bearing_cup':from bearing_cup_live import draw
 elif profile=='dovetail_guide':from dovetail_guide_live import draw
 else:from arc_slot_live import render;return render(step,path,g,r,**kw)
 return draw(path,g,r,**kw)
def source_hashes(profile):
 route='arc_slot' if profile=='arc_slot_plate' else profile
 names=['live_cut_third3.py','live_cut_terminal.py','live_cut_geometry.py','live_cut_v7_pinned.py','pdf_glyph_collision_screen.py','assembly_sheet.py','eccentric_bush_live.py','centerlines.py','form1_layout.py','drawing_numbers.py',route+'_live.py',route+'_live_geometry.py',route+'_live_contract.py']
 if route=='arc_slot':names+=['section_geometry.py']
 return {n:sha(Path(__file__).with_name(n))for n in sorted(set(names))}
def receipt(path,step,g,r,profile):
 with tempfile.TemporaryDirectory()as d:
  bg=Path(d)/'background.pdf';render_args(profile,bg,step,g,r,live_hidden=True);a=audit(path,g,profile,bg)
 a['source_file_sha256']=source_hashes(profile);a['source_authority']=r;return a
def audit(pdf,g,profile,background):
 """Source role geometry and exact actual vector/physical raster, with independent
 background generated without selected cut roles. Never general PDF recognition."""
 roles=expected(profile,g)
 with fitz.open(pdf)as doc,fitz.open(background)as bg:
  need(len(doc)==len(bg)==1 and doc[0].rect==bg[0].rect,'one physical page');page=doc[0];back=bg[0]
  paths=page.get_drawings();bpaths=back.get_drawings();tr=page.get_texttrace();bt=back.get_texttrace();seen=set();labels=set();out=[];boxes=[]
  fonts=[v for v in page.get_fonts()if 'osifont-italic' in v[3].lower()];need(len(fonts)==1,'unique embedded drawing font');font=TTFont(io.BytesIO(doc.extract_font(fonts[0][0])[3]));gs=font.getGlyphSet();em=font['head'].unitsPerEm
  main=[]
  for role,label,anchor,edge in roles:
   p=role.paper();need(role.check_main_width(.6),'same-view width');t=p['tip'];d=p['look'];u=p['outward'];near=1 if dot(u,(-d[1],d[0]))>0 else -1
   r,keys=inspect(page,{'id':role.address,'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':STEM,'tick_width_mm':p['width'],'near_tick_end_sign':near})
   need(not r['issues'] and len(keys)==3,('physical role',role.address,r['issues']));ii={k[1]for k in keys};need(len(ii)==3 and not seen&ii,'unique physical role paths');seen|=ii
   for k,v in [('tick_length_mm',8.2),('tick_tip_offset_mm',2.5),('tick_actual_shaft_offset_mm',2.5),('head_mm',HEAD),('angle_deg',ANGLE),('free_shaft_mm',SHAFT-HEAD)]:need(abs(r[k]-v)<(.04 if k=='angle_deg'else .003),('actual role exact',role.address,k,r[k]))
   a,b=tuple(r['tick_near_endpoint_mm']),tuple(r['tick_far_endpoint_mm']);q=tuple(r['actual_tip_mm']);tail=tuple(r['actual_shaft_far_mm'])
   main.append({'id':role.address,'edge_mm':edge,'physical_path_indices':contour_witness(page,profile,g,edge),'width_mm':.6});clearance=min(dot(tuple(v-w for v,w in zip(q0,edge)),u)for q0 in (a,b))
   need(clearance>p['width']/2+.25+.1,('tick contour clearance',role.address,clearance))
   matches=[(i,x)for i,x in enumerate(tr)if ''.join(chr(c[0])for c in x['chars'])==label and abs((x['bbox'][0]+x['bbox'][2])/2/U-anchor[0])<.5 and abs(x['chars'][0][2][1]/U-anchor[1])<.12]
   need(len(matches)==1 and matches[0][0]not in labels,('actual cut label address',role.address));li,lt=matches[0];labels.add(li);lb=tuple(v/U for v in lt['bbox'])
   need(len(lt['chars'])==1 and tuple(lt['dir'])==(1.,0.),'single upright glyph');_,gid,origin,_=lt['chars'][0];pen=BoundsPen(gs);gs[font.getGlyphName(gid)].draw(pen);x0,y0,x1,y1=pen.bounds;sc=lt['size']/em;gb=tuple(v/U for v in (origin[0]+x0*sc,origin[1]-y1*sc,origin[0]+x1*sc,origin[1]-y0*sc));lb=(min(lb[0],gb[0]),min(lb[1],gb[1]),max(lb[2],gb[2]),max(lb[3],gb[3]))
   headidx=next(k[1]for k in keys if k[0]=='head');verts=[]
   for item in paths[headidx]['items']:
    for v in item[1:]:
     x=xy(v)
     if not any(math.dist(x,y)<.001 for y in verts):verts.append(x)
   need(len(verts)==3,'triangle vertices')
   box=(min(a[0],b[0],tail[0],lb[0])-.5,min(a[1],b[1],tail[1],lb[1])-.5,max(a[0],b[0],tail[0],lb[2])+.5,max(a[1],b[1],tail[1],lb[3])+.5)
   boxes.append(box);X,Y,img,px=rect_crop(page,box);XX,YY,other,bpx=rect_crop(back,box);need((px.x,px.y,px.width,px.height)==(bpx.x,bpx.y,bpx.width,bpx.height),'raster align')
   # New logical marker envelope vs source background; allow only independently
   # addressed flange collinear source centerline on inward side.
   tmask=band(X,Y,a,b,p['width'],.12);smask=band(X,Y,tail,q,STEM,.12);hmask=tri(X,Y,verts,.10);glyphbox=(X>=lb[0])&(X<=lb[2])&(Y>=lb[1])&(Y<=lb[3])
   allowed=(np.abs((X-t[0])*d[0]+(Y-t[1])*d[1])<=.14)&(((X-t[0])*u[0]+(Y-t[1])*u[1])<0)&tmask if profile=='bearing_cup' or (profile=='dovetail_guide' and label=='А') else np.zeros(img.shape,bool)
   overlap=int(((other<140)&(tmask|smask|hmask|glyphbox)&~allowed).sum());need(overlap==0,('actual unrelated background ink in cut/label role',role.address,overlap))
   core=band(X,Y,a,b,p['width']-.16,-.12);need(core.sum()>100 and np.all(img[core]<140),'actual full cut tick core')
   need(((img<140)&glyphbox).sum()>100,'actual letter glyph visible')
   out.append({**r,'outward_vector':u,'actual_label_bbox_mm':lb,'embedded_glyph_outline_bbox_mm':gb,'actual_label_role':label,'actual_main_width_mm':.6,'contour_clearance_centerline_mm':clearance,'other_background_role_ink_pixels':overlap,'collinear_source_axis_ink_pixels':int(((other<140)&allowed).sum()),'strict_tick_dark_pixels':int(core.sum())})
  need([key(p,('seqno',))for i,p in enumerate(paths)if i not in seen]==[key(p,('seqno',))for p in bpaths],'non-cut source vector path mismatch')
  need([textkey(t)for i,t in enumerate(tr)if i not in labels]==[textkey(t)for t in bt],'non-cut source text mismatch')
  locality=[raster_diff_outside(page,back,boxes,dpi)for dpi in(300,600)]
 return {'policy':POLICY,'scope':'selected source-derived A2 distinct physical cut roles; adoption of Fig14 style; no universal or production claim','pdf_sha256':sha(pdf),'geometry_canonical_sha256':hashlib.sha256(json.dumps({k:v for k,v in g.items()if k!='requirements'},sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source_step_sha256':g['step_sha256'],'source_main_contour':main,'physical_roles':out,'source_background_sha256':sha(background),'noncut_vector_and_text_replay_exact':True,'noncut_actual_raster_locality':locality,'manufacturing_release_allowed':False,'complete_normative_review':False}
def verify_package(out,profile,files):
 g=json.loads((out/'geometry.json').read_text());r=json.loads((out/'requirements.json').read_text());stored=json.loads((out/'acceptance.json').read_text());step=out/'source.step';need(g.get('step_sha256')==files['source.step']==r.get('step_sha256') and stored.get('requirements_sha256')==files['requirements.json'] and stored.get('release_allowed') is False and stored.get('pdf_sha256')==files['drawing.pdf'],'source authority mismatch');prior=stored.get('live_cut_terminal');need(isinstance(prior,dict)and prior.get('policy')==POLICY and prior.get('source_file_sha256')==source_hashes(profile),'missing or stale live cut source receipt; regenerate')
 with tempfile.TemporaryDirectory()as d:
  p=Path(d)/'replay.pdf';render_args(profile,p,step,g,r);need(p.read_bytes()==(out/'drawing.pdf').read_bytes(),'exact replay mismatch')
  fresh=receipt(out/'drawing.pdf',step,g,r,profile);need(json.loads(json.dumps(fresh,ensure_ascii=False))==prior,'fresh physical receipt mismatch')
 return True
