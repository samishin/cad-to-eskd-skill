"""Conservative PDF page-box equivalence using existing PyMuPDF low-level API."""
from decimal import Decimal, InvalidOperation
import math,re
_NUM=re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')
_INT=re.compile(r'[+-]?[0-9]+')
_REF=re.compile(r'([1-9][0-9]*)\s+0\s+R')
class PageGeometryError(ValueError):pass
def fail(reason):raise PageGeometryError("PDF_PAGE_GEOMETRY: "+reason)
def object_ref(doc,value):
 m=_REF.fullmatch(value.strip())
 if not m:fail("unsupported or malformed indirect reference")
 x=int(m.group(1))
 if x>=doc.xref_length():fail("out-of-range indirect reference")
 return x
def resolve(doc,typ,value):
 seen=set()
 while typ=='xref':
  x=object_ref(doc,value)
  if x in seen or len(seen)>=32:fail("cyclic/deep indirect value")
  seen.add(x)
  if doc.xref_is_stream(x):fail("stream instead of scalar/array")
  value=doc.xref_object(x,compressed=True).strip()
  typ='xref' if _REF.fullmatch(value) else 'array' if value.startswith('[') else 'number'
 return typ,value
def decimal(value):
 if not _NUM.fullmatch(value):fail("invalid PDF number")
 try:n=Decimal(value)
 except InvalidOperation:fail("invalid PDF number")
 if not n.is_finite() or abs(n)>Decimal('1e9'):fail("unreasonable PDF coordinate")
 return n
def number_value(doc,typ,value,integer=False):
 typ,value=resolve(doc,typ,value)
 if typ not in ('int','float','number'):fail("expected number")
 if integer and not _INT.fullmatch(value):fail("expected integral Rotate")
 return decimal(value)
def rectangle(doc,typ,value):
 typ,value=resolve(doc,typ,value)
 if typ!='array' or not value.startswith('[') or not value.endswith(']'):fail("expected box array")
 tokens=value[1:-1].split()
 coords=[]
 while tokens:
  if len(tokens)>=3 and tokens[2]=='R':
   t,v=resolve(doc,'xref',' '.join(tokens[:3]));tokens=tokens[3:]
   if t not in ('number','float','int'):fail("invalid indirect box coordinate")
  else:v=tokens.pop(0)
  coords.append(decimal(v))
 if len(coords)!=4:fail("box needs four coordinates")
 if coords[0]>=coords[2] or coords[1]>=coords[3]:fail("degenerate or reversed box")
 return tuple(coords)
def ancestors(page):
 doc=page.parent
 if not doc.is_pdf or doc.is_repaired:fail("non-PDF or repaired PDF")
 x=page.xref;seen=set();chain=[]
 while True:
  if x in seen or len(seen)>=128:fail("cyclic/deep page tree")
  seen.add(x);chain.append(x)
  typ,name=doc.xref_get_key(x,'Type')
  if typ!='name' or name!=('/Page' if len(chain)==1 else '/Pages'):fail("invalid page tree node type")
  typ,parent=doc.xref_get_key(x,'Parent')
  if typ=='null':
   if len(chain)==1:fail("page has no parent")
   break
  if typ!='xref':fail("invalid page parent")
  x=object_ref(doc,parent)
 return doc,chain
def inherited(doc,chain,key):
 for x in chain:
  typ,value=doc.xref_get_key(x,key)
  if typ!='null':return typ,value
 return 'null','null'
def check_page_geometry(page):
 """Fail closed on actual crop, nontrivial rotation, non-unit scale or malformed boxes."""
 try:
  doc,chain=ancestors(page)
  media=rectangle(doc,*inherited(doc,chain,'MediaBox'))
  typ,value=inherited(doc,chain,'CropBox')
  crop=media if typ=='null' else rectangle(doc,typ,value)
  if crop!=media:fail("actual CropBox differs from MediaBox")
  typ,value=inherited(doc,chain,'Rotate')
  rotate=Decimal(0) if typ=='null' else number_value(doc,typ,value,integer=True)
  if rotate%90 or rotate%360 or page.rotation:fail("rotated page")
  # UserUnit is a page entry, not inherited. Unsupported non-unit values are
  # rejected rather than letting a physical scale change pass.
  typ,value=doc.xref_get_key(chain[0],'UserUnit')
  unit=Decimal(1) if typ=='null' else number_value(doc,typ,value)
  if unit!=1:fail("non-unit UserUnit (physical scale)")
  width,height=(float(media[2]-media[0]),float(media[3]-media[1]))
  rect=page.rect
  if not all(math.isfinite(v) for v in rect) or abs(rect.width-width)>.005 or abs(rect.height-height)>.005:fail("rendered rectangle disagrees with raw boxes")
  return {'media':tuple(float(v) for v in media),'crop':tuple(float(v) for v in crop),'rotation':int(rotate),'user_unit':float(unit)}
 except PageGeometryError:raise
 except (ValueError,TypeError,RuntimeError,OverflowError,AttributeError) as exc:fail(f"unreadable page metadata: {exc}")
