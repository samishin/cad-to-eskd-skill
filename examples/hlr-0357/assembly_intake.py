#!/usr/bin/env python3
"""Read-only bounded XCAF inventory. Never produces a BOM or accepted drawing."""
import argparse
from collections import Counter, defaultdict
import hashlib, json, os, re, signal, stat, subprocess, sys, tempfile
from pathlib import Path

LIMIT=128*1024*1024
MAX_NODES=3000
MAX_DEPTH=40
SCRIPT=Path(__file__).resolve()
class Unknown(ValueError):
    def __init__(self,code,detail):self.code=code;super().__init__(detail)
def digest(path,copy=None):
    h=hashlib.sha256();n=0
    with path.open('rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise Unknown('invalid_input','regular file required')
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block);n+=len(block)
            if n>LIMIT:raise Unknown('size_limit','128 MiB source limit')
            if copy is not None:copy.write(block)
    if not n:raise Unknown('invalid_input','empty file')
    return h.hexdigest()

def source_observation(text):
    # Read only markers, not geometry; no implicit external links are opened.
    string_comment=re.compile(r"'(?:[^']|'')*'|/\*[\s\S]*?\*/")
    clean=string_comment.sub(' ',text)
    if not clean.lstrip().startswith('ISO-10303-21;'):raise Unknown('invalid_input','STEP Part 21 signature absent')
    if not re.search(r'END-ISO-10303-21;\s*$',clean):raise Unknown('invalid_input','STEP Part 21 end signature absent')
    markers=sorted({m.upper() for m in re.findall(r'\b(DOCUMENT_FILE|APPLIED_EXTERNAL_IDENTIFICATION_ASSIGNMENT|EXTERNAL_SOURCE|EXTERNALLY_DEFINED_ITEM|EXTERNAL_REPRESENTATION_ITEM)\s*\(',clean,re.I)})
    rows=re.findall(r'#\d+\s*=\s*NEXT_ASSEMBLY_USAGE_OCCURRENCE\s*\(',clean,re.I)
    # Named usage raw literals: no decoding of Part21 escape sequences in v1.
    pat=re.compile(r"#\d+\s*=\s*NEXT_ASSEMBLY_USAGE_OCCURRENCE\s*\(\s*'(?:[^']|'')*'\s*,\s*('(?:[^']|'')*')",re.I)
    # Accept only starts known to be outside string/comment tokens; this also
    # avoids fake occurrence declarations in a comment or a quoted description.
    clean_positions={m.start() for m in re.finditer(r'#\d+\s*=\s*NEXT_ASSEMBLY_USAGE_OCCURRENCE\s*\(',string_comment.sub(lambda m:' '*len(m.group()),text),re.I)}
    labels=[m[1][1:-1].replace("''", "'") for m in pat.finditer(text) if m.start() in clean_positions]
    schema=re.search(r'FILE_SCHEMA\s*\(\((.*?)\)\)',text,re.I|re.S)
    return {'schema_marker':schema.group(1) if schema else None,'local_usage_entity_count':len(rows),
            'usage_labels_observed':sum(bool(x.strip()) for x in labels),'usage_label_parse_complete':len(labels)==len(rows),
            'usage_raw_names':labels if len(rows)<=MAX_NODES else [],'external_reference_markers':markers}

