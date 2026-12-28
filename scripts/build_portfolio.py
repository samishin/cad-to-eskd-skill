"""Combine a fresh verified educational corpus and its separate specifications.
Preserve physical pages and raster appearance; never approve manufacture.
"""
from pathlib import Path
import argparse,hashlib,json,tempfile,os
import fitz
from release_status import registry_snapshot,parallel_snapshot,digest,read,Invalid

def build(root,output,proof,report,spec_report):
    root=root.resolve(); registry=root/'examples/corpus-v1.json'
    if output.exists() or proof.exists() or output.is_symlink() or proof.is_symlink():
        raise ValueError('Output/proof exists; use new paths')
    if not output.parent.is_dir() or not proof.parent.is_dir() or output.resolve()==proof.resolve():
        raise ValueError('Output directories missing or identical paths')
    state=registry_snapshot(root,registry); ver=read(report)
    rows=state['rows']
    snap=parallel_snapshot(root,rows)
    snap_hash=hashlib.sha256(json.dumps(snap,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if (ver.get('manufacturing_release_allowed') is not False or ver.get('manifest_sha256')!=digest(registry)
            or ver.get('source_snapshot_sha256')!=snap_hash or ver.get('source_snapshot_file_count')!=len(snap)
            or ver.get('verified_training_sheets')!=len(rows)):
        raise ValueError('No fresh complete profile verification for this snapshot')
    checked=ver.get('sheets');seen=set()
    for v in checked:
        sid=v['id'];r=rows.get(sid)
        if r is None or sid in seen or v.get('status')!='passed' or any(v.get(k)!=r[k] for k in ('cad_sha256','pdf_sha256','requirements_sha256')):
            raise ValueError('Wrong or incomplete verified row '+sid)
        seen.add(sid)
    if seen!=set(rows):raise ValueError('Verification missing rows')
    specs=read(spec_report);sp={}
    if specs.get('passed')!=len(specs.get('sheets',[])):raise ValueError('Incomplete specification report')
    # One root drawing may have its own spec and an independently named
    # subassembly spec. Never flatten their quantities or count either as CAD.
    def expected_specs(requirement):
        linked=requirement.get('linked_sha256',{})
        out={}
        if requirement.get('specification_sha256'):out['specification.pdf']=requirement['specification_sha256']
        for name in ('specification.pdf','subassembly-specification.pdf'):
            if name in linked:out[name]=linked[name]
        return out
    expected={(sid,name):h for sid,x in state['details'].items()
              for name,h in expected_specs(x['requirements']).items()}
    for item in specs['sheets']:
        sid=item['id'];r=rows.get(sid);p=(root/item['spec_path']).resolve()
        name=p.name;key=(sid,name)
        if not r or key in sp or item.get('status')!='passed' or item.get('release_allowed') is not False:raise ValueError('Bad specification entry')
        expected_path=(root/r['pdf']).resolve().with_name(name);linked=expected.get(key)
        if p!=expected_path or linked is None or digest(p)!=linked or linked!=item.get('spec_sha256'):raise ValueError('Wrong specification identity '+sid+'/'+name)
        if name=='subassembly-specification.pdf' and (not isinstance(item.get('document_designation'),str) or not item['document_designation'].startswith(sid+'.')):
            raise ValueError('Missing distinct subassembly designation '+sid)
        sp[key]=(p,linked)
    if set(sp)!=set(expected):raise ValueError('Missing or extra linked specification')
    sources=[]
    for sid,r in rows.items():
        sources.append((sid,root/r['pdf'],r['pdf_sha256'],'drawing'))
        for name in ('specification.pdf','subassembly-specification.pdf'):
            if (sid,name) in sp:
                sources.append((sid,*sp[(sid,name)],'specification' if name=='specification.pdf' else 'subassembly_specification'))
    dest=fitz.open()
    for sid,p,h,kind in sources:
        if digest(p)!=h:raise ValueError('Source changed '+sid)
        with fitz.open(p) as old:
            if len(old)!=1:raise ValueError('Expected exactly one sheet '+sid)
            dest.insert_pdf(old)
    records=[]
    with tempfile.TemporaryDirectory(prefix='.spurv-portfolio-',dir=output.parent) as temp:
        staging=Path(temp)/'portfolio.pdf'
        dest.save(staging,garbage=4,deflate=True);dest.close()
        with fitz.open(staging) as final:
            if len(final)!=len(sources):raise ValueError('Portfolio count mismatch')
            for i,(sid,p,h,kind) in enumerate(sources):
                if digest(p)!=h:raise ValueError('Source changed mid-run')
                with fitz.open(p) as old:
                    a,b=old[0],final[i];check=tuple(a.rect)==tuple(b.rect) and a.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False).samples==b.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False).samples
                    if not check:raise ValueError('Page changed '+sid)
                    records.append({'id':sid,'kind':kind,'page':i+1,'sha256':h,'same_physical_page_and_raster':True})
        data={'scope':'educational portfolio; page size and selected raster equality, not production release','drawings':len(rows),'specifications':len(sp),'pages':len(records),'pdf_sha256':digest(staging),'manufacturing_release_allowed':False,'sources':records}
        # Publish only after every page verified, never overwrite a previous result.
        with output.open('xb') as f:f.write(staging.read_bytes())
        try:
            with proof.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
        except Exception:
            output.unlink()
            raise
    return data
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--root',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--proof',type=Path,required=True);a.add_argument('--report',type=Path,required=True);a.add_argument('--spec-report',type=Path,required=True);p=a.parse_args()
    try:
        result=build(p.root,p.output,p.proof,p.report,p.spec_report)
        print(json.dumps({k:v for k,v in result.items() if k!='sources'},ensure_ascii=False))
    except (ValueError,Invalid,OSError,KeyError,TypeError) as e:
        a.exit(2,str(e)+'\n')
