"""Integration tests with real XCAF fixtures; run only after isolated CAD permission."""
from collections import Counter
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,tempfile,re
ROOT=Path(__file__).resolve().parents[1]
WS=ROOT.parent
SCRIPT=ROOT/'scripts/assembly_intake.py'
CORPUS=ROOT/'examples'
EXTERNAL=None
NESTED=ROOT/'tests/assembly_intake_fixtures/nested.step'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(p,options=(),expected=0):
    before=sha(p)
    proc=subprocess.run([sys.executable,str(SCRIPT),str(p),*options],capture_output=True,text=True,timeout=80)
    assert proc.returncode==expected,(proc.returncode,proc.stdout[-1000:],proc.stderr[-1000:])
    d=json.loads(proc.stdout)
    assert d['release_allowed'] is False and d['route']=='manual' and d['specification_authority']=='unknown_not_provided'
    assert sha(p)==before==d['source_sha256_before']==d['source_sha256_after']
    return d

def counts(d,nodes,edges,leaf,defs):
    assert (d['expanded_node_count'],d['local_usage_count'],d['expanded_leaf_occurrence_count'],d['unique_leaf_definition_count'])==(nodes,edges,leaf,defs)
    assert len({tuple(n['address_xcaf']) for n in d['occurrences']})==nodes
    assert d['root_solid_count']==d['expanded_leaf_solid_count']==leaf
    assert d['material_status']=='unknown_not_extracted' and all(v['material'] is None for v in d['occurrences'])
    assert d['status']=='observed_inventory'

def leaf_paths(d):
    by={tuple(n['address_xcaf']):n for n in d['occurrences']}
    return {tuple(by[tuple(n['address_xcaf'][:i])]['occurrence_name_observed'] for i in range(1,len(n['address_xcaf'])+1)):
                  n['world_matrix_mm'] for n in d['occurrences'] if n['kind']=='leaf'}

