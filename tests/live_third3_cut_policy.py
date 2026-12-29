"""Independent selected physical cut negatives on actual fresh authorized packages."""
from pathlib import Path
import sys,json,hashlib,copy,subprocess,tempfile,shutil,fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from live_cut_third3 import expected,source_hashes,verify_package,render_args,audit,U,inspect,STEM,sha
from live_cut_terminal import raster_diff_outside,textkey,key
OUT=ROOT/'actual/third3-proof';OUT.mkdir(exist_ok=True)
def write(p,q):p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
def main():
 results=[];neg={}
 for profile,leaf in [('bearing_cup','bearing-cup'),('dovetail_guide','dovetail'),('arc_slot_plate','arc-slot')]:
  base=ROOT/'verification'/('live-'+leaf);rejected={}
  for case in ('novel','boundary'):
   folder=base/(case+'-output');g=json.load(open(folder/'geometry.json'));r=json.load(open(folder/'requirements.json'));pack=json.load(open(folder/'package.json'));acc=json.load(open(folder/'acceptance.json'));step=folder/'source.step';pdf=folder/'drawing.pdf';assert verify_package(folder,profile,pack['files_sha256']);proof=acc['live_cut_terminal'];assert len(proof['physical_roles'])=={'bearing_cup':2,'dovetail_guide':4,'arc_slot_plate':6}[profile] and all(x['other_background_role_ink_pixels']==0 for x in proof['physical_roles']);assert proof['source_file_sha256']==source_hashes(profile)
   dir0=OUT/(leaf+'-'+case);dir0.mkdir(exist_ok=True);old=dir0/'legacy.pdf';old2=dir0/'legacy-repeat.pdf';render_args(profile,old,step,g,r,live_terminal=False);render_args(profile,old2,step,g,r,live_terminal=False);assert sha(old)==sha(old2)
   # Independent frozen pre-change live renderer; no historic reference PDF postprocessing.
   old_src=ROOT.parent/'live-second3-actual'/'scripts';code='import sys,json;from pathlib import Path;sys.path.insert(0,sys.argv[1]);p=Path(sys.argv[2]);step=p/"source.step";g=json.load(open(p/"geometry.json"));r=json.load(open(p/"requirements.json"));m=__import__(("arc_slot" if sys.argv[3]=="arc_slot_plate" else sys.argv[3])+"_live",fromlist=["draw"]);m.render(step,Path(sys.argv[4]),g,r) if sys.argv[3]=="arc_slot_plate" else m.draw(Path(sys.argv[4]),g,r)';old_frozen=dir0/'legacy-original-source.pdf';subprocess.run([sys.executable,'-c',code,str(old_src),str(folder),profile,str(old_frozen)],check=True,timeout=60);assert sha(old_frozen)==sha(old)
   with fitz.open(old)as a,fitz.open(pdf)as b:
    x,y=a[0].get_drawings(),b[0].get_drawings();u,v=a[0].get_texttrace(),b[0].get_texttrace();assert len(x)==len(y) and len(u)==len(v)
    changed=[i for i,(p,q)in enumerate(zip(x,y))if key(p,('seqno',))!=key(q,('seqno',))];ids=[]
    for z,_,_,_ in expected(profile,g):
     q=z.paper();_,indices=inspect(b[0],{'id':z.address,'role':'cut','tip_mm':q['tip'],'direction':q['look'],'shaft_width_mm':STEM,'tick_width_mm':q['width'],'near_tick_end_sign':1 if -q['look'][1]*q['outward'][0]+q['look'][0]*q['outward'][1]>0 else -1});ids.extend(k[1] for k in indices)
    assert sorted(ids)==changed and len(changed)==3*len(proof['physical_roles'])
    tg=[i for i,(p,q)in enumerate(zip(u,v))if textkey(p)!=textkey(q)];assert len(tg)==len(proof['physical_roles']) and all(''.join(chr(c[0])for c in u[i]['chars'])==''.join(chr(c[0])for c in v[i]['chars']) in ('А','Б','В')for i in tg)
    rois=[]
    for i in changed:
     p,q=x[i]['rect'],y[i]['rect'];rois.append((min(p.x0,q.x0)/U-.7,min(p.y0,q.y0)/U-.7,max(p.x1,q.x1)/U+.7,max(p.y1,q.y1)/U+.7))
    for i in tg:
     z=fitz.Rect(u[i]['bbox'])|fitz.Rect(v[i]['bbox']);rois.append((z.x0/U-.7,z.y0/U-.7,z.x1/U+.7,z.y1/U+.7))
    locality=[raster_diff_outside(a[0],b[0],rois,k)for k in (300,600)]
   results.append({'profile':profile,'case':case,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'old_source_pdf_sha256':sha(old),'only_cut_path_indices':changed,'only_cut_labels':tg,'raster_locality':locality,'physical_receipt':proof})
   if case!='novel':continue
   with tempfile.TemporaryDirectory()as d:
    T=Path(d);bg=T/'background.pdf';render_args(profile,bg,step,g,r,live_hidden=True)
    def reject(k,fn):
     try:fn()
     except (AssertionError,ValueError)as e:rejected[k]=str(e)
     else:raise AssertionError(('FALSE PASS',profile,k))
    for mode in ('short','wrong_offset','wrong_plane','wrong_role'):
     p=T/(mode+'.pdf');render_args(profile,p,step,g,r,mutation=mode);reject(mode,lambda p=p:audit(p,g,profile,bg))
    reject('legacy',lambda:audit(old,g,profile,bg))
    q=expected(profile,g)[0][0].paper();a,b=q['outer'],q['inner'];cx=q['tip'][0]+q['outward'][0]*1.4;cy=q['tip'][1];p=T/'mask.pdf'
    with fitz.open(pdf)as f:
     before=f[0].get_drawings();f[0].draw_rect(fitz.Rect(*[v*U for v in (cx-.4,cy-.4,cx+.4,cy+.4)]),color=None,fill=(1,1,1));assert [key(k)for k in before]==[key(k)for k in f[0].get_drawings()[:len(before)]];f.save(p)
    reject('actual_mask_retained_vector',lambda:audit(p,g,profile,bg))
    p=T/'duplicate.pdf'
    with fitz.open(pdf)as f:f[0].draw_line(fitz.Point(*(a0*U for a0 in a)),fitz.Point(*(a0*U for a0 in b)),color=(0,0,0),width=.8*U);f.save(p)
    reject('actual_duplicate_tick',lambda:audit(p,g,profile,bg))
    if len(proof['physical_roles'])>2:
     zz=expected(profile,g)[-1][0];pp=zz.paper();cx=pp['tip'][0]+pp['outward'][0]*1.4;cy=pp['tip'][1]+pp['outward'][1]*1.4;lastmask=T/'last-mask.pdf'
     with fitz.open(pdf)as f:
      before=f[0].get_drawings();f[0].draw_rect(fitz.Rect(*[v*U for v in (cx-.4,cy-.4,cx+.4,cy+.4)]),color=None,fill=(1,1,1));assert [key(k)for k in before]==[key(k)for k in f[0].get_drawings()[:len(before)]];f.save(lastmask)
     reject('actual_other_plane_terminal_mask',lambda:audit(lastmask,g,profile,bg))
     lb=proof['physical_roles'][-1]['embedded_glyph_outline_bbox_mm'];lastglyph=T/'last-glyph-mask.pdf'
     with fitz.open(pdf)as f:f[0].draw_rect(fitz.Rect(*[v*U for v in lb]),color=None,fill=(1,1,1));f.save(lastglyph)
     reject('actual_other_plane_letter_mask',lambda:audit(lastglyph,g,profile,bg))
    for mode in ('stale_source_receipt','missing_receipt','wrong_geometry_binding','wrong_pdf_after_rehash'):
     f=T/mode;shutil.copytree(folder,f);ac=copy.deepcopy(acc);ge=copy.deepcopy(g);pa=copy.deepcopy(pack)
     if mode=='stale_source_receipt':ac['live_cut_terminal']['source_file_sha256']['live_cut_third3.py']='0'*64
     elif mode=='missing_receipt':ac.pop('live_cut_terminal')
     elif mode=='wrong_geometry_binding':ge['step_sha256']='0'*64
     else:shutil.copyfile(p,f/'drawing.pdf');ac['pdf_sha256']=sha(f/'drawing.pdf');ac['live_cut_terminal']['pdf_sha256']=sha(f/'drawing.pdf')
     write(f/'acceptance.json',ac);write(f/'geometry.json',ge)
     for n in pa['files_sha256']:pa['files_sha256'][n]=sha(f/n)
     write(f/'package.json',pa);reject(mode,lambda:verify_package(f,profile,pa['files_sha256']))
  neg[profile]=rejected;print('PASS',profile,len(rejected),flush=True)
 write(OUT/'report.json',{'positive':results,'negative':neg,'manufacturing_release_allowed':False,'complete_normative_review':False,'portfolio_increment':0})
if __name__=='__main__':main()
