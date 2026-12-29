"""Finite source-addressed PDF similarity-transform stroke width diagnostic.

Not a generic interpreter, line-role recognizer, paper gate or norm verdict.
Nominal perpendicular width on straight segment interiors only; reject
nonuniform transforms, curves, miter/cap regions, fills, clipping and unknown
content instead of translating a MuPDF projected scalar into an ESKD verdict.
"""
import argparse,io,json,math,hashlib
from pathlib import Path
from dataclasses import dataclass,field
import fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from pypdf.errors import PdfReadError
U=72/25.4
HERE=Path(__file__).resolve().parents[1]/'verification/source-pinned-ctm-width-v2'
AUTHORITY_SHA256='96331e63af8af3c9532cccea62fb4dab3e3cf2969e92d395a6bd98f06e0d79d3'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Review(ValueError):pass
def need(v,why):
 if not v:raise Review(why)
def mat(args):
 a,b,c,d,e,f=map(float,args)
 m=np.array([[a,c,e],[b,d,f],[0,0,1.]],float)
 need(np.isfinite(m).all(),'NONFINITE_CTM');return m
def trans(m,p):
 return (m@np.array([*p,1.]))[:2]
def pt(p):return tuple(float(v) for v in p)
@dataclass
class State:
 m:np.ndarray=field(default_factory=lambda:np.eye(3))
 width:float=1.
 explicit:bool=False
 clip:bool=False
 black:bool=True
 cap:int=0
 join:int=0
 dashes:tuple=()
 def copy(self):return State(self.m.copy(),self.width,self.explicit,self.clip,self.black,self.cap,self.join,self.dashes)
PAINT={b'S':'s',b's':'s',b'f':'f',b'F':'f',b'f*':'f',b'B':'fs',b'B*':'fs',b'b':'fs',b'b*':'fs'}
TEXT={b'BT',b'ET',b'Tf',b'TL',b'Tm',b'T*',b'Tj',b'TJ',b'Td',b'TD',b'Tc',b'Tw',b'Tz',b'Ts',b"'",b'"'}
SUPPORTED=TEXT|set(PAINT)|{b'q',b'Q',b'cm',b'w',b'J',b'j',b'M',b'd',b'm',b'l',b'c',b'v',b'y',b'h',b're',b'n',b'W',b'W*',b'G',b'RG',b'g',b'rg',b'Tr'}
ZERO={b'q',b'Q',b'h',b'S',b's',b'f',b'F',b'f*',b'B',b'B*',b'b',b'b*',b'n',b'W',b'W*',b'BT',b'ET',b'T*'}
NUMERIC={b'cm':6,b'w':1,b'J':1,b'j':1,b'M':1,b'm':2,b'l':2,b'c':6,b'v':4,b'y':4,b're':4,b'G':1,b'RG':3,b'g':1,b'rg':3,b'Tr':1,b'Tm':6,b'Td':2,b'TD':2,b'TL':1,b'Tc':1,b'Tw':1,b'Tz':1,b'Ts':1}
def number(value):
 from pypdf.generic import NumberObject,FloatObject
 need(isinstance(value,(int,float,NumberObject,FloatObject)) and not isinstance(value,bool),'INVALID_NUMERIC_TYPE')
 v=float(value);need(math.isfinite(v),'NONFINITE_NUMERIC_OPERAND');return v
