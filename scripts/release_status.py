#!/usr/bin/env python3
"""Read-only local evidence reconciliation. NEVER authorizes manufacturing release.
Optional fresh verification capture binds report to exact registry/input/code snapshot.
JSON output for an application; symbols UNKNOWN and BLOCKED are intentional.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from datetime import datetime,timezone
import argparse,json,math,re,sys,ast,subprocess,tempfile,os

MODES={'training'}; TARGET=500
DRAFT_GENERATORS=('flange','pocket','shaft','bushing','slotted_plate','eccentric_bush','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle')
KNOWN_PROFILES=set('internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain lab_cover_fixture_ring_insert_three_fasteners_key_assembly civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces two_oblique_blind_channels_separate_curved_chamber_housing eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge face_cam_axially_varied_true_surface_different_heights civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp blind_measuring_cup_flange_flat_partial_90_degree_internal_groove offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange orthogonal_opposed_partial_bends_corner_relief_sensor_bracket left_torsion_spring_unequal_tangent_legs stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports sample_support_fixture_assembly_two_distinct_posts_four_pins stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail symmetric_gauge_support_half_view_section_bottom_local dual_oblique_rounded_slots_nested_step_civilian_inspection_plate crossed_unequal_depth_open_stopped_grooves_inspection_block adjustable_measurement_stop_assembly adjustable_screw_support_assembly adjustable_support_assembly alternating_rounded_slots_civilian_collet analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange annular_flange_nut_unequal_same_end_slots_opposing_face_torus asymmetric_bearing_cup asymmetric_bore_fork_support asymmetric_bushed_pulley_shaft_assembly asymmetric_channel_bracket asymmetric_clamp_angle_fixture_assembly asymmetric_double_groove_pulley asymmetric_dual_flat_inspection_support asymmetric_dual_track_toroidal_guide_roller asymmetric_educational_straight_rack asymmetric_flanged_formed_instrument_cup asymmetric_four_boss_bearing_cover asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove asymmetric_heptagon_flange_adapter_independent_crosschannels asymmetric_hex_shaft_oblique_cross_bore_open_slot asymmetric_hollow_inspection_spindle asymmetric_insert_holder_conditional_screw asymmetric_milled_reducer_cover asymmetric_oblique_pocket_clamping_shoe asymmetric_oblique_ribbed_radial_cover asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore asymmetric_open_ring_two_ears asymmetric_orthogonal_ears_mounting_flange asymmetric_single_bend_tapered_fixture_plate asymmetric_stepped_semicircular_cover_opposite_blind_bores asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall asymmetric_t_head_fixture_bolt asymmetric_t_slot asymmetric_t_slot_nut asymmetric_wedge_two_normal_bores back_counterbore balanced_rotor bearing_cup bend_window bent_section blind_depth_plate blind_threaded_fixture_pin_two_grooves cantilever_bearing_roller_assembly cast_dual_rib_bearing_housing cast_offset_pocket_rib_housing castellated_hex_nut circular_positioning_base_assembly clipped_flange_nested_spherical_seat_three_true_countersinks coating_address communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover conical_adapter_two_radial_slots conical_sleeve cross_channel cz_beam double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support double_eccentric double_keyway_shaft double_supported_bushed_roller_assembly dovetail_guide dual_crankshaft_distinct_cheeks dual_nominal_bushing_jig_plate_assembly dual_open_cylindrical_segment_prismatic_key_oblique_pocket dual_radial_lubrication_adapter dual_spherical_cap_inspection_plate eccentric_bush eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore eccentric_counterbore_instrument_flange eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore eccentric_rotated_elliptical_closed_variable_width_cam_groove eccentric_tangent_cam equal_bore_dual_fit exact_parabolic_saddle_two_unequal_lands_four_blind_bores external_adapter external_insert external_upright fixture_adjustment_pin_screw fixture_flat_flange fixture_pin_cross_hole fixture_square_end_spindle flange flange_adjustment_nut flats_slotted_bushing grouped_plate half_annular_insert_local_sector_recess_opposite_blind_holes helical_involute_gear helical_lubrication_sleeve honed_sleeve inclined_blind_pocket_instrument_housing inclined_bores inclined_link_dual_nominal_vertical_rollers_assembly inclined_metrology_seat inclined_stopped_asymmetric_undercut_prismatic_guide inclined_through_bore_bushing_independent_flange_annular_groove inclined_window independent_dual_v_prism_integral_guide_assembly indexed_flats interleaved_tubular_knuckle_hinge_assembly internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot internal_straight_spline_sleeve intersecting_blind_cylindrical_pockets_open_saddle_housing involute_sector_asymmetric_mount involute_spur_gear island_pocket keyed_dual_bush_sleeve_coupling_assembly keyed_ring labyrinth_groove_sleeve leaf_spring long_threaded_stud matched_guide mmc_shoe native_manifold native_shaft nested_stepped_sliding_carriage_assembly noncollinear_three_center_packaging_cam noninvolute_analytic_circular_crest_straight_flank_sector nonparallel_integral_bent_bracket oblong_flange_eccentric_round_boss_local_sector_groove open_annular_sector_opposed_toroidal_flanged_lips open_parabolic_track_independent_station_control_civilian_disk opposed_bores opposed_dual_cone_shaft_open_round_end_keyway_relief opposed_unequal_end_slot_fixture_nut opposed_unequal_level_side_pockets_open_ramp_fixture_body opposite_cones orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing orthogonal_pocket_housing partial_datum pocket polar_flange polygon_socket_stepped_inspection_spindle radial_ports_bushing ramp_pocket rectangular_open_constant_gauge_rounded_tray_notch removable_hinge_clamp_arm_mixed_ears_assembly reuleaux_three_arc_asymmetric_bore_rotary_plate reworked_assembly rotary_plate_two_true_arc_slots round_rounded_rectangle_loft_guard rounded_window_hemisphere_pin runout_shaft seal_journal section_rib selective_support semicircular_shroud_integral_flanges semitubular_stepped_rivet serial_open_return_hem_cover shaft_triangular_intermediate_stage_blind_axial_counterbore_groove shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad shouldered_fixture_bolt six_tangent_arc_trilobed_inspection_shaft skew_stepped_rounded_channel_guide slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores slot_datum_plate slotted_adjustment_nut slotted_plate socket_shoulder_screw spherical_alignment_washer spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread split_instrument_holder split_tab_washer square_instrument_flange_closed_rounded_rectangular_groove stepped_annular_sector_whole_inclined_face stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs stepped_l_window_plate stepped_pin_rotated_square_through_hole_open_end_rounded_slot stepped_section stopped_groove_stepped_guide_housing straight_spline tangent_arc_adjustment_cam three_bend_stepped_sheet_cover two_gear_shaft two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw unequal_angle_bent_cable_cover unequal_radius_z_offset_web_slot_open_notch unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing upright_full_cut v_block_relief variable_pitch_cylindrical_compression_spring welded_fixture_bracket z_bracket'.split())
from recovered_profile_routes import PROFILES as RECOVERED_PROFILES
KNOWN_PROFILES.update(RECOVERED_PROFILES)
from new_wave_routes import PROFILES as NEW_WAVE_PROFILES
KNOWN_PROFILES.update(NEW_WAVE_PROFILES)
from third_wave_routes import PROFILES as THIRD_WAVE_PROFILES
KNOWN_PROFILES.update(THIRD_WAVE_PROFILES)
from fourth_wave_routes import PROFILES as FOURTH_WAVE_PROFILES
KNOWN_PROFILES.update(FOURTH_WAVE_PROFILES)
from fifth_wave_routes import ACTIVE_PROFILES as FIFTH_WAVE_PROFILES
KNOWN_PROFILES.update(FIFTH_WAVE_PROFILES)
from sixth_wave_routes import PROFILES as SIXTH_WAVE_PROFILES
KNOWN_PROFILES.update(SIXTH_WAVE_PROFILES)
from seventh_wave_routes import PROFILES as SEVENTH_WAVE_PROFILES
KNOWN_PROFILES.update(SEVENTH_WAVE_PROFILES)
from eighth_wave_routes import PROFILES as EIGHTH_WAVE_PROFILES
KNOWN_PROFILES.update(EIGHTH_WAVE_PROFILES)
FIXED_WAVE_PROFILES={**NEW_WAVE_PROFILES,**THIRD_WAVE_PROFILES,**FOURTH_WAVE_PROFILES,**FIFTH_WAVE_PROFILES,**SIXTH_WAVE_PROFILES,**SEVENTH_WAVE_PROFILES,**EIGHTH_WAVE_PROFILES}
COUNT_KEYS={'objects','ocr_spans','ocr_eligible','ocr_overlapping','structured_ocr_groups','arrows','yolo_rows'}
EXTRA_COUNTS={'raw_arrow_emissions','coincident_arrow_overprints'}
ROW_KEYS={'id','profile','step','pdf','requirements','cad_sha256','pdf_sha256','requirements_sha256','status'}
H=re.compile(r'^[0-9a-f]{64}$');ID=re.compile(r'^СПУРВ\.\d{4}$')
class Invalid(ValueError):pass

def require(c,msg):
    if not c:raise Invalid(msg)
def read(path):
    def pairs(xs):
        d={}
        for k,v in xs:require(k not in d,'duplicate JSON key '+k);d[k]=v
        return d
    try:return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(Invalid('invalid number '+v)))
    except (OSError,json.JSONDecodeError) as e:raise Invalid(f'cannot read complete JSON {path}: {e}') from e
def digest(path):
    with Path(path).open('rb') as f:
        h=sha256()
        for buf in iter(lambda:f.read(1024*1024),b''):h.update(buf)
        return h.hexdigest()
def canon(x):return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check_hash(h,label):require(isinstance(h,str) and H.fullmatch(h),f'{label}: malformed sha256')
def integer(i,label):require(type(i)is int and i>=0,f'{label}: non-negative integer required');return i

def inside(base,raw,*,file=True):
    require(isinstance(raw,str) and raw and '\\' not in raw and not re.search(r'[\x00-\x1f]',raw),'invalid relative path')
    q=Path(raw);require(not q.is_absolute() and '..' not in q.parts and not re.match(r'^[A-Za-z]:',raw),f'outside/unsupported relative path {raw}')
    p=(base/q).resolve();require(p.is_relative_to(base.resolve()),f'path escaped root: {raw}')
    require(p.is_file() if file else p.is_dir(),f'missing path: {raw}')
    return p

def file_record(root,row,key,hashkey):
    p=inside(root,row[key]);require(p.is_relative_to((root/'examples').resolve()),f'{row["id"]}: path outside examples')
    check_hash(row[hashkey],row['id']+' '+hashkey);require(digest(p)==row[hashkey],f'{row["id"]}: current {key} sha256 mismatch')
    return p

def registry_snapshot(root,registry):
    m=read(registry);require(isinstance(m,dict) and set(m)=={'schema','target','sheets'} and type(m['schema'])is int and m['schema']==1 and type(m['target'])is int and m['target']==TARGET,'unsupported registry schema/target')
    require(isinstance(m['sheets'],list) and 0<len(m['sheets'])<=TARGET,'registry empty or exceeds target')
    rows={};files={};step_seen=set();pdf_seen=set();details={};all_paths=set()
    for r in m['sheets']:
        require(isinstance(r,dict) and set(r)==ROW_KEYS,'unknown or missing registry fields')
        sid=r['id'];require(isinstance(sid,str) and ID.fullmatch(sid) and sid not in rows,'duplicate/invalid registry ID')
        require(r['profile'] in KNOWN_PROFILES and r['status']=='training',f'{sid}: unsupported profile/status')
        step=file_record(root,r,'step','cad_sha256');pdf=file_record(root,r,'pdf','pdf_sha256');req=file_record(root,r,'requirements','requirements_sha256')
        require(pdf.suffix.lower()=='.pdf' and req.suffix.lower()=='.json' and (step.suffix.lower() in ('.step','.stp') or r['profile']=='two_gear_shaft' and step.name.endswith('.step.gz')),f'{sid}: unsupported file type')
        require(r['cad_sha256'] not in step_seen and r['pdf_sha256'] not in pdf_seen and step not in all_paths and pdf not in all_paths,'duplicate corpus STEP/PDF')
        all_paths.update((step,pdf));step_seen.add(r['cad_sha256']);pdf_seen.add(r['pdf_sha256'])
        rq=read(req);require(isinstance(rq,dict) and rq.get('step_sha256',rq.get('sha256'))==r['cad_sha256'],f'{sid}: requirements refers to another STEP')
        if 'designation'in rq:require(rq['designation']==sid,f'{sid}: requirements designation mismatch')
        require(rq.get('manufacturing_release_allowed',False)is False,f'{sid}: invalid release claim')
        sources={r['requirements']};profile_req_sha=r['requirements_sha256'];profile_req=rq
        for k,h in [('step','cad_sha256'),('pdf','pdf_sha256'),('requirements','requirements_sha256')]:files[r[k]]=r[h]
        if 'profile_requirements_sha256' in rq:
            h=rq['profile_requirements_sha256'];check_hash(h,sid+' profile requirements')
            c=(pdf.parent/'requirements.json');rel=c.relative_to(root).as_posix();c=inside(root,rel);require(c!=req and digest(c)==h,f'{sid}: companion profile requirements hash mismatch')
            rr=read(c);require(isinstance(rr,dict) and rr.get('designation')==sid and rr.get('manufacturing_release_allowed')is False,f'{sid}: companion requirements identity or release claim')
            files[rel]=h;sources.add(rel);profile_req_sha=h;profile_req=rr
        # Exact linked assets for compound training profiles. Never accept a path
        # nominated by an untrusted passport or silently ignore a missing spec.
        linked_profiles={
            'bend_window':{'prism.step','cut-only.dxf','layout-diagnostic.dxf'},
            'sample_support_fixture_assembly_two_distinct_posts_four_pins':{'specification.pdf','specification.csv','occurrences.csv'},
            'lab_cover_fixture_ring_insert_three_fasteners_key_assembly':{'specification.pdf','specification.csv','occurrences.csv'},
            'civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain':{'specification.pdf','specification.csv','occurrences.csv'},
            'adjustable_support_assembly':{'specification.pdf','specification.csv'},
            'cantilever_bearing_roller_assembly':{'specification.pdf','specification.csv'},
            'adjustable_screw_support_assembly':{'specification.pdf','specification.csv'},
            'adjustable_measurement_stop_assembly':{'specification.pdf','specification.csv'},
            'double_supported_bushed_roller_assembly':{'specification.pdf','specification.csv'},
            'asymmetric_clamp_angle_fixture_assembly':{'specification.pdf','specification.csv'},
            'asymmetric_bushed_pulley_shaft_assembly':{'specification.pdf','specification.csv'},
            'circular_positioning_base_assembly':{'specification.pdf','specification.csv'},
            'independent_dual_v_prism_integral_guide_assembly':{'specification.pdf','specification.csv'},
            'inclined_link_dual_nominal_vertical_rollers_assembly':{'specification.pdf','specification.csv'},
            'removable_hinge_clamp_arm_mixed_ears_assembly':{'specification.pdf','specification.csv','xcaf-inventory.json'},
            'dual_nominal_bushing_jig_plate_assembly':{'specification.pdf','specification.csv','xcaf-inventory.json'},
            'asymmetric_insert_holder_conditional_screw':{'specification.pdf','specification.csv','xcaf-inventory.json'},
            'interleaved_tubular_knuckle_hinge_assembly':{'specification.pdf','specification.csv'},
            'welded_fixture_bracket':{'specification.pdf','specification.csv'},
            'keyed_dual_bush_sleeve_coupling_assembly':{'specification.pdf','specification.csv'},
            'nested_stepped_sliding_carriage_assembly':{'specification.pdf','specification.csv','subassembly-specification.pdf','subassembly-specification.csv'},
        }
        if 'profile_requirements_sha256' in rq:
            if 'profile' in rq:require(rq['profile']==r['profile'],f'{sid}: passport profile mismatch')
            if 'revision' in rq:require(rq['revision']==profile_req.get('revision'),f'{sid}: passport revision mismatch')
            if 'pdf_sha256' in rq:require(rq['pdf_sha256']==r['pdf_sha256'],f'{sid}: passport PDF mismatch')
        linked_profiles.update({p:set(v['linked_sha256']) for p,v in RECOVERED_PROFILES.items() if v['linked_sha256']})
        linked_profiles.update({p:set(v['linked_sha256']) for p,v in FIXED_WAVE_PROFILES.items() if v['linked_sha256']})
        # New-wave routes bind exact authored educational leaves, not arbitrary
        # input or a re-signed substituted linked file. Preserve old profile
        # contracts unchanged; the strict dispatcher independently replays CAD.
        if r['profile'] in FIXED_WAVE_PROFILES:
            fixed=FIXED_WAVE_PROFILES[r['profile']]
            require(rq==fixed['passport'] and r['requirements_sha256']==fixed['passport_sha256'],f'{sid}: exact fixed passport differs')
            require(profile_req_sha==fixed['raw_requirements_sha256'],f'{sid}: exact fixed source requirements differ')
            require(rq.get('linked_sha256',{})==fixed['linked_sha256'],f'{sid}: exact fixed linked authority differs')
            require(rq['step_sha256']==r['cad_sha256'] and rq['pdf_sha256']==r['pdf_sha256'],f'{sid}: exact fixed CAD/PDF pair differs')
            for name,h in fixed['files'].items():
                require(digest(inside(root,name))==h,f'{sid}: exact fixed leaf asset differs: {name}')
            if r['profile'] in FIFTH_WAVE_PROFILES:
                for name,h in fixed.get('external_verification_files',{}).items():
                    require(name.startswith('verification/fifth-wave-author-source/'+fixed['sid']+'/') and digest(inside(root,name))==h,f'{sid}: exact external author verification differs: {name}')
            if r['profile'] in SIXTH_WAVE_PROFILES:
                from sixth_wave_inventory_guard import validate_leaf,validate_external
                require(fixed['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED',f'{sid}: pending exact author correction or unsupported status')
                validate_leaf(root,pdf.parent,fixed);validate_external(root,fixed)
            if r['profile'] in SEVENTH_WAVE_PROFILES:
                from seventh_wave_inventory_guard import validate_leaf,validate_external
                require(fixed['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED',f'{sid}: pending exact author correction or unsupported status')
                validate_leaf(root,pdf.parent,fixed);validate_external(root,fixed)
            if r['profile'] in EIGHTH_WAVE_PROFILES:
                from eighth_wave_inventory_guard import validate_leaf,validate_external
                require(fixed['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED',f'{sid}: pending exact author correction or unsupported status')
                validate_leaf(root,pdf.parent,fixed);validate_external(root,fixed)
        allowed_links=linked_profiles.get(r['profile'],set())
        if 'linked_sha256' in rq or allowed_links:
            links=rq.get('linked_sha256')
            require(isinstance(links,dict) and set(links)==allowed_links,f'{sid}: exact linked asset set mismatch')
            for name,h in links.items():
                check_hash(h,sid+' '+name);q=pdf.parent/name
                rel=q.relative_to(root).as_posix();q=inside(root,rel)
                require(digest(q)==h,f'{sid}: linked asset {name} sha256 mismatch');files[rel]=h
        # Registry-bound companion files with explicit names used by current profiles.
        for k,name in [('specification_sha256','specification.pdf'),('blank_sha256','blank.step'),('mirror_sha256','mirror.step'),('protocol_sha256','protocol.json')]:
            if k in rq:
                h=rq[k];check_hash(h,sid+' '+k);q=(pdf.parent/name);rel=q.relative_to(root).as_posix();q=inside(root,rel);require(digest(q)==h,f'{sid}: associated {name} sha256 mismatch');files[rel]=h
        details[sid]={'profile_requirements_sha256':profile_req_sha,'authority_sources':sources,'requirements':rq,'profile_requirements':profile_req}
        rows[sid]=r
    return {'registry_sha256':digest(registry),'rows':rows,'files_sha256':dict(sorted(files.items())),'input_snapshot_sha256':canon(files),'details':details}

# Captured evidence also binds current checker source code. We don't interpret
# the files as executable instructions here; capture runs the known CLI explicitly.
def source_snapshot(root,s):
    paths=set(p.resolve() for p in (root/'scripts').rglob('*.py') if '__pycache__' not in p.parts)
    for r in s['rows'].values():
        folder=inside(root,r['pdf']).parent
        paths.update(q.resolve() for q in folder.glob('*.py'))
    require(paths and (root/'scripts/verify_corpus.py').resolve() in paths,'verifier code missing')
    for p in paths:require(p.is_relative_to(root.resolve()) and p.is_file(),'code path escaped root')
    return {p.relative_to(root).as_posix():digest(p) for p in sorted(paths)}

def parallel_snapshot(root,rows):
    # Independently recompute the release candidate verifier's explicit scope.
    # No hidden temp paths, bytecode, logs or verification output. Reject symlinks.
    fields={}
    for dirname in ('scripts','assets','tests','examples','evidence'):
        folder=root/dirname
        for p in sorted(folder.rglob('*')):
            rel=p.relative_to(root)
            # The hosting service may regenerate its decorative interface icon.
            # It is never consumed by any CAD/verification command.
            if rel.as_posix()=='assets/icon.svg':continue
            if any(part=='__pycache__' or part.startswith('.') for part in rel.parts) or p.suffix.lower() in {'.pyc','.pyo','.log'}:continue
            require(not p.is_symlink(),'symlink in parallel snapshot source: '+str(rel))
            if p.is_file():fields[rel.as_posix()]=digest(p)
    for r in rows.values():
        for k in ('step','pdf','requirements'):require(r[k] in fields,'registered source not captured: '+r[k])
    return fields

def check_report(report,s,root):
    r=read(report);rows=s['rows'];basic={'target','verified_training_sheets','sheets','manufacturing_release_allowed','normative_screen_flag_count','complete_normative_review'};extra={'parallel_scope','cross_worker_duplicate_ids','manifest_sha256','source_snapshot_sha256','source_snapshot_file_count','workers','worker_sizes'}
    require(isinstance(r,dict) and set(r) in (basic,basic|extra),'full/current verification report schema missing (old/partial report)')
    parallel=set(r)==basic|extra
    if parallel:
        require(r['manifest_sha256']==s['registry_sha256'],'parallel manifest revision stale')
        pfields=parallel_snapshot(root,rows);ph=sha256(json.dumps(pfields,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        require(ph==r['source_snapshot_sha256'] and integer(r['source_snapshot_file_count'],'parallel source snapshot file count')==len(pfields),'parallel source snapshot stale')
        n=integer(r['workers'],'parallel workers');sizes=r['worker_sizes'];require(1<=n<=6 and isinstance(sizes,list) and len(sizes)==n and all(integer(v,'worker size')>0 for v in sizes) and sum(sizes)==len(rows),'parallel worker allocation mismatch');require(isinstance(r['parallel_scope'],str) and r['parallel_scope'].strip(),'parallel scope missing')

    require(type(r['target'])is int and r['target']==TARGET and r['manufacturing_release_allowed']is False and r['complete_normative_review']is False,'invalid report target/release claim')
    require(isinstance(r['sheets'],list),'report sheets not list');seen=set();count=0;flags=Counter();flagged=[];blocked=[];binding_unknown=[]
    for q in r['sheets']:
        require(isinstance(q,dict) and q.get('id') in rows and q['id'] not in seen,'extra/duplicate report reference');sid=q['id'];seen.add(sid);rr=rows[sid]
        require(q.get('profile')==rr['profile'] and q.get('pdf_sha256')==rr['pdf_sha256'],f'{sid}: stale report PDF/profile')
        if 'elapsed_ms' in q:integer(q['elapsed_ms'],'diagnostic elapsed milliseconds')
        status=q.get('status');require(status in ('passed','blocked'),f'{sid}: unsupported verification status')
        row_bindings=[]
        if parallel:require({'cad_sha256','requirements_sha256'}<=set(q),f'{sid}: missing explicit parallel row input hashes')
        else:require(not ({'cad_sha256','requirements_sha256'}&set(q)),f'{sid}: unbound serial row claims parallel input hashes')
        if 'cad_sha256'in q:require(q['cad_sha256']==rr['cad_sha256'],f'{sid}: stale row cad_sha256');row_bindings.append('step')
        if 'requirements_sha256'in q:require(q['requirements_sha256']==rr['requirements_sha256'],f'{sid}: stale row requirements_sha256');row_bindings.append('requirements')
        if status=='blocked':
            require(isinstance(q.get('reason'),str) and q['reason'].strip(),f'{sid}: missing rejection reason');blocked.append({'id':sid,'reason':q['reason']})
            if 'normative_screen'in q:
                z=q['normative_screen'];require(isinstance(z,dict) and z.get('complete_normative_review')is False and isinstance(z.get('findings'),list),f'{sid}: malformed blocked-row normative screen');fs=z['findings']
                if fs:flagged.append(sid)
                for f in fs:require(isinstance(f,dict) and isinstance(f.get('code'),str) and f['code'],f'{sid}: invalid normative flag');flags[f['code']]+=1
            continue
        e=q.get('evidence');require(isinstance(e,dict) and e.get('pdf_sha256')==rr['pdf_sha256'] and isinstance(e.get('audit'),str) and e['audit'].strip(),f'{sid}: missing or stale profile evidence')
        if 'release_allowed' in e:require(e['release_allowed']is False,f'{sid}: invalid evidence release claim')
        # Legacy report usually binds PDF but not both input hashes. If explicit
        # bindings are available, reject any discrepancy; otherwise report UNKNOWN.
        bindings=row_bindings.copy()
        for key in ('cad_sha256','step_sha256'):
            if key in e:require(e[key]==rr['cad_sha256'],f'{sid}: stale evidence {key}');bindings.append('step')
        if 'requirements_sha256'in e:require(e['requirements_sha256'] in (rr['requirements_sha256'],s['details'][sid]['profile_requirements_sha256']),f'{sid}: stale evidence requirements hash');bindings.append('requirements')
        if isinstance(e.get('cad'),dict) and 'step_sha256'in e['cad']:
            require(e['cad']['step_sha256']==rr['cad_sha256'],f'{sid}: stale CAD evidence sha');bindings.append('step')
        if not {'step','requirements'}<=set(bindings):binding_unknown.append(sid)
        v=q.get('normative_screen');require(isinstance(v,dict) and v.get('complete_normative_review')is False and isinstance(v.get('scope'),str) and isinstance(v.get('findings'),list),f'{sid}: missing independent text screening evidence')
        fs=v['findings'];
        if fs:flagged.append(sid)
        for f in fs:require(isinstance(f,dict) and isinstance(f.get('code'),str) and f['code'],f'{sid}: invalid normative flag');flags[f['code']]+=1
        count+=1
    require(seen==set(rows),'verification report is partial or missing registry references')
    require(integer(r['verified_training_sheets'],'reported passed count')==count,'reported verification count differs from row statuses')
    require(integer(r['normative_screen_flag_count'],'reported text flag count')==sum(flags.values()),'text flag count mismatch')
    if parallel:
        dups=r['cross_worker_duplicate_ids'];require(isinstance(dups,list) and len(set(dups))==len(dups) and set(dups)<={q['id'] for q in blocked},'parallel duplicate IDs mismatch')
    return {'status':'CURRENT_ALL_PASSED' if count==len(rows) else 'CURRENT_WITH_BLOCKED_FIXTURES','report_sha256':digest(report),'verified_training_sheets':count,'blocked_profiles':blocked,'text_flags':dict(flags),'text_flag_count':sum(flags.values()),'text_flagged_sheets':len(flagged),'input_binding_unknown_ids':binding_unknown,'parallel_snapshot_current':parallel,'complete_normative_review':False}

def stamp_status(path,s):
    r=read(path);rows=s['rows'];require(isinstance(r,dict) and set(r)=={'total','errors','review','sheets'} and isinstance(r['sheets'],list),'stamp-screen schema incomplete')
    seen=set();err=Counter();review=Counter();confirmed=[];unknown=[]
    for q in r['sheets']:
        require(isinstance(q,dict) and q.get('id') in rows and q['id'] not in seen,'extra/duplicate stamp reference');sid=q['id'];seen.add(sid);rr=rows[sid]
        require(q.get('pdf')==rr['pdf'] and q.get('sha256')==rr['pdf_sha256'] and q.get('registry_pdf_match')is True,f'{sid}: stale stamp PDF or registry reference')
        require(q.get('release_checked')is False,f'{sid}: stamp erroneously claims release')
        a=q.get('authority');require(isinstance(a,dict) and isinstance(a.get('sources'),list) and a['sources'] and len(a['sources'])==len(set(a['sources'])) and set(a['sources'])==s['details'][sid]['authority_sources'],f'{sid}: unsupported/missing stamp authority source references')
        for key,counter,out in [('errors',err,confirmed),('review',review,unknown)]:
            require(isinstance(q.get(key),list),f'{sid}: missing stamp findings')
            for f in q[key]:
                require(isinstance(f,dict) and isinstance(f.get('code'),str) and f['code'] and 'detail'in f,f'{sid}: malformed stamp finding')
                counter[f['code']]+=1;out.append({'id':sid,**f})
    require(integer(r['total'],'stamp total')==len(rows)==len(seen) and seen==set(rows),'stamp report incomplete/count mismatch')
    for key,counter in [('errors',err),('review',review)]:
        require(isinstance(r[key],dict) and all(type(i)is int and i>0 for i in r[key].values()) and r[key]==dict(counter),'stamp '+key+' aggregate mismatch')
    return {'status':'CURRENT_SCREEN_ONLY','sha256':digest(path),'error_count':sum(err.values()),'review_count':sum(review.values()),'confirmed_blockers_by_code':dict(err),'unknown_or_review_by_code':dict(review),'confirmed_blockers':confirmed,'unknown_or_review':unknown,'release_checked':False}

def counts(a,label,*,aggregate=False):
    require(isinstance(a,dict) and COUNT_KEYS<=set(a)<=COUNT_KEYS|EXTRA_COUNTS and (not (set(a)&EXTRA_COUNTS) or EXTRA_COUNTS<=set(a)),label+': count fields missing/extra')
    q={k:integer(v,label+' '+k) for k,v in a.items()};require(q['ocr_spans']==q['ocr_eligible']+q['ocr_overlapping'] and q['yolo_rows']==q['objects']+q['arrows'] and q['structured_ocr_groups']<=q['objects'],label+': count equations invalid')
    if EXTRA_COUNTS<=set(q) and not aggregate:require(q['raw_arrow_emissions']==q['arrows']+q['coincident_arrow_overprints'],label+': raw arrow emissions mismatch')
    return q

def compare_counts(declared,actual,label):
    v=counts(declared,label,aggregate=True)
    require(all(v[k]==actual.get(k) for k in v),label+': aggregate count mismatch')

def current_terminal_annotation_receipt(root,summary,receipt_path=None):
    """Current 0059 terminal transition requires exact local regeneration receipt; not an authenticated signature."""
    vp=root/'verification';transition=vp/'annotation-0059-terminal-transition.json';receipt=receipt_path or vp/'training-current-bundle-check.json'
    t=read(transition);r=read(receipt);docs=[q for q in r['documents'] if q['id']=='0059'];samples=[q for q in summary['samples'] if q['id']=='0059'];require(len(docs)==len(samples)==1,'missing or duplicate current terminal annotation receipt')
    q,d=samples[0],docs[0];require(t['new_training_row']==q and t['manufacturing_release_allowed'] is False and digest(root/'scripts/annotation_export/annotate.py')==t['exporter_sha256'],'stale terminal annotation transition or exporter')
    b=inside(root,q['bundle_path'],file=False);src=read(b/'annotations.json')['source'];require(d['bundle_path']==q['bundle_path'] and d['files_sha256']==q['bundle_files_sha256'] and d['pdf_sha256']==src['pdf_sha256']==q['source_pdf_sha256'] and d['requirements_sha256']==src['requirements_sha256'] and d['step_sha256']==src['step_sha256'],'stale terminal annotation receipt assets')
    require(d['reproduced_and_verified'] is True and type(d['exact_temp_regenerate_exit_code']) is int and d['exact_temp_regenerate_exit_code']==0 and d['actual_regenerated_counts']==q['counts'] and d['terminal_transition_sha256']==digest(transition),'missing exact terminal annotation regeneration receipt')
    return {'status':'CURRENT_LOCAL_TERMINAL_REGENERATION_RECEIPT','receipt_sha256':digest(receipt),'transition_sha256':digest(transition),'manufacturing_release_allowed':False}

def annotation_status(path,root,s):
    r=read(path);rows=s['rows'];require(isinstance(r,dict) and r.get('manufacturing_release_allowed')is False,'annotation release/schema invalid')
    seen=set();total=Counter();docs=[];blocked=[];bundle_verified=0
    if {'items','passed','blocked','counts_total'}<=set(r):
        require(r.get('training_only')is True and isinstance(r['items'],list) and isinstance(r['blocked'],list),'unsupported migration annotation summary')
        require(integer(r['passed'],'annotation passed')==len(r['items']),'annotation passed count mismatch')
        kind='migration_summary';records=r['items'];aggregate=r['counts_total'];
        for q in r['blocked']:
            require(isinstance(q,dict) and isinstance(q.get('id'),str) and isinstance(q.get('reason'),str),'invalid blocked annotation record');sid='СПУРВ.'+q['id'] if not q['id'].startswith('СПУРВ.') else q['id'];require(sid in rows and sid not in seen,'extra/duplicate annotation blocker');seen.add(sid);blocked.append({'id':sid,'reason':q['reason']})
        for q in records:
            require(isinstance(q,dict) and q.get('status')=='passed' and q.get('repeat_bundle_byte_exact')is True,'unverified annotation item')
            sid=q.get('id');require(isinstance(sid,str),'annotation ID missing');sid=sid if sid.startswith('СПУРВ.') else 'СПУРВ.'+sid
            require(sid in rows and sid not in seen,'extra/duplicate annotation reference');seen.add(sid);rr=rows[sid];detail=s['details'][sid]
            require(q.get('new_pdf_sha256')==rr['pdf_sha256'] and q.get('step_sha256')==rr['cad_sha256'] and q.get('requirements_sha256')==detail['profile_requirements_sha256'],f'{sid}: stale annotation source identity')
            c=counts(q.get('counts'),sid);total.update(c)
            b=inside(root,q.get('bundle'),file=False);ann=inside(b,'annotations.json');labels=inside(b,'labels.txt');sheet=inside(b,'sheet.png');require(digest(ann)==q.get('annotations_sha256') and digest(labels)==q.get('labels_sha256') and digest(sheet)==q.get('sheet_sha256'),f'{sid}: annotation bundle artifact hash mismatch')
            manifest=q.get('bundle_files_sha256');require(isinstance(manifest,dict) and manifest,'missing bundle file manifest')
            actual={p.relative_to(b).as_posix():digest(p) for p in b.rglob('*') if p.is_file() and p.resolve().is_relative_to(b.resolve())}
            require(all(not p.is_symlink() for p in b.rglob('*')) and actual==manifest and {'annotations.json','labels.txt','sheet.png','classes.txt','overlay.png'}<=set(actual),'annotation bundle extra/missing/stale file')
            ad=read(ann);src=ad.get('source',{});require(ad.get('part_group_id')==sid and ad.get('training_only')is True and ad.get('split')=='unassigned' and ad.get('manufacturing_release_allowed')is False and ad.get('counts')==c and src.get('pdf_sha256')==rr['pdf_sha256'] and src.get('requirements_sha256')==detail['profile_requirements_sha256'] and src.get('step_sha256')=={Path(rr['step']).name:rr['cad_sha256']},f'{sid}: annotation JSON identity/source mismatches')
            require(len(ad.get('objects',[]))==c['objects'] and len(ad.get('ocr_spans',[]))==c['ocr_spans'] and len(ad.get('arrow_tips',[]))==c['arrows'] and len(labels.read_text().splitlines())==c['yolo_rows'],f'{sid}: actual annotation counts mismatch')
            bundle_verified+=1;docs.append({'id':sid,'counts':c,'bundle_hash_verified':True})
    elif {'samples','document_count','counts','source_group_count'}<=set(r):
        require(isinstance(r['samples'],list) and integer(r['document_count'],'annotation count')==len(r['samples']),'annotation sample count mismatch');kind='pilot_summary';aggregate=r['counts'];groups=set()
        for q in r['samples']:
            require(isinstance(q,dict) and isinstance(q.get('id'),str) and q.get('split')=='unassigned' and q.get('complete_normative_review')is False,'annotation sample malformed')
            sid=q.get('group_id');require(sid in rows,'extra annotation group reference');groups.add(sid);rr=rows[sid];docid=q['id'];require(docid not in seen,'duplicate document ref');seen.add(docid)
            if docid=='spec':
                require(rr['profile']=='reworked_assembly','spec not known registry assembly');expect=s['details'][sid]['requirements'].get('specification_sha256');require(expect,'spec linked source missing')
            else:
                require(docid==sid.rsplit('.',1)[1] or docid=='assembly' and rr['profile']=='reworked_assembly','unsupported annotation document reference');expect=rr['pdf_sha256']
            require(q.get('source_pdf_sha256')==expect,f'{sid}/{docid}: stale annotation source PDF');check_hash(q.get('annotation_sha256'),'annotation summary digest');c=counts(q.get('counts'),sid);total.update(c)
            # Current pilot bundles may provide an explicit per-file byte manifest.
            # A compact skill may intentionally omit the optional dataset directories;
            # in that case report partial, never claim bundle verification.
            verified=False
            if 'bundle_files_sha256' in q:
                manifest=q['bundle_files_sha256'];raw=q.get('bundle_path');require(isinstance(raw,str) and raw and '\\' not in raw and not re.search(r'[\x00-\x1f]',raw),'invalid pilot bundle path');rel=Path(raw);require(not rel.is_absolute() and '..' not in rel.parts and not re.match(r'^[A-Za-z]:',raw),'pilot bundle path escape')
                b=(root/rel).resolve();require(b.is_relative_to(root.resolve()) and not (root/rel).is_symlink(),'pilot bundle path escape or symlink');require(isinstance(manifest,dict) and {'annotations.json','labels.txt','sheet.png','classes.txt','overlay.png'}<=set(manifest),'pilot bundle manifest incomplete')
                for name,h in manifest.items():
                    require(isinstance(name,str) and name and '\\' not in name and not Path(name).is_absolute() and '..' not in Path(name).parts and not re.match(r'^[A-Za-z]:',name),'unsafe pilot bundle file');check_hash(h,'pilot bundle artifact digest')
                require(manifest['annotations.json']==q['annotation_sha256'],'pilot annotation summary hash mismatch')
                if b.exists():
                    require(b.is_dir() and all(not p.is_symlink() for p in b.rglob('*')),'pilot bundle invalid files')
                    actual={p.relative_to(b).as_posix():digest(p) for p in b.rglob('*') if p.is_file()};require(actual==manifest,'pilot bundle extra/missing/stale file')
                    ad=read(b/'annotations.json');src=ad.get('source',{});step_hashes={Path(rr['step']).name:rr['cad_sha256']};detail=s['details'][sid]
                    if rr['profile']=='reworked_assembly':step_hashes['blank.step']=detail['requirements']['blank_sha256']
                    require(ad.get('part_group_id')==sid and ad.get('training_only')is True and ad.get('split')=='unassigned' and ad.get('manufacturing_release_allowed')is False and ad.get('counts')==c and src.get('pdf_sha256')==expect and src.get('requirements_sha256')==detail['profile_requirements_sha256'] and src.get('step_sha256')==step_hashes,'pilot annotation JSON identity/source mismatches')
                    require(len(ad.get('objects',[]))==c['objects'] and len(ad.get('ocr_spans',[]))==c['ocr_spans'] and len(ad.get('arrow_tips',[]))==c['arrows'] and len((b/'labels.txt').read_text().splitlines())==c['yolo_rows'],'pilot actual annotation counts mismatch')
                    bundle_verified+=1;verified=True
            docs.append({'id':docid,'group':sid,'counts':c,'bundle_hash_verified':verified})
        require(integer(r['source_group_count'],'annotation group count')==len(groups),'annotation group count mismatch')
        # Pilot summary gives archive filenames and digest, not actual artifact
        # paths. No inference that archives are present or valid.
        for q in r.get('parts',[]):
            require(isinstance(q,dict) and isinstance(q.get('filename'),str) and Path(q['filename']).name==q['filename'] and '/' not in q['filename'] and '\\' not in q['filename'],'invalid annotation archive reference');check_hash(q.get('sha256'),'archive hash')
        if r.get('parts'):
            archive_counts=Counter()
            for q in r['parts']:archive_counts.update(counts(q.get('counts'),'archive',aggregate=True))
            require(all(archive_counts[k]==total[k] for k in COUNT_KEYS),'archive/sample aggregate count mismatch')
            if EXTRA_COUNTS<=set(archive_counts):require(all(archive_counts[k]==total[k] for k in EXTRA_COUNTS),'archive/sample arrow emission aggregate mismatch')
    else:raise Invalid('unsupported annotation summary schema')
    compare_counts(aggregate,total,'annotation aggregate')
    if path.resolve()==(root/'verification/training-current.json').resolve() and (root/'verification/annotation-0059-terminal-transition.json').exists():current_terminal_annotation_receipt(root,r)
    return {'status':'CURRENT_BUNDLES_HASH_VERIFIED' if bundle_verified==len(docs) and not blocked else 'CURRENT_SUMMARY_ONLY_OR_PARTIAL','schema':kind,'summary_sha256':digest(path),'documents':docs,'blocked_documents':blocked,'document_count':len(docs),'bundle_hash_verified_count':bundle_verified,'counts':dict(total),'raw_arrow_metric_document_count':sum(EXTRA_COUNTS<=set(d['counts']) for d in docs),'raw_arrow_metric_scope':'sum only across documents with explicit raw_arrow_emissions and coincident_arrow_overprints; not imputed for earlier docs','independent_holdout':False,'complete_normative_review':False,'adds_corpus_sheets':0}

def receipt_status(path,root,registry,report,s):
    r=read(path);require(isinstance(r,dict) and r.get('kind')=='local_verify_corpus_execution' and type(r.get('schema'))is int and r.get('schema')==1 and r.get('registry_sha256')==s['registry_sha256'] and r.get('report_sha256')==digest(report) and r.get('input_snapshot_sha256')==s['input_snapshot_sha256'] and r.get('files_sha256')==s['files_sha256'],'stale or invalid capture receipt');require(r.get('source_code_sha256')==source_snapshot(root,s) and r.get('all_source_files_sha256')==parallel_snapshot(root,s['rows']),'capture receipt checker/source files changed');require(type(r.get('exit_code'))is int and r['exit_code'] in (0,2),'invalid receipt exit status');return {'status':'CURRENT_CAPTURE_RECEIPT','sha256':digest(path),'scope':'local process and file snapshot; no independent signature/authentication'}

def run_capture(root,registry,report,receipt,freecad_lib,cad_python,parallel_jobs=None):
    require(not report.exists() and not receipt.exists(),'capture output must be new paths');require(all(not p.resolve().is_relative_to((root/d).resolve()) for p in (report,receipt) for d in ('scripts','assets','tests','examples','evidence')),'capture outputs must be outside source snapshot');s=registry_snapshot(root,registry);code=source_snapshot(root,s);all_sources=parallel_snapshot(root,s['rows']);start=datetime.now(timezone.utc).isoformat();cmd=[sys.executable,str(root/'scripts'/('verify_corpus_parallel.py' if parallel_jobs else 'verify_corpus.py')),'--manifest',str(registry),'--freecad-lib',str(freecad_lib),'--cad-python',cad_python]
    if parallel_jobs:require(type(parallel_jobs)is int and 1<=parallel_jobs<=6,'unsupported parallel jobs');cmd+=['--jobs',str(parallel_jobs)]
    proc=subprocess.run(cmd,cwd=root,capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':os.environ.get('QT_QPA_PLATFORM','offscreen'),'PYTHONDONTWRITEBYTECODE':'1'})
    e=registry_snapshot(root,registry);require(e['registry_sha256']==s['registry_sha256'] and e['files_sha256']==s['files_sha256'] and code==source_snapshot(root,e) and all_sources==parallel_snapshot(root,e['rows']),'registry/files/code changed during verification');require(proc.returncode in (0,2),'verifier process failed')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'report.json';p.write_text(proc.stdout);v=check_report(p,e,root);require((proc.returncode==0)==(v['verified_training_sheets']==len(s['rows'])),'verifier exit code and statuses disagree')
    report.parent.mkdir(parents=True,exist_ok=True);receipt.parent.mkdir(parents=True,exist_ok=True);require(report.resolve()!=receipt.resolve() and not report.exists() and not receipt.exists(),'capture output collision');
    with report.open('x') as f:f.write(proc.stdout)
    receipt_data={'schema':1,'kind':'local_verify_corpus_execution','registry_sha256':s['registry_sha256'],'report_sha256':digest(report),'input_snapshot_sha256':s['input_snapshot_sha256'],'files_sha256':s['files_sha256'],'source_code_sha256':code,'all_source_files_sha256':all_sources,'exit_code':proc.returncode,'started_utc':start,'finished_utc':datetime.now(timezone.utc).isoformat()}
    try:
        with receipt.open('x') as f:f.write(json.dumps(receipt_data,ensure_ascii=False,indent=2)+'\n')
    except Exception:
        report.unlink(missing_ok=True);raise

ROUGHNESS_SCREEN_STATES={"WITNESS_SHARED_STYLE_RATIO","REVIEW_GENERAL_OR_BRACKET_RATIO","REVIEW_PROCESS_SPECIFIC_SYMBOL","REVIEW_LOCAL_WITNESS_NOT_IDENTIFIED","REVIEW_AMBIGUOUS_GENERAL_SYMBOL","UNKNOWN_NO_PRINTED_RA_CANDIDATE","UNKNOWN_NOT_SINGLE_PAGE"}
def roughness_screen_status(path,s):
    report=read(path);require(isinstance(report,dict) and report.get('schema')==1 and report.get('manufacturing_release_allowed')is False,'invalid roughness screen report')
    rows=report.get('sheets');require(isinstance(rows,list) and len(rows)==len(s['rows']),'incomplete roughness screen')
    counted={};seen=set()
    for r in rows:
        require(isinstance(r,dict),'invalid roughness screen row');i=r.get('id');state=r.get('state')
        require(i in s['rows'] and i not in seen and r.get('pdf_sha')==s['rows'][i]['pdf_sha256'],'stale or duplicate roughness screen PDF')
        require(state in ROUGHNESS_SCREEN_STATES,'unknown roughness screen state');seen.add(i);counted[state]=counted.get(state,0)+1
    require(report.get('counts')==counted,'roughness screen counts differ')
    return {'status':'CURRENT_SCREEN_ONLY','counts':counted,'review_count':sum(v for k,v in counted.items() if k.startswith('REVIEW_')),'unknown_count':sum(v for k,v in counted.items() if k.startswith('UNKNOWN_')),'pdf_count':len(rows),'report_sha256':digest(path),'scope':'paper-space screen, not proof of general finish authority or normative acceptance','manufacturing_release_allowed':False}

def diversity_screen_status(path,s):
    from corpus_geometry_diversity import similar
    d=read(path);require(isinstance(d,dict) and d.get('schema')==1 and d.get('manufacturing_release_allowed')is False and d.get('manifest_sha256')==s['registry_sha256'],'stale or invalid diversity screen')
    rows=d.get('rows');require(isinstance(rows,list) and len(rows)==len(s['rows'])==d.get('registered'),'incomplete diversity screen');by={};observed=0
    for q in rows:
        require(isinstance(q,dict) and q.get('id') in s['rows'] and q['id'] not in by,'extra/duplicate diversity row');i=q['id'];r=s['rows'][i]
        require(q.get('cad_sha256')==r['cad_sha256'] and q.get('profile')==r['profile'],'stale diversity STEP or profile');state=q.get('status');require(state in ('observed','unknown'),'invalid diversity row status')
        if state=='observed':
            sig=q.get('signature');require(isinstance(sig,list) and sig,'missing diversity signature');observed+=1
            for v in sig:
                require(isinstance(v,dict) and type(v.get('volume_mm3')) in (float,int) and math.isfinite(v['volume_mm3']) and v['volume_mm3']>0,'invalid volume')
                f=v.get('face_area_by_type_mm2');require(isinstance(f,list) and bool(f) and len(f)==integer(v.get('face_count'),'face_count') and all(isinstance(z,list) and len(z)==2 and isinstance(z[0],str) and type(z[1]) in (float,int) and math.isfinite(z[1]) and z[1]>0 for z in f),'invalid face-area signature');integer(v.get('edge_count'),'edge_count');integer(v.get('vertex_count'),'vertex_count')
        else:require(isinstance(q.get('reason'),str) and q['reason'],'unknown reason missing')
        by[i]=q
    require(d.get('observed')==observed and d.get('unknown')==len(rows)-observed,'diversity counts disagree');seen=[];expected=[]
    for i in s['rows']:
        q=by[i]
        if q['status']!='observed':continue
        for v in seen:
            if similar(q['signature'],v['signature']):expected.append({'a':v['id'],'b':i,'same_declared_profile':v['profile']==q['profile'],'classification':'review_near_duplicate_intrinsic_signature'})
        seen.append(q)
    require(d.get('candidate_pairs')==expected,'diversity candidate pair list differs')
    return {'status':'CURRENT_SCREEN_ONLY','observed':observed,'unknown':len(rows)-observed,'candidate_pairs':expected,'report_sha256':digest(path),'scope':'near-duplicate intrinsic signature screen, not proof of distinct functional designs; review candidates and unknown separately','manufacturing_release_allowed':False}

def spec_screen_status(path,s):
    report=read(path);require(isinstance(report,dict) and isinstance(report.get('sheets'),list),'invalid specification screen report')
    expected={}
    exact_document_designations={}
    for i,detail in s['details'].items():
        q=detail['requirements'];links=q.get('linked_sha256',{});nom={}
        if q.get('specification_sha256'):nom['specification.pdf']=q['specification_sha256']
        for name in ('specification.pdf','subassembly-specification.pdf'):
            if name in links:nom[name]=links[name]
        # Fixed source-bound multi-assembly profile: its root BOM and both
        # child BOMs remain separate. Neither filenames nor document
        # identities may be inferred or flattened.
        if s['rows'][i]['profile']=='civil_static_adjustable_stop_plate_two_different_pin_lock_assemblies':
            require(i=='СПУРВ.0303',f'{i}: fixed nested specification identity mismatch')
            raw=detail['profile_requirements'];sub=raw.get('subassemblies')
            require(raw.get('designation')==i and isinstance(sub,dict) and set(sub)=={'A','B'},f'{i}: explicit child specification authority missing')
            require(set(links)=={'specification.pdf','specification.csv','specification-A.pdf','specification-A.csv','specification-B.pdf','specification-B.csv','occurrences.csv'},f'{i}: exact seven nested linked assets required')
            exact_document_designations[(i,'specification.pdf')]=i
            for label in ('A','B'):
                name=f'specification-{label}.pdf';des=sub[label].get('designation')
                require(isinstance(des,str) and des.startswith(i+'.') and des!=i,f'{i}: child specification designation missing')
                nom[name]=links[name];exact_document_designations[(i,name)]=des
            require(exact_document_designations[(i,'specification-A.pdf')]!=exact_document_designations[(i,'specification-B.pdf')],f'{i}: distinct child designation required')
        if s['rows'][i]['profile']=='civil_two_plane_static_fixture_three_identical_pads_one_nested_subassembly':
            require(i=='СПУРВ.0321',f'{i}: fixed nested specification identity mismatch')
            raw=detail['profile_requirements']; sub=raw.get('subassembly')
            require(raw.get('designation')==i and isinstance(sub,dict) and sub.get('designation')==i+'.100',f'{i}: explicit child specification authority missing')
            require(set(links)=={'specification.pdf','specification.csv','specification-A.pdf','specification-A.csv','occurrences.csv','expanded.csv'},f'{i}: exact six nested linked assets required')
            nom['specification-A.pdf']=links['specification-A.pdf']
            exact_document_designations[(i,'specification.pdf')]=i
            exact_document_designations[(i,'specification-A.pdf')]=sub['designation']
        if s['rows'][i]['profile'] in FIFTH_WAVE_PROFILES:
            fixed=FIFTH_WAVE_PROFILES[s['rows'][i]['profile']]
            require(i=='СПУРВ.'+fixed['sid'],f'{i}: exact fifth-wave identity mismatch')
            if fixed['linked_sha256']:
                # Only reviewed simple separate Form2 root document. Future nested assembly
                # needs its own explicit authority branch; never infer from filename.
                expected_links={'specification.pdf','specification.csv','occurrences.csv'}
                if fixed['sid']=='0348':expected_links.add('alternate-B.step')
                require(set(fixed['linked_sha256'])==expected_links and set(links)==expected_links,f'{i}: unsupported fifth-wave specification topology')
                require(detail['profile_requirements'].get('designation')==i,f'{i}: fifth-wave source document authority mismatch')
                exact_document_designations[(i,'specification.pdf')]=i
        if s['rows'][i]['profile'] in SIXTH_WAVE_PROFILES:
            fixed=SIXTH_WAVE_PROFILES[s['rows'][i]['profile']]
            require(i=='СПУРВ.'+fixed['sid'],f'{i}: exact sixth-wave identity mismatch')
            if fixed['linked_sha256']:
                allowed={
                    '0357':{'specification.pdf','specification.csv','occurrences.csv'},
                    '0359':{'alternate-B.step','specification.pdf','specification.csv','occurrences.csv','state-A-bom.csv','state-B-bom.csv'},
                    '0365':{'alternate-B.step','P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','state-A-bom.csv','state-B-bom.csv','detail-links.json'},
                    '0369':{'P1.step','P2.step','P3.step','P1.pdf','P2.pdf','P3.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},
                    '0373':{'P1.step','P2.step','P3.step','P1.pdf','P2.pdf','P3.pdf','specification.pdf','specification.csv','occurrences.csv'},
                }
                require(fixed['sid'] in allowed and set(fixed['linked_sha256'])==allowed[fixed['sid']]==set(links),f'{i}: unsupported sixth-wave specification topology')
                require(detail['profile_requirements'].get('designation')==i,f'{i}: sixth-wave document authority mismatch')
                exact_document_designations[(i,'specification.pdf')]=i
        if s['rows'][i]['profile'] in SEVENTH_WAVE_PROFILES:
            fixed=SEVENTH_WAVE_PROFILES[s['rows'][i]['profile']]
            require(i=='СПУРВ.'+fixed['sid'],f'{i}: exact seventh-wave identity mismatch')
            if fixed['linked_sha256']:
                allowed={'0375':{'specification.pdf','specification.csv','occurrences.csv'},'0377':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},'0382':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv'},'0387':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},'0392':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv'}}
                require(fixed['sid'] in allowed and set(fixed['linked_sha256'])==allowed[fixed['sid']]==set(links),f'{i}: unsupported seventh-wave specification topology')
                require(detail['profile_requirements'].get('designation')==i,f'{i}: seventh-wave document authority mismatch')
                exact_document_designations[(i,'specification.pdf')]=i
        if s['rows'][i]['profile'] in EIGHTH_WAVE_PROFILES:
            fixed=EIGHTH_WAVE_PROFILES[s['rows'][i]['profile']]
            require(i=='СПУРВ.'+fixed['sid'],f'{i}: exact eighth-wave identity mismatch')
            require(not fixed['linked_sha256'] and not links,f'{i}: unsupported eighth-wave compound topology')
        for name,h in nom.items():expected[(i,name)]=(str(Path(s['rows'][i]['pdf']).with_name(name)),h)
    seen=set()
    for q in report['sheets']:
        require(isinstance(q,dict) and isinstance(q.get('spec_path'),str),'invalid specification screen row');i=q.get('id');name=Path(q['spec_path']).name;key=(i,name)
        require(key in expected and key not in seen,'extra/duplicate specification screen row');p,h=expected[key]
        require(q['spec_path']==p and q.get('spec_sha256')==h,'stale specification screen hash or path')
        require(q.get('status')=='passed' and q.get('release_allowed')is False and isinstance(q.get('evidence'),dict) and q['evidence'],'invalid specification screen evidence or release claim')
        ev=q['evidence']
        if 'form2_mm' in ev:
            require(ev['form2_mm']==[185,40] and isinstance(ev.get('checked_graphs'),list) and set(('1','2','4','7','8','9','10','11','12','13')).issubset(ev['checked_graphs']) and ev.get('graph9')=='unknown_blank_blocker' and ev.get('graph35')=='not_inserted_without_authority' and type(ev.get('required_segments')) is int and ev['required_segments']>=24 and ev.get('organization_verified') is False and ev.get('release_allowed') is False,'incomplete Form2 geometry/field checks')
        else:
            require(ev.get('format')=='А4' and ev.get('frame_mm')==[185,40] and ev.get('designation_height_mm')==15 and ev.get('right_row_heights_mm')==[5,5,15] and ev.get('liter_cell_widths_mm')==[5,5,5] and ev.get('graph9_blank') is True and ev.get('graph35_not_assigned') is True and type(ev.get('grid_line_count')) is int and ev['grid_line_count']>=24 and ev.get('graph10_roles_checked')==5 and ev.get('manufacturing_release_allowed') is False,'incomplete legacy Form2 geometry/field checks')
        if name=='subassembly-specification.pdf':require(isinstance(q.get('document_designation'),str) and q['document_designation'].startswith(i+'.'),'missing distinct subassembly designation')
        if key in exact_document_designations:require(q.get('document_designation')==exact_document_designations[key],f'{i}: exact nested document designation mismatch: {name}')
        seen.add(key)
    require(seen==set(expected) and report.get('passed')==len(seen),'incomplete specification screen')
    return {'status':'CURRENT_SCREEN_ONLY','passed':len(seen),'report_sha256':digest(path),'scope':'linked separate specification grid/fields evidence, not manufacturing release','manufacturing_release_allowed':False}

def status(root,registry,report,stamp,annotation=None,annotation_root=None,receipt=None,mode='training',roughness_screen=None,diversity_screen=None,spec_screen=None):
    out={'schema':1,'mode':mode,'manufacturing_release_allowed':False,'release_status':'BLOCKED','scope':'training and draft software evidence only; never manufacturing release','platform':{'tested':'Linux only','windows':'UNKNOWN','macos':'UNKNOWN'},'capabilities':{'draft_generators':list(DRAFT_GENERATORS),'draft_generator_count':len(DRAFT_GENERATORS),'draft_scope':'documented constrained profiles; not universal generation or current fresh-run evidence','experimental_manifold':{'available_only_explicitly':True,'status':'EXPERIMENTAL','default_blocked':True,'warning':'FreeCAD headless exports may hang'},'corpus_fixtures_are_generators':False},'confirmed_manufacturing_blockers':[{'code':'TRAINING_ONLY','detail':'registered corpus and draft outputs never authorize KD release'}],'unknown_manufacturing_requisites':['approved engineering requirements and manufacturing process for arbitrary detail','human normative and visual review','authenticated identity/signatures/authorization','native KOMPAS and physical shop validation'],'errors':[]}
    try:require(mode in MODES,'unsupported mode; only training evidence status');root=root.resolve();s=registry_snapshot(root,registry)
    except (Invalid,OSError,TypeError,KeyError,ValueError) as e:out['errors'].append({'area':'registry','reason':str(e)});out['corpus']={'status':'BLOCKED','registered_count':None,'verified_training_sheets':None,'target':TARGET};return out
    out['registry']={'status':'CURRENT_BYTES','registered_count':len(s['rows']),'registry_sha256':s['registry_sha256'],'input_snapshot_sha256':s['input_snapshot_sha256'],'files_checked':len(s['files_sha256'])}
    out['corpus']={'status':'UNKNOWN','registered_count':len(s['rows']),'verified_training_sheets':None,'target':TARGET}
    try:
        v=check_report(report,s,root);out['corpus'].update(v,target=TARGET);out['corpus']['reported_profile_pass_count']=v['verified_training_sheets'];out['corpus']['matched_pdf_profile_pass_count']=v['verified_training_sheets']
        if receipt:
            try:
                rr=receipt_status(receipt,root,registry,report,s);out['corpus']['capture_receipt']=rr;out['corpus']['input_binding_status']='CURRENT_CAPTURE_RECEIPT'
                # Process status must match current report counts.
                require((read(receipt)['exit_code']==0)==(v['verified_training_sheets']==len(s['rows'])),'receipt exit status disagreement')
            except (Invalid,OSError,ValueError,TypeError,KeyError) as e:
                out['corpus']['input_binding_status']='BLOCKED';out['errors'].append({'area':'receipt','reason':str(e)})
        else:
            out['corpus']['input_binding_status']='CURRENT_PARALLEL_SNAPSHOT' if v['parallel_snapshot_current'] else 'UNKNOWN_UNBOUND_LEGACY_REPORT' if v['input_binding_unknown_ids'] else 'CURRENT_EXPLICIT_INPUT_HASHES'
            if out['corpus']['input_binding_status']=='UNKNOWN_UNBOUND_LEGACY_REPORT':out['unknown_manufacturing_requisites'].append('legacy verification report binds PDFs, but does not individually bind STEP/requirements for all passed rows; fresh capture receipt preferred')
        if out['corpus']['input_binding_status'] in ('UNKNOWN_UNBOUND_LEGACY_REPORT','BLOCKED'):
            out['corpus']['verified_training_sheets']=None;out['corpus']['remaining_to_target']=None
        else:out['corpus']['remaining_to_target']=TARGET-v['verified_training_sheets']
    except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'verification','reason':str(e)});out['corpus']['status']='BLOCKED'
    try:
        st=stamp_status(stamp,s);out['stamp_screen']=st;out['confirmed_manufacturing_blockers']+=st['confirmed_blockers'];
    except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'stamp_screen','reason':str(e)});out['stamp_screen']={'status':'BLOCKED'}
    if annotation:
        try:out['annotations']=annotation_status(annotation,(annotation_root or root).resolve(),s)
        except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'annotation_summary','reason':str(e)});out['annotations']={'status':'BLOCKED','adds_corpus_sheets':0}
    else:out['annotations']={'status':'UNKNOWN_NOT_PROVIDED','adds_corpus_sheets':0}
    if roughness_screen:
        try:out['roughness_screen']=roughness_screen_status(roughness_screen,s)
        except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'roughness_screen','reason':str(e)});out['roughness_screen']={'status':'BLOCKED'}
    else:out['roughness_screen']={'status':'UNKNOWN_NOT_PROVIDED'}
    if diversity_screen:
        try:out['diversity_screen']=diversity_screen_status(diversity_screen,s)
        except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'diversity_screen','reason':str(e)});out['diversity_screen']={'status':'BLOCKED'}
    else:out['diversity_screen']={'status':'UNKNOWN_NOT_PROVIDED'}
    if spec_screen:
        try:out['specification_screen']=spec_screen_status(spec_screen,s)
        except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'specification_screen','reason':str(e)});out['specification_screen']={'status':'BLOCKED'}
    else:out['specification_screen']={'status':'UNKNOWN_NOT_PROVIDED'}
    # Detect mutation between the initial registry read and final evidence output.
    try:e=registry_snapshot(root,registry);require(e['registry_sha256']==s['registry_sha256'] and e['files_sha256']==s['files_sha256'],'inputs changed during status reconciliation')
    except (Invalid,OSError,ValueError,TypeError,KeyError) as e:out['errors'].append({'area':'registry_snapshot','reason':str(e)});out['corpus']['verified_training_sheets']=None;out['corpus']['status']='BLOCKED'
    if not out['errors'] and out['corpus']['status']=='CURRENT_ALL_PASSED' and out['stamp_screen']['status']=='CURRENT_SCREEN_ONLY':
        out['release_status']='TRAINING_EVIDENCE_CURRENT' if out['corpus']['input_binding_status']!='UNKNOWN_UNBOUND_LEGACY_REPORT' else 'TRAINING_PDF_EVIDENCE_CURRENT_INPUT_BINDING_UNKNOWN'
    return out

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--root',type=Path,required=True);cli.add_argument('--registry',type=Path);cli.add_argument('--verification',type=Path,required=True);cli.add_argument('--stamp-screen',type=Path,required=True);cli.add_argument('--annotation-summary',type=Path);cli.add_argument('--annotation-root',type=Path);cli.add_argument('--receipt',type=Path);cli.add_argument('--roughness-screen',type=Path);cli.add_argument('--diversity-screen',type=Path);cli.add_argument('--spec-screen',type=Path);cli.add_argument('--capture',action='store_true');cli.add_argument('--parallel-jobs',type=int,choices=(1,2,3,4,5,6));cli.add_argument('--freecad-lib',type=Path,default=Path('/usr/lib/freecad-python3/lib'));cli.add_argument('--cad-python',default='/usr/bin/python3');cli.add_argument('--mode',default='training');a=cli.parse_args();root=a.root.resolve();reg=(a.registry or root/'examples/corpus-v1.json').resolve()
    if a.capture:
        try:require(a.mode=='training','unsupported mode');require(a.receipt is not None,'capture needs --receipt');run_capture(root,reg,a.verification.resolve(),a.receipt.resolve(),a.freecad_lib.resolve(),a.cad_python,a.parallel_jobs)
        except (Invalid,OSError,ValueError,TypeError,KeyError) as e:print(json.dumps({'schema':1,'release_status':'BLOCKED','manufacturing_release_allowed':False,'errors':[{'area':'capture','reason':str(e)}]},ensure_ascii=False));return 2
    result=status(root,reg,a.verification,a.stamp_screen,a.annotation_summary,a.annotation_root,a.receipt,a.mode,a.roughness_screen,a.diversity_screen,a.spec_screen);print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result['release_status']!='BLOCKED' else 2
if __name__=='__main__':raise SystemExit(main())
