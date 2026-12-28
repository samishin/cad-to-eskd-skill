"""Live conical sleeve CLI: real new STEP, actual dynamic section, no invented requirements."""
import sys,json,hashlib,copy,tempfile,subprocess,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from conical_sleeve_live import audit,draw,dimensions,U
import fitz
SCRIPT=ROOT/'scripts/spurv.py';LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(SCRIPT),*map(str,args)],capture_output=True,text=True,timeout=240,cwd=ROOT)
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
    z,h,H,R,b,c,r0,r1=vals;R,b,c,r0,r1=[x/2 for x in (R,b,c,r0,r1)]
    taper=Part.makeCylinder(r0,H-h,V(0,0,h)) if case=='missing_cone' else Part.makeCone(r0,r1,H-h,V(0,0,h))
    body=Part.makeCylinder(R,h).fuse(taper).cut(Part.makeCylinder(b,H,V(.2 if case=='off_axis' else 0,0,0)))
    if case!='missing_counter':body=body.cut(Part.makeCylinder(c,z))
    body=body.removeSplitter()
    if case=='extra_hole':body=body.cut(Part.makeCylinder(1,35,V(0,0,25),V(1,0,0))).removeSplitter()
    if case=='extra_cut':body=body.cut(Part.makeBox(4,4,3,V(18,0,0))).removeSplitter()
    if case=='shift_z':body.translate(V(0,0,.2))
    if case=='tilt_axis':body.rotate(V(0,0,0),V(1,0,0),3)
    assert body.isValid() and len(body.Solids)==1
    body.exportStep(str(root/(case+'.step')))
