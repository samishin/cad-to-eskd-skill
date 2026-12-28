"""Actual bent section, new STEP geometry, address and cut-direction negatives."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from bent_section_live import draw,audit
from bent_section_live_contract import *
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
 print("creating",k,flush=True)
 R,T=size;body=Part.makeCylinder(R,T)
 for i,(x,y,b,d,c,cd) in enumerate(ports):
    if k=='missing' and i==1:continue
    if k=='other_station' and i==1:x+=1
    if k=='wrong_angle' and i==1:y=0
    if k=='wrong_direction' and i==1:y=-y
    if k=='wrong_branch' and i==0:y=2
    if k=='close' and i==1:x=54
    if k=='lost_floor' and i==1:d=T
    if k=='swap_endings':d=ports[1-i][3]
    body=body.cut(Part.makeCylinder(b/2,d,V(x,y,T-d)))
    if c and k!='unstepped':body=body.cut(Part.makeCylinder(c/2,cd,V(x,y,T-cd)))
 if k=='extra_pocket':body=body.cut(Part.makeBox(4,4,2,V(11,8,T-2)))
 if k=='extra_hole':body=body.cut(Part.makeCylinder(2,T,V(0,-25,0)))
 if k=='flat':body=body.cut(Part.makeBox(4,5,T,V(R-2,0,0)))
 if k=='tilt':body.rotate(V(0,0,0),V(1,0,0),2)
 if k=='shift':body.translate(V(.2,0,0))
 body=body.removeSplitter();assert body.isValid() and len(body.Solids)==1
 if k=='extra_root':body=Part.Compound([body,Part.makePlane(3,4,V(100,100,100))])
 body.exportStep(str(root/(k+'.step')))
nov=(69,28);ports=[(-31,0,12,28,0,0),(42,28,12,19,22,6)]
second=(66,32);pp=[(-33,0,10,32,0,0),(34,31,15,23,24,7)]
model('novel',nov,ports);model('boundary',second,pp);model('layout_collision',(70,32),pp)
for k in ('missing','other_station','wrong_angle','wrong_direction','wrong_branch','close','lost_floor','swap_endings','unstepped','extra_pocket','extra_hole','flat','tilt','shift','extra_root'):model(k,nov,ports)
"""
    p=subprocess.run([CAD,'-c',source,str(LIB),str(dir)],capture_output=True,text=True,timeout=90);assert p.returncode==0,(p.returncode,p.stdout[-3000:],p.stderr)