def check_args(args,op):
 if op in ZERO:need(len(args)==0,'INVALID_OPERATOR_ARITY')
 elif op in NUMERIC:
  need(len(args)==NUMERIC[op],'INVALID_OPERATOR_ARITY')
  vals=[number(v) for v in args]
  if op in {b'J',b'j',b'Tr'}:need(vals[0].is_integer(),'NONINTEGER_OPERATOR')
  if op in {b'G',b'RG',b'g',b'rg'}:need(all(0<=v<=1 for v in vals),'INVALID_COLOR_RANGE')
 elif op==b'd':
  need(len(args)==2 and isinstance(args[0],(list,tuple)),'INVALID_DASH_ARITY')
  vals=[number(v) for v in args[0]];phase=number(args[1]);need(phase>=0 and all(v>=0 for v in vals) and (not vals or sum(vals)>0),'INVALID_DASH_NUMERIC')
 elif op==b'Tf':
  need(len(args)==2,'INVALID_TF_ARITY');number(args[1])
 elif op in {b'Tj',b'TJ',b"'"}:need(len(args)==1,'INVALID_TEXT_ARITY')
 elif op==b'"':need(len(args)==3,'INVALID_TEXT_ARITY');number(args[0]);number(args[1])

def parse(ops):
 state=State();stack=[];paths=[];segments=[];start=last=None;path_ctm=None;rects=0;curves=False;broken=False;clip_pending=False;closed=False;text_open=False
 def begin():
  nonlocal path_ctm
  if path_ctm is None:path_ctm=state.m.copy()
  elif not np.array_equal(path_ctm,state.m):raise Review('CTM_CHANGED_DURING_PATH')
 def clear():
  nonlocal segments,start,last,path_ctm,rects,curves,broken,clip_pending,closed
  segments=[];start=last=None;path_ctm=None;rects=0;curves=False;broken=False;clip_pending=False;closed=False
 def close():
  nonlocal last,closed
  if start is not None and last is not None and start!=last:segments.append((last,start));last=start
  closed=True
 for i,(args,op) in enumerate(ops):
  need(op in SUPPORTED,'UNSUPPORTED_OPERATOR_'+op.decode('latin1'))
  check_args(args,op)
  if op==b'BT':need(not text_open and path_ctm is None,'INVALID_BT');text_open=True;continue
  if op==b'ET':need(text_open,'INVALID_ET');text_open=False;continue
  if op in TEXT or op==b'Tr':need(text_open,'TEXT_OPERATOR_OUTSIDE_BT')
  elif text_open:raise Review('NON_TEXT_OPERATOR_INSIDE_BT')
  if op==b'q':need(path_ctm is None,'STATE_DURING_PATH');stack.append(state.copy())
  elif op==b'Q':need(path_ctm is None and stack,'INVALID_STATE_POP');state=stack.pop()
  elif op==b'cm':need(path_ctm is None,'CTM_CHANGED_DURING_PATH');state.m=state.m@mat(args);need(np.isfinite(state.m).all(),'NONFINITE_CTM_PRODUCT')
  elif op==b'w':state.width=float(args[0]);state.explicit=True
  elif op==b'J':state.cap=int(args[0]);need(state.cap in (0,1,2),'INVALID_CAP')
  elif op==b'j':state.join=int(args[0]);need(state.join in (0,1,2),'INVALID_JOIN')
  elif op==b'M':need(math.isfinite(float(args[0])) and float(args[0])>=1,'INVALID_MITER_LIMIT')
  elif op==b'd':state.dashes=(tuple(map(float,args[0])),float(args[1]))
  elif op==b'G':state.black=float(args[0])==0
  elif op==b'RG':state.black=all(float(v)==0 for v in args)
  elif op==b'Tr':need(float(args[0])==0,'UNSUPPORTED_TEXT_RENDERING_MODE')
  elif op in {b'g',b'rg'}:need(all(float(v)==0 for v in args),'NONBLACK_FILL_OR_TEXT_REVIEW')
  elif op==b'm':
   begin()
   if start is not None:broken=True
   start=last=tuple(map(float,args))
  elif op==b'l':
   begin();need(last is not None,'LINE_WITHOUT_MOVE');p=tuple(map(float,args));segments.append((last,p));last=p
  elif op in {b'c',b'v',b'y'}:
   begin();need(last is not None,'CURVE_WITHOUT_MOVE');curves=True;last=tuple(map(float,args[-2:]))
  elif op==b'h':begin();close()
  elif op==b're':
   begin();rects+=1
   if start is not None:broken=True
   x,y,w,h=map(float,args);corners=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
   segments.extend(zip(corners,corners[1:]));start=last=corners[0];closed=True
  elif op in {b'W',b'W*'}:need(path_ctm is not None,'CLIP_WITHOUT_PATH');clip_pending=True
  elif op in PAINT or op==b'n':
   if op in PAINT:
    need(path_ctm is not None,'PAINT_WITHOUT_PATH')
    if op in {b's',b'b',b'b*'}:close()
    paths.append({'index':len(paths),'op_index':i,'op':op,'type':PAINT[op],'state':state.copy(),'segments':segments[:],
        'curves':curves,'broken':broken,'rects':rects,'closed':closed,'pending_clip':clip_pending})
   if clip_pending:state.clip=True
   clear()
 need(not stack and path_ctm is None and not text_open,'UNCLOSED_GRAPHICS_STATE_OR_PATH')
 return paths
