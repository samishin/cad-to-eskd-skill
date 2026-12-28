"""Recovered independent source-only aux proof."""
import fitz,numpy as np,sys,json,hashlib,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get('SPURV_BASE', ROOT.parents[2]/'recovery/preview25-exact'))
sys.path.insert(0,str(BASE/'scripts'));sys.path.insert(0,str(ROOT))
import bent_section_sheet as bent, polar_flange_sheet as polar,form1_layout
from bent_section_audit import audit as bent_audit
from collections import Counter
U=72/25.4
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
tt=lambda q:''.join(chr(c[0]) for c in q['chars'])
CASES={'0020':bent,'0021':polar}
def raster(page,box=None):
 kw={'matrix':fitz.Matrix(600/72,600/72),'colorspace':fitz.csGRAY,'alpha':False}
 if box is not None:kw['clip']=fitz.Rect(*(v*U for v in box))
 px=page.get_pixmap(**kw);return np.frombuffer(px.samples,np.uint8).reshape((px.height,px.width))
def fields(page,sid):
 h,w=round(page.rect.height/U),round(page.rect.width/U);assert (w,h) in ((420,297),(594,420))
 rects=[];div=[];f26=[]
 for d in page.get_drawings(extended=True):
  if d.get('type')!='s' or d.get('color')!=(0.,0.,0.):continue
  for i in d['items']:
   if i[0]=='re':
    a,b,c,z=[v/U for v in i[1]]
    if abs(a-8)<.06 and abs(c-20)<.06:rects.append((b,z,d['width']/U))
    if all(abs(x-y)<.06 for x,y in zip((a,b,c,z),(20,5,90,19))):f26.append((a,b,c,z,d['width']/U))
   elif i[0]=='l':
    a,b=[[v/U for v in p] for p in i[1:]]
    if abs(a[0]-13)<.06 and abs(b[0]-13)<.06:div.append((min(a[1],b[1]),max(a[1],b[1]),d['width']/U))
 assert len(rects)==len(div)==7,'seven cells absent'
 assert len(f26)==1 and abs(f26[0][-1]-.48)<.02,'graph26 rect absent'
 traces=page.get_texttrace()
 labels=[q for q in traces if 8<(q['bbox'][0]+q['bbox'][2])/2/U<13]
 assert len(labels)==7,'seven labels absent'
 n=0;m=0
 def glyphs(t):
  nonlocal n
  for c in t['chars']:
   if chr(c[0]).isspace():continue
   assert int((raster(page,tuple(v/U for v in c[3]))<150).sum())>3,'masked glyph'
   n+=1
 def ink(a,b):
  nonlocal m
  for i in range(1,10):
   x=a[0]+(b[0]-a[0])*i/10;y=a[1]+(b[1]-a[1])*i/10
   assert raster(page,(x-.3,y-.3,x+.3,y+.3)).min()<150,'masked grid';m+=1
 for start,spec in ((h-292,[(60,'Перв. примен.'),(60,'Справ. №')]),(h-150,[(35,'Подп. и дата'),(25,'Инв. № дубл.'),(25,'Взам. инв. №'),(35,'Подп. и дата'),(25,'Инв. № подл.')])):
  a=start
  for delta,label in spec:
   b=a+delta
   assert sum(abs(x-a)<.03 and abs(y-b)<.03 and abs(z-.35)<.015 for x,y,z in rects)==1,'wrong cell address'
   assert sum(abs(x-a)<.03 and abs(y-b)<.03 and abs(z-.24)<.015 for x,y,z in div)==1,'wrong divider'
   t=[q for q in labels if a<(q['bbox'][1]+q['bbox'][3])/2/U<b]
   assert len(t)==1 and tt(t[0])==label and t[0]['dir']==(0.,-1.),'wrong label'
   glyphs(t[0])
   for x,y in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):ink(x,y)
   assert raster(page,(13.5,a+.5,19.5,b-.5)).min()>=200,'invented registration'
   a=b
 def contains(q,z):
  a,b,c,d=[v/U for v in q['bbox']]
  return z[0]+.3<a<c<z[2]-.3 and z[1]+.3<b<d<z[3]-.3
 ds='СПУРВ.'+sid
 g2=[q for q in traces if contains(q,(w-125,h-60,w-15,h-45)) and tt(q)==ds and q['dir']==(1.,0.)]
 g26=[q for q in traces if contains(q,(20,5,90,19)) and tt(q).strip()]
 assert len(g2)==len(g26)==1 and tt(g26[0])==ds,'graph26 wrong or empty'
 assert g26[0]['dir']==(-1.,0.),'graph26 rotation'
 glyphs(g26[0])
 for a,b in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):ink(a,b)
 return {'upper_start_mm':h-292,'lower_start_mm':h-150,'gap_mm':22,'cells':7,'designation':ds,'glyphs_600dpi':n,'line_samples':m,'blank_registration':True,'authority_DB_DE':'not_assessed'}
