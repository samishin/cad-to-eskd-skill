"""Bounded source-addressed selected font metric prototype, diagnostic only.
No inference from numeric regex, no CAD, no normative PASS. Exact independent
source authority + exact input PDF required, one supported flat vector page.
"""
import hashlib,json,math,io,statistics,tempfile,re
from pathlib import Path
import fitz,numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
U=72/25.4
ALLOWED={b'l',b'n',b'm',b'w',b'S',b'BT',b'Tm',b'Tf',b'TL',b'Tj',b'T*',b'ET',b'h',b'f*',b'q',b'Q',b'cm',b'd',b'c',b'W*',b're'}

def sha(x):return hashlib.sha256(x).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def close(a,b,t=.035):return math.dist(a,b)<t

def same(a,b,x,y):return (close(a,x)and close(b,y))or(close(a,y)and close(b,x))
def line_item(item):return [tuple(x/U for x in q)for q in item[1:]]

def vertices(d):
 out=[]
 for it in d['items']:
  if it[0]!='l':return []
  for v in it[1:]:
   p=tuple(x/U for x in v)
   if not any(close(p,x,.001)for x in out):out.append(p)
 return out

def exact_font(page,s):
 name=s['font'];candidates={f[0]for f in page.get_fonts(full=True)if re.sub(r'^[A-Z]{6}\+','',f[3])==name};need(len(candidates)==1,'ambiguous or missing embedded font');data=page.parent.extract_font(next(iter(candidates)))[-1];need(bool(data),'missing embedded font bytes');return sha(data),TTFont(io.BytesIO(data))
def glyph_bounds(page,s,role):
 font_hash,f=exact_font(page,s);gs=f.getGlyphSet();em=f['head'].unitsPerEm;out=[]
 for code,gid,origin,box in s['chars']:
  c=chr(code)
  if (role=='dimension'and c not in '0123456789')or(role!='dimension'and not('А'<=c<='Я')):continue
  need(gid!=0,'missing glyph');p=BoundsPen(gs);gs[f.getGlyphName(gid)].draw(p);need(p.bounds is not None,'missing glyph outline');scale=s['size']/U/em;out.append({'char':c,'ymin_mm':p.bounds[1]*scale,'ymax_mm':p.bounds[3]*scale,'full_height_mm':(p.bounds[3]-p.bounds[1])*scale})
 need(out,'no relevant glyph bounds');return font_hash,out

def texttrace(page):return [(i,s,''.join(chr(v[0])for v in s['chars']).strip())for i,s in enumerate(page.get_texttrace())]
def match_trace(ss,spec):
 axis=spec.get('axis',0);target=spec['baseline_mm'];ori=(1.,0.)if axis==0 else(0.,-1.);hits=[]
 for i,s,t in ss:
  if t!=spec['text']or math.dist(s['dir'],ori)>.01:continue
  box=[x/U for x in s['bbox']];c=(box[axis]+box[axis+2])/2;baseline=s['chars'][0][2][1-axis]/U
  if abs(c-target[axis])<1.6 and abs(baseline-target[1-axis])<.12:hits.append((i,s))
 need(len(hits)==1,'missing or ambiguous source-addressed text: '+spec['text']);i,s=hits[0];need(s.get('type')==0 and s.get('opacity')==1 and s.get('color')in((0.,0.,0.),(0.,),0.),'unsupported text paint');return i,s

def selected_text_mask(raw):
 """Strict flat ReportLab vector subset. Any unsupported operator -> REVIEW."""
 r=PdfReader(io.BytesIO(raw));w=PdfWriter(clone_from=r);p=w.pages[0];c=ContentStream(p.get_contents(),w);need(all(op in ALLOWED for _,op in c.operations),'unsupported content operator; no selected result');c.operations=[([],b'n')if op in (b'S',b'f*')else(args,op)for args,op in c.operations];p.replace_contents(c);out=io.BytesIO();w.write(out);return fitz.open(stream=out.getvalue(),filetype='pdf')
def raster(page,box,dpi=600):
 pix=page.get_pixmap(dpi=dpi,clip=box,colorspace=fitz.csGRAY,alpha=False);return (pix.x,pix.y,pix.width,pix.height),np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.stride))
def physical_glyph(page,textpage,s,role):
 selected=[]
 for code,gid,origin,box in s['chars']:
  c=chr(code)
  if (role=='dimension'and c not in '0123456789')or(role!='dimension'and not('А'<=c<='Я')):continue
  b=fitz.Rect(box);ka,a=raster(page,b);kb,t=raster(textpage,b);need(ka==kb,'actual glyph crop alignment');m=t<128;need(m.sum()>12 and np.all(a[m]<128),'actual selected glyph ink hidden/missing');selected.append(int(m.sum()))
 need(selected,'no selected visible glyph');return selected