def ordinary_page(p,f):
 # Deliberately excludes rotated page, UserUnit, unusual coordinate origin,
 # annotations, images, XObjects, encrypted or repaired documents.
 need(not f.is_repaired and not f.needs_pass and p.rotation==0,'UNSUPPORTED_PAGE_TRANSFORM')
 need(not p.get_images(full=True) and not p.get_xobjects() and not list(p.annots() or []) and not list(p.widgets() or []),'UNSUPPORTED_PAGE_OBJECTS')
def line_geom(dr):
 out=[]
 for e in dr['items']:
  if e[0]=='l':out.append((pt(e[1]),pt(e[2])))
  elif e[0]=='re':
   a,b,c,d=e[1];ps=[(a,b),(c,b),(c,d),(a,d),(a,b)];out.extend(zip(ps,ps[1:]))
  elif e[0]=='qu':
   q=e[1];ps=[pt(q.ul),pt(q.ur),pt(q.lr),pt(q.ll),pt(q.ul)];out.extend(zip(ps,ps[1:]))
  else:raise Review('UNSUPPORTED_ACTUAL_PATH_PRIMITIVE')
 return out
def compare_segments(want,got):
 need(len(want)==len(got),'PATH_SEGMENT_COUNT')
 remaining=list(got)
 for a,b in want:
  near=lambda u,v:math.dist(u,v)<.004 # PDF point serialization address, ≈.0014mm
  matches=[i for i,(x,y) in enumerate(remaining) if (near(a,x) and near(b,y)) or (near(a,y) and near(b,x))]
  need(len(matches)==1,'PATH_PHYSICAL_ADDRESS')
  remaining.pop(matches[0])
