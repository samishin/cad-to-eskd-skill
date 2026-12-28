"""Live eccentric_bush CLI: actual new STEP nominals, no fabrication, negative gates."""
import sys,json,hashlib,copy,tempfile,subprocess,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from eccentric_bush_live import audit,draw,dimspec,U
import fitz
SCRIPT=ROOT/'scripts/spurv.py';LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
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
def make(case,vals):
    od,fl,L,h,d,D,H,e=vals
    ys=.5 if case=='off_y' else 0
    b=Part.makeCylinder(od/2,L).fuse(Part.makeCylinder(fl/2,h))
    b=b.cut(Part.makeCylinder(d/2,L,V(e,ys,0))).cut(Part.makeCylinder(D/2,H,V(e,ys,L-H))).removeSplitter()
    if case=='extra_hole':b=b.cut(Part.makeCylinder(1,L,V(-22,5,0))).removeSplitter()
    if case=='extra_cut':b=b.cut(Part.makeBox(4,4,3,V(-15,-2,L-3))).removeSplitter()
    if case=='extra_axis':b=Part.makeCylinder(od/2,L).fuse(Part.makeCylinder(fl/2,h)).cut(Part.makeCylinder(d/2,L,V(e,0,0))).cut(Part.makeCylinder(D/2,H,V(e,.2,L-H))).removeSplitter()
    if case=='shift_z':b.translate(V(0,0,.2))
    if case=='tilt_axis':b.rotate(V(0,0,0),V(1,0,0),3)
    assert b.isValid() and len(b.Solids)==1
    b.exportStep(str(root/(case+'.step')))