def geometry_check(page,spec,paths):
 role=spec['role'];need(role in ('dimension','directed_sight_label','paired_caption','directed_view_heading'),'unsupported semantic role')
 lines=spec.get('line_segments',[]);heads=spec.get('heads',[])
 # Reference-size line vs radial leader vs sight are distinct explicit roles.
 if role=='dimension':
  kind=spec.get('kind');need((kind in ('hd','vd') and len(lines)==1 and len(heads)==2)or(kind=='radial_leader'and len(lines)==2 and len(heads)==1),'source dimension role missing physical structure')
 elif role=='directed_sight_label':need(len(lines)==1 and len(heads)==1,'source sight role invalid')
 else:need(not lines and not heads,'caption cannot masquerade as dimension')
 objects=[]
 for q in lines:
  a,b=q['endpoints_mm'];w=q['width_mm'];hits=[]
  for i,d in enumerate(paths):
   if d['type']!='s'or d.get('color')!=(0.,0.,0.)or d.get('stroke_opacity',1)!=1 or abs((d.get('width')or 0)/U-w)>.005:continue
   for j,it in enumerate(d['items']):
    if it[0]=='l'and same(a,b,*line_item(it)):hits.append((i,j))
  need(len(hits)==1,'missing/ambiguous physical dimension line or shelf');objects.append(('line',*hits[0]))
  # Actual centerline raster selected with spacing <=.5mm (not generic occlusion proof).
  n=max(1,math.ceil(math.dist(a,b)/.5));box=fitz.Rect((min(a[0],b[0])-.18)*U,(min(a[1],b[1])-.18)*U,(max(a[0],b[0])+.18)*U,(max(a[1],b[1])+.18)*U);need((box.width*600/72+2)*(box.height*600/72+2)<6_000_000,'selected line raster ROI too large');meta,px=raster(page,box,600);scale=600/25.4
  for k in range(n):
   x,y=[u+(v-u)*(k+.5)/n for u,v in zip(a,b)];ix=round(x*scale-.5-meta[0]);iy=round(y*scale-.5-meta[1]);need(1<=iy<px.shape[0]-1 and 1<=ix<px.shape[1]-1 and px[iy-1:iy+2,ix-1:ix+2].min()<140,'actual physical line ink hidden')
 for v in heads:
  hits=[]
  for i,d in enumerate(paths):
   if d['type']!='f'or d.get('fill')!=(0.,0.,0.)or d.get('fill_opacity',1)!=1:continue
   t=vertices(d)
   if len(t)==3 and all(any(close(x,y)for y in t)for x in v):hits.append(i)
  need(len(hits)==1,'missing/ambiguous physical arrow head');objects.append(('head',hits[0]));c=tuple(sum(x[i]for x in v)/3 for i in(0,1));_,ink=raster(page,fitz.Rect((c[0]-.1)*U,(c[1]-.1)*U,(c[0]+.1)*U,(c[1]+.1)*U),600);need(ink.size and ink.min()<140,'actual physical arrow head ink hidden')
 need(len(set(objects))==len(objects),'reused physical objects within source role');return objects

