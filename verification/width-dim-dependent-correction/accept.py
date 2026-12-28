from pathlib import Path
import sys,json,hashlib,shutil,tempfile
H=Path(__file__).resolve().parent
R=H/'stage'
sys.path.insert(0,str(R/'scripts'))
import verify_corpus as vc
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
rp=R/'examples/corpus-v1.json'
if len(sys.argv)==1:
 m=json.loads(rp.read_text());frags=[]
 for d in sorted((H/'proof').iterdir()):
  p=json.loads((d/'physical.json').read_text());r=next(r for r in m['sheets'] if r['id']=='СПУРВ.'+d.name)
  assert sha(R/r['pdf'])==r['pdf_sha256']==p['old_sha256']
  assert sha(d/'stage-new.pdf')==p['new_sha256']
  old=dict(r);shutil.copyfile(d/'stage-new.pdf',R/r['pdf']);r['pdf_sha256']=p['new_sha256']
  frags.append({'old':old,'new':r})
 rp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');(H/'registry-fragments.json').write_text(json.dumps(frags,ensure_ascii=False,indent=2)+'\n')
 print('validated',len(vc.validate(m,R)))
else:
 sid=sys.argv[1];m=json.loads(rp.read_text());rows=vc.validate(m,R);r=next(r for r in rows if r['id']=='СПУРВ.'+sid)
 with tempfile.TemporaryDirectory() as td:report=vc._measure_archived(r,R,Path('/usr/lib/freecad/lib'),'/usr/bin/python3',Path(td))
 assert report['pdf_sha256']==r['pdf_sha256']
 (H/'proof'/sid/'independent-profile.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(sid,report['pdf_sha256'],report['audit'])
