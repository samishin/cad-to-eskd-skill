"""Fixed address-bound diagnostic §5.10; no general glyph/ESKD conformity claim."""
import math,io,json,hashlib,copy,sys,tempfile
from pathlib import Path
import fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
U=72/25.4
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
L=lambda p:json.loads(Path(p).read_text())
def need(x,msg):
 if not x:raise ValueError(msg)
def eq(x,y,t=.06):return math.dist(x,y)<t
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
PIN={}
def declarations(id):raise ValueError('explicit fixed profile declaration required')
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def trace_signature(s):return [(x['font'],x['dir'],x['chars'],x['size']) for x in s]
def text_only(path):
 r=PdfReader(str(path));w=PdfWriter(clone_from=r);p=w.pages[0];stream=ContentStream(p.get_contents(),w)
 paint={b'S',b's',b'f',b'F',b'f*',b'B',b'B*',b'b',b'b*'}
 need(not any(op in (b'Do',b'INLINE IMAGE',b'sh') for _,op in stream.operations),'unsupported external or image paint in physical screen')
 stream.operations=[([],b'n') if op in paint else (args,op) for args,op in stream.operations];p.replace_contents(stream);mem=io.BytesIO();w.write(mem);return fitz.open(stream=mem.getvalue(),filetype='pdf')
def physical_font(p):
 ff=p.get_fonts(full=True);need(len({f[0] for f in ff})==1,'unsupported multiple embedded faces')
 n=ff[0][0];_,_,ext,buf=p.parent.extract_font(n);need(ext=='TrueType' and buf,'embedded TrueType required')
 f=TTFont(io.BytesIO(buf));return f,hashlib.sha256(buf).hexdigest()
def ink_exact(p,tp,ch):
 box=fitz.Rect(ch[3]);M=fitz.Matrix(600/72,600/72)
 a=tp.get_pixmap(matrix=M,clip=box,colorspace=fitz.csGRAY,alpha=False);b=p.get_pixmap(matrix=M,clip=box,colorspace=fitz.csGRAY,alpha=False)
 need((a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height),'raster alignment')
 aa=np.frombuffer(a.samples_mv,dtype=np.uint8);bb=np.frombuffer(b.samples_mv,dtype=np.uint8);m=aa<64;nt=int(m.sum());missing=int((m&(bb>=160)).sum())
 need(nt>3 and missing==0,'actual glyph visible ink missing')
 return nt
def all_pair_ratio(d,a):
 R=[x/y for x in a for y in d];need(min(R)>=1.7 and max(R)<=2.3,'internal approximate 2x ratio review');return min(R),max(R)
