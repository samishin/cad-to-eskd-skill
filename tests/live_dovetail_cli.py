"""Actual two-sided hole/angle CLI, new STEP and negative authority."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from dovetail_guide_live import draw,audit
from dovetail_guide_live_contract import *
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
def model(k,vals,holes):
 L,b,c,n,h,s=vals
 p=[(-b/2,0),(b/2,0),(b/2,s),(n/2,s),(c/2,h),(-c/2,h),(-n/2,s),(-b/2,s)]
 if k=='asymmetry':p[4]=(p[4][0]-.2,p[4][1])
 body=Part.Face(Part.makePolygon([V(x,0,z) for x,z in p+p[:1]])).extrude(V(0,L,0))
 for j,(y,d,D,depth) in enumerate(holes):
    if k=='missing' and j==2:continue
    xx=.3 if k=='offaxis' and j==0 else 0
    if k=='station_swap' and j==1:y=holes[0][0]+2
    if k=='other_station' and j==1:y+=1
    if k=='wrong_entry' and j==1:body=body.cut(Part.makeCylinder(d/2,depth,V(xx,y,h-depth)));continue
    if D:
        body=body.cut(Part.makeCylinder(d/2,h,V(xx,y,0))).cut(Part.makeCylinder(D/2,depth,V(xx,y,h-depth)))
    else:
        body=body.cut(Part.makeCylinder(d/2,h if k=='through' and j==1 else depth,V(xx,y,0)))
 if k=='extra_pocket':body=body.cut(Part.makeBox(4,4,2,V(12,L/2,h-2)))
 if k=='flat':body=body.cut(Part.makeBox(4,3,h,V(b/2-2,L/2,0)))
 body=body.removeSplitter()
 if k=='shift':body.translate(V(.2,0,0))
 if k=='tilt':body.rotate(V(0,0,0),V(1,0,0),2)
 assert body.isValid() and len(body.Solids)==1
 body.exportStep(str(root/(k+'.step')))
nov=(108,43,35,23.5,19.5,7.5);holes=[(17,6.5,10.5,4.5),(40,5,0,5),(67,5.5,0,5.5),(91,7,11,5)]
second=(114,46,38,26,22,9);hh=[(19,7,11.5,5.5),(43,5.5,0,6),(71,5,0,6.25),(95,7.5,12,6)]
model('novel',nov,holes);model('boundary',second,hh)
for k in ('asymmetry','missing','offaxis','station_swap','other_station','wrong_entry','through','extra_pocket','flat','shift','tilt'):model(k,nov,holes)
"""
    p=subprocess.run([CAD,'-c',source,str(LIB),str(dir)],capture_output=True,text=True,timeout=90);assert p.returncode==0,p.stderr
def main():
 report={'scope':'limited dovetail educational draft; confirmed angle interval derived from dimensional chain, no fit or GD&T','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','dovetail_guide',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','dovetail_guide',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v in [('original',ROOT/'examples/dovetail-guide/guide.step',(110,44,36,24,20,8)),('novel',tmp/'novel.step',(108,43,35,23.5,19.5,7.5)),('boundary',tmp/'boundary.step',(114,46,38,26,22,9))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['angle_limits_deg'] is None and q['requirements_template']['functional_scope'] is None and all(x is None for x in q['requirements_template']['hole_nominals'].values())
   g=q['geometry'];assert tuple(g['size'][k] for k in SIZE)==v
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.DOVE.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE,angle_mode=ANGLE_MODE,angle_limits_deg=['62','67'])
   r['size_deviations']={k:'±0,1' for k in SIZE};r['hole_nominals']=hole_nominals(g);r['hole_deviations']={str(h['id']):{k:'+0,1' if k in ('diameter','step_diameter') else '±0,1' for k in hole_fields(h)} for h in g['holes']}
   r['roughness']={'flank_left':'1,6','flank_right':'0,8','sole':'3,2','H1':'1,6','H2':'3,2','H3':'6,3','H4':'0,8','general':'6,3'}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'size':g['size'],'holes':g['holes'],'angle_deg':g['flank_angle_to_base_deg'],'BRep_delta':g['BRep_delta_mm3']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','dovetail_guide',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'wrong_angle_mode':lambda x:x.update(angle_mode='independent'),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'unknown_root':lambda x:x.update(root_radius='0,2'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'missing_angle_band':lambda x:x.pop('angle_limits_deg'),'narrow_angle_band':lambda x:x.update(angle_limits_deg=['64','64,1']),'wrong_hole_address':lambda x:x['hole_nominals']['2'].update(station=41),'missing_hole_address':lambda x:x['hole_nominals'].pop('3'),'missing_dev':lambda x:x['hole_deviations']['1'].pop('step_diameter'),'wrong_across':lambda x:x['hole_deviations']['2'].update(across='+0,1'),'extra_dev':lambda x:x['hole_deviations']['2'].update(step_diameter='+0,1'),'missing_ra':lambda x:x['roughness'].pop('H3'),'wrong_ra':lambda x:x['roughness'].update(flank_left='30')}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  t=copy.deepcopy(r);t['size_deviations']['shelf']='±1';t['hole_deviations']['3']['depth']='±1';t['angle_limits_deg']=['30','85']
  q=output(st,write(tmp/'limit_floor.json',t),tmp/'bad-floor-limit',3);assert any('DOVE_LIMIT' in x for x in q['blocked']);report['negative'].append('valid_deviation_syntax_floor_limit_loss')
  for k in ('designation','material'):
   t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
  for k in ('asymmetry','missing','offaxis','station_swap','wrong_entry','through','extra_pocket','flat','shift','tilt'):
   s=tmp/(k+'.step');prep(s,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/(k+'.json'),t),tmp/('bad-'+k),2);report['negative'].append(k)
  s=tmp/'other_station.step';prep(s,code=3);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/'other_station_req.json',t),tmp/'bad-other-station',3);report['negative'].append('same_volume_new_sha_wrong_confirmed_station')
  for k in ('hole','cut','section','ra','ra_swap','entry','angle_arc','angle_text'):
   f=tmp/(k+'.pdf')
   try:draw(f,g,r,mutation=k);audit(f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  masked=tmp/'masked.pdf'
  with fitz.open(str(out/'drawing.pdf')) as doc:
   pg=doc[0];U=72/25.4;pg.draw_rect(fitz.Rect(*[v*U for v in (400,282,468,296)]),color=None,fill=(1,1,1));doc.save(str(masked))
  try:audit(masked,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_entry')
  else:raise AssertionError('white mask accepted')
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-dovetail';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-dovetail/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
