"""Constrained live A3 cut roles for flange/pocket/slotted_plate, new policy only.
Historic static render/check default unchanged. Fig14 long head is adopted cut style,
not a universal cut-head norm. Authority: actual CAD geometry passed by profile generator;
independent source formulas here, not renderer-produced coordinates.
"""
from pathlib import Path
import math,hashlib,json,tempfile
import fitz,numpy as np
from live_cut_v7_pinned import inspect,U
from live_cut_geometry import CutTerminal
from pdf_glyph_collision_screen import key
def textkey(t):
 # Embedded subset glyph IDs legitimately differ when selected letter is omitted.
 # Unicode, glyph boxes, origins, text attributes + whole-page pixel diff remain exact.
 return key(dict(t,chars=[(c[0],c[2],c[3]) for c in t['chars']]),('seqno','linewidth'))
def raster_diff_outside(a,b,boxes,dpi):
 f=dpi/72.;ht=math.ceil(a.rect.height*f);wd=math.ceil(a.rect.width*f);outside=inside=0
 for y0 in range(0,ht,768):
  y1=min(ht,y0+768);clip=fitz.Rect(0,y0/f,a.rect.width,y1/f);p=a.get_pixmap(matrix=fitz.Matrix(f,f),clip=clip,colorspace=fitz.csGRAY,alpha=False);q=b.get_pixmap(matrix=fitz.Matrix(f,f),clip=clip,colorspace=fitz.csGRAY,alpha=False);need((p.x,p.y,p.width,p.height)==(q.x,q.y,q.width,q.height),'whole raster alignment');d=np.frombuffer(p.samples_mv,np.uint8).reshape((p.height,p.stride))!=np.frombuffer(q.samples_mv,np.uint8).reshape((q.height,q.stride));rr=np.arange(p.y,p.y+p.height);sel=(rr>=y0)&(rr<y1);d=d[sel];rr=rr[sel];x=(p.x+np.arange(p.width)+.5)/(f*U);y=(rr+.5)/(f*U);roi=np.zeros(d.shape,bool)
  for z in boxes:roi|=((x>=z[0])&(x<=z[2]))[None,:]&((y>=z[1])&(y<=z[3]))[:,None]
  outside+=int((d&~roi).sum());inside+=int((d&roi).sum())
 need(outside==0 and inside>0,('noncut raster locality',dpi,outside,inside));return {'dpi':dpi,'changed_outside':outside,'changed_inside':inside}
POLICY='source-addressed-cut-terminal-a3-v1'
HEAD=5.5;ANGLE=17.5;SHAFT=12.;STEM=.25;LABEL_DY=23.
def need(x,msg):
 if not x:raise ValueError('LIVE_CUT: '+str(msg))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def expected(profile,g):
 if profile=='flange':
  r=g['diameters']['outer']/2;xs=(105-r-8,105+r+8);y=106;w=.65;outline=('circle',(105,106),r);shift=0
 elif profile=='pocket':
  d=g['dimensions_mm'];xs=(54,61+d['length']+7);y=59+d['width']-d['offset_y']-d['pocket_width']/2;w=.65;outline=('rect',(61,59),(61+d['length'],59+d['width']));shift=0
 elif profile=='slotted_plate':
  d=g['dimensions_mm'];sl=[f for f in g['features']if f['kind']=='slot'];need(sl and all(abs(f['y']-sl[0]['y'])<.0001 for f in sl),'source section stations not shared');xs=(38,44+d['length_x']+6);y=56+d['length_y']-sl[0]['y'];w=.62;outline=('rect',(44,56),(44+d['length_x'],56+d['length_y']));shift=1
 else:raise ValueError('unknown cut profile')
 roles=[CutTerminal('А:left' if z<0 else 'А:right',(x,y),(z,0),(0,-1),shift,w)for z,x in zip((-1,1),xs)]
 return roles,outline
