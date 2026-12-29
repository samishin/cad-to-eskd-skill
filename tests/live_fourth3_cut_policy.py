"""Selected actual new live cuts, legacy replay/source locality, paired profile mutants."""
from pathlib import Path
import sys,json,hashlib,copy,subprocess,tempfile,shutil,fitz,math
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from live_cut_fourth3 import expected,source_hashes,verify_package,render_args,audit,U,inspect,stem,sha,dot,xy
from live_cut_terminal import raster_diff_outside,textkey,key
OUT=ROOT/'actual/fourth3-proof';OUT.mkdir(exist_ok=True)
def write(p,q):p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
def legacy_roles(profile,g,r,page):
 if profile=='spherical_plate':from spherical_plate_live import layout
 elif profile=='dual_cone_shaft':from dual_cone_shaft_live import layout
 else:from opposed_inner_cone_spindle_live import layout
 z=layout(g,r);marks=z['marks'] if isinstance(z,dict)else z[3];paths=page.get_drawings();texts=page.get_texttrace();ids=set();labels=set();op=profile=='opposed_inner_cone_spindle';same=lambda a,b:math.dist(a,b)<.055
 for t,d,l in marks:
  x,y=t;dx,dy=d;u=(-dy,dx);length=3 if op else 2.5;shaft=12 if op else 9;w=.8 if op else .65;sw=.30 if op else .22;le=5.5 if op else 2.7;h=le*math.tan(math.radians(17.5)) if op else .55
  pairs=[(((x+length*u[0],y+length*u[1]),(x-length*u[0],y-length*u[1])),w),(((x-shaft*dx,y-shaft*dy),t),sw)]
  for (a,b),width in pairs:
   ii=[i for i,p in enumerate(paths)if p.get('color')==(0.,0.,0.)and abs((p.get('width')or 0)/U-width)<.004 and len(p['items'])==1 and p['items'][0][0]=='l'and ((same(xy(p['items'][0][1]),a)and same(xy(p['items'][0][2]),b))or(same(xy(p['items'][0][1]),b)and same(xy(p['items'][0][2]),a)))];assert len(ii)==1 and not ids&set(ii),(profile,t,'old line',ii);ids.update(ii)
  b=(x-le*dx,y-le*dy);want=[t,(b[0]+h*u[0],b[1]+h*u[1]),(b[0]-h*u[0],b[1]-h*u[1])];ii=[]
  for i,p in enumerate(paths):
   if p.get('fill')!=(0.,0.,0.)or len(p['items'])!=3:continue
   vv=[xy(v) for k in p['items']if k[0]=='l'for v in k[1:]]
   if all(any(same(a,b) for b in vv)for a in want):ii.append(i)
  assert len(ii)==1 and not ids&set(ii),(profile,t,'old head',ii);ids.update(ii)
  a=(x-(18 if op else 17)*dx,y-(18 if op else 17)*dy+(3 if op and dx else 0));ii=[i for i,t0 in enumerate(texts)if ''.join(chr(c[0])for c in t0['chars'])==l and abs((t0['bbox'][0]+t0['bbox'][2])/2/U-a[0])<.7 and abs(t0['chars'][0][2][1]/U-a[1])<.13];assert len(ii)==1 and not labels&set(ii);labels.update(ii)
 return ids,labels

