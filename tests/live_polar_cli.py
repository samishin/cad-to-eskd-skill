"""Actual signed two-PCD CLI: independent new STEP, strict rejection, receipt + PDF negatives."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from polar_flange_live import draw,audit
from polar_flange_live_contract import *
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,q):Path(p).write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');return p
def run(args,code):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=180)
    assert p.returncode==code,(args,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);q=json.loads(p.stdout);assert q['manufacturing_release_allowed'] is False
    return q
def make(dir):
    source=r"""
import sys,math
from pathlib import Path
sys.path.insert(0,sys.argv[1]);import FreeCAD as A,Part
V=A.Vector;root=Path(sys.argv[2])
def model(k,vals):
 R,t,b,px,pr,a,n,r,d,c,m,s,e=vals
 body=Part.makeCylinder(R,t)
 offs=[(0,0,b),(px,0,pr)]
 for phase,N,PCD,diam in ((a,n,r,d),(c,m,s,e)):
  for j in range(N):
   u=math.radians(phase+j*360/N+(1 if k=='nonuniform' and j==1 else 0))
   offs.append((PCD/2*math.cos(u),PCD/2*math.sin(u),diam/2))
 if k=='missing':offs.pop()
 for i,(x,y,rr) in enumerate(offs):body=body.cut(Part.makeCylinder(rr,t-3 if k=='blind' and i==3 else t,V(x,y,0)))
 if k=='extra_hole':body=body.cut(Part.makeCylinder(1,t,V(-20,0,0)))
 if k=='extra_flat':body=body.cut(Part.makeBox(5,30,t,V(R-2,-15,0)))
 body=body.removeSplitter()
 if k=='tilt':body.rotate(V(0,0,0),V(1,0,0),2)
 if k=='shift':body.translate(V(.2,0,0))
 if k=='mirror':body=body.mirror(V(0,0,0),V(0,1,0))
 assert body.isValid() and len(body.Solids)==1
 body.exportStep(str(root/(k+'.step')))
nov=(69,17,14.5,21.5,2.25,14,6,98,8.5,-20,4,62,6.5)
second=(71,19,15.5,23,2.75,16,8,104,8,-24,4,66,6.5)
model('novel',nov);model('boundary',second)
o=list(second);o[9]=-12;model('layout_collision',o)
for k in ('missing','nonuniform','blind','extra_hole','extra_flat','tilt','shift','mirror'):model(k,nov)
# Geometry itself is still supported; stale nominal angular authority cannot be hidden by new SHA.
o=list(nov);o[5]=15;model('phase_other',o)
o=list(nov);o[5]=0;model('cut_hits',o)
o=list(nov);o[5]=30;model('ambiguous',o)
o=list(nov);o[6]=5;model('count_5',o)
o=list(nov);o[8]=o[12];model('equal_diameter',o)
"""
    p=subprocess.run([CAD,'-c',source,str(LIB),str(dir)],capture_output=True,text=True,timeout=90);assert p.returncode==0,p.stderr
def main():
 report={'scope':'limited two distinct PCD draft; no manufacturing','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','polar_flange',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,code=0):
   q=run(['draw',st,'--profile','polar_flange',*deps,*(['--requirements',r] if r else []),'--out',out],code)
   if code:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,nom in [('original',ROOT/'examples/polar-flange/flange.step',(140,18,30,5,22,6,100,8,12,4,64,6,-18)),('novel',tmp/'novel.step',(138,17,29,4.5,21.5,6,98,8.5,14,4,62,6.5,-20)),('boundary',tmp/'boundary.step',(142,19,31,5.5,23,8,104,8,16,4,66,6.5,-24))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and all(v is None for v in q['requirements_template']['deviations'].values()) and q['requirements_template']['orientation'] is None
   g=q['geometry'];a,b=g['groups']['G1'],g['groups']['G2'];assert (g['outer_diameter_mm'],g['thickness_mm'],g['bore_diameter_mm'],g['pin_diameter_mm'],g['pin_radius_mm'],a['count'],a['pcd_mm'],a['diameter_mm'],a['phase_deg'],b['count'],b['pcd_mm'],b['diameter_mm'],b['phase_deg'])==nom
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.POLAR.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',orientation=ORIENT)
   r['group_nominals']=group_nominals(g);r['deviations']={k:'±0,1' if k.endswith('phase') or k not in ('bore','G1_diameter','G2_diameter') else '+0,15' for k in FIELDS};r['roughness']={k:'1,6' if k=='bore' else '3,2' if k!='general' else '6,3' for k in RA}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'groups':g['groups'],'volume_mm3':g['CAD_volume_mm3'],'BRep_delta':g['BRep_delta_mm3']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','polar_flange',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'wrong_orient':lambda x:x.update(orientation='negative_Z'),'unknown_field':lambda x:x.update(GD_T='unsupported'),'missing_group_tol':lambda x:x['deviations'].pop('G2_phase'),'extra_group_tol':lambda x:x['deviations'].update(G3_phase='±0,1'),'wrong_ra':lambda x:x['roughness'].update(G1='100'),'missing_ra':lambda x:x['roughness'].pop('pin'),'asymmetric_angle':lambda x:x['deviations'].update(G1_phase='+0,1'),'large_angle':lambda x:x['deviations'].update(G1_phase='±1')}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  for k in ('missing','nonuniform','blind','extra_hole','extra_flat','tilt','shift','mirror','cut_hits','ambiguous','count_5','equal_diameter'):
   s=tmp/(k+'.step');prep(s,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(s);output(s,write(tmp/(k+'.json'),t),tmp/('bad-'+k),2);report['negative'].append(k)
  # Valid other phase must not be re-used with old SHA; the new geometry needs its own requirement authorization.
  output(tmp/'phase_other.step',rp,tmp/'bad-angle-revision',3);report['negative'].append('same_volume_phase_other_stale_revision')
  t=copy.deepcopy(r);t['step_sha256']=sha(tmp/'phase_other.step');output(tmp/'phase_other.step',write(tmp/'phase_other_req.json',t),tmp/'bad-angle-auth',3);report['negative'].append('same_volume_phase_other_updated_hash_wrong_confirmed_nominal')
  ss=tmp/'layout_collision.step';qq=prep(ss,code=3);t=copy.deepcopy(r);t['step_sha256']=sha(ss);t['group_nominals']=group_nominals(qq['geometry'])
  output(ss,write(tmp/'layout_collision.json',t),tmp/'bad-layout-collision',2);report['negative'].append('geometry_valid_but_leader_collision')
  for k in ('circle','pcd','group','reverse_cut','section','ra','table'):
   f=tmp/(k+'.pdf')
   try:draw(f,g,r,mutation=k);audit(f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  masked=tmp/'masked.pdf'
  with fitz.open(str(out/'drawing.pdf')) as doc:
   pg=doc[0];U=72/25.4;pg.draw_rect(fitz.Rect(*[v*U for v in (468,131,518,147)]),color=None,fill=(1,1,1));doc.save(str(masked))
  try:audit(masked,g,r)
  except (ValueError,AssertionError):report['negative'].append('pdf_masked_phase_cell')
  else:raise AssertionError('white mask accepted')
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  # Reissue exact good package before freezing evidence.
  shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-polar';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-polar/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
