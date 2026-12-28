"""Live slotted_plate CLI: actual STEP, exact input questions, fresh draft outputs, negative mutations."""
import sys,json,hashlib,copy,tempfile,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'scripts/spurv.py'
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'))
CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,q):Path(p).write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(SCRIPT),*map(str,args)],capture_output=True,text=True,timeout=180,cwd=ROOT)
    try:q=json.loads(p.stdout)
    except Exception:raise AssertionError((p.returncode,p.stdout[-1000:],p.stderr[-1000:]))
    assert p.returncode==expect,(args,expect,p.returncode,q)
    assert q.get('manufacturing_release_allowed') is False,q
    return q
def make_external(folder):
    script=r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD as A, Part
root=Path(sys.argv[2]);V=A.Vector
def make(mode):
    L,W,T=(141.5,84.5,21.5) if mode!='too_small' else (118,84.5,21.5)
    b=Part.makeBox(L,W,T)
    slots=[(41.25,42.5,37.5,13,9.25),(101,42.5,36,14,T)]
    if mode=='near_edge':slots[0]=(26,42.5,37.5,13,9.25)
    if mode=='off_axis':slots[1]=(101,44,36,14,T)
    if mode=='thin_floor':slots[0]=(41.25,42.5,37.5,13,T-2)
    for x,y,l,w,d in slots:
        r=w/2;a,c=x-l/2+r,x+l/2-r;z=T-d
        tool=Part.makeBox(c-a,w,d,V(a,y-r,z)).fuse(Part.makeCylinder(r,d,V(a,y,z))).fuse(Part.makeCylinder(r,d,V(c,y,z))).removeSplitter()
        b=b.cut(tool)
    holes=[(24,16,8),(120,68,7)]
    if mode=='close_holes':holes=[(24,16,8),(33,16,7)]
    if mode=='too_small':holes=[(24,16,8),(103,68,7)] # remains valid geometry
    for x,y,d in holes:b=b.cut(Part.makeCylinder(d/2,T,V(x,y,0)))
    if mode=='extra_rectangle':b=b.cut(Part.makeBox(8,8,4,V(64,16,T-4)))
    if mode=='blind_hole':b=b.cut(Part.makeCylinder(3.5,5,V(62,68,T-5)))
    if mode=='collision':b=b.cut(Part.makeCylinder(6,T,V(40,42.5,0)))
    b=b.removeSplitter()
    assert b.isValid() and len(b.Solids)==1
    b.exportStep(str(root/(mode+'.step')))