def main():
    global CORPUS,EXTERNAL,NESTED
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--examples',type=Path,default=CORPUS);ap.add_argument('--external',type=Path,default=EXTERNAL);ap.add_argument('--nested',type=Path,default=NESTED);ap.add_argument('--evidence-out',type=Path,default=ROOT/'verification/assembly-intake-current.json');args=ap.parse_args()
    CORPUS=args.examples;EXTERNAL=args.external;NESTED=args.nested
    out={}
    for key,nodes,edges,leaf,defs,repeat in [('0097',7,6,6,5,2),('0089',6,5,5,4,2)]:
        p=CORPUS/f'hlr-{key}'/f'SPURV-{key}.step';d=run(p);counts(d,nodes,edges,leaf,defs)
        assert sorted(v['expanded_leaf_occurrence_count'] for v in d['definitions'] if v['kind']=='leaf')==[1]*(defs-1)+[repeat]
        out[key]=d
    # Public external input not included in distributable tests/patch.
    if EXTERNAL is not None:
        assert EXTERNAL.exists() and hashlib.sha1(f'blob {EXTERNAL.stat().st_size}\0'.encode()+EXTERNAL.read_bytes()).hexdigest()=='e6e84080df0e518d68d983a28921e0e453a53f4d'
        d=run(EXTERNAL);counts(d,28,13,18,5);out['as1']=d
        assert sorted(v['expanded_leaf_occurrence_count'] for v in d['definitions'] if v['kind']=='leaf')==[1,1,2,6,8]
    nominal=run(NESTED);counts(nominal,11,6,6,2);out['nested']=nominal
    # Preserve geometry and occurrences; only swap explicit names at usage records.
    # This is intentional and must not silently collapse name/address differences.
    src=NESTED.read_text();assert "'Left',''" in src and "'Right',''" in src
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        def save(name,text):
            p=t/(name+'.step');p.write_text(text);return p
        swap=save('swap',src.replace("'Left',''","'TEMPLEFT',''",1).replace("'Right',''","'Left',''",1).replace("'TEMPLEFT',''","'Right',''",1))
        s=run(swap);counts(s,11,6,6,2);out['swap']=s
        assert s['source_sha256_before']!=nominal['source_sha256_before']
        # If XCAF preserved names, name+world pairs change; otherwise explicit unknown must be reported.
        if nominal['source_name_status'].startswith('matching') and s['source_name_status'].startswith('matching'):
            assert leaf_paths(nominal)!=leaf_paths(s)
        else:assert nominal['source_name_status'].startswith('unknown') or s['source_name_status'].startswith('unknown')
        # True pose exchange: same shape/multiset, same occurrence names and definitions,
        # but local transforms of Left and Right swap. No geometry-only volume test can catch it.
        pat1="#52 = ITEM_DEFINED_TRANSFORMATION('','',#11,#15);"
        pat2="#331 = ITEM_DEFINED_TRANSFORMATION('','',#11,#19);"
        assert pat1 in src and pat2 in src
        swap_pose=save('swap_pose',src.replace(pat1,pat1.replace('#15','#19')).replace(pat2,pat2.replace('#19','#15')))
        pose=run(swap_pose);counts(pose,11,6,6,2);out['swap_pose']=pose
        assert pose['roots'][0]['root_shape_volume_mm3_observed']==nominal['roots'][0]['root_shape_volume_mm3_observed']
        def root_positions(d):
            return {n['occurrence_name_observed']:tuple(r[3] for r in n['world_matrix_mm'][:3]) for n in d['occurrences'] if len(n['address_xcaf'])==2}
        pos=root_positions(nominal);assert pos=={'Left':(10,20,0),'Right':(100,30,0)}
        assert root_positions(pose)=={'Left':pos['Right'],'Right':pos['Left']}
        def native_pose(d):return {tuple(n['address_xcaf']):n['world_matrix_mm'] for n in d['occurrences']}
        assert native_pose(pose)!=native_pose(nominal)
        def leaves_matrices(d):return Counter(tuple(x for row in n['world_matrix_mm'] for x in row) for n in d['occurrences'] if n['kind']=='leaf')
        assert leaves_matrices(pose)==leaves_matrices(nominal)
        # Raw named duplication is observable as ambiguous even if underlying shape stays valid.
        dup=run(save('duplicate',src.replace("'Right',''","'Left',''",1)));out['duplicate']=dup
        assert any(v['name_status'].startswith('unknown') for v in dup['occurrences']) or dup['source_name_status'].startswith('unknown')
        blank=run(save('missing_name',src.replace("'Right',''","'',''",1)));out['missing_name']=blank
        assert blank['source_name_status']=='unknown_source_name_binding'
        flat=run(CORPUS/'hlr-0091/SPURV-0091.step',expected=3);assert flat['hierarchy_status']=='unknown' and 'no_xcaf_assembly_tree' in flat['warnings'];out['flat_real_part']=flat
        timeout=run(NESTED,('--timeout','0.05'),expected=3);assert timeout['reason_code']=='cad_timeout';out['timeout']=timeout
        bad=run(save('damage','ISO-10303-21;\n'),expected=3);assert bad['reason_code']=='invalid_input';out['damaged']=bad
        ext=src.replace('ENDSEC;\nEND-ISO-10303-21;',"#999999 = DOCUMENT_FILE('fake','','',$);\nENDSEC;\nEND-ISO-10303-21;")
        assert ext!=src;bad=run(save('external',ext),expected=3);assert bad['reason_code']=='external_references';out['external']=bad
        bad=run(NESTED,('--cad-python','/not/a/python'),expected=3);assert bad['reason_code']=='cad_unavailable';out['no_cad']=bad
    args.evidence_out.parent.mkdir(parents=True,exist_ok=True)
    args.evidence_out.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('PASS',len(out),'actual STEP diagnostic cases')
if __name__=='__main__':main()