def inspect_content(raw,a):
 """Private physical check; caller must use exact authority-bound verify().
 Tests deliberately call this on synthetic fixtures to verify content rejection.
 """
 with fitz.open(stream=raw,filetype='pdf')as doc:
  need(len(doc)==1 and not doc.is_repaired and not doc.needs_pass,'one exact page only');p=doc[0];need(not p.rotation and not p.get_images(full=True)and not p.get_xobjects()and not list(p.annots()or [])and not list(p.widgets()or []),'unsupported objects or rotation');ss=texttrace(p);paths=p.get_drawings();seen_text=set();seen_geom=set();dims=[];labs=[]
  specs=a['dimensions']+a['labels'];need(len(a['dimensions'])>=3,'insufficient independent source dimension addresses');need(all(o['role']=='dimension'for o in a['dimensions']),'non-dimension source role in dimension inventory')
  pairs={}
  for l in a['labels']:
   if l['role']=='paired_caption':need(re.fullmatch(r'([А-Я])[-–]\1',l['text']) is not None,'paired section caption role/text mismatch')
   else:
    need(l['role']in ('directed_view_heading','directed_sight_label') and 'pair_id'in l and re.fullmatch('[А-Я]',l['text'])is not None,'directed view role/text mismatch');pairs.setdefault(l['pair_id'],[]).append(l)
  for group in pairs.values():need(len(group)==2 and len({l['text']for l in group})==1 and {l['role']for l in group}=={'directed_view_heading','directed_sight_label'},'directed view sight/caption pair source missing or mismatched')
  # First actual role/address geometry, then font/visibility. No role based on string alone.
  for spec in specs:
   objects=geometry_check(p,spec,paths);need(not set(objects)&seen_geom,'same physical dimension geometry reused');seen_geom.update(objects);i,s=match_trace(ss,spec);need(i not in seen_text,'same text witness reused');seen_text.add(i);book=(dims if spec['role']=='dimension'else labs);book.append((spec,i,s,objects))
  need(len(dims)>=3,'insufficient distinct observed dimension witnesses')
  with selected_text_mask(raw)as tdoc:
   tp=tdoc[0];need([(i,s['font'],s['size'],s['chars'])for i,s,_ in ss]==[(i,s['font'],s['size'],s['chars'])for i,s,_ in texttrace(tp)],'text-only actual identity changed');out=[]
   for spec,i,s,obj in dims+labs:
    fh,bounds=glyph_bounds(p,s,spec['role']);pixels=physical_glyph(p,tp,s,spec['role']);out.append({'role':spec['role'],'id':spec['id'],'text':spec['text'],'trace_index':i,'font_sha256':fh,'font':s['font'],'embedded_em_mm':s['size']/U,'glyph_bounds':bounds,'selected_600dpi_visible_glyph_pixels':pixels,'actual_vector_objects':obj})
  D=out[:len(dims)];L=out[len(dims):];need(len({x['font_sha256']for x in D})==1,'mixed embedded dimension font; no ratio inference');need(max(x['embedded_em_mm']for x in D)-min(x['embedded_em_mm']for x in D)<.001,'mixed primary dimension size; no pooling');em=statistics.median(x['embedded_em_mm']for x in D);digit=statistics.median(statistics.median(b['full_height_mm']for b in x['glyph_bounds'])for x in D)
  for x in L:
   need(x['font_sha256']==D[0]['font_sha256'],'different embedded font face; no EM ratio comparison');ratio=x['embedded_em_mm']/em;x['same_face_em_ratio']=ratio;x['body_top_to_digit_height_diagnostic']=[b['ymax_mm']/digit for b in x['glyph_bounds']];x['full_outline_to_digit_height_diagnostic']=[b['full_height_mm']/digit for b in x['glyph_bounds']];x['status']='SELECTED_SAME_FACE_EM_DOUBLE_OBSERVED'if abs(ratio-2)<.01 else 'REVIEW_SELECTED_EM_SIZE_RELATION';
  # .01 only profile-internal numerical evidence for exact authored 2x, not a normative approximate threshold.
  return {'status':'SELECTED_SOURCE_ADDRESSED_DIAGNOSTIC_ONLY','dimension_witnesses':D,'label_witnesses':L,'unclassified_single_letter_traces_not_promoted':a.get('unclassified_single_count',0),'manufacturing_release_allowed':False,'complete_normative_review':False}

def verify(raw,authority_bytes,expected_authority_sha,root=None):
 need(sha(authority_bytes)==expected_authority_sha,'independent authority SHA mismatch');a=json.loads(authority_bytes);need(sha(raw)==a['pdf_sha256'],'exact source-addressed PDF SHA mismatch')
 if a.get('source_files'):
  need(root is not None,'source-bound root required');root=Path(root).resolve()
  for path,h in a['source_files'].items():
   p=(root/path).resolve();need(p.is_relative_to(root)and p.is_file()and sha(p.read_bytes())==h,'source authority file mismatch')
 else:raise ValueError('no independent source authority (synthetic fixtures use private content test only)')
 return inspect_content(raw,a)

# Add-only registered-cases CLI: only pre-reviewed, immutable packaged authorities.
# Intentionally no arbitrary authority path/sha supplied by CLI user and no
# auto-registration by matching new strings. The registry may grow, but a
# selected old exact PDF/source revision must remain the same for its case.
PACKAGED_PIN_MAP_SHA256='bc2d22db934e61ca7865ce09cef810cabd8097c7d0c27ed03e0f73c658242812'
PACKAGED_PRIOR_PROOF_SHA256='5e4dd99d80b2e113fe10c814c650d051e8d71898d24f08cdd5b4fc6c2e9481f3'
PACKAGED_CASE_DIR='verification/source-addressed-font-v1'

