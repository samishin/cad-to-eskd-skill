"""Приёмка зарегистрированных учебных листов из одного архива."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
ROUTES={"asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp","blind_measuring_cup_flange_flat_partial_90_degree_internal_groove","offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes","wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket","asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats","civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances","asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread","civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat","face_cam_axially_varied_true_surface_different_heights","civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge","three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes","eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot","eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring","two_oblique_blind_channels_separate_curved_chamber_housing","civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces","civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate","civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads","lab_cover_fixture_ring_insert_three_fasteners_key_assembly","civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain","internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development","open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections","civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove","dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing","civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels","opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange","orthogonal_opposed_partial_bends_corner_relief_sensor_bracket","left_torsion_spring_unequal_tangent_legs","stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports","sample_support_fixture_assembly_two_distinct_posts_four_pins","stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views","civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes","crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail","symmetric_gauge_support_half_view_section_bottom_local","dual_oblique_rounded_slots_nested_step_civilian_inspection_plate","crossed_unequal_depth_open_stopped_grooves_inspection_block","native_shaft","native_manifold","section_rib","flange","pocket","slotted_plate","bearing_cup","stepped_section","bent_section","polar_flange","eccentric_bush","conical_sleeve","dovetail_guide","two_gear_shaft","straight_spline","reworked_assembly","grouped_plate","inclined_window","honed_sleeve","z_bracket","partial_datum","cz_beam","mmc_shoe","matched_guide","runout_shaft","selective_support","balanced_rotor","seal_journal","slot_datum_plate","back_counterbore","blind_depth_plate","indexed_flats","cross_channel","inclined_bores","leaf_spring","external_adapter","external_upright","external_insert","keyed_ring","split_instrument_holder","opposite_cones","opposed_bores","coating_address","ramp_pocket","island_pocket","double_eccentric","flats_slotted_bushing","radial_ports_bushing","double_keyway_shaft","bend_window","asymmetric_t_slot","equal_bore_dual_fit","upright_full_cut","long_threaded_stud","v_block_relief","orthogonal_pocket_housing","fixture_flat_flange","asymmetric_channel_bracket","asymmetric_bearing_cup","inclined_metrology_seat","shouldered_fixture_bolt","adjustable_support_assembly","cast_dual_rib_bearing_housing","stepped_l_window_plate","flange_adjustment_nut","tangent_arc_adjustment_cam","cantilever_bearing_roller_assembly","socket_shoulder_screw","fixture_pin_cross_hole","involute_spur_gear","slotted_adjustment_nut","asymmetric_bore_fork_support","adjustable_screw_support_assembly","split_tab_washer","adjustable_measurement_stop_assembly","rectangular_open_constant_gauge_rounded_tray_notch","inclined_through_bore_bushing_independent_flange_annular_groove","double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support","stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs","reuleaux_three_arc_asymmetric_bore_rotary_plate","stepped_pin_rotated_square_through_hole_open_end_rounded_slot","oblong_flange_eccentric_round_boss_local_sector_groove","exact_parabolic_saddle_two_unequal_lands_four_blind_bores","shaft_triangular_intermediate_stage_blind_axial_counterbore_groove","slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores","opposed_unequal_level_side_pockets_open_ramp_fixture_body","open_annular_sector_opposed_toroidal_flanged_lips","eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore","independent_dual_v_prism_integral_guide_assembly","noninvolute_analytic_circular_crest_straight_flank_sector","half_annular_insert_local_sector_recess_opposite_blind_holes","orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing","clipped_flange_nested_spherical_seat_three_true_countersinks","eccentric_rotated_elliptical_closed_variable_width_cam_groove","asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore","asymmetric_single_bend_tapered_fixture_plate","inclined_stopped_asymmetric_undercut_prismatic_guide","annular_flange_nut_unequal_same_end_slots_opposing_face_torus","opposed_dual_cone_shaft_open_round_end_keyway_relief","unequal_radius_z_offset_web_slot_open_notch","inclined_link_dual_nominal_vertical_rollers_assembly","internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot","shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad","asymmetric_stepped_semicircular_cover_opposite_blind_bores","removable_hinge_clamp_arm_mixed_ears_assembly","dual_open_cylindrical_segment_prismatic_key_oblique_pocket","spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread","serial_open_return_hem_cover","asymmetric_heptagon_flange_adapter_independent_crosschannels","stepped_annular_sector_whole_inclined_face","eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore","dual_nominal_bushing_jig_plate_assembly","six_tangent_arc_trilobed_inspection_shaft","asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall","semicircular_shroud_integral_flanges","involute_sector_asymmetric_mount","intersecting_blind_cylindrical_pockets_open_saddle_housing","asymmetric_t_head_fixture_bolt","dual_spherical_cap_inspection_plate","castellated_hex_nut","asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove","open_parabolic_track_independent_station_control_civilian_disk","asymmetric_hex_shaft_oblique_cross_bore_open_slot","unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing","round_rounded_rectangle_loft_guard","asymmetric_open_ring_two_ears","square_instrument_flange_closed_rounded_rectangular_groove","skew_stepped_rounded_channel_guide","analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange","polygon_socket_stepped_inspection_spindle","dual_crankshaft_distinct_cheeks","communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover","helical_involute_gear","asymmetric_insert_holder_conditional_screw","interleaved_tubular_knuckle_hinge_assembly","two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw","asymmetric_flanged_formed_instrument_cup","variable_pitch_cylindrical_compression_spring","semitubular_stepped_rivet","alternating_rounded_slots_civilian_collet","helical_lubrication_sleeve","noncollinear_three_center_packaging_cam","welded_fixture_bracket","keyed_dual_bush_sleeve_coupling_assembly","rotary_plate_two_true_arc_slots","asymmetric_dual_track_toroidal_guide_roller","circular_positioning_base_assembly","eccentric_tangent_cam","conical_adapter_two_radial_slots","asymmetric_oblique_ribbed_radial_cover","nested_stepped_sliding_carriage_assembly","rounded_window_hemisphere_pin","dual_radial_lubrication_adapter","three_bend_stepped_sheet_cover","opposed_unequal_end_slot_fixture_nut","fixture_square_end_spindle","asymmetric_bushed_pulley_shaft_assembly","asymmetric_orthogonal_ears_mounting_flange","blind_threaded_fixture_pin_two_grooves","inclined_blind_pocket_instrument_housing","asymmetric_wedge_two_normal_bores","fixture_adjustment_pin_screw","asymmetric_clamp_angle_fixture_assembly","nonparallel_integral_bent_bracket","asymmetric_dual_flat_inspection_support","eccentric_counterbore_instrument_flange","asymmetric_four_boss_bearing_cover","asymmetric_hollow_inspection_spindle","asymmetric_t_slot_nut","double_supported_bushed_roller_assembly","labyrinth_groove_sleeve","asymmetric_educational_straight_rack","unequal_angle_bent_cable_cover","internal_straight_spline_sleeve","asymmetric_milled_reducer_cover","asymmetric_double_groove_pulley","asymmetric_oblique_pocket_clamping_shoe","cast_offset_pocket_rib_housing","stopped_groove_stepped_guide_housing","spherical_alignment_washer"}

from recovered_profile_routes import PROFILES as RECOVERED_PROFILES
ROUTES.update(RECOVERED_PROFILES)
from new_wave_routes import PROFILES as NEW_WAVE_PROFILES
ROUTES.update(NEW_WAVE_PROFILES)
from third_wave_routes import PROFILES as THIRD_WAVE_PROFILES
ROUTES.update(THIRD_WAVE_PROFILES)
from fourth_wave_routes import PROFILES as FOURTH_WAVE_PROFILES
ROUTES.update(FOURTH_WAVE_PROFILES)
from fifth_wave_routes import ACTIVE_PROFILES as FIFTH_WAVE_PROFILES
ROUTES.update(FIFTH_WAVE_PROFILES)
from sixth_wave_routes import PROFILES as SIXTH_WAVE_PROFILES
ROUTES.update(SIXTH_WAVE_PROFILES)
from seventh_wave_routes import PROFILES as SEVENTH_WAVE_PROFILES
ROUTES.update(SEVENTH_WAVE_PROFILES)
from eighth_wave_routes import PROFILES as EIGHTH_WAVE_PROFILES
ROUTES.update(EIGHTH_WAVE_PROFILES)

def canonical(base,rel):
    if not isinstance(rel,str) or not rel.strip():
        raise ValueError("Пустой или нестроковый путь в реестре.")
    raw=Path(rel)
    if raw.is_absolute() or ".." in raw.parts:
        raise ValueError(f"Недопустимый путь реестра: {rel}")
    target=(base/raw).resolve()
    if not target.is_relative_to(base.resolve()) or not target.is_file():
        raise ValueError(f"Нет файла внутри пакета: {rel}")
    return target

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def validate(m,base):
    if set(m)!={"schema","target","sheets"} or m["schema"]!=1 or m["target"]!=500:
        raise ValueError("Неизвестный формат или цель реестра.")
    if not isinstance(m["sheets"],list) or not m["sheets"]:
        raise ValueError("Реестр должен содержать непустой список учебных листов.")
    ids,steps,pdfs=set(),set(),set()
    resolved=[]
    for row in m["sheets"]:
        expected={"id","profile","step","pdf","requirements","cad_sha256","pdf_sha256","requirements_sha256","status"}
        if set(row)!=expected or row["profile"] not in ROUTES or row["status"]!="training":
            raise ValueError("В корпус принимаются только зарегистрированные учебные профили.")
        r={**row}
        for path,hsh,seen in (("step","cad_sha256",steps),("pdf","pdf_sha256",pdfs),("requirements","requirements_sha256",None)):
            r[path]=canonical(base,row[path])
            actual=digest(r[path])
            if row[hsh]!=actual:
                raise ValueError(f"{row['id']}: изменились байты {path}, нужна повторная приёмка.")
            if seen is not None:
                if actual in seen:raise ValueError("Один STEP или PDF зарегистрирован дважды.")
                seen.add(actual)
        if row["id"] in ids:raise ValueError("Повтор обозначения в реестре.")
        ids.add(row["id"])
        req=json.loads(r["requirements"].read_text())
        if row["cad_sha256"]!=req.get("step_sha256",req.get("sha256")):
            raise ValueError(f"{row['id']}: требования ссылаются не на этот STEP.")
        if "designation" in req and row["id"]!=req["designation"]:
            raise ValueError("Обозначение в требованиях не совпадает с реестром.")
        # Нативные прототипы ещё привязаны к своим исходным протоколам.
        native={"native_shaft":"shaft","native_manifold":"housing"}
        if row["profile"] in native:
            prefix="demo-pair/"+native[row["profile"]]
            expected={"step":prefix+".step","requirements":prefix+".json","pdf":prefix+"/drawing.pdf"}
            if any(r[k]!=(base/"examples"/value).resolve() for k,value in expected.items()):
                raise ValueError("Нативному учебному приёмщику передан чужой пример.")
        elif any(not r[k].is_relative_to((base/"examples").resolve()) for k in ("pdf","step","requirements")):
            raise ValueError("Учебный пример должен находиться в папке examples.")
        step_name_ok = (r["step"].name.endswith(".step.gz") if row["profile"]=="two_gear_shaft"
                        else r["step"].suffix.lower() in {".step",".stp"})
        if not step_name_ok or r["pdf"].suffix.lower()!=".pdf" or r["requirements"].suffix.lower()!=".json":
            raise ValueError("Ожидаются STEP, PDF и JSON требований.")
        resolved.append(r)
    return resolved

def _geometry_process(base,row,lib,cad_python,folder):
    kind=row["profile"]
    if kind=="two_gear_shaft":
        from two_gear_shaft_sheet import unpack
        req=json.loads(row["requirements"].read_text())
        model=unpack(row["step"],folder/"shaft.step",req)
        cmd=[cad_python,str(base/"scripts/two_gear_shaft_geometry.py"),str(model),"--freecad-lib",str(lib)]
    elif kind=="slotted_plate":
        cmd=[cad_python,str(base/"scripts/slot_geometry.py"),"--freecad-lib",str(lib),
             "read",str(row["step"]),str(row["requirements"])]
    elif kind=="bearing_cup":
        cmd=[cad_python,str(base/"scripts/bearing_cup_geometry.py"),str(row["step"]),"--freecad-lib",str(lib)]
    elif kind in {"stepped_section","bent_section","polar_flange","eccentric_bush","conical_sleeve","straight_spline"}:
        cmd=[cad_python,str(base/f"scripts/{kind}_geometry.py"),str(row["step"]),"--freecad-lib",str(lib)]
    else:
        cmd=[cad_python,str(base/f"scripts/{kind}_geometry.py"),str(row["step"]),
             str(row["requirements"]),"--freecad-lib",str(lib)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=360 if kind=="two_gear_shaft" else 60)
    if p.returncode:raise ValueError((p.stderr or p.stdout)[-1500:])
    return json.loads(p.stdout)

def _run(base,script,*arguments,interpreter=sys.executable,timeout=100):
    p=subprocess.run([interpreter,str(base/script),*map(str,arguments)],capture_output=True,text=True,timeout=timeout)
    if p.returncode:
        raise ValueError(f"{script}: {(p.stdout+p.stderr)[-1800:]}")
    return p.stdout

def _measure_archived(row,base,lib,cad_python,folder):
    kind=row["profile"]
    from terminal_transition_gate import BINDINGS,validate as validate_terminal
    sid=row['id'].split('.')[-1]
    if sid in BINDINGS:validate_terminal(base,sid)
    if kind in EIGHTH_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/eighth_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=900))
    if kind in SEVENTH_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/seventh_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=900))
    if kind in SIXTH_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/sixth_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=900))
    if kind in FIFTH_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/fifth_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=600))
    if kind in FOURTH_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/fourth_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=600))
    if kind in THIRD_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/third_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=(900 if THIRD_WAVE_PROFILES[kind]['sid']=='0307' else 300)))
    if kind in NEW_WAVE_PROFILES:
        return json.loads(_run(base,'scripts/new_wave_pair.py',kind,row['step'],row['pdf'],row['requirements'],timeout=300))
    if kind in RECOVERED_PROFILES:
        return json.loads(_run(base,"scripts/recovered_profile_pair.py",kind,row["step"],row["pdf"],row["requirements"],timeout=240))
    if kind in {"asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp","blind_measuring_cup_flange_flat_partial_90_degree_internal_groove","offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes","wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket","asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats","civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances","asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread","civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat","face_cam_axially_varied_true_surface_different_heights","civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge","three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes","eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot","eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring","two_oblique_blind_channels_separate_curved_chamber_housing","civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces","civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate","civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads","lab_cover_fixture_ring_insert_three_fasteners_key_assembly","civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain","internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development","open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections","civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove","dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing","civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels","opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange","orthogonal_opposed_partial_bends_corner_relief_sensor_bracket","left_torsion_spring_unequal_tangent_legs","stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports","sample_support_fixture_assembly_two_distinct_posts_four_pins","stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views","civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes","crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail","symmetric_gauge_support_half_view_section_bottom_local","dual_oblique_rounded_slots_nested_step_civilian_inspection_plate","crossed_unequal_depth_open_stopped_grooves_inspection_block","flats_slotted_bushing","radial_ports_bushing","double_keyway_shaft","bend_window","asymmetric_t_slot","equal_bore_dual_fit","upright_full_cut","long_threaded_stud","v_block_relief","orthogonal_pocket_housing","fixture_flat_flange","asymmetric_channel_bracket","asymmetric_bearing_cup","inclined_metrology_seat","shouldered_fixture_bolt","adjustable_support_assembly","cast_dual_rib_bearing_housing","stepped_l_window_plate","flange_adjustment_nut","tangent_arc_adjustment_cam","cantilever_bearing_roller_assembly","socket_shoulder_screw","fixture_pin_cross_hole","involute_spur_gear","slotted_adjustment_nut","asymmetric_bore_fork_support","adjustable_screw_support_assembly","split_tab_washer","adjustable_measurement_stop_assembly","rectangular_open_constant_gauge_rounded_tray_notch","inclined_through_bore_bushing_independent_flange_annular_groove","double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support","stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs","reuleaux_three_arc_asymmetric_bore_rotary_plate","stepped_pin_rotated_square_through_hole_open_end_rounded_slot","oblong_flange_eccentric_round_boss_local_sector_groove","exact_parabolic_saddle_two_unequal_lands_four_blind_bores","shaft_triangular_intermediate_stage_blind_axial_counterbore_groove","slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores","opposed_unequal_level_side_pockets_open_ramp_fixture_body","open_annular_sector_opposed_toroidal_flanged_lips","eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore","independent_dual_v_prism_integral_guide_assembly","noninvolute_analytic_circular_crest_straight_flank_sector","half_annular_insert_local_sector_recess_opposite_blind_holes","orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing","clipped_flange_nested_spherical_seat_three_true_countersinks","eccentric_rotated_elliptical_closed_variable_width_cam_groove","asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore","asymmetric_single_bend_tapered_fixture_plate","inclined_stopped_asymmetric_undercut_prismatic_guide","annular_flange_nut_unequal_same_end_slots_opposing_face_torus","opposed_dual_cone_shaft_open_round_end_keyway_relief","unequal_radius_z_offset_web_slot_open_notch","inclined_link_dual_nominal_vertical_rollers_assembly","internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot","shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad","asymmetric_stepped_semicircular_cover_opposite_blind_bores","removable_hinge_clamp_arm_mixed_ears_assembly","dual_open_cylindrical_segment_prismatic_key_oblique_pocket","spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread","serial_open_return_hem_cover","asymmetric_heptagon_flange_adapter_independent_crosschannels","stepped_annular_sector_whole_inclined_face","eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore","dual_nominal_bushing_jig_plate_assembly","six_tangent_arc_trilobed_inspection_shaft","asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall","semicircular_shroud_integral_flanges","involute_sector_asymmetric_mount","intersecting_blind_cylindrical_pockets_open_saddle_housing","asymmetric_t_head_fixture_bolt","dual_spherical_cap_inspection_plate","castellated_hex_nut","asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove","open_parabolic_track_independent_station_control_civilian_disk","asymmetric_hex_shaft_oblique_cross_bore_open_slot","unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing","round_rounded_rectangle_loft_guard","asymmetric_open_ring_two_ears","square_instrument_flange_closed_rounded_rectangular_groove","skew_stepped_rounded_channel_guide","analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange","polygon_socket_stepped_inspection_spindle","dual_crankshaft_distinct_cheeks","communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover","helical_involute_gear","asymmetric_insert_holder_conditional_screw","interleaved_tubular_knuckle_hinge_assembly","two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw","asymmetric_flanged_formed_instrument_cup","variable_pitch_cylindrical_compression_spring","semitubular_stepped_rivet","alternating_rounded_slots_civilian_collet","helical_lubrication_sleeve","noncollinear_three_center_packaging_cam","welded_fixture_bracket","keyed_dual_bush_sleeve_coupling_assembly","rotary_plate_two_true_arc_slots","asymmetric_dual_track_toroidal_guide_roller","circular_positioning_base_assembly","eccentric_tangent_cam","conical_adapter_two_radial_slots","asymmetric_oblique_ribbed_radial_cover","nested_stepped_sliding_carriage_assembly","rounded_window_hemisphere_pin","dual_radial_lubrication_adapter","three_bend_stepped_sheet_cover","opposed_unequal_end_slot_fixture_nut","fixture_square_end_spindle","asymmetric_bushed_pulley_shaft_assembly","asymmetric_orthogonal_ears_mounting_flange","blind_threaded_fixture_pin_two_grooves","inclined_blind_pocket_instrument_housing","asymmetric_wedge_two_normal_bores","fixture_adjustment_pin_screw","asymmetric_clamp_angle_fixture_assembly","nonparallel_integral_bent_bracket","asymmetric_dual_flat_inspection_support","eccentric_counterbore_instrument_flange","asymmetric_four_boss_bearing_cover","asymmetric_hollow_inspection_spindle","asymmetric_t_slot_nut","double_supported_bushed_roller_assembly","labyrinth_groove_sleeve","asymmetric_educational_straight_rack","unequal_angle_bent_cable_cover","internal_straight_spline_sleeve","asymmetric_milled_reducer_cover","asymmetric_double_groove_pulley","asymmetric_oblique_pocket_clamping_shoe","cast_offset_pocket_rib_housing","stopped_groove_stepped_guide_housing","spherical_alignment_washer"}:
        # Изолированные фиксированные профили CadQuery; проверяется именно архивный STEP/PDF.
        return json.loads(_run(base,"scripts/occt_reference_pair.py",kind,row["step"],row["pdf"],row["requirements"],timeout=240 if kind=="involute_spur_gear" else 100))
    if kind in {"native_shaft","native_manifold"}:
        # Встроенный генератор нативных черновиков всё ещё имеет фиксированные fixtures.
        # Нельзя приписывать результат этой пары произвольному пути или изменённой ревизии.
        report=json.loads((row["pdf"].parent/"report.json").read_text())
        if (row["cad_sha256"]!=report.get("source_sha256") or
            row["pdf_sha256"]!=report.get("output_sha256",{}).get("drawing.pdf") or
            report.get("declared")!=json.loads(row["requirements"].read_text())):
            raise ValueError("Архив не совпадает с проверенным нативным протоколом.")
        return {"pdf_sha256":row["pdf_sha256"],"audit":"native_bound_fixture"}
    if kind=="section_rib":
        rebuilt_geometry=folder/"rib-geometry.json"
        _run(base,"scripts/rib_sections_cad.py",row["step"],"--requirements",row["requirements"],"--out",rebuilt_geometry,"--freecad-lib",lib,interpreter=cad_python)
        if json.loads(rebuilt_geometry.read_text())!=json.loads((row["pdf"].parent/"geometry.json").read_text()):
            raise ValueError("Геометрия и параметры разрезов не соответствуют текущим требованиям кронштейна.")
        audit=json.loads(_run(base,"scripts/rib_sheet_audit.py",row["pdf"]))
        _run(base,"scripts/dimension_closure.py",row["pdf"],"--out",folder/"rib.json")
        _run(base,"scripts/rebuild_rib_from_dimensions.py",folder/"rib.json",row["step"],folder/"rib-proof",
             "--freecad-lib",lib,interpreter=cad_python)
        rebuilt=json.loads((folder/"rib-proof/comparison.json").read_text())
        if rebuilt["pdf_sha256"]!=audit["pdf_sha256"] or rebuilt["reference_sha256"]!=row["cad_sha256"]:
            raise ValueError("Пересборка не подтверждает именно этот архив.")
        return {"pdf_sha256":audit["pdf_sha256"],"audit":"section_and_step_rebuild"}
    if kind=="reworked_assembly":
        from reworked_assembly_sheet import audit,draw,spec
        req=json.loads(row["requirements"].read_text())
        pdf,step=row["pdf"],row["step"]
        if pdf.parent!=step.parent or req.get("manufacturing_release_allowed") is not False:
            raise ValueError("Стадии СБ и спецификация должны составлять учебный комплект.")
        blankspec=canonical(base,str(pdf.with_name("specification.pdf").relative_to(base)))
        before=canonical(base,str(step.with_name("blank.step").relative_to(base)))
        if (blankspec!=pdf.with_name("specification.pdf") or before!=step.with_name("blank.step")
                or digest(blankspec)!=req["specification_sha256"] or digest(before)!=req["blank_sha256"]):
            raise ValueError("Связанные спецификация или ранний STEP изменились.")
        cad=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(pdf,blankspec,req)
        d,b=folder/"drawing.pdf",folder/"specification.pdf"
        draw(d,req);spec(b,req)
        if digest(d)!=evidence["pdf_sha256"] or digest(b)!=evidence["specification_sha256"]:
            raise ValueError("СБ или спецификация отличаются от повторной сборки.")
        # Геометрия подтверждена двусторонним B-Rep сравнением с одним учебным телом.
        return dict(evidence,audit="reopened_stage_pair_and_pdf",cad=cad,
                    shape_signature="reworked_assembly_fixed_nominal_v1")
    if kind=="grouped_plate":
        from grouped_plate_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        step=row["step"]
        mirror=canonical(base,str(step.with_name("mirror.step").relative_to(base)))
        if (row["pdf"].parent!=step.parent or mirror!=step.with_name("mirror.step")
                or digest(mirror)!=req["mirror_sha256"]):
            raise ValueError("Не подтверждён зеркальный STEP того же комплекта.")
        cad=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],cad,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Групповой А2 отличается от повторной сборки.")
        return dict(evidence,audit="two_reopened_step_and_group_matrix",cad=cad,
                    shape_signature="grouped_plate_fixed_nominals_v1")
    if kind=="inclined_window":
        from inclined_window_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Разрез наклонного окна отличается от повторной сборки.")
        return dict(evidence,audit="reopened_inclined_window_and_section",cad=g,
                    shape_signature="inclined_window_fixed_nominal_v1")
    if kind=="selective_support":
        from selective_support_sheet import audit,draw,spec
        req=json.loads(row["requirements"].read_text())
        pdf,step=row["pdf"],row["step"]
        if pdf.parent!=step.parent or req.get("manufacturing_release_allowed") is not False:
            raise ValueError("СБ, STEP и спецификация должны составлять учебный комплект.")
        bom=canonical(base,str(pdf.with_name("specification.pdf").relative_to(base)))
        if bom!=pdf.with_name("specification.pdf") or digest(bom)!=req["specification_sha256"]:
            raise ValueError("Изменилась связанная спецификация.")
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(pdf,bom,g,req)
        d,b=folder/"drawing.pdf",folder/"specification.pdf"
        draw(d,g,req);spec(b,req)
        if digest(d)!=evidence["pdf_sha256"] or digest(b)!=evidence["specification_sha256"]:
            raise ValueError("СБ подбора или спецификация не воспроизводятся.")
        return dict(evidence,audit="reopened_installed_variant_and_linked_bom",cad=g,
                    shape_signature="selective_support_fixed_variant_v1")
    if kind=="balanced_rotor":
        from balanced_rotor_sheet import audit,draw
        from two_plane_balance import evaluate
        req=json.loads(row["requirements"].read_text())
        protocol=canonical(base,str(row["pdf"].with_name("protocol.json").relative_to(base)))
        if protocol!=row["pdf"].with_name("protocol.json") or digest(protocol)!=req["protocol_sha256"]:
            raise ValueError("Изменился связанный учебный протокол балансировки.")
        sample=json.loads(protocol.read_text())
        if sample.get("synthetic") is not True:
            raise ValueError("Протокол не объявлен учебным.")
        outcomes={}
        for case in sample["cases"]:
            r=evaluate(req["balance"],case["observation"])
            if r["status"]!=case["expected"] or r["release_allowed"] is not False:
                raise ValueError("Решение по учебному вектору изменилось.")
            outcomes[case["id"]]=r["status"]
        if len(outcomes)!=4:
            raise ValueError("Неполный контрольный протокол.")
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Лист ротора и плоскости не воспроизводятся.")
        return dict(evidence,audit="reopened_rotor_two_plane_balance",cad=g,protocol=outcomes,
                    shape_signature="balanced_rotor_fixed_nominal_v1")
    if kind=="slot_datum_plate":
        from slot_datum_plate_sheet import audit,draw
        from slot_datum_plate_protocol import audit as protocol_audit
        req=json.loads(row["requirements"].read_text())
        pdf,step=row["pdf"],row["step"]
        protocol=canonical(base,str(pdf.with_name("protocol.json").relative_to(base)))
        if pdf.parent!=step.parent or protocol!=pdf.with_name("protocol.json"):
            raise ValueError("PLATE_PACKAGE_ASSOCIATION")
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(pdf,g,req)
        regenerated=folder/"drawing.pdf"
        draw(regenerated,g,req)
        if digest(regenerated)!=evidence["pdf_sha256"]:raise ValueError("PLATE_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_slot_and_shared_setup",cad=g,
                    protocol=protocol_audit(protocol,req),
                    shape_signature="slot_datum_plate_fixed_nominal_v1")
    if kind=="back_counterbore":
        from back_counterbore_sheet import audit,draw
        from back_counterbore_protocol import audit as setup_audit
        req=json.loads(row["requirements"].read_text())
        pdf,step=row["pdf"],row["step"]
        protocol=canonical(base,str(pdf.with_name("protocol.json").relative_to(base)))
        if pdf.parent!=step.parent or pdf.parent!=row["requirements"].parent:
            raise ValueError("COUNTERBORE_PACKAGE")
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(pdf,g,req)
        regenerated=folder/"drawing.pdf"
        draw(regenerated,g,req)
        if digest(regenerated)!=evidence["pdf_sha256"]:
            raise ValueError("COUNTERBORE_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_back_counterbore",cad=g,
                    protocol=setup_audit(protocol,req),
                    shape_signature="back_counterbore_fixed_nominal_v1")
    if kind=="blind_depth_plate":
        from blind_depth_plate_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("DEPTH_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_blind_depth_address",cad=g,
                    shape_signature="blind_depth_plate_fixed_nominal_v1")
    if kind=="indexed_flats":
        from indexed_flats_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("INDEXED_FLATS_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_indexed_flat_sides",cad=g,
                    shape_signature="indexed_flats_fixed_nominal_v1")
    if kind=="cross_channel":
        from cross_channel_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("HYDRO_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_cross_channel_topology_and_pdf",cad=g,
                    shape_signature="cross_channel_fixed_nominal_v1")
    if kind=="inclined_bores":
        from inclined_bores_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("INCLINED_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_inclined_bore_addresses_and_geometry",cad=g,
                    shape_signature="inclined_bores_fixed_nominal_v1")
    if kind=="double_eccentric":
        from double_eccentric_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("ECC_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_double_eccentric_phase_and_address",
                    shape_signature="double_eccentric_shaft_v1",cad=g)
    if kind=="island_pocket":
        from island_pocket_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("ISLAND_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_recessed_island_and_blind_bore",
                    shape_signature="recessed_island_blind_bore_v1")
    if kind=="ramp_pocket":
        from ramp_pocket_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("RAMP_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_ramp_floor_addresses",
                    shape_signature="ramp_rounded_pocket_v1")
    if kind=="coating_address":
        from coating_address_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("COATING_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_coating_address",
                    shape_signature="coating_address_pocket_two_bores_v1")
    if kind=="opposed_bores":
        from opposed_bores_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("BORE_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps(g["section"],separators=(",",":")).encode()).hexdigest()
        return dict(evidence,audit="reopened_opposed_blind_bores_and_web",shape_signature=sig)
    if kind=="opposite_cones":
        from opposite_cones_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("CONE_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps([g["volume"],g["features"]],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_opposite_face_cones",shape_signature=sig)
    if kind=="split_instrument_holder":
        from split_instrument_holder_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("HOLDER_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps([g["volume"],g["sections"]],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_split_holder_two_jaw_sections",
                    shape_signature=sig)
    if kind=="keyed_ring":
        from keyed_ring_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("RING_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps(g["holes"],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_keyed_ring_phase_cut_and_mouth",
                    shape_signature=sig)
    if kind=="external_insert":
        from external_insert_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("MEC022_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps(g["holes"],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_external_insert_addresses_and_source_requirements",
                    shape_signature=sig)
    if kind=="external_upright":
        from external_upright_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("MEC003_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps(g["axes"],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_external_upright_addresses_and_source_requirements",
                    shape_signature=sig)
    if kind=="external_adapter":
        from external_adapter_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("MEC_PDF_REPRODUCIBILITY")
        sig=sha256(json.dumps([g["holes"],g["cones"]],sort_keys=True).encode()).hexdigest()
        return dict(evidence,audit="reopened_external_adapter_addresses_and_source_requirements",
                    shape_signature=sig)
    if kind=="leaf_spring":
        from leaf_spring_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("SPRING_PDF_REPRODUCIBILITY")
        return dict(evidence,audit="reopened_leaf_spring_free_shape_fixture_and_force_bands",
                    shape_signature="leaf_spring_fixed_nominal_v1")
    if kind=="seal_journal":
        from seal_journal_measure import evaluate
        from seal_journal_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        pdf,step=row["pdf"],row["step"]
        protocol=canonical(base,str(pdf.with_name("protocol.json").relative_to(base)))
        if pdf.parent!=step.parent or protocol!=pdf.with_name("protocol.json") or digest(protocol)!=req["protocol_sha256"]:
            raise ValueError("Не подтверждён протокол макроследа той же ревизии.")
        data=json.loads(protocol.read_text())
        expected={"rings":"within","positive":"outside","negative":"outside","partial":"not_established"}
        if data.get("synthetic") is not True or [c["id"] for c in data["cases"]]!=list(expected):
            raise ValueError("Неполный учебный протокол макроследа.")
        outcomes={}
        for case in data["cases"]:
            r=evaluate(case["observation"])
            if r["status"]!=case["expected"] or r["status"]!=expected[case["id"]] or r["release_allowed"] is not False:
                raise ValueError("Изменился результат оценки макроследа.")
            outcomes[case["id"]]=r
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(pdf,g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("А3 вала под манжету не воспроизводится.")
        return dict(evidence,audit="reopened_seal_journal_and_separate_synthetic_lead_map",
                    shape_signature="seal_journal_fixed_nominal_v1",cad=g,protocol=outcomes)
    if kind=="runout_shaft":
        from runout_shaft_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Лист вала с кругом контроля не воспроизводится.")
        return dict(evidence,audit="reopened_face_and_neck_with_runout_path",cad=g,
                    shape_signature="runout_shaft_fixed_nominal_v1")
    if kind=="matched_guide":
        from matched_guide_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Лист с совместной обработкой отличается от повторной сборки.")
        return dict(evidence,audit="reopened_two_halves_one_joint_bore",cad=g,
                    shape_signature="matched_guide_two_halves_one_bore_v1")
    if kind=="mmc_shoe":
        from mmc_shoe_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Разрез с крепёжным отверстием и знаком Ⓜ отличается от сборки.")
        return dict(evidence,audit="reopened_brep_with_feature_mmc_binding",cad=g,
                    shape_signature="mmc_shoe_fixed_nominal_v1")
    if kind=="cz_beam":
        from cz_beam_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Разрез с CZ и таблицами отличается от повторной сборки.")
        return dict(evidence,audit="reopened_brep_three_surfaces_and_cz",cad=g,
                    shape_signature="cz_beam_fixed_nominal_v1")
    if kind=="partial_datum":
        from partial_datum_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Разрез с ограниченной базой отличается от повторной сборки.")
        return dict(evidence,audit="reopened_brep_and_partial_datum_binding",cad=g,
                    shape_signature="partial_datum_fixed_nominal_v1")
    if kind=="z_bracket":
        from z_bracket_flat import audit as flat_audit
        from z_bracket_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        flat=row["step"].with_name("layout.dxf")
        if (row["pdf"].parent!=row["step"].parent or row["requirements"].parent!=flat.parent
                or canonical(base,str(flat.relative_to(base)))!=flat
                or digest(flat)!=req["dxf_sha256"]):
            raise ValueError("DXF не принадлежит проверяемой ревизии Z-кронштейна.")
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Лист Z-кронштейна отличается от повторной сборки.")
        return dict(evidence,audit="reopened_z_bracket_pdf_step_and_dxf",cad=g,
                    flat=flat_audit(flat,req["k_factors"]),shape_signature="z_bracket_fixed_nominal_v1")
    if kind=="honed_sleeve":
        from honed_sleeve_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        g=_geometry_process(base,row,lib,cad_python,folder)
        evidence=audit(row["pdf"],g,req)
        candidate=folder/"drawing.pdf"
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Разрез и схемы поясков отличаются от повторной сборки.")
        return dict(evidence,audit="reopened_bands_and_signed_texture_schematic",cad=g,
                    shape_signature="honed_sleeve_fixed_nominal_v1")

    g=_geometry_process(base,row,lib,cad_python,folder)
    candidate=folder/"layout.pdf"
    if kind=="slotted_plate":
        from slot_sheet import draw,audit
        evidence=audit(row["pdf"],g,draw(candidate,g))
        signature=[g["dimensions_mm"],g["features"]]
    elif kind=="pocket":
        from pocket_sheet import draw,audit
        evidence=audit(row["pdf"],g,draw(candidate,g))
        signature=g["dimensions_mm"]
    elif kind=="flange":
        from flange_sheet import drawing,check
        evidence=check(row["pdf"],g,drawing(candidate,g))
        signature=[g["diameters"],g["total"],g["plate"],g["hole_centers"]]
    elif kind=="bearing_cup":
        from bearing_cup_sheet import drawing,verify
        req=json.loads(row["requirements"].read_text())
        if (row["id"]!="СПУРВ.0018" or req.get("drawing_profile")!="bearing_cup_a2_v1"
                or req.get("drawing_revision")!="03" or req["step_sha256"]!=g["step_sha256"]):
            raise ValueError("Эта учебная приёмка закреплена за одним стаканом.")
        evidence=verify(row["pdf"],g,drawing(candidate,g))
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый лист отличается от повторной сборки по проверенному STEP.")
        signature=[g[k] for k in ("rear","front","small","seat","groove","st","fl","g0","g1","end","h","p")]
    elif kind=="stepped_section":
        from stepped_section_sheet import draw,audit
        req=json.loads(row["requirements"].read_text())
        draw(candidate,g,req)
        evidence=audit(row["pdf"],g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый А2 отличается от повторной сборки.")
        signature=[g["size_mm"],g["ports"]]
    elif kind=="bent_section":
        from bent_section_audit import audit
        from bent_section_sheet import draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый ломаный разрез А2 отличается от повторной сборки.")
        signature=[g[k] for k in ("radius","top","axes","ports")]
    elif kind=="polar_flange":
        from polar_flange_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый фланец А2 отличается от повторной сборки.")
        signature=[g[k] for k in ("diameter","height","central","pin","pin_diameter","outer","inner")]
    elif kind=="eccentric_bush":
        from eccentric_bush_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённая эксцентриковая втулка отличается от повторной сборки.")
        signature=g["size"]
    elif kind=="conical_sleeve":
        from conical_sleeve_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый лист конуса отличается от повторной сборки.")
        signature=g["size"]
    elif kind=="dovetail_guide":
        from dovetail_guide_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённая направляющая отличается от повторной сборки.")
        signature=[g["a"],g["b"],g["cylinders"]]
    elif kind=="two_gear_shaft":
        from two_gear_shaft_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Сохранённый двухвенцовый вал отличается от пересборки.")
        signature=[g["axial"],g["journals"],[g["rims"][t]["hand"] for t in ("А","Б")]]
    elif kind=="straight_spline":
        from straight_spline_sheet import audit,draw
        req=json.loads(row["requirements"].read_text())
        evidence=audit(row["pdf"],g,req)
        draw(candidate,g,req)
        if digest(candidate)!=evidence["pdf_sha256"]:
            raise ValueError("Шлицевой вал отличается от повторной сборки.")
        signature=[g["axial"],g["edges"],g["diameters"]]
    else:raise ValueError(f"Нет приёмщика {kind}.")
    evidence["audit"]="stored_pdf_and_step"
    evidence["shape_signature"]=sha256(json.dumps(signature,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return evidence

def checked(m,base,lib,cad_python):
    from slot_sheet import BindingError

    entries=validate(m,base)
    sheets=[]; shapes=set()
    native=any(r["profile"] in {"native_shaft","native_manifold"} for r in entries)
    error_native=None
    if native:
        try:
            _run(base,"tests/demo_pair.py",lib,interpreter=cad_python)
            _run(base,"tests/sheet_readability.py")
        except (ValueError,OSError,subprocess.TimeoutExpired) as exc:error_native=str(exc)
    with tempfile.TemporaryDirectory() as work:
        for i,row in enumerate(entries):
            begun=time.monotonic()
            result={k:row[k] for k in ("id","profile","pdf_sha256")}
            try:
                if row["profile"] in {"native_shaft","native_manifold"} and error_native:
                    raise ValueError(error_native)
                folder=Path(work)/str(i);folder.mkdir()
                # Width norm is independent from template hashes and CAD reconstruction.
                width_evidence=None
                from pdf_section_line_weights import PROFILES as WIDTH_PROFILES,audit as section_width_audit
                sid=row["id"].removeprefix("СПУРВ.")
                if sid in WIDTH_PROFILES:
                    width_evidence=section_width_audit(row["pdf"],sid)
                    if width_evidence["findings"]:
                        raise ValueError("SECTION_LINE_WEIGHTS: "+json.dumps(width_evidence["findings"],ensure_ascii=False))
                native_style_evidence=None
                if row["profile"]=="native_manifold" and sid=="0011":
                    from native_housing_pdf_style import audit as native_style_audit
                    native_style_evidence=native_style_audit(row["pdf"])
                    if native_style_evidence["findings"]:raise ValueError("NATIVE_HOUSING_PDF_STYLE: "+json.dumps(native_style_evidence["findings"],ensure_ascii=False))
                evidence=_measure_archived(row,base,lib,cad_python,folder)
                if native_style_evidence is not None:evidence["native_pdf_style"]=native_style_evidence["roles"]
                if width_evidence is not None:evidence["section_line_weights"]=width_evidence["sections"]
                if evidence.get("pdf_sha256")!=row["pdf_sha256"]:
                    raise ValueError("Аудитор не подтвердил хеш хранимого PDF.")
                if sig:=evidence.get("shape_signature"):
                    k=(row["profile"],sig)
                    if k in shapes:raise ValueError("Номинальная геометрия уже зарегистрирована под другим номером.")
                    shapes.add(k)
                # Independent screening output remains separate from profile
                # acceptance. The absence of text flags never approves ЕСКД.
                from pdf_text_normcheck import inspect as text_screen
                result.update(status="passed",evidence=evidence,normative_screen={
                    "scope":"selected text rules, context review required",
                    "findings":text_screen(row["pdf"]),"complete_normative_review":False})
            except BindingError as exc:
                result.update(status="blocked",reason=str(exc),findings=[exc.finding])
            except (ValueError,TypeError,KeyError,OSError,EOFError,subprocess.TimeoutExpired) as exc:
                result.update(status="blocked",reason=str(exc))
            result["elapsed_ms"]=round((time.monotonic()-begun)*1000)
            sheets.append(result)
    return {"target":m["target"],"verified_training_sheets":sum(r["status"]=="passed" for r in sheets),
            "sheets":sheets,"manufacturing_release_allowed":False,
            "normative_screen_flag_count":sum(len(r.get("normative_screen",{}).get("findings",[])) for r in sheets),
            "complete_normative_review":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--manifest",type=Path,default=ROOT/"examples/corpus-v1.json")
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--cad-python",default="/usr/bin/python3")
    p=cli.parse_args()
    try:out=checked(json.loads(p.manifest.read_text()),ROOT,p.freecad_lib,p.cad_python)
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as exc:cli.exit(2,f"Корпус не принят: {exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if any(row["status"]!="passed" for row in out["sheets"]):raise SystemExit(2)
