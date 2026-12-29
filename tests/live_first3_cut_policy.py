"""Actual civil educational fixtures; source-only live cut migration. No production authorization."""
from pathlib import Path
import copy,hashlib,json,sys,subprocess,shutil,tempfile,math,os
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from live_cut_terminal import audit,source_hashes,expected,receipt,verify_package,U,POLICY,textkey
from pdf_glyph_collision_screen import key
from flange_sheet import drawing as fd,check as fc
from pocket_sheet import draw as pd,audit as pc
from slot_sheet import draw as sd,audit as sc
O=ROOT/'actual';O.mkdir(exist_ok=True);CAD='/usr/bin/python3';LIB='/usr/lib/freecad-python3/lib'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,code=0):
 p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],capture_output=True,text=True,cwd=ROOT,timeout=180)
 try:r=json.loads(p.stdout)
 except Exception:raise AssertionError((p.returncode,p.stdout[-1000:],p.stderr[-1000:]))
 assert p.returncode==code,(args,p.returncode,r,p.stderr[-1000:]);assert r.get('manufacturing_release_allowed')is False
 return r
deps=['--freecad-lib',LIB,'--cad-python',CAD]
def create():
 src=O/'fixture-input';src.mkdir(exist_ok=True)
 if all((src/(n+'.step')).is_file() for n in ('flange-novel','flange-boundary','pocket-novel','pocket-boundary')):return src
 code=r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]);sys.path.insert(0,sys.argv[2])
import FreeCAD as A,Part
from pocket_geometry import rounded_tool
from math import cos,sin,tau
V=A.Vector;root=Path(sys.argv[3])
for name,n,ro,rh,rb,rr,rp,z1,z2 in [('flange-novel',4,54.25,30.5,24.5,3.5,43,11,36),('flange-boundary',8,65,34,21,4,50,16,30)]:
 b=Part.makeCylinder(ro,z1).fuse(Part.makeCylinder(rh,z2-z1,V(0,0,z1))).cut(Part.makeCylinder(rb,z2))
 for i in range(n):
  a=i*tau/n;b=b.cut(Part.makeCylinder(rr,z1,V(rp*cos(a),rp*sin(a),0)))
 b=b.removeSplitter();assert b.isValid() and len(b.Solids)==1;b.exportStep(str(root/(name+'.step')))
for name,L,W,T,px,py,z,pw,ph,plan,blend in [('pocket-novel',145,98,23,25,22,9,83,49,5.5,.6),('pocket-boundary',140,90,20,24,20,9,65,42,4,.5)]:
 b=Part.makeBox(L,W,T).cut(rounded_tool(Part,V,px,py,z,pw,ph,T-z+2,plan,blend)).removeSplitter()
 assert b.isValid() and len(b.Solids)==1;b.exportStep(str(root/(name+'.step')))