def diagnostic_path(p,record,dr):
 st=record['state'];need(record['op'] in {b'S',b's'} and dr['type']=='s','NOT_PURE_STROKE')
 need(st.explicit and math.isfinite(st.width) and st.width>0,'NONPOSITIVE_OR_IMPLICIT_WIDTH')
 need(not st.clip and not record['pending_clip'],'CLIPPED_STROKE_REVIEW')
 need(st.black and dr['color']==(0.,0.,0.) and dr.get('stroke_opacity',1)==1,'NONBLACK_OR_TRANSPARENT_STROKE')
 need(not record['curves'] and not record['broken'] and ((len(record['segments'])==1 and not record['closed']) or
      (len(record['segments'])==4 and record['rects']==1 and record['closed'])),'UNSUPPORTED_PATH_SHAPE')
 need(not st.dashes or not st.dashes[0],'DASH_PHASE_REVIEW')
 # Uniform similarity, including reflections. Anisotropy/skew not guessed.
 M=st.m[:2,:2];sv=np.linalg.svd(M,compute_uv=False)
 need(np.isfinite(sv).all() and min(sv)>1e-12,'SINGULAR_CTM')
 need(abs(sv[0]-sv[1])<=1e-6*max(sv),'NONUNIFORM_OR_SKEW_CTM_REVIEW')
 scale=float(np.mean(sv));width=st.width/U*scale
 wanted=[]
 for a,b in record['segments']:
  aa=trans(st.m,a);bb=trans(st.m,b)
  a2=fitz.Point(*aa)*p.transformation_matrix;b2=fitz.Point(*bb)*p.transformation_matrix
  need(math.dist(a2,b2)>2*U,'SHORT_SEGMENT_NO_INTERIOR')
  wanted.append((pt(a2),pt(b2)))
 compare_segments(wanted,line_geom(dr))
 return {'state':'PROVEN_NOMINAL_UNIFORM_CTM_INTERIOR','path_index':record['index'],'paint_operator_index':record['op_index'],
    'raw_width_pdf_points':st.width,'source_nominal_width_mm':st.width/U,'linear_ctm':M.tolist(),'translate_pdf_points':st.m[:2,2].tolist(),
    'orientation_reversed':bool(np.linalg.det(M)<0),'singular_values':sv.tolist(),'nominal_perpendicular_mm':width,
    'mupdf_reported_mm':dr['width']/U if dr.get('width') is not None else None,
    'cap':st.cap,'join':st.join,'scope':'straight segment interior; no cap, miter, fill, actual print or general norm claim',
    'segments_paper_mm':[[[x/U for x in a],[x/U for x in b]] for a,b in wanted]}
def isolated(path,paint_op_index):
 r=PdfReader(str(path));w=PdfWriter(clone_from=r);p=w.pages[0];c=ContentStream(p.get_contents(),w)
 c.operations=[([],b'n') if op in PAINT and i!=paint_op_index else (args,op)
               for i,(args,op) in enumerate(c.operations) if op not in {b'Tj',b'TJ',b"'",b'"'}]
 p.replace_contents(c);io_=io.BytesIO();w.write(io_);return fitz.open(stream=io_.getvalue(),filetype='pdf')
def suppressed(path,paint_op_index):
 r=PdfReader(str(path));w=PdfWriter(clone_from=r);p=w.pages[0];c=ContentStream(p.get_contents(),w)
 need(0<=paint_op_index<len(c.operations) and c.operations[paint_op_index][1] in (b'S',b's'),'SUPPRESSION_OPERATOR_ADDRESS')
 c.operations=[([],b'n') if i==paint_op_index else op for i,op in enumerate(c.operations)]
 p.replace_contents(c);io_=io.BytesIO();w.write(io_);return fitz.open(stream=io_.getvalue(),filetype='pdf')
