"""Physical PDF mutations + fail-closed authority tests for leader shelf contract."""
import copy,json,tempfile,hashlib,subprocess,sys,shutil,os
from pathlib import Path
import fitz
from roughness_leader_shelf_authority import read,validated,Blocked
from roughness_leader_shelf_render import render
from roughness_leader_shelf_verify import verify,U
PACKAGE=Path(__file__).resolve().parents[1]
ROOT=PACKAGE/'verification/roughness-leader-shelf'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tokens(p):
    with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
def reject(fn,lab):
    try:fn()
    except Blocked as e:return (lab,str(e))
    raise AssertionError('accepted defective '+lab)
def main():
    variants=('local-hatched','local-reversed','general-remaining','general-all');pos=[];neg=[];authneg=[];same=[]
    for lab in variants:
        a=read(ROOT/'fixtures'/(lab+'.json'));p=ROOT/'evidence'/(lab+'.pdf');render(a,p);r=verify(a,p)
        with tempfile.TemporaryDirectory() as td:
            q=Path(td)/'repeat.pdf';render(a,q);assert sha(q)==sha(p),'exact PDF replay'
        pos.append({'fixture':lab,'exact_pdf_replay':True,'authority_sha256':sha(ROOT/'fixtures'/(lab+'.json')),**r})
    a=read(ROOT/'fixtures/local-hatched.json');p=ROOT/'evidence/local-hatched.pdf';retained=ROOT/'evidence/negative';retained.mkdir(exist_ok=True)
    def record(q,n,base):
        file=retained/q.name;shutil.copy2(q,file);neg.append({'mutation':n[0],'rejection':n[1],'mutated_pdf_sha256':sha(file),'retained_file':'negative/'+file.name})
        if tokens(q)==tokens(base):same.append(n[0])
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        mutations=('wrong_tip','off_surface_tip','tip_on_other_surface','wrong_elbow','anchor_shift','floating_V','V_below_shelf','merged_stroke','tilted_shelf','short_shelf','shelf_wrong_width','no_lower_shelf','duplicated_shelf','no_shaft','arrow_missing','arrow_reversed','arrow_wrong_tip','extra_crossing','extra_vertical_crossing','extra_coincident_leg','parameter_swap','numeric_swap','converted_pair','method_swap','missing_bar','bar_wrong_height','missing_ring','ring_detached','ring_big','wrong_angle','wrong_h','wrong_H','thin_symbol','missing_shelf','range_inverted','range_same_line','extra_bar','wrong_symbol_scale','missing_hatch','swap_local_addresses','swap_parameters','extra_local')
        for lab in mutations:
            q=t/(lab+'.pdf');render(a,q,lab);n=reject(lambda:verify(a,q),lab);record(q,n,p)
        masks=[('masked_arrow_fill',(53.6,122.4,55.0,123.8)),('masked_baseline',(64.8,87.6,66.5,88.4)),('masked_upper_shelf',(63.5,78.85,64.9,79.7)),('masked_lower_leg',(44.1,85.0,45.5,87.1)),('masked_circle',(188.0,87.2,190.0,88.0)),('masked_closure',(110.0,74.1,112.0,74.9)),('masked_parameter',(51.8,79.5,72.0,84.6))]
        for lab,rec in masks:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=None,fill=(1,1,1),overlay=True);d.save(q,no_new_id=True)
            n=reject(lambda:verify(a,q),lab);record(q,n,p)
        aa=read(ROOT/'fixtures/general-remaining.json');base=ROOT/'evidence/general-remaining.pdf'
        for lab in ('general_wrong_location','general_scale','general_on_leader','bracket_missing','extra_bracket'):
            q=t/(lab+'.pdf');render(aa,q,lab);n=reject(lambda:verify(aa,q),lab);record(q,n,base)
        aa=read(ROOT/'fixtures/general-all.json');base=ROOT/'evidence/general-all.pdf';q=t/'uniform_extra_bracket.pdf';render(aa,q,'extra_bracket');n=reject(lambda:verify(aa,q),'uniform_extra_bracket');record(q,n,base)
        def am(lab,fn,base=a):
            q=copy.deepcopy(base);fn(q);candidate=t/('authority-'+lab+'.pdf');n=reject(lambda:render(q,candidate),lab);assert not candidate.exists(),'authority failure produced bytes';authneg.append({'mutation':n[0],'rejection':n[1],'no_pdf':True})
        am('missing_method',lambda q:q['surfaces']['S1']['specification'].pop('method'))
        am('unknown_method',lambda q:q['surfaces']['S1']['specification'].__setitem__('method','unknown'))
        am('missing_source',lambda q:q['surfaces']['S1']['specification'].__setitem__('source_id',''))
        am('unsupported_parameter',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('kind','Rmax'))
        am('nonexplicit_numeric',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('value',.63))
        am('incorrect_range',lambda q:q['surfaces']['S5']['specification']['parameter'].__setitem__('upper','0.1'))
        am('unknown_surface',lambda q:q['surfaces'].__setitem__('S2',{'state':'unknown'}))
        am('missing_surface',lambda q:q['surfaces'].pop('S2'))
        am('duplicate_local',lambda q:q['locals'].append(copy.deepcopy(q['locals'][0])))
        am('misaddressed_tip',lambda q:q['locals'][0].__setitem__('tip',[125,108]))
        am('off_surface_tip',lambda q:q['locals'][0].__setitem__('tip',[55,124]))
        am('horizontal_shaft',lambda q:q['locals'][0].__setitem__('tip',[55,88]))
        am('invalid_elbow',lambda q:q['locals'][0].__setitem__('elbow',[45,88]))
        am('tilted_shelf',lambda q:q['locals'][0].__setitem__('shelf_end',[85,89]))
        am('short_shelf',lambda q:q['locals'][0].__setitem__('shelf_end',[80,88]))
        am('missing_section_state',lambda q:q.pop('section_hatched'))
        am('broken_view_unsupported',lambda q:q.__setitem__('broken_view',True))
        am('hidden_contour_unsupported',lambda q:q['locals'][0].__setitem__('visibility','hidden'))
        am('unknown_visibility',lambda q:q['locals'][0].__setitem__('visibility','unknown'))
        am('direct_symbol_unsupported',lambda q:q['locals'][0].__setitem__('placement','direct'))
        am('parameter_overflows_shelf',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('value','99999.999'))
        am('manufacturing_claim',lambda q:q.__setitem__('manufacturing_release_allowed',True))
        am('unapproved_edition',lambda q:q.__setitem__('edition','ГОСТ Р 2.309-2026'))
        am('overlapping_corridors',lambda q:q['locals'][1].update({'shelf_start':[60,75],'shelf_end':[103,75],'elbow':[103,75]}))
        gr=read(ROOT/'fixtures/general-remaining.json')
        am('general_unregulated',lambda q:q['surfaces'].__setitem__('S2',{'state':'unregulated','reason':'explicit','source_id':'AUTH'}),gr)
        am('general_scope_missing',lambda q:q['general']['surface_ids'].remove('S2'),gr)
        am('general_scope_overlap',lambda q:q['general']['surface_ids'].append('S1'),gr)
        am('general_missing_bracket',lambda q:q['general'].__setitem__('bracket_anchor',None),gr)
        am('general_top_margin',lambda q:q['general'].__setitem__('anchor',[220,34]),gr)
        # CLI independently verifies selected valid PDF and fails closed on bad authority.
        cli=Path(__file__).with_name('roughness_leader_shelf_cli.py');out=t/'cli.pdf';rp=t/'cli.json'
        rr=subprocess.run([sys.executable,str(cli),'render','--authority',str(ROOT/'fixtures/local-hatched.json'),'--pdf',str(out),'--report',str(rp)],capture_output=True,text=True,env=os.environ)
        assert rr.returncode==0 and sha(out)==sha(p) and json.loads(rp.read_text())['status']=='synthetic_leader_shelf_verified_only',rr.stderr
        bad=copy.deepcopy(a);bad['locals'][0]['visibility']='hidden';badfile=t/'bad.json';badfile.write_text(json.dumps(bad,ensure_ascii=False));q=t/'blocked.pdf'
        rr=subprocess.run([sys.executable,str(cli),'render','--authority',str(badfile),'--pdf',str(q),'--report',str(rp)],capture_output=True,text=True,env=os.environ)
        assert rr.returncode==2 and not q.exists() and json.loads(rp.read_text())['status']=='blocked'
    out={'status':'synthetic_leader_shelf_verified_only','manufacturing_release_allowed':False,'positives':pos,'actual_pdf_negatives':neg,'same_text_multiset_rejected':same,'authority_negatives':authneg,'CLI_exact_render_and_blocked_no_file':True,'legacy_Ra_gate_changed':False,'direct_figure2_gate_changed':False}
    (ROOT/'evidence/report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'positive_cases':len(pos),'actual_pdf_negatives':len(neg),'authority_negatives':len(authneg),'same_text_multiset_rejected':same,'masks':[q for q in neg if q['mutation'].startswith('masked_')]},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
