"""Selected live-only eccentric/conical/polar cut roles. No manufacturing release."""
from pathlib import Path
import hashlib,json,math,tempfile
import fitz,numpy as np
from live_cut_terminal import key,xy,textkey,band,tri,rect_crop,raster_diff_outside,role_draw,need,sha,U,HEAD,ANGLE,SHAFT,STEM,inspect
from live_cut_geometry import CutTerminal
POLICY='source-addressed-cut-terminal-round-a3-a2-v1'
LABEL_DY=23.
def expected(profile,g):
 if profile=='eccentric_bush':cx,cy,r,gap=114,221,g['size'][1],9
 elif profile=='conical_sleeve':cx,cy,r,gap=115,150,2.5*g['size'][3]/2,8
 elif profile=='polar_flange':cx,cy,r,gap=180,264,g['outer_diameter_mm'],9
 else:raise ValueError('unsupported round source profile')
 roles=[CutTerminal('А:left' if s<0 else 'А:right',(cx+s*(r+gap),cy),(s,0),(0,-1),0,.8)for s in (-1,1)]
 return roles,(profile,(cx,cy),r)
def contour_proof(page,outline):
 kind,c,r=outline;want=(c[0]-r,c[1]-r,c[0]+r,c[1]+r);hits=[];arcs=[]
 for i,p in enumerate(page.get_drawings()):
  if p.get('color')!=(0.,0.,0.)or p.get('dashes')!='[] 0' or abs((p.get('width')or 0)/U-.6)>.004:continue
  q=p['rect'];bb=tuple(v/U for v in q)
  if len(p['items'])==4 and all(k[0]=='c' for k in p['items'])and max(abs(a-b)for a,b in zip(bb,want))<.035:hits.append(i)
  if kind=='conical_sleeve' and len(p['items'])==1 and p['items'][0][0]=='l':
   a,b=[(v.x/U,v.y/U)for v in p['items'][0][1:]]
   if all(abs(math.dist(v,c)-r)<.04 for v in (a,b)):arcs.append((i,a,b))
 if kind=='conical_sleeve':
  need(len(arcs)>30,'actual outer HLR chords absent');ends=[q for _,a,b in arcs for q in (a,b)];angles=sorted(math.atan2(q[1]-c[1],q[0]-c[0]) for q in ends);need(max(v-u for u,v in zip(angles,angles[1:]+[angles[0]+2*math.pi]))<.15,'outer HLR contour coverage');need(max(abs(a-b)for a,b in zip((min(q[0] for q in ends),min(q[1] for q in ends),max(q[0]for q in ends),max(q[1]for q in ends)),want))<.08,'outer HLR extents');hits=[i for i,*_ in arcs]
 else:need(len(hits)==1,'actual outer circle width/geometry not unique')
 return [{'paths':hits,'bbox_mm':want,'width_mm':.6}],(want[0],want[2])
def render_args(profile,path,step,g,r,**kw):
 if profile=='eccentric_bush':from eccentric_bush_live import draw
 elif profile=='conical_sleeve':from conical_sleeve_live import draw;return draw(path,step,g,r,**kw)
 else:from polar_flange_live import draw
 return draw(path,g,r,**kw)
def source_hashes(profile):
 names=['live_cut_second3.py','live_cut_terminal.py','live_cut_v7_pinned.py','live_cut_geometry.py','assembly_sheet.py','eccentric_bush_live.py','centerlines.py','form1_layout.py',profile+'_live_contract.py',profile+'_live.py']
 names+= ['conical_sleeve_live_geometry.py','section_geometry.py'] if profile=='conical_sleeve' else [profile+'_geometry.py'] if profile=='eccentric_bush' else ['polar_flange_live_geometry.py']
 return {n:sha(Path(__file__).with_name(n)) for n in sorted(set(names))}
def receipt(path,step,g,r,profile):
 with tempfile.TemporaryDirectory()as d:
  bg=Path(d)/'background.pdf';render_args(profile,bg,step,g,r,live_hidden=True);a=audit(path,g,profile,bg)
 a['source_file_sha256']=source_hashes(profile);a['source_authority']=r;return a
