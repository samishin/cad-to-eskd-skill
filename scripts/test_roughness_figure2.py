"""Actual PDF negative fixtures + authority fail-closed tests. No legacy gate modified."""
import copy,json,tempfile,hashlib,subprocess,sys,shutil
from pathlib import Path
import fitz
from roughness_figure2_authority import read,validated,Blocked
from roughness_figure2_render import render
from roughness_figure2_verify import verify,U
PACKAGE=Path(__file__).resolve().parents[1]
ROOT=PACKAGE/'verification/roughness-figure2' if (PACKAGE/'verification/roughness-figure2').is_dir() else PACKAGE
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tokens(p):
    with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
def reject(fn,lab):
    try:fn()
    except Blocked as e:return (lab,str(e))
    raise AssertionError('accepted defective '+lab)
def main():
    variants=('local-only','general-remaining','general-all');pos=[];neg=[];authneg=[];same=[]
    for lab in variants:
        a=read(ROOT/'fixtures'/(lab+'.json'));p=ROOT/'evidence'/(lab+'.pdf');render(a,p);r=verify(a,p)
        with tempfile.TemporaryDirectory() as td:
            q=Path(td)/'repeat.pdf';render(a,q);assert sha(q)==sha(p),'exact PDF replay'
        pos.append({'fixture':lab,'exact_pdf_replay':True,'authority_sha256':sha(ROOT/'fixtures'/(lab+'.json')),**r})
    a=read(ROOT/'fixtures/general-remaining.json');p=ROOT/'evidence/general-remaining.pdf';retained=ROOT/'evidence/negative';retained.mkdir(exist_ok=True)
    def record(q,n):
        file=retained/q.name;shutil.copy2(q,file);neg.append({'mutation':n[0],'rejection':n[1],'mutated_pdf_sha256':sha(file),'retained_file':'negative/'+file.name})
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        mutations=('parameter_swap','numeric_swap','converted_pair','method_swap','missing_bar','bar_wrong_height','missing_ring','ring_detached','ring_big','ring_at_apex','wrong_angle','wrong_h','wrong_H','thin_symbol','missing_shelf','range_inverted','range_same_line','anchor_shift','local_address_swap','wrong_local_scale','general_scale','bracket_scale','bracket_shelf','bracket_method','bracket_missing','general_wrong_location','local_extra','extra_bar','general_swap_parameter')
        for lab in mutations:
            q=t/(lab+'.pdf');render(a,q,lab);n=reject(lambda:verify(a,q),lab);record(q,n)
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_circle',(183.6,106.0,186.4,107.7)),('masked_closure',(124.2,86.15,125.8,86.85)),('masked_parameter',(131.0,82.0,143.0,86.8)),('masked_bracket',(277.8,26.8,279.7,29.3)),('masked_general_ring',(220.1,23.5,223.9,25.9))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:
                d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=None,fill=(1,1,1),overlay=True);d.save(q)
            n=reject(lambda:verify(a,q),lab);record(q,n)
            if tokens(q)==tokens(p):same.append(lab)
        # General uniform fixture must not have bracket sign.
        aa=read(ROOT/'fixtures/general-all.json');q=t/'unexpected_bracket.pdf';render(aa,q,'unexpected_bracket')
        n=reject(lambda:verify(aa,q),'unexpected_bracket');record(q,n)
        # Authority mutations fail before drawing. Do not write any unverified PDF.
        def am(lab,fn):
            q=copy.deepcopy(a);fn(q);candidate=t/(lab+'.pdf');n=reject(lambda:render(q,candidate),lab);assert not candidate.exists(),'authority failure produced bytes';authneg.append({'mutation':n[0],'rejection':n[1],'no_pdf':True})
        am('missing_method',lambda q:q['surfaces']['S1']['specification'].pop('method'))
        am('unknown_method',lambda q:q['surfaces']['S1']['specification'].__setitem__('method','unknown'))
        am('missing_source',lambda q:q['surfaces']['S1']['specification'].__setitem__('source_id',''))
        am('unsupported_parameter',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('kind','Rmax'))
        am('nonexplicit_numeric',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('value',.63))
        am('incorrect_range',lambda q:q['surfaces']['S5']['specification']['parameter'].__setitem__('upper','1'))
        am('unknown_surface',lambda q:q['surfaces'].__setitem__('S2',{'state':'unknown'}))
        am('general_unregulated',lambda q:q['surfaces'].__setitem__('S2',{'state':'unregulated','reason':'explicit','source_id':'AUTH'}))
        am('missing_surface',lambda q:q['surfaces'].pop('S2'))
        am('duplicate_local',lambda q:q['locals'].append(copy.deepcopy(q['locals'][0])))
        am('misaddressed_local',lambda q:q['locals'][0].__setitem__('anchor',[125,90]))
        am('local_contour_collision',lambda q:q['locals'][0].__setitem__('anchor',[85,105]))
        am('parameter_overflows_shelf',lambda q:q['surfaces']['S1']['specification']['parameter'].__setitem__('value','99999.999'))
        am('general_scope_missing',lambda q:q['general']['surface_ids'].remove('S2'))
        am('general_scope_overlap',lambda q:q['general']['surface_ids'].append('S1'))
        am('general_different_parameter',lambda q:q['surfaces']['S2']['specification']['parameter'].__setitem__('kind','Ra'))
        am('general_missing_bracket',lambda q:q['general'].__setitem__('bracket_anchor',None))
        am('general_all_with_locals',lambda q:q['general'].__setitem__('scope','all'))
        am('general_unapproved_edition',lambda q:q.__setitem__('edition','ГОСТ Р 2.309-2026'))
        am('manufacturing_claim',lambda q:q.__setitem__('manufacturing_release_allowed',True))
        am('missing_general',lambda q:q.__setitem__('general',None))
        # CLI independently verifies selected valid PDF and fails closed on bad authority.
        cli=Path(__file__).with_name('roughness_figure2_cli.py');out=t/'cli.pdf';rp=t/'cli.json'
        rr=subprocess.run([sys.executable,str(cli),'render','--authority',str(ROOT/'fixtures/general-remaining.json'),'--pdf',str(out),'--report',str(rp)],capture_output=True,text=True)
        assert rr.returncode==0 and sha(out)==sha(p) and json.loads(rp.read_text())['status']=='synthetic_figure2_verified_only'
        bad=copy.deepcopy(a);bad['general']['scope']='all';badfile=t/'bad.json';badfile.write_text(json.dumps(bad,ensure_ascii=False));q=t/'blocked.pdf'
        rr=subprocess.run([sys.executable,str(cli),'render','--authority',str(badfile),'--pdf',str(q),'--report',str(rp)],capture_output=True,text=True)
        assert rr.returncode==2 and not q.exists() and json.loads(rp.read_text())['status']=='blocked'
    out={'status':'synthetic_figure2_verified_only','manufacturing_release_allowed':False,'positives':pos,'actual_pdf_negatives':neg,'same_text_multiset_rejected':same,'authority_negatives':authneg,'CLI_exact_render_and_blocked_no_file':True,'legacy_Ra_gate_changed':False}
    (ROOT/'evidence/report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'positive_cases':len(pos),'actual_pdf_negatives':len(neg),'authority_negatives':len(authneg),'same_text_multiset_rejected':same,'masks':neg[-6:]},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
