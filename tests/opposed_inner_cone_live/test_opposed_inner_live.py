"""Actual live regression, no manufacturing release. Run from staging with base dependencies."""
import copy,json,math,subprocess,sys,tempfile,shutil
from pathlib import Path
import cadquery as cq,fitz
from opposed_inner_cone_spindle_live_geometry import read,build,sha,FIELDS,V
from opposed_inner_cone_spindle_live_contract import validate,questionnaire,RA,NO_RA
from opposed_inner_cone_spindle_live import render,audit,U
ROOT=Path(__file__).resolve().parents[2]
FIXTURES=Path(__file__).resolve().parent
def need(b,msg):
    if not b:raise AssertionError(msg)
def reject(fn,label,rows):
    try:fn()
    except (ValueError,RuntimeError,AssertionError,TypeError,KeyError) as e:
        rows.append((label,str(e)[:250]));return
    raise AssertionError('Accepted '+label)
def main():
    rows=[];positives=[]
    for name in ('novel','boundary'):
        step=FIXTURES/f'{name}.step';g=read(step);r=json.loads((FIXTURES/f'{name}-requirements.json').read_text());pdf=FIXTURES/f'{name}.pdf'
        a=audit(step,pdf,g,r)
        need(questionnaire(g,r)['status']=='ready_for_profile_check','ready')
        need(questionnaire(g,{})['status']=='needs_input' and len(questionnaire(g,{})['missing'])==65,'all missing fields surfaced')
        need(questionnaire(g,r,0)['status']=='needs_input','wrong section option blocked')
        with tempfile.TemporaryDirectory() as td:
            repeat=Path(td)/'repeat.pdf';render(step,repeat,g,r);need(sha(repeat)==sha(pdf),'exact replay '+name)
        positives.append({'name':name,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'acceptance':a,'exact_replay':True})
    ng=positives[0]['geometry'];r=json.loads((FIXTURES/'novel-requirements.json').read_text());step=FIXTURES/'novel.step';p=ng['nominals']
    authority=[
      ('wrong_hash',lambda x:x.update(step_sha256='0'*64)),
      ('unknown_fit',lambda x:x.update(fit='H7')),
      ('unknown_GDT',lambda x:x.update(gdt_primary='А')),
      ('wrong_orientation',lambda x:x.update(orientation='unknown')),
      ('wrong_title',lambda x:x.update(title='Шпиндель произвольный')),
      ('blank_material',lambda x:x.update(material='')),
      ('unconfirmed_source',lambda x:x.update(source='')),
      ('bad_revision',lambda x:x.update(revision='00000')),
      ('wrong_nominal',lambda x:x['nominals'].update(g3_d=99)),
      ('wrong_nominal_type',lambda x:x['nominals'].update(g3_d='17')),
      ('missing_nominal',lambda x:x['nominals'].pop('flat_z')),
      ('missing_deviation',lambda x:x['deviations'].pop('right_l')),
      ('non_symmetric',lambda x:x['deviations'].update(d2='+0,1')),
      ('oversized_deviation',lambda x:x['deviations'].update(d2='±1,1')),
      ('missing_Ra',lambda x:x['roughness'].pop('left_cone')),
      ('wrong_Ra',lambda x:x['roughness'].update(left_cone='99')),
      ('ambiguous_general',lambda x:x['roughness'].update(left_cone=NO_RA)),
      ('missing_explicit_material',lambda x:x.pop('material')),
    ]
    for label,edit in authority:
        rr=copy.deepcopy(r);edit(rr);reject(lambda:validate(ng,rr),label,rows)
        need(questionnaire(ng,rr)['status']=='needs_input','questionnaire blocked '+label)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('swapped_cones','missing_inner_groove','mirrored_flat','extra_hole'):
            q=tmp/(label+'.step');cq.exporters.export(build(p,label),str(q));reject(lambda:read(q),label,rows)
        for label,body in [('translated_x',build(p).translate((1,0,0))),('translated_y',build(p).translate((0,1,0))),('rotated_mirror',build(p).rotate((0,0,0),(1,0,0),180)),('two_solids',cq.Compound.makeCompound([build(p),build(p).translate((0,60,0))]))]:
            q=tmp/(label+'.step');cq.exporters.export(body,str(q));reject(lambda:read(q),label,rows)
        # Another legitimate geometric variation must not silently reuse the old authority.
        p2=dict(p);p2['g1_x']+=.5;q=tmp/'valid_different.step';cq.exporters.export(build(p2),str(q));g2=read(q)
        need(g2['nominals']==p2,'independent new address extraction')
        reject(lambda:validate(g2,r),'older_authority_on_valid_changed_model',rows)
        # Explicit extreme tolerances can remove the positive-Z material region even with a valid nominal.
        p3=dict(p);p3['d3']=46;p3['flat_z']=22;q=tmp/'narrow_flat_nominal.step';cq.exporters.export(build(p3),str(q));g3=read(q)
        r3=copy.deepcopy(r);r3['step_sha256']=g3['step_sha256'];r3['nominals']=g3['nominals'];r3['deviations']['d3']='±1';r3['deviations']['flat_z']='±1'
        reject(lambda:validate(g3,r3),'combined_deviation_wall_limit',rows)
        # Unknown live geometry receives an explicit manual route rather than successful drawing.
        q=tmp/'extra_hole.step';cmd=[sys.executable,str(ROOT/'scripts/spurv.py'),'prepare',str(q),'--profile','opposed_inner_cone_spindle']
        e=subprocess.run(cmd,capture_output=True,text=True,timeout=90);need(e.returncode==3 and json.loads(e.stdout)['status']=='manual_review','CLI unknown manual geometry')
        for label in ('wrong_groove','wrong_cone','wrong_flat','wrong_ratio','wrong_trace','A_section_only','B_full_cut','A_unhatched','B_unhatched','wrong_ra'):
            q=tmp/(label+'.pdf');render(step,q,ng,r,label);reject(lambda:audit(step,q,ng,r),label,rows)
        bstep=FIXTURES/'boundary.step';bg=positives[1]['geometry'];br=json.loads((FIXTURES/'boundary-requirements.json').read_text());q=tmp/'unauthorized_general.pdf';render(bstep,q,bg,br,'unauthorized_general');reject(lambda:audit(bstep,q,bg,br),'unauthorized_general',rows)
        q=tmp/'masked.pdf'
        with fitz.open(FIXTURES/'novel.pdf') as doc:
            doc[0].draw_rect(fitz.Rect(*(v*U for v in (65,103,84,108))),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(q)
        reject(lambda:audit(step,q,ng,r),'physical_contour_mask',rows)
        # Rebinding hashes is insufficient: CLI verify reopens actual STEP/PDF and reruns acceptance.
        src=FIXTURES/'novel-package';dst=tmp/'tampered-package';shutil.copytree(src,dst);render(step,dst/'drawing.pdf',ng,r,'wrong_groove')
        ap=dst/'acceptance.json';acc=json.loads(ap.read_text());acc['pdf_sha256']=sha(dst/'drawing.pdf');ap.write_text(json.dumps(acc,ensure_ascii=False,indent=2)+'\n')
        from pdf_form1_aux_gate import review as aux_review
        auxp=dst/'form1-aux-review.json';auxp.write_text(json.dumps(aux_review(dst/'drawing.pdf',r['designation'],required=True),ensure_ascii=False,indent=2)+'\n')
        pkg=dst/'package.json';gg=json.loads(pkg.read_text());gg['files_sha256']['drawing.pdf']=sha(dst/'drawing.pdf');gg['files_sha256']['acceptance.json']=sha(ap);gg['files_sha256']['form1-aux-review.json']=sha(auxp);pkg.write_text(json.dumps(gg,ensure_ascii=False,indent=2)+'\n')
        e=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),'verify',str(dst)],capture_output=True,text=True,timeout=120)
        need(e.returncode==2 and json.loads(e.stdout)['status']=='blocked','tamper despite rehash rejected');rows.append(('CLI_rehashed_tamper',json.loads(e.stdout)['reason']))
    from profile_preflight import route
    base={'solid','civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat','separate_annular_grooves','full_cut_and_removed_section','opposed_internal_cones','external_flat','central_bore'}
    more={'signed_internal_cones','verified_independent_annular_grooves','verified_positive_z_flat','signed_bore_and_station_addresses'}
    need(route('shaft',list(base))['route']=='reference','legacy fixed route')
    need(route('shaft',list(base|more))['route']=='draft','new explicit route')
    need(route('shaft',list(base|{'signed_internal_cones'}))['route']=='manual','partial route manual')
    need(route('shaft',list(base|more|{'thread'}))['route']=='manual','unknown feature manual')
    print(json.dumps({'status':'PASS','preflight_cases':4,'positives':positives,'negative_count':len(rows),'negatives':rows,'unknown_manual_route':True,'missing_questions':65,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
