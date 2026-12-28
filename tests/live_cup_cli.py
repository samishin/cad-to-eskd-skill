"""Actual bearing cup live route, 2 novel STEP; unknown manufacturing requirements fail closed."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from bearing_cup_live import draw,audit
from bearing_cup_live_contract import *
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=180)
    assert p.returncode==expect,(args,expect,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);q=json.loads(p.stdout);assert q['manufacturing_release_allowed'] is False
    return q
def make(dir):
    source=r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]);import FreeCAD as A,Part
V=A.Vector;root=Path(sys.argv[2])
def model(k,vals):
 ro,rf,ri,rs,rg,a,b,c,d,e,h,p=vals
 body=Part.makeCylinder(ro,b).fuse(Part.makeCylinder(rf,e-b,V(0,0,b)))
 for rr,lo,hi in ((ri,0,a),(rs,a,c),(rs+(0.5 if k=='unequal_seat' else 0),d,e)):
  body=body.cut(Part.makeCylinder(rr,hi-lo,V(0,0,lo)))
 if k!='missing_groove':body=body.cut(Part.makeCylinder(rg,d-c,V(0,0,c)))
 else:body=body.cut(Part.makeCylinder(rs,d-c,V(0,0,c)))
 holes=[(p,0),(0,p),(-p,0),(0,-p)]
 if k=='missing_hole':holes.pop()
 if k=='unequal_offsets':holes[0]=(p,.5)
 for j,(x,y) in enumerate(holes):body=body.cut(Part.makeCylinder(h+(0.5 if k=='unequal_diameter' and j==0 else 0),e-b-(3 if k=='blind' and j==0 else 0),V(x,y,b)))
 if k=='extra_hole':body=body.cut(Part.makeCylinder(1,e-b,V(p/2,p/2,b)))
 if k=='extra_flat':body=body.cut(Part.makeBox(4,20,e,V(rf-2,-10,0)))
 body=body.removeSplitter()
 if k=='shift':body.translate(V(.2,0,0))
 if k=='tilt':body.rotate(V(0,0,0),V(1,0,0),2)
 if k=='clocked':body.rotate(V(0,0,0),V(0,0,1),12)
 assert body.isValid() and len(body.Solids)==1
 body.exportStep(str(root/(k+'.step')))
nov=(29.5,44.5,18,22.5,24.5,23,37,43,47,57,3.5,37)
second=(30.5,46,19,23,25,25,39,45,50,59,3.75,38)
model('novel',nov);model('boundary',second)
for k in ('unequal_seat','missing_groove','missing_hole','unequal_offsets','unequal_diameter','blind','extra_hole','extra_flat','shift','tilt','clocked'):model(k,nov)
o=list(nov);o[8]=48.5;model('wide_groove',o)
o=list(nov);o[0]=32;model('outer_range',o)
"""
    p=subprocess.run([CAD,'-c',source,str(LIB),str(dir)],capture_output=True,text=True,timeout=90);assert p.returncode==0,p.stderr
def main():
 report={'scope':'limited bearing cup educational draft without GD&T/HT','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','bearing_cup',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','bearing_cup',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v in [('original',ROOT/'examples/bearing-cup/cup.step',(30,45,18,22,24,24,38,44,48,58,3.5,37)),('novel',tmp/'novel.step',(29.5,44.5,18,22.5,24.5,23,37,43,47,57,3.5,37)),('boundary',tmp/'boundary.step',(30.5,46,19,23,25,25,39,45,50,59,3.75,38))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and all(v is None for v in q['requirements_template']['deviations'].values()) and q['requirements_template']['functional_scope'] is None
   g=q['geometry'];assert tuple(g[k] for k in ('rear','front','small','seat','groove','st','fl','g0','g1','end','h','p'))==v
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.CUP.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',orientation=ORIENT,functional_scope=SCOPE,seat_fit='numeric_only' if name=='boundary' else 'H7')
   r['deviations']={k:{'lower':'-0,1','upper':'+0,1'} for k in FIELDS};r['deviations']['rear']={'lower':'-0,12','upper':'0'}
   r['deviations']['seat']={'lower':'-0,005','upper':'+0,025'} if name=='boundary' else {'lower':'0','upper':'+0,025'}
   r['deviations']['groove_width']={'lower':'0','upper':'+0,1'}
   r['roughness']={k:'0,8' if k=='seat' else '3,2' if k!='general' else '6,3' for k in RA}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'nominals':nominals(g),'volume_mm3':g['CAD_volume_mm3'],'BRep_delta':g['gap_mm3']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','bearing_cup',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'wrong_orient':lambda x:x.update(orientation='clocked'),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_ht':lambda x:x.update(heat_treatment='cementation'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'unknown_fit':lambda x:x.update(seat_fit='H6'),'wrong_h7':lambda x:x['deviations']['seat'].update(upper='+0,02'),'missing_dev':lambda x:x['deviations'].pop('groove_width'),'extra_dev':lambda x:x['deviations'].update(radius={'lower':'0','upper':'+0,1'}),'missing_ra':lambda x:x['roughness'].pop('holes'),'invalid_angle':lambda x:x['deviations']['hole_angle'].update(upper='+1'),'wrong_ra':lambda x:x['roughness'].update(seat='30'),'reversed_dev':lambda x:x['deviations']['rear'].update(lower='+0,2')}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  for k in ('designation','material'):
   t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
  for k in ('unequal_seat','missing_groove','missing_hole','unequal_offsets','unequal_diameter','blind','extra_hole','extra_flat','shift','tilt','clocked','wide_groove','outer_range'):
   s=tmp/(k+'.step');prep(s,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/(k+'.json'),t),tmp/('bad-'+k),2);report['negative'].append(k)
  for k in ('hole','cut','section','dimension','detail_marker','ra'):
   f=tmp/(k+'.pdf')
   try:draw(f,g,r,mutation=k);audit(f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  masked=tmp/'masked.pdf'
  with fitz.open(str(out/'drawing.pdf')) as doc:
   pg=doc[0];U=72/25.4;pg.draw_rect(fitz.Rect(*[v*U for v in (400,117,409,165)]),color=None,fill=(1,1,1));doc.save(str(masked))
  try:audit(masked,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_seat')
  else:raise AssertionError('white mask accepted')
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-bearing-cup';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-bearing-cup/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
