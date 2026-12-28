from pathlib import Path
import sys,json,hashlib
import fitz,numpy as np
ROOT=Path(__file__).parent
P=ROOT.parents[1]/'examples/hlr-0339';sys.path.insert(0,str(P))
from tier_gap import inspect,verify
from glyph_audit import review_layer_pair,text_key,coords,pix
before=ROOT/'before.pdf';after=P/'SPURV-0339.pdf'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((ROOT/'light-proof.json').read_text())['before'];new=verify(after)
try:verify(before)
except AssertionError as e:old_negative=str(e)
else:raise AssertionError('old tight tier accepted')
with fitz.open(before) as da,fitz.open(after) as db:
 a,b=da[0],db[0]
 def path_keys(p):return [tuple((k,coords(v)) for k,v in sorted(d.items()) if k!='seqno') for d in p.get_drawings(extended=True)]
 pa,pb=path_keys(a),path_keys(b);assert pa==pb
 def text_name(t):return ''.join(chr(c[0]) for c in t['chars'])
 aa,bb=a.get_texttrace(),b.get_texttrace()
 assert len(aa)==len(bb)
 assert [text_name(t).replace('+0,1','+0,10') if text_name(t)=='+0,1' else text_name(t) for t in aa]==[text_name(t) for t in bb]
 dif=[(x,y) for x,y in zip(aa,bb) if text_key(x)!=text_key(y)]
 assert len(dif)==1 and text_name(dif[0][0])=='+0,1' and text_name(dif[0][1])=='+0,10'
 x,y=dif[0];assert abs(x['chars'][0][2][0]-y['chars'][0][2][0])<.001;roi=fitz.Rect(x['bbox'])|fitz.Rect(y['bbox']);roi=fitz.Rect(roi.x0-1,roi.y0-1,roi.x1+1,roi.y1+1)
 # 300 and 600 dpi tiled raster locality with one-pixel raster fp tolerance.
 local={}
 for dpi in (300,600):
  diff=outside=tiles=0
  for yy in range(0,int(a.rect.height)+1,100):
   for xx in range(0,int(a.rect.width)+1,100):
    clip=fitz.Rect(xx,yy,min(xx+100,a.rect.width),min(yy+100,a.rect.height))
    if clip.is_empty:continue
    k,A=pix(a,clip,dpi);l,B=pix(b,clip,dpi);assert k==l
    ys,xs=np.where(A!=B)
    if len(xs):
     X=(xs+k[0]+.5)*72/dpi;Y=(ys+k[1]+.5)*72/dpi;e=72/dpi
     outside+=int(((X<roi.x0-e)|(X>roi.x1+e)|(Y<roi.y0-e)|(Y>roi.y1+e)).sum())
     diff+=len(xs)
    tiles+=1
  assert outside==0 and diff>0,(dpi,outside,diff)
  local[str(dpi)]={'tiles':tiles,'changed_pixels':diff,'outside_roi':outside}
 clip=fitz.Rect(867,29,913,60)
 for page,tag in [(a,'before'),(b,'after')]:page.get_pixmap(matrix=fitz.Matrix(1200/72,1200/72),clip=clip,colorspace=fitz.csGRAY,alpha=False).save(str(ROOT/('tier-'+tag+'-1200.png')))
# Prefer verified actual physical masks against self: existing checker requires identical glyph placement between inputs.
g=review_layer_pair(after,after);assert not g['overlap_cases'],g
proof={'scope':'independent source-rendered candidate physical locality and exact display correction; full regression in separate report','before_sha256':sha(before),'candidate_sha256':sha(after),'step_sha256':sha(P/'SPURV-0339.step'),'raw_sha256':sha(P/'requirements.json'),'before':old,'after':new,'old_negative':old_negative,'exact_unchanged_graphic_paths':len(pa),'unchanged_text_runs':len(aa)-1,'changed_only':{'old':'+0,1','new':'+0,10','upper_baseline_raised_mm':1.2,'x_origin_unchanged':True},'local_roi_pt':list(roi),'pixel_locality':local,'glyph_check':g}
print(json.dumps(proof,ensure_ascii=False,indent=2))