def role_draw(sheet,base,side,width,*,shift=0,look=(0,-1),size=6.9,mutation=None,label_dy=LABEL_DY):
 z=CutTerminal('А:left'if side<0 else'А:right',base,(side,0),look,shift,width);p=z.paper();q=p['tip'];u=p['outward'];d=p['look']
 if mutation=='wrong_plane':q=(q[0],q[1]+1);p=dict(p,tip=q,outer=(p['outer'][0],p['outer'][1]+1),inner=(p['inner'][0],p['inner'][1]+1))
 if mutation=='short':p['inner']=(q[0]-3*u[0],q[1]-3*u[1]);p['outer']=(q[0]+2.5*u[0],q[1]+2.5*u[1])
 if mutation=='wrong_offset':p['inner']=(q[0]-4.2*u[0],q[1]-4.2*u[1]);p['outer']=(q[0]+4*u[0],q[1]+4*u[1])
 if mutation=='wrong_role':d=(-d[0],-d[1])
 sheet.line(p['outer'],p['inner'],width)
 tail=(q[0]-SHAFT*d[0],q[1]-SHAFT*d[1]);sheet.line(tail,q,STEM)
 b=(q[0]-HEAD*d[0],q[1]-HEAD*d[1]);half=HEAD*math.tan(math.radians(ANGLE/2));n=(-d[1],d[0]);sheet.poly([q,(b[0]+half*n[0],b[1]+half*n[1]),(b[0]-half*n[0],b[1]-half*n[1])],fill=1)
 sheet.text(q[0],q[1]+label_dy,'А',size)
def xy(p):return p.x/U,p.y/U
def contour_proof(page,outline):
 paths=page.get_drawings();out=[]
 if outline[0]=='circle':
  c,r=outline[1:];rows=[]
  for i,p in enumerate(paths):
   if p.get('color')!=(0.,0.,0.)or p.get('dashes')!='[] 0' or abs((p.get('width')or 0)/U-.5)>.004 or len(p['items'])!=4 or any(t[0]!='c'for t in p['items']):continue
   b=p['rect'];v=(b.x0/U,b.y0/U,b.x1/U,b.y1/U);e=(c[0]-r,c[1]-r,c[0]+r,c[1]+r)
   if max(abs(x-y)for x,y in zip(v,e))<.035:rows.append((i,v))
  need(len(rows)==1,'source actual outer circle .50 not unique');out=[{'path':rows[0][0],'bbox_mm':rows[0][1],'width_mm':.5,'support':'closed actual cubic contour, four items'}]
  return out,(c[0]-r,c[0]+r)
 a,b=outline[1:];pts=[a,(b[0],a[1]),b,(a[0],b[1])];edges=list(zip(pts,pts[1:]+pts[:1]));hits=[]
 for i,p in enumerate(paths):
  if p.get('color')!=(0.,0.,0.)or p.get('dashes')!='[] 0' or abs((p.get('width')or 0)/U-.5)>.004:continue
  for j,item in enumerate(p['items']):
   if item[0]=='re':
    br=item[1];corners=[xy(br.tl),xy(br.tr),xy(br.br),xy(br.bl)];items=list(zip(corners,corners[1:]+corners[:1]))
   elif item[0]=='l':items=[tuple(map(xy,item[1:]))]
   else:continue
   for x,y in items:
    for n,(q,r)in enumerate(edges):
     if min(max(math.dist(x,q),math.dist(y,r)),max(math.dist(x,r),math.dist(y,q)))<.035:hits.append((n,i,j))
 need(sorted(n for n,_,_ in hits)==list(range(4)),'actual four source outline edges .50 not unique');return [{'edge':n,'path':i,'item':j,'width_mm':.5}for n,i,j in hits],(a[0],b[0])
def rect_crop(page,box,dpi=1200):
 pix=page.get_pixmap(dpi=dpi,clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csGRAY,alpha=False);sc=dpi/25.4
 X=(pix.x+np.arange(pix.width)+.5)[None,:]/sc;Y=(pix.y+np.arange(pix.height)+.5)[:,None]/sc
 return X,Y,np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride)),pix