def physical(page,orig,stroke,without,expected,dpi=2400):
 # Quantized local digital raster, not metrological actual ink. Selected
 # solid-line interiors only, isolated operator and original pixel witness.
 details=[];scale=dpi/72
 for a,b in expected['segments_paper_mm']:
  a=np.array(a)*U;b=np.array(b)*U;v=b-a;v=v/np.linalg.norm(v);norm=np.array([-v[1],v[0]])
  for f in (.3,.5,.7):
   mid=a+(b-a)*f;box=fitz.Rect(*(mid-.6*U),*(mid+.6*U))
   need(page.rect.contains(box),'VISIBLE_STROKE_OUTSIDE_PAGE')
   opt=dict(matrix=fitz.Matrix(scale,scale),clip=box,colorspace=fitz.csGRAY,alpha=False)
   t,z,m=stroke.get_pixmap(**opt),orig.get_pixmap(**opt),without.get_pixmap(**opt);need(t.irect==z.irect==m.irect,'RASTER_EXTENT')
   T=np.frombuffer(t.samples,dtype=np.uint8).reshape(t.height,t.width);Z=np.frombuffer(z.samples,dtype=np.uint8).reshape(z.height,z.width);M=np.frombuffer(m.samples,dtype=np.uint8).reshape(m.height,m.width)
   target=T<128;need(target.any() and np.all(Z[target]<128),'STROKE_HIDDEN_IN_ORIGINAL')
   contribution=target & (Z<128) & (M>=128)
   offsets=np.arange(-.5,.50001,.001)
   pts=(mid+offsets[:,None]*norm*U)*scale-np.array([t.x,t.y]);coords=np.floor(pts).astype(int);dark=T[coords[:,1],coords[:,0]]<128;k=len(dark)//2
   need(dark[k],'INTERIOR_NO_VISIBLE_INK')
   lo=hi=k
   while lo>0 and dark[lo-1]:lo-=1
   while hi<len(dark)-1 and dark[hi+1]:hi+=1
   need(lo>0 and hi<len(dark)-1,'RASTER_CLIPPED_TRANSVERSE')
   measured=(hi-lo+1)*.001
   need(abs(measured-expected['nominal_perpendicular_mm'])<=2*math.sqrt(2)*25.4/dpi+.003,'RASTER_WIDTH_MISMATCH')
   center=coords[k];center_unique=bool(contribution[center[1],center[0]])
   total=int(target.sum());unique=int(contribution.sum())
   # Require true visible differential at the intended centre and substantial crop contribution.
   # Black overpaint can keep original pixels dark even when this stroke is completely hidden.
   visible=center_unique and unique>=max(3,math.ceil(.5*total))
   details.append({'fraction':f,'paper_station_mm':(mid/U).tolist(),'dark_span_mm_approx':measured,'selected_dark_pixels':total,'differential_dark_pixels':unique,'center_contributes':center_unique,'visibility':'VISIBLE_SELECTED_CONTRIBUTION' if visible else 'REVIEW_AMBIGUOUS_CONTRIBUTION'})
 return {'dpi':dpi,'scope':'isolated nominal stroke and deletion differential in original at selected stations; no continuity or actual print','stations':details,'visible_station_count':sum(q['visibility']=='VISIBLE_SELECTED_CONTRIBUTION' for q in details),'review_station_count':sum(q['visibility']!='VISIBLE_SELECTED_CONTRIBUTION' for q in details)}
def _inspect(path,indices,raster=True,source_bound=False):
 path=Path(path);result={'pdf_sha256':None,'manufacturing_release_allowed':False,'scope':'nominal arithmetic, actual selected stroke differential only when available','authority_bound':source_bound,'selected':[]}
 try:
  need(path.is_file(),'PDF_MISSING');result['pdf_sha256']=sha(path)
  r=PdfReader(str(path),strict=True);need(len(r.pages)==1 and not r.is_encrypted,'ONE_UNENCRYPTED_PAGE')
  rp=r.pages[0];need(float(rp.get('/UserUnit',1))==1 and list(rp.cropbox)==list(rp.mediabox) and float(rp.mediabox.left)==float(rp.mediabox.bottom)==0,'UNSUPPORTED_PAGE_BOX_OR_UNIT')
  ops=ContentStream(rp.get_contents(),r).operations;paths=parse(ops)
  with fitz.open(path) as d:
   need(len(d)==1,'ONE_PAGE');p=d[0];ordinary_page(p,d)
   ds=p.get_drawings()
   need(len(ds)==len(paths) and all(a['type']==b['type'] for a,b in zip(paths,ds)),'PAINT_PATH_INVENTORY')
   for i in indices:
    try:
     need(type(i)==int and 0<=i<len(ds),'PATH_INDEX')
     q=diagnostic_path(p,paths[i],ds[i]);q['nominal_state']=q.pop('state')
     if raster:
      try:
       with isolated(path,q['paint_operator_index']) as iso,suppressed(path,q['paint_operator_index']) as omit:
        da=iso[0].get_drawings();need(len(da)==1,'ISOLATED_PATH_COUNT');key=lambda d:{k:v for k,v in d.items() if k!='seqno'}
        need(key(da[0])==key(ds[i]),'ISOLATED_ACTUAL_PATH_CHANGED')
        need([key(x) for x in omit[0].get_drawings(extended=True)]==[key(x) for x in p.get_drawings(extended=True) if x.get('seqno')!=ds[i]['seqno']],'SUPPRESSION_OTHER_PATH_CHANGED')
        # Fill-only text (Tr=0) cannot depend on stroke width. MuPDF reports
        # stale last painted path width even when that width has no effect on glyph fill.
        textkey=lambda x:{k:v for k,v in x.items() if k!='seqno' and not(k=='linewidth' and x['type']==0)}
        need([textkey(x) for x in omit[0].get_texttrace()]==[textkey(x) for x in p.get_texttrace()],'SUPPRESSION_TEXT_CHANGED')
        q['physical']=physical(p,p,iso[0],omit[0],q)
       if q['physical']['review_station_count']:
        q.update(state='REVIEW',reason='AMBIGUOUS_SELECTED_PAINT_CONTRIBUTION')
       else:q['state']='PROVEN_NOMINAL_UNIFORM_CTM_INTERIOR' if source_bound else 'UNBOUND_NOMINAL'
      except Review as ex:q.update(state='REVIEW',reason=str(ex))
     else:q.update(state='NOT_RASTER_VERIFIED',reason='RASTER_DISABLED')
     result['selected'].append(q)
    except Review as ex:result['selected'].append({'path_index':i,'state':'REVIEW','reason':str(ex)})
 except (Review,PdfReadError,ValueError,TypeError,KeyError,IndexError,RuntimeError,OverflowError,OSError) as ex:
  result['selected']=[{'path_index':i,'state':'REVIEW','reason':str(ex)} for i in indices]
 return result
