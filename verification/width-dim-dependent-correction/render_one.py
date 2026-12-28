"""Actual old/new source replay; record genuine width_dim calls without altering drawing."""
from pathlib import Path
import sys,json,hashlib,tempfile,importlib
H=Path(__file__).resolve().parent
mode,sid=sys.argv[1:];root=H/mode;assert mode in ('old','stage')
rows=json.loads((root/'examples/corpus-v1.json').read_text())['sheets'];r=next(x for x in rows if x['id']=='СПУРВ.'+sid)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for k,h in [('step','cad_sha256'),('pdf','pdf_sha256'),('requirements','requirements_sha256')]:assert sha(root/r[k])==r[h]
sys.path.insert(0,str(root/'scripts'));import verify_corpus as vc,cross_channel_sheet as shared
d=importlib.import_module(r['profile']+'_sheet');assert Path(d.__file__).resolve()==root/'scripts'/(r['profile']+'_sheet.py') and d.width_dim is shared.width_dim
rr={**r,**{k:root/r[k] for k in ('step','pdf','requirements')}}
with tempfile.TemporaryDirectory() as td:g=vc._geometry_process(root,rr,Path('/usr/lib/freecad/lib'),'/usr/bin/python3',Path(td))
req=json.loads((root/r['requirements']).read_text());out=H/'proof'/sid;out.mkdir(parents=True,exist_ok=True)
calls=[];actual=d.width_dim
def track(s,a,b,y,sy,text):
 calls.append({'a':a,'b':b,'y':y,'sy':sy,'text':text})
 return actual(s,a,b,y,sy,text)
d.width_dim=track
p=out/(mode+'-new.pdf');d.draw(p,g,req);observed=list(calls);calls.clear()
repeat=out/(mode+'-repeat.pdf');d.draw(repeat,g,req);assert calls==observed and sha(p)==sha(repeat)
if mode=='old':assert sha(p)==r['pdf_sha256']
e=d.audit(p,g,req);assert e['pdf_sha256']==sha(p)
data={'id':r['id'],'mode':mode,'pdf_sha256':sha(p),'repeat_sha256':sha(repeat),'archived_pdf_sha256':r['pdf_sha256'],'step_sha256':r['cad_sha256'],'requirements_sha256':r['requirements_sha256'],'width_dim_calls':observed,'geometry_sha256':hashlib.sha256(json.dumps(g,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'renderer_sha256':sha(Path(d.__file__)),'shared_width_dim_source_sha256':sha(Path(shared.__file__)),'audit':e,'manufacturing_release_allowed':False}
(out/(mode+'-render.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False))