def main():
 report={'scope':'limited two nonparallel radial cuts; educational numerical draft only','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','bent_section',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','bent_section',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v,xy in [('original',ROOT/'examples/bent-section/disk.step',(140,24),(40,30)),('novel',tmp/'novel.step',(138,28),(42,28)),('boundary',tmp/'boundary.step',(132,32),(34,31))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and q['requirements_template']['orientation'] is None and all(x is None for x in q['requirements_template']['port_nominals'].values())
   assert any('градус' in z['question'] for z in q['missing'] if 'angle_deg' in z['field'])
   g=q['geometry'];assert tuple(g['size_mm'])==v and abs(g['angle_deg']-math.degrees(math.atan2(xy[1],xy[0])))<1e-6 and abs(g['port_addresses'][1]['radius']-math.hypot(*xy))<1e-6
   if name=='novel':assert g['port_addresses'][0]['bore']==g['port_addresses'][1]['bore']==12 and g['port_addresses'][0]['termination']!=g['port_addresses'][1]['termination']
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.BENT.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE,orientation=ORIENT)
   r['size_deviations']={k:'±0,1' for k in SIZE};r['port_nominals']=port_nominals(g);r['port_deviations']={p['id']:{k:('±0,05' if p['id']=='P1' else '±0,15') if k in ('radius','angle_deg') else ('+0,1' if p['id']=='P1' else '+0,15') if k in ('bore','counter') else '±0,1' for k in fields(p)} for p in g['port_addresses']}
   r['roughness']={'P1_bore':'1,6','P2_bore':'0,8','P2_counter':'1,6','P2_shoulder':'3,2','P2_floor':'0,8','general':'6,3'}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'size':g['size_mm'],'ports':g['port_addresses'],'section_areas_mm2':[s['area_mm2'] for s in g['source_sections']],'BRep_delta':g['gaps_mm3'],'analytic_volume_delta_mm3':g['CAD_volume_mm3']-g['analytic_volume_mm3'],'behind_projection_exclusion_clearance_mm':g['behind_projection_exclusion_clearance_mm']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','bent_section',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'wrong_orientation':lambda x:x.update(orientation='clockwise'),'missing_orientation':lambda x:x.pop('orientation'),'wrong_angle':lambda x:x['port_nominals']['P2'].update(angle_deg=-32),'wrong_address':lambda x:x['port_nominals']['P2'].update(radius=45),'swap_roles':lambda x:x['port_nominals']['P1'].update(termination='blind'),'missing_port':lambda x:x['port_nominals'].pop('P1'),'missing_dev':lambda x:x['port_deviations']['P2'].pop('counter_depth'),'wrong_axis_dev':lambda x:x['port_deviations']['P2'].update(angle_deg='+0,1'),'extra_through_depth':lambda x:x['port_deviations']['P1'].update(depth='±0,1'),'missing_ra':lambda x:x['roughness'].pop('P2_floor'),'wrong_ra':lambda x:x['roughness'].update(P1_bore='30')}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  opt=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),'draw',str(st),'--profile','bent_section',*map(str,deps),'--requirements',str(rp),'--out',str(tmp/'bad-opt')],cwd=ROOT,env={**os.environ,'PYTHONOPTIMIZE':'1'},capture_output=True,text=True,timeout=180)
  assert opt.returncode==2 and not (tmp/'bad-opt').exists() and json.loads(opt.stdout)['manufacturing_release_allowed'] is False
  report['negative'].append('python_optimization_cannot_disable_audit')
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  for k in ('designation','material'):
   t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
  for k in ('missing','wrong_angle','wrong_direction','wrong_branch','close','lost_floor','swap_endings','unstepped','extra_pocket','extra_hole','flat','tilt','shift','extra_root'):
   s=tmp/(k+'.step');prep(s,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/(k+'.json'),t),tmp/('bad-geometry-'+k),2);report['negative'].append('geometry_'+k)
  s=tmp/'other_station.step';q=prep(s,code=3);assert abs(q['geometry']['CAD_volume_mm3']-g['CAD_volume_mm3'])<1e-5;t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/'other_station_req.json',t),tmp/'bad-other-station',3);report['negative'].append('same_volume_new_sha_wrong_confirmed_station_angle')
  ss=tmp/'layout_collision.step';qq=prep(ss,code=3);tt=copy.deepcopy(r);tt['step_sha256']=sha(ss);tt['port_nominals']=port_nominals(qq['geometry'])
  assert prep(ss,write(tmp/'layout_collision_req.json',tt),3)['blocked'];output(ss,write(tmp/'layout_collision_req.json',tt),tmp/'bad-layout-collision',3);report['negative'].append('valid_geometry_layout_collision')
  for k in ('drift','swap_id','angle','reverse','angle_arc','section','false_seam','ra','rough_id','rough_general','table','rough_table'):
   f=tmp/(k+'.pdf')
   try:draw(f,g,r,mutation=k);audit(f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  masked=tmp/'masked.pdf'
  with fitz.open(str(out/'drawing.pdf')) as doc:
   pg=doc[0];U=72/25.4;pg.draw_rect(fitz.Rect(*[v*U for v in (389,109,441,125)]),color=None,fill=(1,1,1));doc.save(str(masked))
  try:audit(masked,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_angle_cell')
  else:raise AssertionError('white mask accepted')
  masked_cut=tmp/'masked_cut.pdf'
  from bent_section_live import layout
  _,tr,_,_,_=layout(g);cut=tr[1][3]
  with fitz.open(str(out/'drawing.pdf')) as doc:
   x,y=cut;doc[0].draw_rect(fitz.Rect(*[v*U for v in (x-3,y-3,x+3,y+3)]),color=None,fill=(1,1,1));doc.save(str(masked_cut))
  try:audit(masked_cut,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_cut_arrow')
  else:raise AssertionError('masked cutting arrow accepted')
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  shutil.rmtree(out);output(st,rp,out)
  bad=tmp/'bad-rehashed';shutil.copytree(out,bad);f=bad/'drawing.pdf'
  with fitz.open(str(f)) as doc:
   p=doc[0];p.draw_rect(fitz.Rect(*[v*U for v in (389,109,441,125)]),color=None,fill=(1,1,1));p.draw_line(fitz.Point(0,0),fitz.Point(1,1));doc.save(str(bad/'mask.pdf'))
  (bad/'mask.pdf').replace(f);acc=json.loads((bad/'acceptance.json').read_text());acc['pdf_sha256']=sha(f);write(bad/'acceptance.json',acc);package=json.loads((bad/'package.json').read_text());package['files_sha256']['drawing.pdf']=sha(f);package['files_sha256']['acceptance.json']=sha(bad/'acceptance.json');write(bad/'package.json',package)
  run(['verify',bad],2);report['negative'].append('rehashed_masked_pdf_reaudit')
  dest=ROOT/'verification/live-bent-section';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-bent-section/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