novel=(59.5,63.5,29.5,5.5,36.5,41,9,6.25)
make('novel',novel);make('boundary',(62,66,31,6,40,44,10,7.5))
for m in ('extra_hole','extra_cut','extra_axis','off_y','shift_z','tilt_axis'):make(m,novel)
make('reverse_offset',(59.5,63.5,29.5,5.5,36.5,41,9,-6.25))
make('out_of_range',(63,67,29.5,5.5,36.5,41,9,6.25))
make('thin_wall',(58,62,28,5,40,44,8,6.8))
"""
    p=subprocess.run([CAD,'-c',script,str(LIB),str(folder)],text=True,capture_output=True,timeout=90)
    assert p.returncode==0,p.stderr
def main():
    report={'scope':'constrained live eccentric_bush draft CLI, never manufacturing release','positive':[],'negative':[]}
    with tempfile.TemporaryDirectory(prefix='spurv-live-ecc-') as td:
        tmp=Path(td);make_external(tmp)
        mark=tmp/'cad-calls.txt';wrapper=tmp/'cad-python';wrapper.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{mark}"\nexec "{CAD}" "$@"\n');wrapper.chmod(0o700)
        deps=['--freecad-lib',LIB,'--cad-python',wrapper]
        def prep(step,r=None,code=0,extra=[]):return run(['prepare',step,'--profile','eccentric_bush',*deps,*(['--requirements',r] if r else []),*extra],code)
        def output(step,r,out,code=0,extra=[]):
            q=run(['draw',step,'--profile','eccentric_bush',*deps,*(['--requirements',r] if r else []),'--out',out,*extra],code)
            if code:assert not out.exists(),f'Published on failure {out}'
            else:
                assert q['step_sha256']==sha(step);assert run(['verify',out],0)['status']=='hashes_match'
                assert all((out/f).is_file() for f in ('drawing.pdf','geometry.json','acceptance.json','requirements.json','source.step','package.json'))
            return q
        f=ROOT/'examples/eccentric-bush';old=f/'bush.step';oldreq=json.loads((f/'requirements.json').read_text());oldreq['title']='Втулка эксцентриковая'
        cases=(('original',old,oldreq,[60,64,30,5,40,44,8,7.5]),('novel',tmp/'novel.step',None,[59.5,63.5,29.5,5.5,36.5,41,9,6.25]),('boundary',tmp/'boundary.step',None,[62,66,31,6,40,44,10,7.5]))
        outputs={}
        for name,st,r,vals in cases:
            q=prep(st,code=3);assert q['status']=='needs_input' and q['step_sha256']==sha(st) and q['geometry']['size']==vals
            assert len(q['requirements_template']['deviations'])==8 and all(v is None for v in q['requirements_template']['deviations'].values())
            if r is None:
                r=q['requirements_template'];r.update(source='Авторское учебное задание, рев. 01',designation='LIVE.ECC.'+('01' if name=='novel' else '02'),revision='01',title='Втулка эксцентриковая',material='Сталь 45 ГОСТ 1050-2013',bore_ra='1,6',general_ra='6,3')
                r['deviations']={k:'+0,05' if k=='bore' else '+0,1' if k=='counter' else '±0,1' for k in r['deviations']}
            rr=write(tmp/(name+'.json'),r);ready=prep(st,rr);assert ready['status']=='ready_for_profile_check' and ready['ideal_limit_check']['limit_min_wall_mm']>0
            out=tmp/('positive-'+name);output(st,rr,out)
            acc=json.loads((out/'acceptance.json').read_text());assert acc['dimensions_checked']==8 and acc['section_edges']==16
            report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'nominal_addresses':ready['nominal_addresses_mm'],'min_wall_nominal_mm':acc['minimum_wall_nominal_mm'],'min_wall_limit_mm':acc['minimum_wall_limit_mm'],'physical_labels_mm':acc['physical_image_label_heights_mm'],'dimension_digit_raster_witness_counts':acc['dimension_digit_raster_witness_counts'],'physical_dimension_digit_height_ranges_mm':acc['physical_dimension_digit_height_ranges_mm']})
            outputs[name]=(st,rr,out,r)
        demo=tmp/'demo';z=run(['demo','--profile','eccentric_bush','--out',demo,*deps],0);assert z['demo'] and run(['verify',demo],0)['status']=='hashes_match';report['positive'].append({'case':'demo','step_sha256':z['step_sha256'],'pdf_sha256':sha(demo/'drawing.pdf')})
        step,req,out,rq=outputs['novel']
        mutations={}
        def add(name,fn,code=3):
            r=copy.deepcopy(rq);fn(r);mutations[name]=(r,code)
        add('stale_hash',lambda r:r.update(step_sha256='0'*64))
        add('unknown_field',lambda r:r.update(GDT='not representable'))
        add('missing_dev',lambda r:r['deviations'].pop('offset'))
        add('extra_dev',lambda r:r['deviations'].update(radius='±0,1'))
        add('bad_dev_type',lambda r:r['deviations'].update(offset=.1))
        add('unsupported_one_sided_minus',lambda r:r['deviations'].update(offset='-0,1'))
        add('bad_precision',lambda r:r['deviations'].update(offset='±0,1234'))
        add('missing_ra',lambda r:r.pop('bore_ra'))
        add('bad_ra',lambda r:r.update(general_ra='30'))
        add('missing_title',lambda r:r.pop('title'))
        add('wrong_revision_format',lambda r:r.update(revision='REVISION-LONG'))
        add('wrong_title',lambda r:r.update(title='Втулка другая'))
        add('material_collision',lambda r:r.update(material='Очень длинное наименование материала '*10),2)
        for key,(r,code) in mutations.items():
            res=output(step,write(tmp/(key+'.json'),r),tmp/('bad-'+key),code);report['negative'].append({'case':key,'returncode':code,'reason':res.get('reason') or res.get('blocked') or res.get('missing')})
        # At original thin-wall nominal, even legitimate individual tolerance syntax can break through the wall.
        s0,r0,o0,q0=outputs['original'];q1=copy.deepcopy(q0);q1['deviations']['offset']='±0,8'
        q=output(s0,write(tmp/'thin_limit.json',q1),tmp/'bad-wall-limit',3);assert any('ECC_BREAKOUT' in x for x in q['blocked'])
        report['negative'].append({'case':'wall_limit_breakout','returncode':3,'reason':q['blocked']})
        output(step,None,tmp/'bad-no-req',3);report['negative'].append({'case':'no_requirements','returncode':3})
        dup=tmp/'dup.json';dup.write_text(req.read_text().replace('{','{"title":"duplicate",',1));output(step,dup,tmp/'bad-dup',2);report['negative'].append({'case':'duplicate_json_key','returncode':2})
        output(step,req,tmp/'bad-section-y',3,extra=['--section-y','0']);report['negative'].append({'case':'external_section_y','returncode':3})
        for key in ('extra_hole','extra_cut','extra_axis','off_y','shift_z','tilt_axis','reverse_offset','out_of_range','thin_wall'):
            st=tmp/(key+'.step');x=prep(st,code=2)
            r=copy.deepcopy(rq);r['step_sha256']=sha(st);rp=write(tmp/(key+'.json'),r)
            output(st,rp,tmp/('bad-'+key),2)
            report['negative'].append({'case':key,'returncode':2,'reason':x['reason']})
        geom=json.loads((out/'geometry.json').read_text())
        for fault in ('wrong_circle','wrong_section','wrong_ra','wrong_dim','reverse_cut','small_label','small_dim','wrong_hatch'):
            pdf=tmp/(fault+'.pdf');draw(pdf,geom,rq,mutation=fault)
            try:audit(pdf,geom,rq)
            except (ValueError,AssertionError) as ex:report['negative'].append({'case':'pdf_'+fault,'reason':str(ex)})
            else:raise AssertionError('Accepted malformed PDF '+fault)
        masked=tmp/'masked.pdf'
        with fitz.open(str(out/'drawing.pdf')) as doc:
            p=doc[0];tx,ty=dimspec(geom)['offset']['text'];p.draw_rect(fitz.Rect(*[v*U for v in (tx-15,ty-6,tx+15,ty+.7)]),color=None,fill=(1,1,1));doc.save(str(masked))
        try:audit(masked,geom,rq)
        except (ValueError,AssertionError) as ex:report['negative'].append({'case':'pdf_masked_offset','reason':str(ex)})
        else:raise AssertionError('Accepted white mask')
        extra=out/'unexpected-dir';extra.mkdir();run(['verify',out],2);extra.rmdir();report['negative'].append({'case':'extra_output_dir','returncode':2})
        pdf=out/'drawing.pdf';b=pdf.read_bytes();pdf.write_bytes(b+b'NOTE');run(['verify',out],2);pdf.write_bytes(b);assert run(['verify',out],0)['status']=='hashes_match'
        report['negative'].append({'case':'changed_pdf','returncode':2})
        calls=mark.read_text();assert 'eccentric_bush_geometry.py' in calls and '--live' in calls;report['cad_python_argument_invoked_count']=calls.count('eccentric_bush_geometry.py')
        evidence=ROOT/'verification/live-eccentric';evidence.mkdir(parents=True,exist_ok=True)
        for name in ('novel','boundary'):
            st,rr,oo,_=outputs[name]
            for p in (st,rr):(evidence/p.name).write_bytes(p.read_bytes())
            shutil.copytree(oo,evidence/(name+'-output'),dirs_exist_ok=True)
    report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
    write(ROOT/'verification/live-eccentric/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