def inspect(path,id,decl=None,expected_sha=None,internal_mutation=False):
 # Public exact gate only; internal mutation mode used in targeted tests, never production authority.
 need(internal_mutation or H(path)==expected_sha==PIN[id][1],'stale PDF revision')
 expected=declarations(id);decl=decl or expected
 need(decl==expected,'role/address/ID differs from independent fixed profile declaration')
 with fitz.open(path) as doc,text_only(path) as tdoc:
  need(len(doc)==len(tdoc)==1 and doc[0].rotation==0,'fixed page unsupported');p=doc[0];tp=tdoc[0];tr=p.get_texttrace()
  need(p.rect==tp.rect and trace_signature(tr)==trace_signature(tp.get_texttrace()),'physical text layer identity')
  f,font_hash=physical_font(p);gs=f.getGlyphSet();em=f['head'].unitsPerEm
  lines=[];arrows=[];paths=p.get_drawings()
  for i,dr in enumerate(paths):
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]]
     if dr['type']=='s':lines.append((i,a,b,w))
     pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append((i,pts))
  def line(a,b,width):
   c=[i for i,x,y,w in lines if abs(w-width)<.008 and ((eq(a,x) and eq(b,y)) or(eq(a,y) and eq(b,x)))]
   need(c,'physical dimension/cut anchor absent');return c
  def arrow(t,d):
   h=[]
   for i,pts in arrows:
    v=[(q[0]-t[0])*d[0]+(q[1]-t[1])*d[1] for q in pts]
    if min(math.dist(t,q) for q in pts)<.06 and max(v)<.07 and min(v)<-1:h.append(i)
   need(len(h)==1,'physical arrow address/direction ambiguous or absent')
   return h[0]
  def span(q,kind):
   s=tr[q['trace']];need(text(s)==q['text'] and eq(s['dir'],q['dir']),('trace role or text',q['id']))
   loc=((s['bbox'][0]+s['bbox'][2])/2/U,s['chars'][0][2][1]/U) if q['dir']==(1,0) else (s['chars'][0][2][0]/U,(s['bbox'][1]+s['bbox'][3])/2/U)
   need(eq(loc,q['baseline'],.2),('actual text baseline/role address',q['id'],loc,q['baseline']))
   selected=[]
   for j,ch in enumerate(s['chars']):
    code,gid,orig,box=ch;v=chr(code)
    if kind=='digits' and v not in '0123456789':continue
    if kind=='letters' and not ('А'<=v<='Я'):continue
    need(gid>0,'unresolved embedded glyph')
    pen=BoundsPen(gs);gs[f.getGlyphName(gid)].draw(pen);need(pen.bounds and pen.bounds[3]>pen.bounds[1],'embedded outline absent')
    h=(pen.bounds[3]-pen.bounds[1])/em*s['size']/U;need(math.isfinite(h) and h>0,'invalid outline height')
    selected.append({'char':v,'index':j,'gid':gid,'height_mm':h,'bbox_mm':[x/U for x in box],'visible_core_ink_pix':ink_exact(p,tp,ch)})
   need(selected,'no selected glyph')
   return {'id':q['id'],'role':q['role'],'trace':q['trace'],'text':q['text'],'baseline_mm':loc,'bbox_mm':[x/U for x in s['bbox']],'embedded_font_size_pt':s['size'],'glyphs':selected}
  dims=[];labels=[]
  for q in decl['dimensions']:
   a,b=q['a'],q['b'];v=np.asarray(b)-a;v=v/np.linalg.norm(v)
   row=span(q,'digits');row['physical_dimension_line_paths']=line(*q.get('line',(a,b)),.30);row['physical_arrow_paths']=[arrow(a,v if q.get('outside') else -v),arrow(b,-v if q.get('outside') else v)];dims.append(row)
  for q in decl['labels']:
   row=span(q,'letters');matches=[m for m in decl['markers'] if m['trace']==q['trace']]
   if matches:
    m=matches[0];t,d0,o=m['tip'],m['dir'],m['trace_dir'];h,k=m['half_length'];row['physical_cut_trace_paths']=line(add(t,o,h),add(t,o,-k),.8);row['physical_cut_stem_paths']=line(add(t,d0,-m['stem']),t,.3);row['physical_cut_arrow_path']=arrow(t,d0)
   elif q['role'] in ('detail_reference_letter','detail_caption'):
    # Explicit bounded detail source and displayed circle, rather than a cut-marker pair.
    m=decl['detail']
    def circle(c,r):
     found=0
     for path in paths:
      if abs((path.get('width') or 0)/U-.30)>.008:continue
      for it in path['items']:
       if it[0]=='c' and all(abs(math.dist(tuple(v/U for v in x),c)-r)<.04 for x in (it[1],it[-1])):found+=1
     need(found==4,'physical detail circle absent')
     return found
    row['physical_detail_circles']=[circle(m['source_center'],m['source_radius']),circle(m['detail_center'],m['detail_radius'])]
    row['physical_detail_reference_paths']=[line(*l,.30) for l in m['shelf_lines']]
    need(text(tr[m['source_trace']])==m['letter'] and text(tr[m['caption_trace']]).startswith(m['letter']+' '),'detail role/address')
   else:
    # caption matches both physically addressed marker letters on this sheet; not arbitrary table reference
    letter=q['text'][0];peers=[m for m in decl['markers'] if tr[m['trace']] and text(tr[m['trace']])==letter];need(len(peers)==2,'caption does not have two physical cut marker addresses');row['paired_cut_trace_indices']=[m['trace'] for m in peers]
   labels.append(row)
  D=[g['height_mm'] for a in dims for g in a['glyphs']];A=[g['height_mm'] for a in labels for g in a['glyphs']]
  need(len(dims)>=3 and len(D)>=3 and len(A)>0,'insufficient selected dimensional reference')
  v=all_pair_ratio(D,A)
  return {'status':'SELECTED_ADDRESSED_FONT_RATIO_SCREEN_OK','pdf_sha256':H(path),'font_sha256':font_hash,'dimension_count':len(dims),'digit_count':len(D),'label_count':len(labels),'letter_count':len(A),'digit_height_min_max_mm':[min(D),max(D)],'letter_height_min_max_mm':[min(A),max(A)],'all_pair_ratio_min_max':v,'individual_pairs':len(D)*len(A),'dimensions':dims,'labels':labels,'scope':'selected actual embedded outline height and physical glyph core ink; all selected ratios; not full conformity','internal_range_not_normative':[1.7,2.3],'unselected_roles':'UNKNOWN_NOT_ASSESSED','manufacturing_release_allowed':False}
