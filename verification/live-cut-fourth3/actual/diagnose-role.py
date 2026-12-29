import sys,json,fitz,numpy as np,io
from pathlib import Path
sys.path[:0]=['scripts','tests'];from live_cut_fourth3 import expected,render_args,audit,inspect,xy,U,dot,STEM,rect_crop,band,tri,stem
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
profile,p0,step0=sys.argv[1:];p=Path(p0);step=Path(step0);g=json.load(open(p/'geometry.json'));r=json.load(open(p/'requirements.json'));render_args(profile,p/'live.pdf',step,g,r);render_args(profile,p/'background.pdf',step,g,r,live_hidden=True)
try:audit(p/'live.pdf',g,profile,p/'background.pdf')
except ValueError as e:print(e)
f=fitz.open(p/'live.pdf');b=fitz.open(p/'background.pdf');page=f[0];font=TTFont(io.BytesIO(f.extract_font([v for v in page.get_fonts()if 'osifont-italic'in v[3].lower()][0][0])[3]));gs=font.getGlyphSet();em=font['head'].unitsPerEm
for z,label,anchor,edge in expected(profile,g):
 q=z.paper();t=q['tip'];u=q['outward'];d=q['look'];r0,k=inspect(page,{'id':z.address,'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':stem(profile),'tick_width_mm':q['width'],'near_tick_end_sign':1 if dot(u,(-d[1],d[0]))>0 else -1});a,b0=r0['tick_near_endpoint_mm'],r0['tick_far_endpoint_mm'];tail=r0['actual_shaft_far_mm'];verts=[xy(i[1]) for i in page.get_drawings()[next(k0[1]for k0 in k if k0[0]=='head')]['items']];lt=[x for x in page.get_texttrace()if ''.join(chr(c[0])for c in x['chars'])==label and abs((x['bbox'][0]+x['bbox'][2])/2/U-anchor[0])<.5 and abs(x['chars'][0][2][1]/U-anchor[1])<.12][0];lb=tuple(v/U for v in lt['bbox']);_,gid,origin,_=lt['chars'][0];pen=BoundsPen(gs);gs[font.getGlyphName(gid)].draw(pen);x0,y0,x1,y1=pen.bounds;sc=lt['size']/em;gb=tuple(v/U for v in (origin[0]+x0*sc,origin[1]-y1*sc,origin[0]+x1*sc,origin[1]-y0*sc));lb=(min(lb[0],gb[0]),min(lb[1],gb[1]),max(lb[2],gb[2]),max(lb[3],gb[3]));box=(min(a[0],b0[0],tail[0],lb[0])-1,min(a[1],b0[1],tail[1],lb[1])-1,max(a[0],b0[0],tail[0],lb[2])+1,max(a[1],b0[1],tail[1],lb[3])+1);X,Y,img,px=rect_crop(b[0],box);masks=[band(X,Y,a,b0,q['width'],.12),band(X,Y,tail,t,stem(profile),.12),tri(X,Y,verts,.10),(X>=lb[0])&(X<=lb[2])&(Y>=lb[1])&(Y<=lb[3])];allow=(np.abs((X-t[0])*d[0]+(Y-t[1])*d[1])<=.14)&(((X-t[0])*u[0]+(Y-t[1])*u[1])<0)&masks[0] if profile in ('spherical_plate','dual_cone_shaft')and label=='А'else np.zeros(img.shape,bool)
 print(z.address,t,anchor,lb)
 for i,m in enumerate(masks):
  ys,xs=np.where((img<140)&m&~allow)
  if len(ys):print('collision',i,len(ys),(X[0,xs].min(),Y[ys,0].min(),X[0,xs].max(),Y[ys,0].max()))
