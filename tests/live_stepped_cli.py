"""Actual stepped section CLI, equal but distinct ports, independent role and surface authority."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from stepped_section_live import draw,audit
from stepped_section_live_contract import *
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
def model(k,size,ports):
 L,W,T=size;body=Part.makeBox(L,W,T)
 for i,(x,y,b,d,c,cd) in enumerate(ports):
    if k=='missing' and i==1:continue
    if k=='other_station' and i==1:x+=1
    if k=='layout_collision' and i==0:x=20
    if k=='swap_endings':d=ports[1-i][3]
    if k=='same_y' and i==1:y=ports[0][1]
    if k=='close' and i==1:x=45
    body=body.cut(Part.makeCylinder(b/2,d,V(x,y,T-d)))
    if not(k=='unstepped' and i==0):body=body.cut(Part.makeCylinder(c/2,cd,V(x,y,T-cd)))
 if k=='extra_pocket':body=body.cut(Part.makeBox(4,4,2,V(L/2,8,T-2)))
 if k=='extra_hole':body=body.cut(Part.makeCylinder(2,T,V(L/2,W-6,0)))
 if k=='flat':body=body.cut(Part.makeBox(4,5,T,V(L-2,W/2,0)))
 if k=='tilt':body.rotate(V(0,0,0),V(1,0,0),2)
 if k=='shift':body.translate(V(.2,0,0))
 body=body.removeSplitter();assert body.isValid() and len(body.Solids)==1
 body.exportStep(str(root/(k+'.step')))
nov=(118,74,32);ports=[(30,22,12,32,24,6.5),(86,52,12,23,24,8.5)]
second=(120,76,36);pp=[(34,24,9.5,36,22.5,7),(87,52,15,25,28.5,9.5)]
model('novel',nov,ports);model('boundary',second,pp)
for k in ('missing','other_station','layout_collision','swap_endings','same_y','close','unstepped','extra_pocket','extra_hole','flat','tilt','shift'):model(k,nov,ports)
"""
    p=subprocess.run([CAD,'-c',source,str(LIB),str(dir)],capture_output=True,text=True,timeout=90);assert p.returncode==0,p.stderr
def main():
 report={'scope':'limited two-hole stepped section educational draft; confirmed nominal port identity and numeric tolerances','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','stepped_section',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','stepped_section',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v in [('original',ROOT/'examples/stepped-section/plate.step',(116,72,34)),('novel',tmp/'novel.step',(118,74,32)),('boundary',tmp/'boundary.step',(120,76,36))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and all(x is None for x in q['requirements_template']['port_nominals'].values())
   g=q['geometry'];assert tuple(g['size_mm'])==v
   if name=='novel':assert g['ports'][0]['bore']==g['ports'][1]['bore']==12 and g['ports'][0]['counter']==g['ports'][1]['counter']==24 and g['ports'][0]['termination']!=g['ports'][1]['termination']
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.STEPSEC.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE)
   r['size_deviations']={k:'±0,1' for k in SIZE};r['port_nominals']=port_nominals(g);r['port_deviations']={p['id']:{k:('±0,05' if p['id']=='P1' else '±0,15') if k in ('x','y') else ('+0,1' if p['id']=='P1' else '+0,15') if k in ('bore','counter') else '±0,1' for k in fields(p)} for p in g['ports']}
   r['roughness']={'P1_bore':'1,6','P1_counter':'3,2','P1_shoulder':'6,3','P2_bore':'0,8','P2_counter':'1,6','P2_shoulder':'3,2','P2_floor':'0,8','general':'6,3'}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'size':g['size_mm'],'ports':g['ports'],'connector_area_mm2':g['connector_area_mm2'],'BRep_delta':g['gaps_mm3']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','stepped_section',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'wrong_address':lambda x:x['port_nominals']['P2'].update(x=85),'swap_roles':lambda x:x['port_nominals']['P1'].update(termination='blind'),'missing_port':lambda x:x['port_nominals'].pop('P1'),'missing_dev':lambda x:x['port_deviations']['P1'].pop('counter_depth'),'wrong_axis_dev':lambda x:x['port_deviations']['P2'].update(x='+0,1'),'extra_through_depth':lambda x:x['port_deviations']['P1'].update(depth='±0,1'),'missing_ra':lambda x:x['roughness'].pop('P2_floor'),'wrong_ra':lambda x:x['roughness'].update(P1_bore='30')}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  for k in ('designation','material'):
   t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
  for k in ('missing','swap_endings','same_y','close','unstepped','extra_pocket','extra_hole','flat','tilt','shift'):
   s=tmp/(k+'.step');prep(s,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/(k+'.json'),t),tmp/('bad-'+k),2);report['negative'].append(k)
  s=tmp/'other_station.step';prep(s,code=3);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/'other_station_req.json',t),tmp/'bad-other-station',3);report['negative'].append('same_volume_new_sha_wrong_confirmed_station')
  s=tmp/'layout_collision.step';qq=prep(s,code=3);t=copy.deepcopy(r);t['step_sha256']=sha(s);t['port_nominals']=port_nominals(qq['geometry'])
  output(s,write(tmp/'layout_collision_req.json',t),tmp/'bad-layout-collision',2);report['negative'].append('valid_geometry_layout_collision')
  for k in ('drift','swap_id','step','section','ra','table','rough_table'):
   f=tmp/(k+'.pdf')
   try:draw(f,g,r,mutation=k);audit(f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  masked=tmp/'masked.pdf'
  with fitz.open(str(out/'drawing.pdf')) as doc:
   pg=doc[0];U=72/25.4;pg.draw_rect(fitz.Rect(*[v*U for v in (450,109,494,125)]),color=None,fill=(1,1,1));doc.save(str(masked))
  try:audit(masked,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_depth_cell')
  else:raise AssertionError('white mask accepted')
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-stepped-section';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-stepped-section/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