def band(X,Y,a,b,w,extra=0):
 l=math.dist(a,b);u=((b[0]-a[0])/l,(b[1]-a[1])/l);xx=X-a[0];yy=Y-a[1];t=xx*u[0]+yy*u[1];n=-xx*u[1]+yy*u[0];return(t>=-extra)&(t<=l+extra)&(abs(n)<=w/2+extra)
def tri(X,Y,v,pad=0):
 # halfplane distances, positive orientation independent
 z=[]
 for a,b in zip(v,v[1:]+v[:1]):
  l=math.dist(a,b);z.append(((X-a[0])*(b[1]-a[1])-(Y-a[1])*(b[0]-a[0]))/l)
 return ((z[0]>=-pad)&(z[1]>=-pad)&(z[2]>=-pad))|((z[0]<=pad)&(z[1]<=pad)&(z[2]<=pad))
def audit(pdf,g,profile,background):
 """Source role geometry and exact actual vector/physical raster, with independent
 background generated without selected cut roles. Never general PDF recognition."""
 roles,outline=expected(profile,g)
 with fitz.open(pdf)as doc,fitz.open(background)as bg:
  need(len(doc)==len(bg)==1 and doc[0].rect==bg[0].rect,'one physical page');page=doc[0];back=bg[0]
  paths=page.get_drawings();bpaths=back.get_drawings();tr=page.get_texttrace();bt=back.get_texttrace();seen=set();labels=set();out=[];boxes=[]
  main,lim=contour_proof(page,outline)
  for role in roles:
   p=role.paper();need(role.check_main_width(.5),'same-view width');t=p['tip'];d=p['look'];u=p['outward'];near=1 if u[0]>0 else -1
   r,keys=inspect(page,{'id':role.address,'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':STEM,'tick_width_mm':p['width'],'near_tick_end_sign':near})
   need(not r['issues'] and len(keys)==3,('physical role',role.address,r['issues']));ii={k[1]for k in keys};need(len(ii)==3 and not seen&ii,'unique physical role paths');seen|=ii
   for k,v in [('tick_length_mm',8.2),('tick_tip_offset_mm',2.5),('tick_actual_shaft_offset_mm',2.5),('head_mm',HEAD),('angle_deg',ANGLE),('free_shaft_mm',SHAFT-HEAD)]:need(abs(r[k]-v)<(.04 if k=='angle_deg'else .003),('actual role exact',role.address,k,r[k]))
   a,b=tuple(r['tick_near_endpoint_mm']),tuple(r['tick_far_endpoint_mm']);q=tuple(r['actual_tip_mm']);tail=tuple(r['actual_shaft_far_mm'])
   clearance=(lim[0]-max(a[0],b[0]))if u[0]<0 else(min(a[0],b[0])-lim[1])
   need(clearance>p['width']/2+.25+.1,('tick contour clearance',role.address,clearance))
   matches=[(i,x)for i,x in enumerate(tr)if ''.join(chr(c[0])for c in x['chars'])=='А'and abs((x['bbox'][0]+x['bbox'][2])/2/U-t[0])<.4 and abs(x['chars'][0][2][1]/U-(t[1]+(18. if profile=='slotted_plate' else 19. if profile=='pocket' else LABEL_DY)))<.12]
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
   allowed=(np.abs(Y-t[1])<=.14)&((X-t[0])*u[0]<0)&tmask if profile=='flange' else np.zeros(img.shape,bool)
   overlap=int(((other<140)&(tmask|smask|hmask|glyphbox)&~allowed).sum());need(overlap==0,('actual unrelated background ink in cut/label role',role.address,overlap))
   core=band(X,Y,a,b,p['width']-.16,-.12);need(core.sum()>100 and np.all(img[core]<140),'actual full cut tick core')
   need(((img<140)&glyphbox).sum()>100,'actual letter glyph visible')
   out.append({**r,'outward_vector':u,'actual_label_bbox_mm':lb,'actual_label_role':'А','actual_main_width_mm':.5,'contour_clearance_centerline_mm':clearance,'other_background_role_ink_pixels':overlap,'collinear_source_axis_ink_pixels':int(((other<140)&allowed).sum()),'strict_tick_dark_pixels':int(core.sum())})
  need([key(p,('seqno',))for i,p in enumerate(paths)if i not in seen]==[key(p,('seqno',))for p in bpaths],'non-cut source vector path mismatch')
  need([textkey(t)for i,t in enumerate(tr)if i not in labels]==[textkey(t)for t in bt],'non-cut source text mismatch')
  locality=[raster_diff_outside(page,back,boxes,dpi)for dpi in(300,600)]
 return {'policy':POLICY,'scope':'selected source-derived A3 physical cut roles; adoption of Fig14 style; no universal or production claim','pdf_sha256':sha(pdf),'geometry_canonical_sha256':hashlib.sha256(json.dumps(g,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source_step_sha256':g['requirements']['step_sha256'],'source_authority':g['requirements'],'source_main_contour':main,'physical_roles':out,'source_background_sha256':sha(background),'noncut_vector_and_text_replay_exact':True,'noncut_actual_raster_locality':locality,'manufacturing_release_allowed':False,'complete_normative_review':False}
def source_hashes(profile):
 names=['live_cut_terminal.py','live_cut_geometry.py','live_cut_v7_pinned.py','assembly_sheet.py','pdf_glyph_collision_screen.py','pdf_early_label_height.py']
 names+=({'flange':['flange_sheet.py','flange_geometry.py','run_flange.py'],'pocket':['pocket_sheet.py','pocket_geometry.py','pdf_sections.py'],'slotted_plate':['slot_sheet.py','slot_geometry.py']}[profile])
 return {n:sha(Path(__file__).with_name(n))for n in names}
def receipt(pdf,g,profile,render):
 with tempfile.TemporaryDirectory()as td:
  bg=Path(td)/'background.pdf';render(bg,g,live_terminal=True,live_hidden=True);result=audit(pdf,g,profile,bg)
 result['source_file_sha256']=source_hashes(profile)
 return result
def verify_package(out,profile,files):
 """Fresh selected physical replay in addition to preexisting package byte checks.
 A historical package without this policy is not silently claimed current.
 Geometry authority was measured at authorized draw; verify is not a new CAD inspection.
 """
 get=lambda n:json.loads((out/n).read_text());g=get('geometry.json');req=get('requirements.json');stored=get('acceptance.json')
 need(g.get('requirements')==req and req['step_sha256']==files['source.step'] and stored.get('release_allowed')is False and stored.get('pdf_sha256')==files['drawing.pdf'],'source authority or PDF binding')
 prior=stored.get('live_cut_terminal');need(isinstance(prior,dict)and prior.get('policy')==POLICY,'legacy cut receipt missing; regenerate current live draft')
 need(prior.get('source_file_sha256')==source_hashes(profile),'live cut source revision differs; regenerate current draft')
 if profile=='flange':from flange_sheet import drawing as render,check as check
 elif profile=='pocket':from pocket_sheet import draw as render,audit as check
 elif profile=='slotted_plate':from slot_sheet import draw as render,audit as check,check_live_pdf_layout
 else:raise ValueError('unsupported new live cut profile')
 with tempfile.TemporaryDirectory()as td:
  replay=Path(td)/'drawing.pdf';meta=render(replay,g,live_terminal=True);need(replay.read_bytes()==(out/'drawing.pdf').read_bytes(),'exact current source PDF replay differs');fresh=check(out/'drawing.pdf',g,meta,live_terminal=True)
  if profile=='slotted_plate':
   check_live_pdf_layout(out/'drawing.pdf',g,meta);fresh['live_layout_scope']=g['live_layout'];fresh['live_layout_text_bounds_checked']=True
 need(json.loads(json.dumps(fresh,ensure_ascii=False))==stored,'fresh cut physical/source receipt differs')
 return True