for m in ('novel','near_edge','off_axis','thin_floor','close_holes','extra_rectangle','blind_hole','collision'):make(m)
# too_small need a separate valid plate/fixture with shorter second slot; geometric range gate tested via near_edge instead.
"""
    p=subprocess.run([CAD,'-c',script,str(LIB),str(folder)],text=True,capture_output=True,timeout=90)
    assert p.returncode==0,p.stderr
def main():
    report={'scope':'constrained live slotted_plate draft CLI, never manufacturing release','positive':[],'negative':[]}
    with tempfile.TemporaryDirectory(prefix='spurv-live-slots-') as td:
        tmp=Path(td);make_external(tmp)
        mark=tmp/'cad-calls.txt';wrapper=tmp/'cad-python'
        wrapper.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{mark}"\nexec "{CAD}" "$@"\n');wrapper.chmod(0o700)
        deps=['--freecad-lib',LIB,'--cad-python',wrapper]
        def prepare(step,req=None,code=0,extra=[]):return run(['prepare',step,'--profile','slotted_plate',*deps,*(['--requirements',req] if req else []),*extra],code)
        def draw(step,req,out,code=0,extra=[]):
            q=run(['draw',step,'--profile','slotted_plate',*deps,*(['--requirements',req] if req else []),'--out',out,*extra],code)
            if code:assert not out.exists(),f'Published on failure: {out}'
            else:
                assert q['profile']=='slotted_plate' and q['step_sha256']==sha(step)
                v=run(['verify',out],0);assert v['status']=='hashes_match'
                assert (out/'drawing.pdf').is_file() and (out/'geometry.json').is_file() and (out/'acceptance.json').is_file()
            return q
        for key in ('guide','seat','bridge','locators'):
            f=ROOT/'examples/slots'/key;step=f/'plate.step';req=f/'requirements.json'
            q=prepare(step,code=3);assert q['status']=='needs_input' and q['step_sha256']==sha(step)
            assert all(v is None for v in q['requirements_template']['tolerances_mm'].values())
            ready=prepare(step,req);assert ready['status']=='ready_for_profile_check'
            out=tmp/('positive-'+key);v=draw(step,req,out)
            acc=json.loads((out/'acceptance.json').read_text());assert acc['live_layout_text_bounds_checked']
            report['positive'].append({'case':key,'step_sha256':sha(step),'pdf_sha256':sha(out/'drawing.pdf'),'features':acc['features_checked'],'tolerance_groups':q['tolerance_address_groups']})
        novel=tmp/'novel.step';q=prepare(novel,code=3);g=q['geometry'];assert g['dimensions_mm']=={'length_x':141.5,'length_y':84.5,'thickness_z':21.5}
        rq=q['requirements_template'];rq.update(source='Авторское учебное задание, рев. 01',designation='LIVE.SLOT.01',title='Плита с пазами',material='Сталь 45 ГОСТ 1050-2013')
        rq['tolerances_mm']={k:.1 for k in rq['tolerances_mm']};rq['slot_roughness_ra_um']={k:1.6 for k in rq['slot_roughness_ra_um']}
        req=write(tmp/'novel.json',rq);ready=prepare(novel,req);assert ready['status']=='ready_for_profile_check'
        out=tmp/'positive-novel';draw(novel,req,out);acc=json.loads((out/'acceptance.json').read_text())
        report['positive'].append({'case':'novel','step_sha256':sha(novel),'pdf_sha256':sha(out/'drawing.pdf'),'features':acc['features_checked'],'tolerance_groups':q['tolerance_address_groups']})
        demo=tmp/'demo';v=run(['demo','--profile','slotted_plate','--out',demo,*deps],0);assert v['demo'];assert run(['verify',demo],0)['status']=='hashes_match'
        report['positive'].append({'case':'demo','step_sha256':v['step_sha256'],'pdf_sha256':sha(demo/'drawing.pdf')})
        # Fresh CLI calls for each failed requirement; no retained output folder.
        cases={}
        def add(name,fn,code=3):
            r=copy.deepcopy(rq);fn(r);cases[name]=(r,code)
        add('stale_hash',lambda r:r.update(step_sha256='0'*64))
        add('extra_topfield',lambda r:r.update(GDT='not representable'))
        add('missing_group',lambda r:r['tolerances_mm'].pop('width'))
        add('extra_group',lambda r:r['tolerances_mm'].update(radius=.1))
        add('missing_roughness',lambda r:r['slot_roughness_ra_um'].pop(next(iter(r['slot_roughness_ra_um']))))
        add('extra_roughness',lambda r:r['slot_roughness_ra_um'].update(P99=3.2))
        add('bad_type',lambda r:r['tolerances_mm'].update(x=True))
        add('bad_precision',lambda r:r['tolerances_mm'].update(x=.123456))
        add('missing_title',lambda r:r.pop('title'))
        add('wrong_group_type',lambda r:r.update(tolerances_mm=[]))
        add('title_collision',lambda r:r.update(title='Очень длинное наименование детали '*10),2)
        add('material_collision',lambda r:r.update(material='Очень длинное наименование материала '*10),2)
        for key,(r,code) in cases.items():
            f=write(tmp/(key+'.json'),r);res=draw(novel,f,tmp/('bad-'+key),code)
            report['negative'].append({'case':key,'returncode':code,'status':res['status'],'reason':res.get('reason') or res.get('blocked') or res.get('missing')})
        res=draw(novel,None,tmp/'bad-no-requirements',3);assert res['status']=='needs_input'
        report['negative'].append({'case':'no_requirements','returncode':3})
        dup=tmp/'dup.json';dup.write_text(req.read_text().replace('{','{"title":"duplicate",',1))
        draw(novel,dup,tmp/'bad-duplicate',2);report['negative'].append({'case':'duplicate_json_key','returncode':2})
        draw(novel,req,tmp/'bad-section-y',3,extra=['--section-y','17']);report['negative'].append({'case':'external_section_y','returncode':3})
        for key in ('near_edge','off_axis','thin_floor','close_holes','extra_rectangle','blind_hole','collision'):
            st=tmp/(key+'.step');res=prepare(st,code=2)
            r=copy.deepcopy(rq);r['step_sha256']=sha(st);rpath=write(tmp/(key+'.json'),r)
            outbad=tmp/('bad-'+key);draw(st,rpath,outbad,2)
            report['negative'].append({'case':key,'returncode':2,'reason':res.get('reason')})
        # Real verify receipt catches post-generation changes and additions.
        extra=out/'unregistered.txt';extra.write_text('unexpected');run(['verify',out],2);extra.unlink()
        pdf=out/'drawing.pdf';original=pdf.read_bytes();pdf.write_bytes(original+b'NOTE');run(['verify',out],2);pdf.write_bytes(original)
        assert run(['verify',out],0)['status']=='hashes_match'
        report['negative'] += [{'case':'extra_output_file','returncode':2},{'case':'changed_pdf','returncode':2}]
        calls=mark.read_text();assert ' inspect ' in calls and ' read ' in calls;report['cad_python_argument_invoked']={'inspect':calls.count(' inspect '),'read':calls.count(' read ')}
        # Persist only authorized synthetic test STEP and result evidence outside the registered corpus.
        evidence=ROOT/'verification/live-slots';evidence.mkdir(parents=True,exist_ok=True)
        for p in (novel,req): (evidence/p.name).write_bytes(p.read_bytes())
        import shutil
        shutil.copytree(out,evidence/'novel-output',dirs_exist_ok=True)
    report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
    write(ROOT/'verification/live-slots/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