def inspect(path,indices,raster=True):
 return _inspect(path,indices,raster,source_bound=False)
def canonical(root,rel):
 root=root.resolve();p=(root/rel).resolve();need(p.is_relative_to(root) and p.is_file(),'AUTHORITY_PATH_UNAVAILABLE');return p
def enrolled(root,ident):
 authority=HERE/'authority.json'
 if not authority.is_file() or sha(authority)!=AUTHORITY_SHA256:return {'id':ident,'state':'REVIEW','reason':'AUTHORITY_PINMAP_CHANGED'}
 pins=json.loads(authority.read_text());q=pins.get(ident)
 if q is None:return {'id':ident,'state':'REVIEW','reason':'UNKNOWN_SOURCE_ROLE'}
 try:
  p=canonical(root,q['pdf']);need(sha(p)==q['pdf_sha256'],'PDF_PIN_MISMATCH')
  reg=json.loads(canonical(root,'examples/corpus-v1.json').read_text())
  rows=[r for r in reg['sheets'] if r['id']=="СПУРВ."+ident]
  need(len(rows)==1 and rows[0]==q['registry_row'],'REGISTRY_PIN_MISMATCH')
  for rel,h in q['sources'].items():need(sha(canonical(root,rel))==h,'SOURCE_PIN_MISMATCH')
  for rel,h in q['immutable_authority_files'].items():need(sha(canonical(root,rel))==h,'REQUIREMENTS_OR_CAD_PIN_MISMATCH')
  result=_inspect(p,q['indices'],True,source_bound=True);result.update(id=ident,role=q['role'],source_sha256=q['sources'],source_nominal_mm=q['width'],registry_row=q['registry_row'],immutable_authority_sha256=q['immutable_authority_files'])
  for item in result['selected']:
   if 'nominal_perpendicular_mm' in item and abs(item['nominal_perpendicular_mm']-q['width'])>1e-5:item.update(state='REVIEW',reason='SOURCE_NOMINAL_MISMATCH')
  return result
 except (Review,OSError,ValueError,KeyError) as ex:return {'id':ident,'state':'REVIEW','reason':str(ex)}
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--root',type=Path,required=True);cli.add_argument('--id',action='append',required=True);a=cli.parse_args()
 print(json.dumps([enrolled(a.root,i) for i in a.id],ensure_ascii=False,indent=2))