def read_inventory(step):
    src=source_observation(step.read_text(encoding='latin-1'))
    # Conservative guard: don't hand any file with external-link markers to translator.
    if src['external_reference_markers']:
        raise Unknown('external_references','external-reference marker(s): '+','.join(src['external_reference_markers']))
    if src['local_usage_entity_count']>MAX_NODES:raise Unknown('node_limit','too many source assembly relation entities')
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
    from OCP.TDF import TDF_Label, TDF_LabelSequence, TDF_Tool
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    reader=STEPCAFControl_Reader();reader.SetNameMode(True)
    if reader.ReadFile(str(step))!=IFSelect_RetDone or not reader.Transfer(doc):
        raise Unknown('cad_import_error','XCAF ReadFile or Transfer failed')
    def entry(label):
        a=TCollection_AsciiString();TDF_Tool.Entry_s(label,a);return a.ToCString()
    def name(label):
        a=TDataStd_Name()
        if label.FindAttribute(TDataStd_Name.GetID_s(),a):
            s=a.Get().ToExtString()
            if isinstance(s,str) and s.strip():return s
        return None
    def pose(loc):
        t=loc.Transformation();return [[round(t.Value(i,j),10) for j in range(1,5)] for i in range(1,4)]+[[0,0,0,1]]
    def labels_in(seq):return [seq.Value(i) for i in range(1,seq.Length()+1)]
    def solids(shape):
        if shape.IsNull():return None
        it=TopExp_Explorer(shape,TopAbs_SOLID);n=0
        while it.More():
            n+=1;it.Next()
            if n>MAX_NODES:raise Unknown('node_limit','too many geometric solid occurrences')
        return n
    def get_children(label):
        seq=TDF_LabelSequence();tool.GetComponents_s(label,seq);return labels_in(seq)
    roots_seq=TDF_LabelSequence();tool.GetFreeShapes(roots_seq);roots=labels_in(roots_seq)
    if not roots:raise Unknown('hierarchy_unknown','XCAF free-shape labels absent')
    nodes=[];seen_addresses=set();defs={};edges={};warnings=[];global_leaves=Counter();occ_count=Counter();roots_evidence=[]
    for r in roots:
        shape=tool.GetShape_s(r);props=GProp_GProps()
        if not shape.IsNull():BRepGProp.VolumeProperties_s(shape,props)
        roots_evidence.append({'label':entry(r),'root_shape_solids':solids(shape),'root_shape_volume_mm3_observed':round(props.Mass(),8) if not shape.IsNull() else None})
    def walk(label,path,parent_world,ancestors,depth):
        if depth>MAX_DEPTH or len(nodes)>=MAX_NODES:raise Unknown('node_limit','tree depth or occurrence limit')
        e=entry(label);d=TDF_Label()
        if tool.IsReference_s(label):
            if not tool.GetReferredShape_s(label,d):raise Unknown('hierarchy_unknown','unresolved XCAF reference '+e)
            local=tool.GetLocation_s(label)
        else:
            d=label;local=tool.GetLocation_s(label)
        di=entry(d)
        if di in ancestors:raise Unknown('hierarchy_unknown','cycle in XCAF definitions at '+di)
        world=parent_world.Multiplied(local)
        address=path+[e]
        if tuple(address) in seen_addresses:raise Unknown('hierarchy_unknown','duplicated XCAF path')
        seen_addresses.add(tuple(address))
        assembly=tool.IsAssembly_s(d)
        kind='assembly' if assembly else 'leaf'
        ch=get_children(d) if assembly else []
        if assembly and not ch:raise Unknown('hierarchy_unknown','empty assembly definition '+di)
        source_name=name(label);definition_name=name(d)
        data={'address_xcaf':address,'parent_address_xcaf':path or None,'occurrence_label':e,'definition_label':di,
              'kind':kind,'occurrence_name_observed':source_name,'definition_name_observed':definition_name,
              'name_status':'observed_xcaf_not_verified_source' if source_name else 'unknown',
              'local_matrix_mm':pose(local),'world_matrix_mm':pose(world),'material':None,'material_status':'unknown_not_extracted'}
        nodes.append(data);occ_count[di]+=1
        if di not in defs:
            definition_shape=tool.GetShape_s(d)
            direct=[entry(c) for c in ch]
            defs[di]={'definition_label':di,'kind':kind,'observed_name':definition_name,
                      'shape_solids':solids(definition_shape),'direct_component_labels':direct,
                      'material':None,'material_status':'unknown_not_extracted'}
            if not assembly and not definition_shape.IsNull():
                defs[di]['shape_valid']=bool(BRepCheck_Analyzer(definition_shape).IsValid())
            if assembly:
                for c in ch:
                    dest=TDF_Label()
                    if not tool.GetReferredShape_s(c,dest):raise Unknown('hierarchy_unknown','component without definition')
                    edges[entry(c)]=(di,entry(dest))
        if not assembly:global_leaves[di]+=1
        for c in ch:walk(c,address,world,ancestors|{di},depth+1)
    for r in roots:walk(r,[],TopLoc_Location(),set(),0)
    sibling_names=Counter((tuple(n['parent_address_xcaf'] or []),n['occurrence_name_observed']) for n in nodes if n['occurrence_name_observed'])
    for n in nodes:
        name_=n['occurrence_name_observed']
        if name_ and sibling_names[(tuple(n['parent_address_xcaf'] or []),name_)]>1:n['name_status']='unknown_ambiguous_sibling_display_name'
        if name_ and (name_.startswith('=>') or re.fullmatch(r'(?:ASSEMBLY|SOLID|COMPOUND|SHAPE|REFERENCE|PART)(?:[_ ]?\d+)?',name_,re.I)):
            n['name_status']='unknown_generic_xcaf_display_name'
    # Counts are native definition IDs, never geometric or textual merging.
    for d,info in defs.items():
        info['expanded_occurrence_count_including_root']=occ_count[d]
        info['expanded_leaf_occurrence_count']=global_leaves[d]
        info['direct_child_definition_counts']=dict(sorted(Counter(target for p,target in edges.values() if p==d).items()))
    expected_solids=sum((defs[d]['shape_solids'] or 0)*count for d,count in global_leaves.items())
    root_solids=sum(r['root_shape_solids'] or 0 for r in roots_evidence)
    if expected_solids!=root_solids:warnings.append('leaf_vs_root_solid_count_mismatch')
    if any(v['shape_solids']!=1 or not v.get('shape_valid') for v in defs.values() if v['kind']=='leaf'):
        warnings.append('leaf_not_single_valid_solid')
    if len(roots)!=1:warnings.append('multiple_free_roots')
    if not edges:warnings.append('no_xcaf_assembly_tree')
    if src['local_usage_entity_count']!=len(edges):warnings.append('source_usage_count_vs_xcaf_edge_count_mismatch')
    # Compare one observation per definition-local usage, not expanded repeats.
    imported_names={n['occurrence_label']:n['occurrence_name_observed'] or '' for n in nodes if n['parent_address_xcaf']}
    raw=src.pop('usage_raw_names')
    comparable=src['usage_label_parse_complete'] and len(raw)==src['local_usage_entity_count'] and all('\\' not in x for x in raw)
    if not comparable or not raw or any(not x.strip() for x in raw):
        name_compare='unknown_source_name_binding';warnings.append('source_occurrence_names_unknown_or_unsupported')
    elif Counter(raw)!=Counter(imported_names.values()):
        name_compare='unknown_source_vs_xcaf_name_multiset_mismatch';warnings.append('source_occurrence_names_changed_or_lost')
    else:name_compare='matching_name_multiset_only_not_address_verified'
    if any(n['name_status'].startswith('unknown') for n in nodes):warnings.append('some_xcaf_names_unconfirmed')
    structural=not any(w in warnings for w in ('leaf_vs_root_solid_count_mismatch','leaf_not_single_valid_solid','multiple_free_roots','no_xcaf_assembly_tree','source_usage_count_vs_xcaf_edge_count_mismatch'))
    return {'schema_version':1,'status':'observed_inventory' if structural else 'unknown','route':'manual','release_allowed':False,'specification_authority':'unknown_not_provided',
            'source_observation':src,'hierarchy_status':'xcaf_tree_observed_not_source_equivalence' if structural else 'unknown',
            'source_name_status':name_compare,'material_status':'unknown_not_extracted','warnings':warnings,
            'root_count':len(roots),'roots':roots_evidence,'local_usage_count':len(edges),'expanded_node_count':len(nodes),
            'expanded_leaf_occurrence_count':sum(global_leaves.values()),'unique_leaf_definition_count':len(global_leaves),
            'unique_assembly_definition_count':sum(v['kind']=='assembly' for v in defs.values()),
            'expanded_leaf_solid_count':expected_solids,'root_solid_count':root_solids,
            'definitions':list(defs.values()),'occurrences':nodes,
            'identity_scope':'XCAF document-local definition label; never part-number authority or cross-file identity'}