def relative(old,new,m,r):
 with fitz.open(old) as a,fitz.open(new) as b:
  p,q=a[0],b[0];x=m.X;l=x-140;z=x+140;y=m.Z;old_y=18 if m is bent else 20;old_ext=16 if m is bent else 18;new_y=27
  norm=lambda a,b:tuple(sorted((tuple(a),tuple(b))))
  old_lines=[norm((l,y),(l,old_ext)), norm((z,y),(z,old_ext)),norm((l,old_y),(z,old_y))]
  new_lines=[norm((l,y),(l,25)),norm((z,y),(z,25)),norm((l,new_y),(z,new_y))]
  def classify(page,ln,yy):
   modified=[];rest=[];arrows=[];lines=[]
   for d in page.get_drawings(extended=True):
    items=d.get('items',[])
    if len(items)==1 and items[0][0]=='l':
     key=tuple(sorted(tuple(round(v/U,3) for v in a) for a in items[0][1:]))
     if key in ln:modified.append(d);lines.append(key);continue
    if d.get('type')=='f' and len(items)==3 and all(i[0]=='l' for i in items):
     ax,ay=[round(v/U,3) for v in items[0][1]]
     if (ax,ay) in ((l,yy),(z,yy)):
      modified.append(d);arrows.append((ax,ay));continue
    rest.append(d)
   assert Counter(lines)==Counter(ln) and sorted(arrows)==[(l,yy),(z,yy)],'wrong diameter address'
   return rest,modified
  op,om=classify(p,old_lines,old_y);np0,nm=classify(q,new_lines,new_y)
  clean=lambda ds:[{k:v for k,v in d.items() if k!='seqno'} for d in ds]
  assert clean(op)==clean(np0[:len(op)]),'unrelated original path modified'
  def text_sep(page):
   ds=page.get_texttrace();out=[d for d in ds if tt(d)=='⌀140 '+r[("diameter_dev" if m is bent else "outer_dev")]]
   assert len(out)==1;return [d for d in ds if d not in out],out
  ot,od=text_sep(p);nt,nd=text_sep(q)
  assert clean(ot)==clean(nt[:len(ot)]),'unrelated original text modified'
  x0,y0,x1,y1=[v/U for v in nd[0]['bbox']]
  assert y0>19.5 and y1<new_y
  rr=[(7.6,127.6,20.4,248.4),(7.6,269.6,20.4,415.4),(19.6,4.6,90.4,19.4),(l-.6,old_ext-.5,z+.6,new_y+1),(x0-1,min(od[0]['bbox'][1]/U,y0)-.5,x1+1,max(od[0]['bbox'][3]/U,y1)+.5)]
  diff=raster(p)!=raster(q);n=int(diff.sum())
  for box in rr:
   a,b,c,d=[round(v*600/25.4) for v in box];diff[b:d,a:c]=False
  assert n>0 and not diff.any(),'unrelated final raster changed'
  return {'old_paths_exact':len(op),'old_text_exact':len(ot),'relocated_paths':len(om),'dimension_to_contour_mm':y-new_y,'extension_overhang_mm':2,'clearance_graph26':round(y0-19,4),'changed_pixels':n,'outside':0}
def render(m,api,path,g,r):return api['draw'](path,g,r)
def audit(m,path,g,r,meta):return (bent_audit if m is bent else m.audit)(path,g,r)
def diameter(page,m):
 x=m.X;l=x-140;e=x+140;Y=m.Z
 near=lambda p,a,b:abs(p.x/U-a)<.04 and abs(p.y/U-b)<.04
 paths=page.get_drawings();lines=[(i[1],i[2]) for d in paths if d['type']=='s' for i in d['items'] if i[0]=='l']
 for a,b,c,d in ((l,Y,l,25),(e,Y,e,25),(l,27,e,27)):
  assert sum((near(p,a,b) and near(q,c,d)) or (near(q,a,b) and near(p,c,d)) for p,q in lines)==1,'wrong diameter geometry/address'
 for xx,dx in ((l,-1),(e,1)):
  ar=[v['items'] for v in paths if v['type']=='f' and len(v['items'])==3 and near(v['items'][0][1],xx,27)]
  assert len(ar)==1 and all((v[2].x/U-xx)*dx<.01 for v in ar[0]),'wrong arrow direction'
