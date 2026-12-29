"""Bounded fourth migration: actual cut roles, not universal drawing normcontrol."""
from pathlib import Path
import hashlib,json,math,tempfile,io
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
import fitz,numpy as np
from live_cut_terminal import key,xy,textkey,band,tri,rect_crop,raster_diff_outside,need,sha,U,HEAD,ANGLE,SHAFT,STEM,inspect
from live_cut_geometry import CutTerminal
POLICY='source-addressed-cut-terminal-shaft-plate-a2-a1-v1'
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def expected(profile,g):
 out=[]
 def put(label,tip,u,d,edge,shift=0):
  z=CutTerminal(label+':'+str(len(out)),tip,u,d,shift,.8 if profile=='opposed_inner_cone_spindle' else .65);p=z.paper()['tip'];a=add(p,d,-23 if d[1]<-.1 else -17 if d[1]>.1 else -21)
  if abs(d[0])>.1:a=add(a,(0,1),2.)
  if profile=='spherical_plate' and label=='Б':a=add(p,d,-33)
  if profile=='spherical_plate' and label=='В':a=add(p,d,-19)
  if profile=='opposed_inner_cone_spindle' and label=='Б' and u[1]<0:a=add(a,(0,1),-2.)
  out.append((z,label,a,edge))
 if profile=='spherical_plate':
  z=g['size_mm'];L,W,C=z['length'],z['width'],z['corner_cut'];cx,cy=150,160
  for s in (-1,1):
   for yy,d,lab in ((cy,-1,'А'),(cy-2*g['ports'][0]['y'],-1,'Б'),(cy-2*g['ports'][1]['y'],1,'В')):
    edge=cx+s*L
    if s>0:edge-=max(0,cy-W+2*C-yy)
    put(lab,(cx+s*(L+8),yy),(s,0),(0,d),(edge,yy))
 elif profile=='dual_cone_shaft':
  E=65+2*g['stations_mm']['x6']
  for lab,yy,d in (('А',225,-1),('Б',92,1)):
   for s,x in ((-1,65),(1,E)):put(lab,(x+s*18,yy),(s,0),(0,d),(x,yy),21 if lab=='А'and s<0 else 0)
 elif profile=='opposed_inner_cone_spindle':
  from opposed_inner_cone_spindle_live_geometry import get_radius
  p=g['nominals'];E=65+2*p['length'];bx=65+2*g['removed_section_x'];rr=get_radius(p,g['removed_section_x']);top=min(rr,p['flat_z']) if p['flat_x']<g['removed_section_x']<p['flat_x']+p['flat_l'] else rr
  for s,x in ((-1,65),(1,E)):put('А',(x+s*13,355),(s,0),(0,-1),(x,355),3)
  for s,yy,e,shift in ((-1,95,150-2*top,0),(1,205,150+2*rr,2)):put('Б',(bx,yy),(0,s),(-1,0),(bx,e),shift)
 else:raise ValueError('unsupported profile')
 return out
def stem(profile):return .30 if profile=='opposed_inner_cone_spindle' else .25
def draw_roles(s,g,profile,mutation=''):
 for z,label,a,edge in expected(profile,g):
  p=z.paper();q=p['tip'];u=p['outward'];d=p['look'];bad=mutation if z.address.endswith(':0')else ''
  if bad in ('cut','reverse_cut','wrong_trace','wrong_role'):d=tuple(-x for x in d)
  if bad=='wrong_plane':q=add(q,d,1);p=dict(p,outer=add(p['outer'],d,1),inner=add(p['inner'],d,1))
  if bad=='short':p=dict(p,inner=add(q,u,-3))
  if bad=='wrong_offset':p=dict(p,outer=add(q,u,4),inner=add(q,u,-4.2))
  s.line(p['outer'],p['inner'],p['width']);tail=add(q,d,-SHAFT);s.line(tail,q,stem(profile));b=add(q,d,-HEAD);h=HEAD*math.tan(math.radians(ANGLE/2));n=(-d[1],d[0]);s.poly([q,add(b,n,h),add(b,n,-h)],fill=1);s.text(*a,label,4 if mutation=='small_label' else 7)
def dist(p,a,b):
 v=tuple(y-x for x,y in zip(a,b));m=dot(v,v)
 t=max(0,min(1,dot(tuple(x-y for x,y in zip(p,a)),v)/m))if m else 0
 return math.dist(p,add(a,v,t))