novel=(5.5,9,45,56,14,22,40.5,36)
make('novel',novel);make('boundary',(7,10,50,60,18,26,42,38.8))
# Same actual control diameter at z21 as novel, but C=1:10 instead of 1:8.
make('angle_other',(5.5,9,45,56,14,22,40.2,36.6))
for m in ('extra_hole','extra_cut','missing_cone','missing_counter','off_axis','shift_z','tilt_axis'):make(m,novel)
make('reverse_cone',(5.5,9,45,56,14,22,36,40.5))
make('outside_layout',(5.5,9,45,62,14,22,40.5,36))
"""
    p=subprocess.run([CAD,'-c',script,str(LIB),str(folder)],text=True,capture_output=True,timeout=90)
    assert p.returncode==0,p.stderr
def main():
    report={'scope':'constrained live conical_sleeve draft CLI, never manufacturing release','positive':[],'negative':[]}
    with tempfile.TemporaryDirectory(prefix='spurv-live-cone-') as td:
        tmp=Path(td);make_external(tmp)
        mark=tmp/'cad-calls.txt';wrapper=tmp/'cad-python';wrapper.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{mark}"\nexec "{CAD}" "$@"\n');wrapper.chmod(0o700)
        deps=['--freecad-lib',LIB,'--cad-python',wrapper]
        def prep(step,r=None,code=0,extra=[]):return run(['prepare',step,'--profile','conical_sleeve',*deps,*(['--requirements',r] if r else []),*extra],code)
        def output(step,r,out,code=0,extra=[]):
            q=run(['draw',step,'--profile','conical_sleeve',*deps,*(['--requirements',r] if r else []),'--out',out,*extra],code)
            if code:assert not out.exists(),f'Published on failure {out}'
            else:
                assert q['step_sha256']==sha(step);assert run(['verify',out],0)['status']=='hashes_match'
                assert all((out/f).is_file() for f in ('drawing.pdf','geometry.json','acceptance.json','requirements.json','source.step','package.json'))
            return q
        f=ROOT/'examples/conical-sleeve';old=f/'sleeve.step';oldreq=json.loads((f/'requirements.json').read_text());oldreq['title']='Втулка коническая'
        cases=(('original',old,oldreq,[6,8,48,58,16,24,40,36],18,39,['0.098','0.102']),('novel',tmp/'novel.step',None,[5.5,9,45,56,14,22,40.5,36],21,39,['0.123','0.127']),('boundary',tmp/'boundary.step',None,[7,10,50,60,18,26,42,38.8],27.5,40.6,['0.078','0.082']))
        outputs={}
        for name,st,r,vals,plane,dia,ratio_limits in cases:
            q=prep(st,code=3);assert q['status']=='needs_input' and q['step_sha256']==sha(st) and q['geometry']['size']==vals
            assert 'control' not in q['geometry'] and q['nominal_addresses_mm']['control_diameter'] is None
            assert len(q['requirements_template']['deviations'])==7 and all(v is None for v in q['requirements_template']['deviations'].values())
            # User first supplies plane only. Actual CAD measurement returned, question remains.
            part=write(tmp/(name+'-plane-only.json'),{'step_sha256':sha(st),'plane_from_flange_mm':plane})
            measured=prep(st,part,code=3)
            assert measured['geometry']['control']['diameter_at_plane_mm']==dia and any(x['field']=='diameter_at_plane_mm' for x in measured['missing'])
            if r is None:
                r=q['requirements_template'];r.update(source='Авторское учебное задание, рев. 01',designation='LIVE.CONE.'+('01' if name=='novel' else '02'),revision='01',title='Втулка коническая',material='Сталь 45 ГОСТ 1050-2013',cone_ra='1,6',general_ra='6,3',mode='diameter_at_fixed_plane',plane_from_flange_mm=plane,diameter_at_plane_mm=dia,taper_limits=ratio_limits)
                r['deviations']={k:'+0,05' if k=='bore' else '+0,1' if k=='counter' else '±0,1' for k in r['deviations']}
            rr=write(tmp/(name+'.json'),r);ready=prep(st,rr);assert ready['status']=='ready_for_profile_check' and ready['ideal_limit_check']['minimum_ideal_cone_wall_limit_mm']>0
            out=tmp/('positive-'+name);output(st,rr,out)
            acc=json.loads((out/'acceptance.json').read_text());assert acc['dimensions_checked']==7 and acc['basic_dimensions_checked']==1 and acc['control_plane_mm']==plane and acc['control_diameter_mm']==dia
            report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'nominal_addresses':ready['nominal_addresses_mm'],'control':ready['geometry']['control'],'ideal_limit_check':acc['ideal_limit_check'],'HLR_counts':acc['actual_HLR_counts'],'physical_labels_mm':acc['physical_image_label_heights_mm'],'physical_dim_height_ranges_mm':acc['physical_dim_height_ranges_mm']})
            outputs[name]=(st,rr,out,r)
        demo=tmp/'demo';a=run(['demo','--profile','conical_sleeve','--out',demo,*deps],0);assert a['demo'] and run(['verify',demo],0)['status']=='hashes_match';report['positive'].append({'case':'demo','step_sha256':a['step_sha256'],'pdf_sha256':sha(demo/'drawing.pdf')})
        step,req,out,rq=outputs['novel'];mutations={}
        def add(name,fn,code=3):
            r=copy.deepcopy(rq);fn(r);mutations[name]=(r,code)
        add('stale_hash',lambda r:r.update(step_sha256='0'*64))
        add('unknown_field',lambda r:r.update(GDT='not representable'))
        add('missing_dev',lambda r:r['deviations'].pop('control_diameter'))
        add('extra_dev',lambda r:r['deviations'].update(cone_start='±0,1'))
        add('bad_dev_type',lambda r:r['deviations'].update(depth=.1))
        add('unsupported_one_sided_minus',lambda r:r['deviations'].update(depth='-0,1'))
        add('missing_ra',lambda r:r.pop('cone_ra'))
        add('bad_ra',lambda r:r.update(general_ra='30'))
        add('missing_plane',lambda r:r.pop('plane_from_flange_mm'))
        add('plane_outside',lambda r:r.update(plane_from_flange_mm=10))
        add('wrong_control_dia',lambda r:r.update(diameter_at_plane_mm=40))
        add('wrong_taper_limits',lambda r:r.update(taper_limits=['0.098','0.102']))
        add('missing_limit',lambda r:r.pop('taper_limits'))
        add('wrong_mode',lambda r:r.update(mode='end_diameters'))
        add('wrong_title',lambda r:r.update(title='Втулка другая'))
        add('material_collision',lambda r:r.update(material='Очень длинное наименование материала '*10),2)
        for key,(r,code) in mutations.items():
            res=output(step,write(tmp/(key+'.json'),r),tmp/('bad-'+key),code);report['negative'].append({'case':key,'returncode':code,'reason':res.get('reason') or res.get('blocked') or res.get('missing')})
        # Same control diameter, different actual angle; user limits must reject.
        st=tmp/'angle_other.step';q=prep(st,code=3);assert q['geometry']['nominal_taper_ratio']=='1/10'
        r=copy.deepcopy(rq);r['step_sha256']=sha(st);q=output(st,write(tmp/'angle_other.json',r),tmp/'bad-angle',3);assert any('конус' in z.lower() or 'номиналь' in z.lower() for z in q['blocked'])
        assert q['geometry']['control']['diameter_at_plane_mm']==39
        report['negative'].append({'case':'same_control_diameter_wrong_angle','returncode':3,'reason':q['blocked']})
        # Large but syntactically valid tolerance on counterbore depth erases the step.
        s0,r0,o0,q0=outputs['original'];q1=copy.deepcopy(q0);q1['deviations']['depth']='±1';q1['deviations']['flange_length']='±1'
        q=output(s0,write(tmp/'step_limit.json',q1),tmp/'bad-step-limit',3);assert any('CONE_LIMIT' in x for x in q['blocked'])
        report['negative'].append({'case':'step_limit_loss','returncode':3,'reason':q['blocked']})
        output(step,None,tmp/'bad-no-req',3);report['negative'].append({'case':'no_requirements','returncode':3})
        dup=tmp/'dup.json';dup.write_text(req.read_text().replace('{','{"title":"duplicate",',1));output(step,dup,tmp/'bad-dup',2);report['negative'].append({'case':'duplicate_json_key','returncode':2})
        output(step,req,tmp/'bad-section-y',3,extra=['--section-y','0']);report['negative'].append({'case':'external_section_y','returncode':3})
        for key in ('extra_hole','extra_cut','missing_cone','missing_counter','off_axis','shift_z','tilt_axis','reverse_cone','outside_layout'):
            st=tmp/(key+'.step');x=prep(st,code=2)
            r=copy.deepcopy(rq);r['step_sha256']=sha(st);rp=write(tmp/(key+'.json'),r);output(st,rp,tmp/('bad-'+key),2)
            report['negative'].append({'case':key,'returncode':2,'reason':x['reason']})
        geom=json.loads((out/'geometry.json').read_text())
        for fault in ('wrong_hatch','missing_control_line','reverse_cut','small_label','wrong_plane_origin','wrong_control_dia','missing_basic_box','reverse_taper_sign','wrong_taper','wrong_ra'):
            pdf=tmp/(fault+'.pdf');draw(pdf,step,geom,rq,mutation=fault)
            try:audit(pdf,step,geom,rq)
            except (ValueError,AssertionError) as ex:report['negative'].append({'case':'pdf_'+fault,'reason':str(ex)})
            else:raise AssertionError('Accepted malformed PDF '+fault)
        masked=tmp/'masked.pdf'
        with fitz.open(str(out/'drawing.pdf')) as doc:
            p=doc[0];tx,ty=dimensions(geom,rq)['control_diameter']['text'];p.draw_rect(fitz.Rect(*[v*U for v in (tx-7,ty-17,tx+2,ty+17)]),color=None,fill=(1,1,1));doc.save(str(masked))
        try:audit(masked,step,geom,rq)
        except (ValueError,AssertionError) as ex:report['negative'].append({'case':'pdf_masked_control_diameter','reason':str(ex)})
        else:raise AssertionError('Accepted white mask')
        extra=out/'unexpected-dir';extra.mkdir();run(['verify',out],2);extra.rmdir();report['negative'].append({'case':'extra_output_dir','returncode':2})
        pdf=out/'drawing.pdf';b=pdf.read_bytes();pdf.write_bytes(b+b'NOTE');run(['verify',out],2);pdf.write_bytes(b);assert run(['verify',out],0)['status']=='hashes_match'
        report['negative'].append({'case':'changed_pdf','returncode':2})
        calls=mark.read_text();assert 'conical_sleeve_live_geometry.py' in calls and '--control-plane' in calls;report['cad_python_argument_invoked_count']=calls.count('conical_sleeve_live_geometry.py')
        evidence=ROOT/'verification/live-conical';evidence.mkdir(parents=True,exist_ok=True)
        for name in ('novel','boundary'):
            st,rr,oo,_=outputs[name]
            for p in (st,rr):(evidence/p.name).write_bytes(p.read_bytes())
            shutil.copytree(oo,evidence/(name+'-output'),dirs_exist_ok=True)
    report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
    write(ROOT/'verification/live-conical/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
