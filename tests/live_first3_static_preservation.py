"""Exact replay of six old registered PDFs, bounded new cut changes only."""
from pathlib import Path
import hashlib,json,sys
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from live_cut_terminal import receipt,textkey,U,raster_diff_outside,expected,inspect,STEM
from pdf_glyph_collision_screen import key
from flange_sheet import drawing,check
from pocket_sheet import draw as pd,audit as pc
from slot_sheet import draw as sd,audit as sc
O=ROOT/'actual/static-replay';O.mkdir(parents=True,exist_ok=True)
def sha(f): return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def main():
 results=[]
 for name,profile,source,render,verify in [('flange','flange','flange',drawing,check),('pocket','pocket','pocket',pd,pc)]+[('slots-'+i,'slotted_plate','slots/'+i,sd,sc)for i in ('guide','seat','bridge','locators')]:
  src=ROOT/'examples'/source;g=json.load(open(src/'geometry.json'));f=O/name;f.mkdir(exist_ok=True);old=src/'drawing.pdf';replay=f/'legacy.pdf';new=f/'live.pdf';meta=render(replay,g);assert sha(old)==sha(replay);assert verify(replay,g,meta)==json.load(open(src/'acceptance.json'));render(new,g,live_terminal=True);r=receipt(new,g,profile,render)
  with fitz.open(old)as a,fitz.open(new)as b:
   x,y=a[0].get_drawings(),b[0].get_drawings();assert len(x)==len(y);u,v=a[0].get_texttrace(),b[0].get_texttrace();assert len(u)==len(v)
   dif=[i for i,(p,q)in enumerate(zip(x,y))if key(p,('seqno',))!=key(q,('seqno',))];width=[i for i in dif if key(x[i],('seqno','width'))==key(y[i],('seqno','width'))];geom=sorted(set(dif)-set(width));assert len(geom)==6
   # independently proved actual cut indices from new PDF, not path appearance alone.
   expected_indices=[]
   for z in expected(profile,g)[0]:
    a0=z.paper();_,indices=inspect(b[0],{'id':z.address,'role':'cut','tip_mm':a0['tip'],'direction':a0['look'],'shaft_width_mm':STEM,'tick_width_mm':a0['width'],'near_tick_end_sign':1 if a0['outward'][0]>0 else -1});expected_indices.extend(k[1] for k in indices)
   assert sorted(expected_indices)==geom
   # Pinned gate receipt fields differ by version; use source role physical endpoints and candidate path envelopes.
   gd=[i for i,(p,q)in enumerate(zip(u,v))if textkey(p)!=textkey(q)];assert len(gd)==2 and all(''.join(chr(c[0])for c in u[i]['chars'])==''.join(chr(c[0])for c in v[i]['chars'])=='А' for i in gd)
   wproof=[];rois=[]
   for i in width:
    w1,w2=x[i]['width']/U,y[i]['width']/U;assert .4<w1<.5 and abs(w2-.5)<.001;wproof.append([i,w1,w2])
   for i in dif:
    a0,b0=x[i]['rect'],y[i]['rect'];rois.append((min(a0.x0,b0.x0)/U-.7,min(a0.y0,b0.y0)/U-.7,max(a0.x1,b0.x1)/U+.7,max(a0.y1,b0.y1)/U+.7))
   for i in gd:
    z=fitz.Rect(u[i]['bbox'])|fitz.Rect(v[i]['bbox']);rois.append((z.x0/U-.7,z.y0/U-.7,z.x1/U+.7,z.y1/U+.7))
   raster=[raster_diff_outside(a[0],b[0],rois,k)for k in (300,600)]
   results.append({'case':name,'legacy_pdf_exact_sha256':sha(old),'new_pdf_sha256':sha(new),'same_path_count':len(x),'cut_changed_paths':geom,'width_only_main_view_paths':wproof,'moved_cut_label_paths':gd,'outside_roi':raster,'complete_normative_review':False,'manufacturing_release_allowed':False,'actual_cut_receipt':r})
  print('PASS',name,flush=True)
 (O/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
