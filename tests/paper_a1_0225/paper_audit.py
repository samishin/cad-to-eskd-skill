"""Role-addressed A1 print-oriented PoC. No plotter, no general compliance claim."""
from pathlib import Path
import math,hashlib,json,collections,tempfile
import fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream,NameObject,DecodedStreamObject,FloatObject
ROOT=Path(__file__).parent
U=72/25.4
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def num(w):return round(w/U,3)
def coords(v):
 if isinstance(v,(fitz.Point,fitz.Rect)):return tuple(v)
 if isinstance(v,(list,tuple)):return tuple(coords(q) for q in v)
 return v
def path_key(d):
 # positions, clipping geometry, fill/linecap/dash role exactly; ignore only width.
 return tuple((k,coords(v)) for k,v in sorted(d.items()) if k not in ('width',))
def text_key(t):
 return tuple((k,coords(v)) for k,v in sorted(t.items()) if k not in ('seqno','linewidth'))
def print_roles(old,new):
 with fitz.open(str(old)) as a,fitz.open(str(new)) as b:
  p,q=a[0],b[0];assert tuple(p.rect)==tuple(q.rect)
  assert [text_key(x) for x in p.get_texttrace()]==[text_key(x) for x in q.get_texttrace()],'text placement changed'
  A=p.get_drawings(extended=True);B=q.get_drawings(extended=True)
  assert len(A)==len(B),'path count changed'
  roles=collections.Counter();oldw=collections.Counter();neww=collections.Counter()
  for x,y in zip(A,B):
   assert path_key(x)==path_key(y),'non-width path geometry changed'
   if x['type'] not in ('s','fs'):continue
   w0,w1=num(x['width']),num(y['width']);oldw[w0]+=1;neww[w1]+=1
   b0=x['rect'];zone='clipped_hatch' if x['level']>0 else 'main_form1' if b0.x0/U>=650 and b0.y0/U>=532 else 'left_aux' if b0.x1/U<=20 else 'drawing'
   # This role table is explicitly tied to one reviewed renderer and its actual original path geometry.
   if zone=='clipped_hatch':role='actual section hatch';expected=.3;assert w0==.22
   elif zone in ('main_form1','left_aux') and w0 in (.24,.27):role='stamp and auxiliary thin grid';expected=.3
   elif zone=='drawing' and w0==.2:role='centerline';expected=.3
   elif zone=='drawing' and w0==.22:role='dimension/extension/leader/detail bound/roughness local or bracket';expected=.3
   elif zone=='drawing' and w0==.33:role='general roughness symbol' ;expected=.45
   elif zone=='drawing' and w0==.35:role='hole table thin grid';expected=.3
   else:role='unchanged other visible contour/frame/section-mark/stamp divider';expected=w0
   assert w1==expected and w1>=.3,('paper role width',role,w0,w1,expected)
   roles[(role,w0,w1)]+=1
  assert roles[('actual section hatch',.22,.3)]==726
  assert roles[('centerline',.2,.3)]==97
  return {'old_histogram':dict(oldw),'new_histogram':dict(neww),'roles':[{'role':k[0],'old_mm':k[1],'new_mm':k[2],'paths':n} for k,n in roles.items()], 'same_path_geometry_count':len(A),'exact_text_runs':len(p.get_texttrace()),'below_0_3_positive_stroke_count':sum(n for w,n in neww.items() if w<.3)}
def layers(src,text,stroke):
 for path,what in ((text,'text'),(stroke,'stroke')):
  r=PdfReader(str(src));w=PdfWriter(clone_from=r)
  p=w.pages[0];c=ContentStream(p.get_contents(),w)
  allowed={b'l',b'n',b'm',b'w',b'S',b'BT',b'Tm',b'Tf',b'TL',b'Tj',b'T*',b'ET',b'h',b'f*',b'q',b'Q',b'cm',b'd',b'c',b'W*'}
  assert all(op in allowed for _,op in c.operations),'unhandled source operator'
  if what=='text':c.operations=[([],b'n') if op in (b'S',b'f*') else (args,op) for args,op in c.operations]
  else:c.operations=[(args,op) for args,op in c.operations if op!=b'Tj']
  p.replace_contents(c)
  w.write(str(path))
def pix(page,rect,dpi=600):
 z=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=rect,colorspace=fitz.csGRAY,alpha=False)
 return (z.x,z.y,z.width,z.height),np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.width))
