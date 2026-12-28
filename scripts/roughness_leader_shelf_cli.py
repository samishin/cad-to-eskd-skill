"""Separate draft CLI; no legacy Ra-only route changes."""
from pathlib import Path
import argparse,json,tempfile,os
from roughness_leader_shelf_authority import read,Blocked
from roughness_leader_shelf_render import render
from roughness_leader_shelf_verify import verify
def main():
    p=argparse.ArgumentParser(description='Synthetic roughness leader shelf controlled PDF, no manufacturing release')
    p.add_argument('command',choices=['render','verify']);p.add_argument('--authority',required=True,type=Path);p.add_argument('--pdf',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    try:
        authority=read(a.authority)
        if a.command=='render':
            a.pdf.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=a.pdf.parent) as td:
                q=Path(td)/'candidate.pdf';render(authority,q);result=verify(authority,q);os.replace(q,a.pdf)
        else:result=verify(authority,a.pdf)
        code=0
    except Exception as e:
        result={'status':'blocked','manufacturing_release_allowed':False,'reason':str(e)}
        code=2
    if a.report:a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(code)
if __name__=='__main__':main()