def contour_witness(page,profile,g,edge):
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
 if profile=='spherical_plate':from spherical_plate_live import render
 elif profile=='dual_cone_shaft':from dual_cone_shaft_live import render
 else:from opposed_inner_cone_spindle_live import render
 if profile=='opposed_inner_cone_spindle' and 'mutation' in kw:kw['mut']=kw.pop('mutation')
 return render(step,path,g,r,**kw)
def source_hashes(profile):
 route=profile
 names=['live_cut_fourth3.py','live_cut_terminal.py','live_cut_geometry.py','live_cut_v7_pinned.py','pdf_glyph_collision_screen.py','assembly_sheet.py','eccentric_bush_live.py','arc_slot_live.py','centerlines.py','form1_layout.py','drawing_numbers.py','section_geometry.py',route+'_live.py',route+'_live_geometry.py',route+'_live_contract.py']
 if profile=='opposed_inner_cone_spindle':names+=['opposed_inner_cone_spindle_sheet.py','opposed_inner_cone_spindle_form1.py','opposed_inner_cone_spindle_field26.py','opposed_inner_cone_spindle_aux.py','roughness_symbol.py','pdf_paper_line_width_screen.py','pdf_text_normcheck.py']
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
   r,keys=inspect(page,{'id':role.address,'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':stem(profile),'tick_width_mm':p['width'],'near_tick_end_sign':near})
   need(not r['issues'] and len(keys)==3,('physical role',role.address,r['issues']));ii={k[1]for k in keys};need(len(ii)==3 and not seen&ii,'unique physical role paths');seen|=ii
   for k,v in [('tick_length_mm',8.2),('tick_tip_offset_mm',2.5),('tick_actual_shaft_offset_mm',2.5),('head_mm',HEAD),('angle_deg',ANGLE),('free_shaft_mm',SHAFT-HEAD)]:need(abs(r[k]-v)<(.04 if k=='angle_deg'else .003),('actual role exact',role.address,k,r[k]))
   a,b=tuple(r['tick_near_endpoint_mm']),tuple(r['tick_far_endpoint_mm']);q=tuple(r['actual_tip_mm']);tail=tuple(r['actual_shaft_far_mm'])
   main.append({'id':role.address,'edge_mm':edge,'physical_path_indices':contour_witness(page,profile,g,edge),'width_mm':.6});clearance=min(dot(tuple(v-w for v,w in zip(q0,edge)),u)for q0 in (a,b))
   need(clearance>p['width']/2+.25+.1,('tick contour clearance',role.address,clearance))
   matches=[(i,x)for i,x in enumerate(tr)if ''.join(chr(c[0])for c in x['chars'])==label and abs((x['bbox'][0]+x['bbox'][2])/2/U-anchor[0])<.5 and abs(x['chars'][0][2][1]/U-anchor[1])<.12]
   need(len(matches)==1 and matches[0][0]not in labels,('actual cut label address',role.address));li,lt=matches[0];labels.add(li);lb=tuple(v/U for v in lt['bbox'])
   need(len(lt['chars'])==1 and tuple(lt['dir'])==(1.,0.),'single upright glyph');_,gid,origin,_=lt['chars'][0];pen=BoundsPen(gs);gs[font.getGlyphName(gid)].draw(pen);x0,y0,x1,y1=pen.bounds;sc=lt['size']/em;need(abs((y1-y0)*sc/U-7)<.13,'actual physical cut label height');gb=tuple(v/U for v in (origin[0]+x0*sc,origin[1]-y1*sc,origin[0]+x1*sc,origin[1]-y0*sc));lb=(min(lb[0],gb[0]),min(lb[1],gb[1]),max(lb[2],gb[2]),max(lb[3],gb[3]))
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
   tmask=band(X,Y,a,b,p['width'],.12);smask=band(X,Y,tail,q,stem(profile),.12);hmask=tri(X,Y,verts,.10);glyphbox=(X>=lb[0])&(X<=lb[2])&(Y>=lb[1])&(Y<=lb[3])
   allowed=(np.abs((X-t[0])*d[0]+(Y-t[1])*d[1])<=.14)&(((X-t[0])*u[0]+(Y-t[1])*u[1])<0)&tmask if profile=='dual_cone_shaft' or (profile=='spherical_plate' and label=='А') else np.zeros(img.shape,bool)
   overlap=int(((other<140)&(tmask|smask|hmask|glyphbox)&~allowed).sum());need(overlap==0,('actual unrelated background ink in cut/label role',role.address,overlap))
   core=band(X,Y,a,b,p['width']-.16,-.12);need(core.sum()>100 and np.all(img[core]<140),'actual full cut tick core')
   need(((img<140)&glyphbox).sum()>100,'actual letter glyph visible')
   out.append({**r,'outward_vector':u,'actual_label_bbox_mm':lb,'embedded_glyph_outline_bbox_mm':gb,'actual_label_role':label,'actual_main_width_mm':.6,'contour_clearance_centerline_mm':clearance,'other_background_role_ink_pixels':overlap,'collinear_source_axis_ink_pixels':int(((other<140)&allowed).sum()),'strict_tick_dark_pixels':int(core.sum())})
  need([key(p,('seqno',))for i,p in enumerate(paths)if i not in seen]==[key(p,('seqno',))for p in bpaths],'non-cut source vector path mismatch')
  need([textkey(t)for i,t in enumerate(tr)if i not in labels]==[textkey(t)for t in bt],'non-cut source text mismatch')
  locality=[raster_diff_outside(page,back,boxes,dpi)for dpi in(300,600)]
 return {'policy':POLICY,'scope':'selected source-derived A2/A1 physical cut roles; adoption of Fig14 style; no universal or production claim','pdf_sha256':sha(pdf),'geometry_canonical_sha256':hashlib.sha256(json.dumps({k:v for k,v in g.items()if k!='requirements'},sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source_step_sha256':g['step_sha256'],'source_main_contour':main,'physical_roles':out,'source_background_sha256':sha(background),'noncut_vector_and_text_replay_exact':True,'noncut_actual_raster_locality':locality,'manufacturing_release_allowed':False,'complete_normative_review':False}
def verify_package(out,profile,files):
 g=json.loads((out/'geometry.json').read_text());r=json.loads((out/'requirements.json').read_text());stored=json.loads((out/'acceptance.json').read_text());step=out/'source.step';need(g.get('step_sha256')==files['source.step']==r.get('step_sha256') and stored.get('requirements_sha256')==files['requirements.json'] and stored.get('release_allowed') is False and stored.get('pdf_sha256')==files['drawing.pdf'],'source authority mismatch');prior=stored.get('live_cut_terminal');need(isinstance(prior,dict)and prior.get('policy')==POLICY and prior.get('source_file_sha256')==source_hashes(profile),'missing or stale live cut source receipt; regenerate')
 with tempfile.TemporaryDirectory()as d:
  p=Path(d)/'replay.pdf';render_args(profile,p,step,g,r);need(p.read_bytes()==(out/'drawing.pdf').read_bytes(),'exact replay mismatch')
  fresh=receipt(out/'drawing.pdf',step,g,r,profile);need(json.loads(json.dumps(fresh,ensure_ascii=False))==prior,'fresh physical receipt mismatch')
 return True
def strip_layout(texts,lines,arrows,marks):
 """Remove only exact historic role primitives, not other .65 lines or arrows."""
 texts=list(texts);lines=list(lines);arrows=list(arrows)
 for (x,y),d,label in marks:
  old=[((x-2.5,y),(x+2.5,y),.65),((x,y-d[1]*9),(x,y),.22)];a=(x,y-d[1]*17)
  for p,q,w in old:
   matches=[i for i,(u,v,t)in enumerate(lines)if abs(t-w)<1e-8 and ((u==p and v==q)or(u==q and v==p))];need(len(matches)==1,('legacy cut primitive address',p,q,w));lines.pop(matches[0])
  idx=[i for i,(p,v)in enumerate(arrows)if p==(x,y)and v==d];need(len(idx)==1,'legacy cut arrow address');arrows.pop(idx[0])
  idx=[i for i,t in enumerate(texts)if t[0]==label and t[1]==a and t[4]==7];need(len(idx)==1,'legacy cut label address');texts.pop(idx[0])
 return texts,lines,arrows
def strip_opposed(z):
 z={k:list(v) if isinstance(v,list) else v for k,v in z.items()}
 for (x,y),d,label in z['marks']:
  dx,dy=d;a=(x-18*dx,y-18*dy+(3 if dx else 0))
  for p,q,w in [((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),((x-12*dx,y-12*dy),(x,y),.30)]:
   idx=[i for i,(u,v,t)in enumerate(z['lines'])if abs(t-w)<1e-8 and ((u==p and v==q)or(u==q and v==p))];need(len(idx)==1,'legacy opposed cut line');z['lines'].pop(idx[0])
  idx=[i for i,(p,v,s)in enumerate(z['arrows'])if p==(x,y)and v==d and s];need(len(idx)==1,'legacy opposed cut arrow');z['arrows'].pop(idx[0])
  idx=[i for i,t in enumerate(z['texts'])if t[0]==label and t[1]==a and t[3]==7];need(len(idx)==1,'legacy opposed cut letter');z['texts'].pop(idx[0])
 return z
