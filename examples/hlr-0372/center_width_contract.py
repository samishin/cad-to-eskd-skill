"""Selected exact A1 nominal centerline width, leaf 0372 only.
This is not a universal paper/print or role recognizer. All physical addresses
come from the independently pinned exact old-source/actual-PDF audit.
"""
from pathlib import Path
import hashlib,json,math,fitz,numpy as np
from centerlines import check_cross,is_nominal_a1_centerline_width,PDF_WIDTH_DECODE_EPS_MM
ROOT=Path(__file__).parent
U=72/25.4
AUTHORITY_SHA='f2b5951ab896235bb490ace454d22c92171ead89f1317402dad288153ba7508d'
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def read_authority():
 p=ROOT/'center-width-authority.json';need(hashlib.sha256(p.read_bytes()).hexdigest()==AUTHORITY_SHA,'centerline authority hash');a=json.loads(p.read_bytes());need(len(a['segments'])==50 and a['nominal_mm']==.30,'centerline authority inventory');return a
def core(page,a,b):
 length=math.dist(a,b);d=tuple((y-x)/length for x,y in zip(a,b));n=(-d[1],d[0]);margin=.4;pix=page.get_pixmap(dpi=1200,clip=fitz.Rect((min(a[0],b[0])-margin)*U,(min(a[1],b[1])-margin)*U,(max(a[0],b[0])+margin)*U,(max(a[1],b[1])+margin)*U),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride));scale=1200/25.4;X,Y=np.meshgrid((pix.x+np.arange(pix.width)+.5)/scale-a[0],(pix.y+np.arange(pix.height)+.5)/scale-a[1]);L=X*d[0]+Y*d[1];N=X*n[0]+Y*n[1];mask=(L>.08)&(L<length-.08)&(abs(N)<.07);need(mask.sum()>10 and np.all(im[mask]<140),'A1 centerline actual raster core hidden');return int(mask.sum())
def same(a,b,x,y,t=.001):return min(max(math.dist(a,x),math.dist(b,y)),max(math.dist(a,y),math.dist(b,x)))<t
def check_a1_centerlines(page):
 a=read_authority();need(abs(max(page.rect.width,page.rect.height)/U-841)<.01 and abs(min(page.rect.width,page.rect.height)/U-594)<.01,'selected A1 format only');ds=page.get_drawings();lines=[]
 for i,d in enumerate(ds):
  for j,it in enumerate(d['items']):
   if it[0]=='l':x,y=[tuple(v/U for v in q)for q in it[1:]];lines.append((i,j,x,y,d))
 used=set();rows=[]
 for r in a['segments']:
  x,y=r['line_mm'];hits=[(i,j,b,c,d)for i,j,b,c,d in lines if same(x,y,b,c)];need(len(hits)==1,('missing/ambiguous independent centreline address',r['index'],len(hits)));i,j,b,c,d=hits[0];need((i,j)not in used,'centerline object reuse');used.add((i,j));w=(d.get('width')or 0)/U
  need(d['type']=='s'and d.get('color')==(0.,0.,0.)and d.get('stroke_opacity',1)==1 and d.get('dashes')in ('[] 0',None)and is_nominal_a1_centerline_width(w),('A1 centerline nominal .30 physical stroke width',r['feature'],r['index'],w))
  rows.append({'pinned_old_index':r['index'],'actual_path_index':i,'actual_line_mm':[b,c],'source_feature':r['feature'],'axis':r['axis'],'actual_width_mm':w,'raster_core_samples':core(page,b,c)})
 crosses=[check_cross(page,c,a1_paper_nominal=True)for c in sorted({tuple(r['center_mm'])for r in a['segments']})]
 return {'scope':'source-bound exact selected A1 nominal .30 mm in PDF; numerical equality band not manufacturing tolerance','nominal_width_mm':.30,'pdf_decode_epsilon_mm':PDF_WIDTH_DECODE_EPS_MM,'segments':rows,'crosses':crosses,'all_50_checked':True,'manufacturing_release_allowed':False}