def main(argv=None):
    p=argparse.ArgumentParser(prog='inventory-assembly',description=__doc__)
    p.add_argument('step',type=Path);p.add_argument('--cad-python',type=Path,default=Path(sys.executable));p.add_argument('--timeout',type=float,default=25)
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);p.add_argument('--expected',help=argparse.SUPPRESS);p.add_argument('--report',type=Path,help=argparse.SUPPRESS)
    a=p.parse_args(argv)
    if not .05<=a.timeout<=60:p.error('timeout must be in 0.05..60 s')
    def fail(code,detail):return {'schema_version':1,'status':'unknown','route':'manual','release_allowed':False,'reason_code':code,'detail':str(detail)[:800], 'occurrences':[], 'definitions':[], 'specification_authority':'unknown_not_provided'}
    if a.worker:
        try:
            if digest(a.step)!=a.expected:raise Unknown('snapshot_changed','SHA mismatch before import')
            r=read_inventory(a.step)
            if digest(a.step)!=a.expected:raise Unknown('snapshot_changed','SHA mismatch after import')
            r['snapshot_sha256']=a.expected
        except Unknown as exc:r=fail(exc.code,exc)
        except ImportError as exc:r=fail('cad_unavailable',exc)
        except Exception as exc:r=fail('cad_execution_error',type(exc).__name__+': '+str(exc))
        a.report.write_text(json.dumps(r,ensure_ascii=False,allow_nan=False),encoding='utf-8');return 0
    before=None;after=None
    try:
        src=a.step.resolve(strict=True)
        if not src.is_file():raise Unknown('invalid_input','regular file required')
        with tempfile.TemporaryDirectory(prefix='spurv-inventory-') as td:
            t=Path(td);snap=t/'snapshot.step';report=t/'report.json'
            with snap.open('xb') as f:before=digest(src,f)
            snap.chmod(0o400)
            env=dict(os.environ,HOME=td,XDG_CONFIG_HOME=td,XDG_CACHE_HOME=td,XDG_DATA_HOME=td)
            cmd=[str(a.cad_python),str(SCRIPT),str(snap),'--worker','--expected',before,'--report',str(report)]
            try:
                with (t/'worker.log').open('wb') as log:
                    proc=subprocess.Popen(cmd,cwd=td,env=env,stdout=log,stderr=log,start_new_session=True)
                    try:proc.wait(timeout=a.timeout)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);proc.wait();raise Unknown('cad_timeout','XCAF reader timed out')
                if proc.returncode or not report.is_file():raise Unknown('cad_execution_error',f'worker exit {proc.returncode}')
                r=json.loads(report.read_text(encoding='utf-8'))
                if r.get('status')=='observed_inventory' and r.get('snapshot_sha256')!=before:raise Unknown('snapshot_changed','unbound positive report')
            except FileNotFoundError as e:raise Unknown('cad_unavailable',e)
            if digest(snap)!=before:raise Unknown('snapshot_changed','snapshot SHA changed')
    except Unknown as exc:r=fail(exc.code,exc)
    except Exception as exc:r=fail('input_or_execution_error',type(exc).__name__+': '+str(exc))
    if before:
        try:after=digest(src)
        except Exception:after=None
        if after!=before:r=fail('source_changed','source changed during inventory; observations discarded')
    r['source_sha256_before']=before;r['source_sha256_after']=after
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
    return 0 if r['status']=='observed_inventory' else 3
if __name__=='__main__':raise SystemExit(main())