def audit_cases(root,sheets=None):
 root=Path(root).resolve();case=(root/PACKAGED_CASE_DIR).resolve();need(case.is_relative_to(root),'case directory outside root');pin_path=case/'authority-pins.json';pins_raw=pin_path.read_bytes();need(sha(pins_raw)==PACKAGED_PIN_MAP_SHA256,'packaged authority pin-map identity mismatch');pins=json.loads(pins_raw);need(len(pins)==20 and set(pins)=={f'{i:04d}-authority.json'for i in range(374,394)},'packaged authority inventory mismatch');need(sha((case/'independent-prior-proof.json').read_bytes())==PACKAGED_PRIOR_PROOF_SHA256,'packaged independent prior proof identity mismatch')
 registry_path=root/'examples/corpus-v1.json';registry_raw=registry_path.read_bytes();rows=json.loads(registry_raw)['sheets'];by={r['id']:r for r in rows};need(len(by)==len(rows),'duplicate registry identities');wanted=sorted(pins)if sheets is None else []
 if sheets is not None:
  for s in sheets:
   m=re.fullmatch(r'(?:СПУРВ\.)?(\d{4})',s);need(m is not None,'sheet must be one selected exact identifier');n=m[1]+'-authority.json';need(n in pins,'unknown source-addressed selected case (not enrolled)');wanted.append(n)
  need(len(set(wanted))==len(wanted)and wanted,'duplicate/empty selected cases');wanted.sort()
 results=[]
 for name in wanted:
  expected_id='СПУРВ.'+name[:4];receipt={'id':expected_id,'authority_sha256':pins[name]}
  try:
   b=(case/name).read_bytes();need(sha(b)==pins[name],'packaged authority bytes mismatch');a=json.loads(b);need(a['sheet']==expected_id and a['prior_review_sha256']==PACKAGED_PRIOR_PROOF_SHA256 and a['scope']=='independent source-addressed selected frozen drawing metrics only','case authority role/sheet scope mismatch');row=by.get(expected_id);need(row is not None,'exact selected sheet not in registry');need(row['pdf_sha256']==a['pdf_sha256'],'registered PDF revision differs from selected authority');pdf=(root/row['pdf']).resolve();leaf=root/'examples'/('hlr-'+name[:4]);need(pdf==leaf/('SPURV-'+name[:4]+'.pdf') and pdf.is_relative_to(root),'registered selected PDF address differs');need(set(a['source_files'])=={str((leaf/f).relative_to(root))for f in ('drawing.py','check.py','sheet_style.py')},'selected source file inventory mismatch');receipt.update(pdf_sha256=a['pdf_sha256'],source_files=a['source_files']);q=verify(pdf.read_bytes(),b,pins[name],root);receipt.update(q)
  except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,AssertionError,OverflowError,OSError)as e:receipt.update(status='REVIEW_UNSUPPORTED',reason=str(e),manufacturing_release_allowed=False,complete_normative_review=False)
  results.append(receipt)
 selected=[r for r in results if r['status']=='SELECTED_SOURCE_ADDRESSED_DIAGNOSTIC_ONLY'];labels=[v for r in selected for v in r['label_witnesses']];dimensions=[v for r in selected for v in r['dimension_witnesses']];summary={'selected_case_count':len(wanted),'observed_selected_case_count':len(selected),'review_case_count':len(results)-len(selected),'selected_dimension_witness_count':len(dimensions),'paired_caption_count':sum(v['role']=='paired_caption'for v in labels),'directed_view_heading_count':sum(v['role']=='directed_view_heading'for v in labels),'directed_sight_label_count':sum(v['role']=='directed_sight_label'for v in labels),'observed_same_face_em_double_count':sum(v['status']=='SELECTED_SAME_FACE_EM_DOUBLE_OBSERVED'for v in labels),'review_em_relation_count':sum(v['status']!='SELECTED_SAME_FACE_EM_DOUBLE_OBSERVED'for v in labels),'unclassified_single_letter_traces_not_promoted':sum(r['unclassified_single_letter_traces_not_promoted']for r in selected)}
 return {'schema':1,'status':'SELECTED_SOURCE_ADDRESSED_DIAGNOSTIC_ONLY'if summary['review_case_count']==summary['review_em_relation_count']==0 else 'DIAGNOSTIC_WITH_REVIEW','scope':'explicitly enrolled source-addressed font relation only; existing generic font screen independent, no automatic status promotion, no normative PASS','current_registry_sha256':sha(registry_raw),'packaged_authority_pinmap_sha256':PACKAGED_PIN_MAP_SHA256,'prior_proof_sha256':PACKAGED_PRIOR_PROOF_SHA256,'summary':summary,'cases':results,'existing_font_screen_counts_modified':False,'manufacturing_release_allowed':False,'complete_normative_review':False}

if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--sheet',action='append',default=None,help='one explicitly enrolled 0374–0393, may repeat; default all20');args=ap.parse_args()
 try:
  result=audit_cases(args.root,args.sheet);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(0 if result['status']=='SELECTED_SOURCE_ADDRESSED_DIAGNOSTIC_ONLY'else 2)
 except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,AssertionError,OverflowError,OSError)as e:
  print(json.dumps({'status':'REVIEW_UNSUPPORTED','reason':str(e),'manufacturing_release_allowed':False,'complete_normative_review':False},ensure_ascii=False,indent=2));raise SystemExit(2)