def audit(pdf,g,profile,background):
 """Source role geometry and exact actual vector/physical raster, with independent
 background generated without selected cut roles. Never general PDF recognition."""
 roles,outline=expected(profile,g)
 with fitz.open(pdf)as doc,fitz.open(background)as bg:
  need(len(doc)==len(bg)==1 and doc[0].rect==bg[0].rect,'one physical page');page=doc[0];back=bg[0]
  paths=page.get_drawings();bpaths=back.get_drawings();tr=page.get_texttrace();bt=back.get_texttrace();seen=set();labels=set();out=[];boxes=[]
  main,lim=contour_proof(page,outline)
  for role in roles:
   p=role.paper();need(role.check_main_width(.6),'same-view width');t=p['tip'];d=p['look'];u=p['outward'];near=1 if u[0]>0 else -1
   r,keys=inspect(page,{'id':role.address,'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':STEM,'tick_width_mm':p['width'],'near_tick_end_sign':near})
   need(not r['issues'] and len(keys)==3,('physical role',role.address,r['issues']));ii={k[1]for k in keys};need(len(ii)==3 and not seen&ii,'unique physical role paths');seen|=ii
   for k,v in [('tick_length_mm',8.2),('tick_tip_offset_mm',2.5),('tick_actual_shaft_offset_mm',2.5),('head_mm',HEAD),('angle_deg',ANGLE),('free_shaft_mm',SHAFT-HEAD)]:need(abs(r[k]-v)<(.04 if k=='angle_deg'else .003),('actual role exact',role.address,k,r[k]))
   a,b=tuple(r['tick_near_endpoint_mm']),tuple(r['tick_far_endpoint_mm']);q=tuple(r['actual_tip_mm']);tail=tuple(r['actual_shaft_far_mm'])
   clearance=(lim[0]-max(a[0],b[0]))if u[0]<0 else(min(a[0],b[0])-lim[1])
   need(clearance>p['width']/2+.25+.1,('tick contour clearance',role.address,clearance))
   matches=[(i,x)for i,x in enumerate(tr)if ''.join(chr(c[0])for c in x['chars'])=='А'and abs((x['bbox'][0]+x['bbox'][2])/2/U-t[0])<.4 and abs(x['chars'][0][2][1]/U-(t[1]+LABEL_DY))<.12]
   need(len(matches)==1 and matches[0][0]not in labels,('actual cut label address',role.address));li,lt=matches[0];labels.add(li);lb=tuple(v/U for v in lt['bbox'])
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
   allowed=(np.abs(Y-t[1])<=.14)&((X-t[0])*u[0]<0)&tmask
   overlap=int(((other<140)&(tmask|smask|hmask|glyphbox)&~allowed).sum());need(overlap==0,('actual unrelated background ink in cut/label role',role.address,overlap))
   core=band(X,Y,a,b,p['width']-.16,-.12);need(core.sum()>100 and np.all(img[core]<140),'actual full cut tick core')
   need(((img<140)&glyphbox).sum()>100,'actual letter glyph visible')
   out.append({**r,'outward_vector':u,'actual_label_bbox_mm':lb,'actual_label_role':'А','actual_main_width_mm':.6,'contour_clearance_centerline_mm':clearance,'other_background_role_ink_pixels':overlap,'collinear_source_axis_ink_pixels':int(((other<140)&allowed).sum()),'strict_tick_dark_pixels':int(core.sum())})
  need([key(p,('seqno',))for i,p in enumerate(paths)if i not in seen]==[key(p,('seqno',))for p in bpaths],'non-cut source vector path mismatch')
  need([textkey(t)for i,t in enumerate(tr)if i not in labels]==[textkey(t)for t in bt],'non-cut source text mismatch')
  locality=[raster_diff_outside(page,back,boxes,dpi)for dpi in(300,600)]
 return {'policy':POLICY,'scope':'selected source-derived A3/A2 physical cut roles; adoption of Fig14 style; no universal or production claim','pdf_sha256':sha(pdf),'geometry_canonical_sha256':hashlib.sha256(json.dumps({k:v for k,v in g.items()if k!='requirements'},sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source_step_sha256':g['step_sha256'],'source_main_contour':main,'physical_roles':out,'source_background_sha256':sha(background),'noncut_vector_and_text_replay_exact':True,'noncut_actual_raster_locality':locality,'manufacturing_release_allowed':False,'complete_normative_review':False}
def verify_package(out,profile,files):
 g=json.loads((out/'geometry.json').read_text());r=json.loads((out/'requirements.json').read_text());stored=json.loads((out/'acceptance.json').read_text());step=out/'source.step';need(g.get('requirements')==r and g.get('step_sha256')==files['source.step']==r.get('step_sha256') and stored.get('release_allowed') is False and stored.get('pdf_sha256')==files['drawing.pdf'],'source authority mismatch');prior=stored.get('live_cut_terminal');need(isinstance(prior,dict)and prior.get('policy')==POLICY and prior.get('source_file_sha256')==source_hashes(profile),'missing or stale live cut source receipt; regenerate')
 with tempfile.TemporaryDirectory()as d:
  p=Path(d)/'replay.pdf';render_args(profile,p,step,g,r);need(p.read_bytes()==(out/'drawing.pdf').read_bytes(),'exact replay mismatch')
  fresh=receipt(out/'drawing.pdf',step,g,r,profile);need(json.loads(json.dumps(fresh,ensure_ascii=False))==prior,'fresh physical receipt mismatch')
 return True