"""
 r=subprocess.run([CAD,'-c',code,LIB,str(ROOT/'scripts'),str(src)],capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stderr
 return src
def draw_case(name,profile,step,req):
 folder=O/name
 rr=run(['draw',step,'--profile',profile,'--requirements',req,'--out',folder,*deps],0);v=run(['verify',folder],0);assert v['status']=='hashes_match';assert sha(folder/'source.step')==sha(step)==rr['step_sha256'];assert json.load(open(folder/'requirements.json'))==json.load(open(req));return folder
def positive(folder,profile):
 g=json.load(open(folder/'geometry.json'));a=json.load(open(folder/'acceptance.json'));r=a['live_cut_terminal'];assert r['policy']==POLICY and r['source_file_sha256']==source_hashes(profile);assert r['source_step_sha256']==sha(folder/'source.step');assert r['pdf_sha256']==sha(folder/'drawing.pdf');assert len(r['physical_roles'])==2 and all(x['other_background_role_ink_pixels']==0 for x in r['physical_roles'])
 return {'case':folder.name,'profile':profile,'step_sha256':sha(folder/'source.step'),'pdf_sha256':sha(folder/'drawing.pdf'),'raw_sha256':sha(folder/'requirements.json'),'acceptance_sha256':sha(folder/'acceptance.json'),'source_file_sha256':r['source_file_sha256'],'actual_roles':r['physical_roles'],'noncut_actual_raster_locality':r['noncut_actual_raster_locality']}
def negatives(folder,profile):
 g=json.load(open(folder/'geometry.json'));render,check={'flange':(fd,fc),'pocket':(pd,pc),'slotted_plate':(sd,sc)}[profile];rejected={}
 with tempfile.TemporaryDirectory()as td:
  T=Path(td);bg=T/'background.pdf';render(bg,g,live_terminal=True,live_hidden=True)
  def reject(name,fn):
   try:fn()
   except (ValueError,AssertionError)as e:rejected[name]=str(e)
   else:raise AssertionError(('FALSE PASS',name,profile))
  for mode in ('short','wrong_offset','wrong_plane','wrong_role'):
   p=T/(mode+'.pdf');render(p,g,live_terminal=True,terminal_mutation=mode);reject(mode,lambda p=p:audit(p,g,profile,bg))
  # actual original numeric short / wrong offset; width and shape may be legacy, not reclassified.
  p=T/'legacy.pdf';render(p,g);reject('legacy_short_and_old_head',lambda:audit(p,g,profile,bg))
  pos=expected(profile,g)[0][0].paper();q=pos['tip'];u=pos['outward'];cx=q[0]+u[0]*1.4;cy=q[1];p=T/'mask.pdf'
  with fitz.open(folder/'drawing.pdf')as d:
   rect=fitz.Rect((cx-.35)*U,(cy-.35)*U,(cx+.35)*U,(cy+.35)*U);old=d[0].get_drawings();d[0].draw_rect(rect,color=None,fill=(1,1,1),overlay=True);assert [key(k)for k in old]==[key(k)for k in d[0].get_drawings()[:len(old)]];d.save(p)
  reject('actual_tick_mask_retained_vector',lambda:audit(p,g,profile,bg))
  p=T/'duplicate.pdf'
  with fitz.open(folder/'drawing.pdf')as d:
   a,b=pos['outer'],pos['inner'];d[0].draw_line(fitz.Point(*(x*U for x in a)),fitz.Point(*(x*U for x in b)),color=(0,0,0),width=pos['width']*U);d.save(p)
  reject('actual_duplicate_tick',lambda:audit(p,g,profile,bg))
  # Package hash rebind attacks: independently rerun physical package reader and reject stale/removed receipt.
  for mode in ('missing_cut_receipt','stale_source_receipt','wrong_geometry_authority','wrong_pdf_after_rehash'):
   f=T/mode;shutil.copytree(folder,f);pack=json.load(open(f/'package.json'));acc=json.load(open(f/'acceptance.json'));geom=json.load(open(f/'geometry.json'))
   if mode=='missing_cut_receipt':acc.pop('live_cut_terminal');write(f/'acceptance.json',acc)
   elif mode=='stale_source_receipt':acc['live_cut_terminal']['source_file_sha256']['live_cut_terminal.py']='0'*64;write(f/'acceptance.json',acc)
   elif mode=='wrong_geometry_authority':geom['requirements']['step_sha256']='0'*64;write(f/'geometry.json',geom)
   else:shutil.copyfile(p,f/'drawing.pdf');acc['pdf_sha256']=sha(f/'drawing.pdf');acc['live_cut_terminal']['pdf_sha256']=sha(f/'drawing.pdf');write(f/'acceptance.json',acc)
   for n in pack['files_sha256']:pack['files_sha256'][n]=sha(f/n)
   write(f/'package.json',pack);reject(mode,lambda f=f,pack=pack:verify_package(f,profile,pack['files_sha256']))
 # Actual user-level stale raw requirement must block publication.
 bad=O/(profile+'-stale-requirements.json');rq=json.load(open(folder/'requirements.json'));rq['step_sha256']='0'*64;write(bad,rq);dest=O/(profile+'-stale-output')
 code=3;res=run(['draw',folder/'source.step','--profile',profile,'--requirements',bad,'--out',dest,*deps],code);assert not dest.exists();rejected['actual_stale_raw_no_publish']=res.get('status')
 return rejected
def main():
 src=create();results=[];ns={}
 for profile in ('flange','pocket'):
  for case in ('novel','boundary'):
   name=profile+'-'+case;step=src/(name+'.step');req=json.load(open(ROOT/'examples'/profile/'requirements.json'));req.update(step_sha256=sha(step),designation='LIVE.'+profile.upper()+'.'+case.upper(),source='Авторское учебное задание, рев. 01')
   rp=write(src/(name+'.json'),req);folder=draw_case(name,profile,step,rp);results.append(positive(folder,profile));print('PASS',name,flush=True)
 for profile,key0 in [('flange','flange'),('pocket','pocket'),('slotted_plate','slots-guide')]:
  folder=O/key0;results.append(positive(folder,profile));ns[profile]=negatives(folder,profile);print('NEG',profile,len(ns[profile]),flush=True)
 write(O/'first3-actual-report.json',{'scope':'actual nominal/novel/boundary and selected independent cut negatives; slot external original suite separate','positive':results,'negative':ns,'manufacturing_release_allowed':False,'complete_normative_review':False})
if __name__=='__main__':main()