def negative(m,g,r,sid):
 src=(ROOT/'form1_layout.py').read_text();target=m;original=target.form1;out={}
 def expect(name,path):
  with fitz.open(path) as d:
   try:fields(d[0],sid)
   except AssertionError as e:out[name]=str(e)
   else:raise AssertionError(('accepted bad',sid,name))
 expect('missing',ROOT/f'{sid}-old.pdf')
 for name in ('old_upper','empty','wrong','rotation'):
  if name=='old_upper':target.form1=lambda s,**kw:original(s,**kw,auxiliary_start_override=78)
  else:
   if name=='empty':ss=src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"");s.c.restoreState()')
   elif name=='wrong':ss=src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"СПУРВ.9999");s.c.restoreState()')
   else:ss=src.replace('fx,fy,angle=55,10.0,180','fx,fy,angle=55,10.0,0')
   env={};exec(compile(ss,'<negative renderer>','exec'),env);target.form1=env['form1']
  bad=ROOT/f'{sid}-{name}.pdf';render(m,vars(m),bad,g,r);expect(name,bad)
 target.form1=original
 mask=ROOT/f'{sid}-mask.pdf';mask.unlink(missing_ok=True)
 with fitz.open(ROOT/f'{sid}-new.pdf') as doc:
  page=doc[0];t=next(q for q in page.get_texttrace() if tt(q)=='СПУРВ.'+sid and q['dir']==(-1.,0.))
  page.draw_rect(fitz.Rect(t['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(mask)
 expect('mask',mask);return out
def main():
 corpus=json.loads((BASE/'examples/corpus-v1.json').read_text())['sheets'];out={}
 for sid,m in CASES.items():
  rec=next(r for r in corpus if r['id']=='СПУРВ.'+sid)
  step,req,archive=[BASE/rec[k] for k in ('step','requirements','pdf')];g=json.loads((ROOT/f'{sid}-geometry.json').read_text());r=json.loads(req.read_text())
  assert (sha(step),sha(req),sha(archive))==(rec['cad_sha256'],rec['requirements_sha256'],rec['pdf_sha256'])
  old=ROOT/f'{sid}-old.pdf';new=ROOT/f'{sid}-new.pdf';rep=ROOT/f'{sid}-repeat.pdf'
  oldmod=BASE/'scripts'/f'{m.__name__}.py';env={'__name__':'old_'+m.__name__,'__file__':str(oldmod)}
  exec(compile(oldmod.read_text(),str(oldmod),'exec'),env);render(m,env,old,g,r);assert sha(old)==sha(archive),(sid,'old replay')
  meta=render(m,vars(m),new,g,r);render(m,vars(m),rep,g,r);assert sha(new)==sha(rep)
  a=audit(m,new,g,r,meta)
  with fitz.open(new) as d:proof=fields(d[0],sid);diameter(d[0],m)
  proof['locality']=relative(old,new,m,r);proof['negative']=negative(m,g,r,sid)
  src=oldmod.read_text().replace('auxiliary=False','auxiliary=True');env={};exec(compile(src,'<old dim+new frame>','exec'),env);bad=ROOT/f'{sid}-old-dim.pdf';env['draw'](bad,g,r)
  with fitz.open(bad) as d:
   try:diameter(d[0],m)
   except AssertionError as e:proof['negative']['old_diameter_overlap']=str(e)
   else:raise AssertionError('occupied geometry accepted')
  proof.update({'old_sha256':sha(old),'new_sha256':sha(new),'repeat_sha256':sha(rep),'cad_sha256':sha(step),'requirements_sha256':sha(req),'source_audit':a,'release_allowed':False})
  out[sid]=proof
  print(sid,'PASS',proof['locality'],flush=True)
  (ROOT/'physical-report.partial.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 (ROOT/'physical-report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