def review_layer_pair(old,new):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d); ot=p/'ot.pdf';os=p/'os.pdf';nt=p/'nt.pdf';ns=p/'ns.pdf';layers(old,ot,os);layers(new,nt,ns)
  files=[old,new,ot,os,nt,ns]
  ds=[fitz.open(str(x)) for x in files]
  try:
   a,b,at,ast,bt,bst=[d[0] for d in ds]
   assert [text_key(x) for x in a.get_texttrace()]==[text_key(x) for x in at.get_texttrace()]==[text_key(x) for x in bt.get_texttrace()]==[text_key(x) for x in b.get_texttrace()]
   assert not ast.get_texttrace() and not bst.get_texttrace()
   # Extracted painting geometry including clips, paths, fill arrows all unchanged.
   def only_paths(p):return [tuple((k,coords(v)) for k,v in sorted(d.items()) if k!='seqno') for d in p.get_drawings(extended=True)]
   assert only_paths(a)==only_paths(ast) and only_paths(b)==only_paths(bst)
   def fonts(doc,page):
    return {f[3].split('+')[-1]:hashlib.sha256(doc.extract_font(f[0])[-1]).hexdigest() for f in page.get_fonts(full=True) if doc.extract_font(f[0])[-1]}
   assert fonts(ds[0],a)==fonts(ds[1],b)==fonts(ds[2],at)==fonts(ds[4],bt)
   # Bounded physical crop per *every* text trace; not bbox intersection. Both masks actual raster.
   findings=[]
   for tr in b.get_texttrace():
    text=''.join(chr(c[0]) for c in tr['chars']);box=fitz.Rect(tr['bbox'])
    box=fitz.Rect(box.x0-1.5,box.y0-1.5,box.x1+1.5,box.y1+1.5)&b.rect
    if not text.strip():continue
    values=[pix(pg,box) for pg in (a,b,at,ast,bt,bst)];assert len({x[0] for x in values})==1
    A,B,T0,S0,T1,S1=[x[1] for x in values]
    assert np.array_equal(T0,T1),'glyph raster changed'
    # Actual visible full page must agree with separated black sources.
    for F,T,S in ((A,T0,S0),(B,T1,S1)):
     assert not (((T<128)|(S<128))&~(F<128)).any(),'layer union not visible'
     assert not ((F<128)&(T>=250)&(S>=250)).any(),'unexpected ink'
    o=(T0<128)&(S0<128);n=(T1<128)&(S1<128)
    new_only=int((n&~o).sum());old_only=int((o&~n).sum())
    findings.append({'text':text,'bbox_mm':[round(x/U,3) for x in box],'old_overlap_pixels':int(o.sum()),'new_overlap_pixels':int(n.sum()),'added_pixels':new_only,'removed_pixels':old_only})
   return {'dpi':600,'glyph_source_identity':True,'exact_painting_paths_and_clips_identity':True,'all_text_runs':len(findings),'overlap_cases':[q for q in findings if q['old_overlap_pixels'] or q['new_overlap_pixels']],'new_only_cases':[q for q in findings if q['added_pixels']],'total_added_pixels':sum(q['added_pixels'] for q in findings),'manufacturing_release_allowed':False}
  finally:
   for d in ds:d.close()
def hatch_raster(path,expected):
 with fitz.open(str(path)) as d:
  p=d[0];rows=[];scale=1200/72
  for x,y in ((448,156),(620,168),(540,320),(634,322)):
   rect=fitz.Rect((x-1)*U,(y-1)*U,(x+1)*U,(y+1)*U);q=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=rect,colorspace=fitz.csGRAY,alpha=False);buf=q.samples
   def ink(t):
    xx=round((x+t/math.sqrt(2))*U*scale-q.x);yy=round((y+t/math.sqrt(2))*U*scale-q.y)
    return buf[yy*q.stride+xx]<128
   offsets=[i*.01 for i in range(-50,51) if ink(i*.01)]
   assert offsets and not ink(-.8) and not ink(.8)
   width=max(offsets)-min(offsets)+.01
   assert abs(width-expected)<.055,('raster hatch width witness',x,y,width,expected)
   rows.append({'point_mm':[x,y],'dpi':1200,'raster_normal_width_mm':round(width,3),'white_gap_both_sides_at_0_8_mm':True})
  return rows
def write_mutation(src,dst,kind):
 r=PdfReader(str(src));w=PdfWriter(clone_from=r);p=w.pages[0];c=ContentStream(p.get_contents(),w)
 if kind=='one_hatch_0_22':
  armed=False;changed=False
  for i,(args,op) in enumerate(c.operations):
   if op==b'W*':armed=True
   if armed and op==b'w':
    assert abs(float(args[0])-.3*U)<.01
    c.operations[i]=([FloatObject(.22*U)],b'w');changed=True;break
  assert changed
 elif kind=='glyph_crossing':
  with fitz.open(str(src)) as doc:
   tr=next(t for t in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])=='100±0,2')
   x0,y0,x1,y1=tr['bbox'];Y=doc[0].rect.height-(y0+y1)/2
  c.operations.extend([([],b'q'),([FloatObject(.3*U)],b'w'),([FloatObject(x0),FloatObject(Y)],b'm'),([FloatObject(x1),FloatObject(Y)],b'l'),([],b'S'),([],b'Q')])
 else:raise ValueError(kind)
 p.replace_contents(c);w.write(str(dst))
def negatives(old,new):
 neg=[]
 for kind in ('old_digital_mode','one_hatch_0_22'):
  with tempfile.TemporaryDirectory() as td:
   q=old if kind=='old_digital_mode' else Path(td)/'bad.pdf'
   if q!=old:write_mutation(new,q,kind)
   try:print_roles(old,q)
   except AssertionError as e:neg.append({'mutation':kind,'rejected':True,'reason':str(e)})
   else:raise AssertionError('accepted '+kind)
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)/'cross.pdf';write_mutation(new,q,'glyph_crossing')
  a=review_layer_pair(new,q)
  assert a['total_added_pixels']>0 and any(v['text']=='100±0,2' for v in a['new_only_cases']),a
  neg.append({'mutation':'glyph_crossing','rejected':True,'actual_added_glyph_overlap_pixels':a['total_added_pixels'],'affected_runs':a['new_only_cases']})
 return neg
if __name__=='__main__':
 old=ROOT/'SPURV-0225.pdf';new=ROOT/'SPURV-0225-paper-a1.pdf'
 r={'role_widths':print_roles(old,new),'glyph_collision':review_layer_pair(old,new),'hatch_raster_old':hatch_raster(old,.22),'hatch_raster_paper':hatch_raster(new,.30),'negative_controls':negatives(old,new),'sha256':{'digital':sha(old),'paper':sha(new),'paper_repeat':sha(ROOT/'paper-repeat.pdf'),'digital_replay':sha(ROOT/'digital-replay.pdf')},'manufacturing_release_allowed':False}
 (ROOT/'paper-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(r,ensure_ascii=False,indent=2))