def main():
 results=[];neg={}
 for profile,leaf in [('spherical_plate','spherical-plate'),('dual_cone_shaft','dual-cone-shaft'),('opposed_inner_cone_spindle','opposed-inner')]:
  base=ROOT/'verification'/('live-'+leaf);rejected={}
  for case in ('novel','boundary'):
   folder=base/(case+'-output');g=json.load(open(folder/'geometry.json'));r=json.load(open(folder/'requirements.json'));pack=json.load(open(folder/'package.json'));acc=json.load(open(folder/'acceptance.json'));step=folder/'source.step';pdf=folder/'drawing.pdf';assert verify_package(folder,profile,pack['files_sha256']);proof=acc['live_cut_terminal'];assert len(proof['physical_roles'])=={'spherical_plate':6,'dual_cone_shaft':4,'opposed_inner_cone_spindle':4}[profile] and all(x['other_background_role_ink_pixels']==0 for x in proof['physical_roles']);assert proof['source_file_sha256']==source_hashes(profile)
   dir0=OUT/(leaf+'-'+case);dir0.mkdir(exist_ok=True);old=dir0/'legacy.pdf';old2=dir0/'legacy-repeat.pdf';render_args(profile,old,step,g,r,live_terminal=False);render_args(profile,old2,step,g,r,live_terminal=False);assert sha(old)==sha(old2)
   old_src=ROOT.parent/'live-third3-actual'/'scripts';code='import sys,json;from pathlib import Path;sys.path.insert(0,sys.argv[1]);p=Path(sys.argv[2]);step=p/"source.step";g=json.load(open(p/"geometry.json"));r=json.load(open(p/"requirements.json"));m=__import__(sys.argv[3]+"_live",fromlist=["render"]);m.render(step,Path(sys.argv[4]),g,r)';old_frozen=dir0/'legacy-original-source.pdf';subprocess.run([sys.executable,'-c',code,str(old_src),str(folder),profile,str(old_frozen)],check=True,timeout=90);assert sha(old_frozen)==sha(old)
   with fitz.open(old)as a,fitz.open(pdf)as b:
    x,y=a[0].get_drawings(),b[0].get_drawings();u,v=a[0].get_texttrace(),b[0].get_texttrace();assert len(x)==len(y) and len(u)==len(v)
    oldids,oldlab=legacy_roles(profile,g,r,a[0]);ids=set();labels=set()
    for z,label,anchor,edge in expected(profile,g):
     q=z.paper();_,indices=inspect(b[0],{'id':z.address,'role':'cut','tip_mm':q['tip'],'direction':q['look'],'shaft_width_mm':stem(profile),'tick_width_mm':q['width'],'near_tick_end_sign':1 if dot(q['outward'],(-q['look'][1],q['look'][0]))>0 else -1});ids.update(k[1] for k in indices)
     ii=[i for i,t in enumerate(v)if ''.join(chr(c[0])for c in t['chars'])==label and abs((t['bbox'][0]+t['bbox'][2])/2/U-anchor[0])<.5 and abs(t['chars'][0][2][1]/U-anchor[1])<.12];assert len(ii)==1;labels.update(ii)
    assert len(ids)==len(oldids)==3*len(proof['physical_roles']) and len(labels)==len(oldlab)==len(proof['physical_roles'])
    assert [key(p,('seqno',))for i,p in enumerate(x)if i not in oldids]==[key(p,('seqno',))for i,p in enumerate(y)if i not in ids]
    assert [textkey(p)for i,p in enumerate(u)if i not in oldlab]==[textkey(p)for i,p in enumerate(v)if i not in labels]
    rois=[]
    for pp,ids0,tt,ll in ((x,oldids,u,oldlab),(y,ids,v,labels)):
     for i in ids0:
      z=pp[i]['rect'];rois.append((z.x0/U-.8,z.y0/U-.8,z.x1/U+.8,z.y1/U+.8))
     for i in ll:
      z=tt[i]['bbox'];rois.append((z[0]/U-1.0,z[1]/U-1.0,z[2]/U+1.0,z[3]/U+1.0))
    locality=[raster_diff_outside(a[0],b[0],rois,k)for k in (300,600)]
   results.append({'profile':profile,'case':case,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'old_source_pdf_sha256':sha(old),'old_cut_path_indices':sorted(oldids),'new_cut_path_indices':sorted(ids),'old_cut_labels':sorted(oldlab),'new_cut_labels':sorted(labels),'raster_locality':locality,'physical_receipt':proof})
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
    q=expected(profile,g)[0][0].paper();a,b=q['outer'],q['inner'];cx=q['tip'][0]+q['outward'][0]*1.4;cy=q['tip'][1]+q['outward'][1]*1.4;p=T/'mask.pdf'
    with fitz.open(pdf)as f:
     before=f[0].get_drawings();f[0].draw_rect(fitz.Rect(*[v*U for v in (cx-.4,cy-.4,cx+.4,cy+.4)]),color=None,fill=(1,1,1));assert [key(k)for k in before]==[key(k)for k in f[0].get_drawings()[:len(before)]];f.save(p)
    reject('actual_mask_retained_vector',lambda:audit(p,g,profile,bg))
    p=T/'duplicate.pdf'
    with fitz.open(pdf)as f:f[0].draw_line(fitz.Point(*(a0*U for a0 in a)),fitz.Point(*(a0*U for a0 in b)),color=(0,0,0),width=q['width']*U);f.save(p)
    reject('actual_duplicate_tick',lambda:audit(p,g,profile,bg))
    pp=expected(profile,g)[-1][0].paper();cx=pp['tip'][0]+pp['outward'][0]*1.4;cy=pp['tip'][1]+pp['outward'][1]*1.4;lastmask=T/'last-mask.pdf'
    with fitz.open(pdf)as f:f[0].draw_rect(fitz.Rect(*[v*U for v in (cx-.4,cy-.4,cx+.4,cy+.4)]),color=None,fill=(1,1,1));f.save(lastmask)
    reject('actual_other_plane_terminal_mask',lambda:audit(lastmask,g,profile,bg))
    lb=proof['physical_roles'][-1]['embedded_glyph_outline_bbox_mm'];lastglyph=T/'last-glyph-mask.pdf'
    with fitz.open(pdf)as f:f[0].draw_rect(fitz.Rect(*[v*U for v in lb]),color=None,fill=(1,1,1));f.save(lastglyph)
    reject('actual_other_plane_letter_mask',lambda:audit(lastglyph,g,profile,bg))
    for mode in ('stale_source_receipt','missing_receipt','wrong_geometry_binding','wrong_pdf_after_rehash'):
     f=T/mode;shutil.copytree(folder,f);ac=copy.deepcopy(acc);ge=copy.deepcopy(g);pa=copy.deepcopy(pack)
     if mode=='stale_source_receipt':ac['live_cut_terminal']['source_file_sha256']['live_cut_fourth3.py']='0'*64
     elif mode=='missing_receipt':ac.pop('live_cut_terminal')
     elif mode=='wrong_geometry_binding':ge['step_sha256']='0'*64
     else:shutil.copyfile(p,f/'drawing.pdf');ac['pdf_sha256']=sha(f/'drawing.pdf');ac['live_cut_terminal']['pdf_sha256']=sha(f/'drawing.pdf')
     write(f/'acceptance.json',ac);write(f/'geometry.json',ge)
     for n in pa['files_sha256']:pa['files_sha256'][n]=sha(f/n)
     write(f/'package.json',pa);reject(mode,lambda:verify_package(f,profile,pa['files_sha256']))
  neg[profile]=rejected;print('PASS',profile,len(rejected),flush=True)
 write(OUT/'report.json',{'positive':results,'negative':neg,'manufacturing_release_allowed':False,'complete_normative_review':False,'portfolio_increment':0})
if __name__=='__main__':main()
