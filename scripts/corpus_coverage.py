"""Planning taxonomy, not proof of geometry or released drawings."""
import json,sys
from pathlib import Path
CATEGORIES={
 'fasteners':(55,'Болты, шпильки, гайки, шайбы, штифты'),
 'shafts':(60,'Валы, шпиндели, ролики, оси'),
 'bushings':(55,'Втулки, стаканы, опоры подшипников, уплотнения'),
 'flanges':(45,'Фланцы, кольца, переходники'),
 'fixtures':(85,'Плиты, направляющие, башмаки, кронштейны, оснастка'),
 'housings':(65,'Корпуса, крышки, отливки, коллекторы'),
 'sheet_metal':(45,'Листовые, гибка, сварные детали'),
 'kinematic':(45,'Шестерни, шлицы, кулачки, пружины'),
 'assemblies':(45,'Сборочные узлы и связанные спецификации')
}
PROFILE_CATEGORIES={}
for cat,group in {
  'fasteners':'asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove long_threaded_stud shouldered_fixture_bolt flange_adjustment_nut socket_shoulder_screw fixture_pin_cross_hole slotted_adjustment_nut split_tab_washer spherical_alignment_washer asymmetric_t_slot_nut fixture_adjustment_pin_screw blind_threaded_fixture_pin_two_grooves opposed_unequal_end_slot_fixture_nut rounded_window_hemisphere_pin semitubular_stepped_rivet asymmetric_open_ring_two_ears castellated_hex_nut asymmetric_t_head_fixture_bolt spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad annular_flange_nut_unequal_same_end_slots_opposing_face_torus eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore stepped_pin_rotated_square_through_hole_open_end_rounded_slot stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs',
  'shafts':'eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats native_shaft runout_shaft balanced_rotor indexed_flats double_eccentric double_keyway_shaft asymmetric_hollow_inspection_spindle asymmetric_dual_flat_inspection_support fixture_square_end_spindle asymmetric_dual_track_toroidal_guide_roller two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw dual_crankshaft_distinct_cheeks polygon_socket_stepped_inspection_spindle asymmetric_hex_shaft_oblique_cross_bore_open_slot six_tangent_arc_trilobed_inspection_shaft opposed_dual_cone_shaft_open_round_end_keyway_relief asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore shaft_triangular_intermediate_stage_blind_axial_counterbore_groove',
  'bushings':'internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels blind_measuring_cup_flange_flat_partial_90_degree_internal_groove bearing_cup eccentric_bush conical_sleeve honed_sleeve seal_journal opposed_bores flats_slotted_bushing radial_ports_bushing asymmetric_bearing_cup labyrinth_groove_sleeve dual_radial_lubrication_adapter conical_adapter_two_radial_slots helical_lubrication_sleeve alternating_rounded_slots_civilian_collet unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot half_annular_insert_local_sector_recess_opposite_blind_holes slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores inclined_through_bore_bushing_independent_flange_annular_groove',
  'flanges':'civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange flange polar_flange external_adapter keyed_ring opposite_cones fixture_flat_flange eccentric_counterbore_instrument_flange asymmetric_orthogonal_ears_mounting_flange analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange square_instrument_flange_closed_rounded_rectangular_groove round_rounded_rectangle_loft_guard asymmetric_heptagon_flange_adapter_independent_crosschannels clipped_flange_nested_spherical_seat_three_true_countersinks oblong_flange_eccentric_round_boss_local_sector_groove',
  'fixtures':'civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail symmetric_gauge_support_half_view_section_bottom_local dual_oblique_rounded_slots_nested_step_civilian_inspection_plate crossed_unequal_depth_open_stopped_grooves_inspection_block section_rib pocket slotted_plate stepped_section bent_section dovetail_guide grouped_plate inclined_window partial_datum mmc_shoe selective_support slot_datum_plate blind_depth_plate inclined_bores external_upright external_insert split_instrument_holder coating_address ramp_pocket island_pocket asymmetric_t_slot equal_bore_dual_fit upright_full_cut v_block_relief inclined_metrology_seat stepped_l_window_plate asymmetric_bore_fork_support asymmetric_oblique_pocket_clamping_shoe asymmetric_wedge_two_normal_bores rotary_plate_two_true_arc_slots open_parabolic_track_independent_station_control_civilian_disk asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove dual_spherical_cap_inspection_plate dual_open_cylindrical_segment_prismatic_key_oblique_pocket inclined_stopped_asymmetric_undercut_prismatic_guide',
  'housings':'civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads two_oblique_blind_channels_separate_curved_chamber_housing dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes native_manifold back_counterbore cross_channel orthogonal_pocket_housing cast_dual_rib_bearing_housing stopped_groove_stepped_guide_housing cast_offset_pocket_rib_housing asymmetric_milled_reducer_cover asymmetric_four_boss_bearing_cover inclined_blind_pocket_instrument_housing asymmetric_oblique_ribbed_radial_cover communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover skew_stepped_rounded_channel_guide intersecting_blind_cylindrical_pockets_open_saddle_housing asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall stepped_annular_sector_whole_inclined_face asymmetric_stepped_semicircular_cover_opposite_blind_bores orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing opposed_unequal_level_side_pockets_open_ramp_fixture_body exact_parabolic_saddle_two_unequal_lands_four_blind_bores double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support',
  'sheet_metal':'civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge orthogonal_opposed_partial_bends_corner_relief_sensor_bracket z_bracket cz_beam bend_window asymmetric_channel_bracket unequal_angle_bent_cable_cover nonparallel_integral_bent_bracket three_bend_stepped_sheet_cover asymmetric_flanged_formed_instrument_cup semicircular_shroud_integral_flanges serial_open_return_hem_cover unequal_radius_z_offset_web_slot_open_notch asymmetric_single_bend_tapered_fixture_plate open_annular_sector_opposed_toroidal_flanged_lips rectangular_open_constant_gauge_rounded_tray_notch',
  'kinematic':'face_cam_axially_varied_true_surface_different_heights left_torsion_spring_unequal_tangent_legs two_gear_shaft straight_spline leaf_spring tangent_arc_adjustment_cam involute_spur_gear asymmetric_double_groove_pulley internal_straight_spline_sleeve asymmetric_educational_straight_rack eccentric_tangent_cam noncollinear_three_center_packaging_cam variable_pitch_cylindrical_compression_spring helical_involute_gear involute_sector_asymmetric_mount eccentric_rotated_elliptical_closed_variable_width_cam_groove noninvolute_analytic_circular_crest_straight_flank_sector reuleaux_three_arc_asymmetric_bore_rotary_plate',
  'assemblies':'civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain lab_cover_fixture_ring_insert_three_fasteners_key_assembly sample_support_fixture_assembly_two_distinct_posts_four_pins reworked_assembly matched_guide adjustable_support_assembly cantilever_bearing_roller_assembly adjustable_screw_support_assembly adjustable_measurement_stop_assembly double_supported_bushed_roller_assembly asymmetric_clamp_angle_fixture_assembly asymmetric_bushed_pulley_shaft_assembly nested_stepped_sliding_carriage_assembly circular_positioning_base_assembly keyed_dual_bush_sleeve_coupling_assembly welded_fixture_bracket interleaved_tubular_knuckle_hinge_assembly asymmetric_insert_holder_conditional_screw dual_nominal_bushing_jig_plate_assembly removable_hinge_clamp_arm_mixed_ears_assembly inclined_link_dual_nominal_vertical_rollers_assembly independent_dual_v_prism_integral_guide_assembly',
}.items():
 for p in group.split():
    if p in PROFILE_CATEGORIES:raise ValueError('duplicate classification')
    PROFILE_CATEGORIES[p]=cat
from recovered_profile_routes import PROFILES as RECOVERED_PROFILES
for profile, meta in RECOVERED_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES: raise ValueError("duplicate or unknown recovered classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from new_wave_routes import PROFILES as NEW_WAVE_PROFILES
for profile, meta in NEW_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES: raise ValueError("duplicate or unknown new wave classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from third_wave_routes import PROFILES as THIRD_WAVE_PROFILES
for profile, meta in THIRD_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES: raise ValueError("duplicate or unknown third wave classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from fourth_wave_routes import PROFILES as FOURTH_WAVE_PROFILES
for profile, meta in FOURTH_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES: raise ValueError("duplicate or unknown fourth wave classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from fifth_wave_routes import ACTIVE_PROFILES as FIFTH_WAVE_PROFILES
for profile, meta in FIFTH_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES: raise ValueError("duplicate or unknown fifth wave classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from sixth_wave_routes import PROFILES as SIXTH_WAVE_PROFILES
for profile,meta in SIXTH_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta["category"] not in CATEGORIES:raise ValueError("duplicate or unknown sixth wave classification")
    PROFILE_CATEGORIES[profile]=meta["category"]

from seventh_wave_routes import PROFILES as SEVENTH_WAVE_PROFILES
for profile,meta in SEVENTH_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta['category'] not in CATEGORIES:raise ValueError('duplicate or unknown seventh wave classification')
    PROFILE_CATEGORIES[profile]=meta['category']

from eighth_wave_routes import PROFILES as EIGHTH_WAVE_PROFILES
for profile,meta in EIGHTH_WAVE_PROFILES.items():
    if profile in PROFILE_CATEGORIES or meta['category'] not in CATEGORIES:raise ValueError('duplicate or unknown eighth wave classification')
    PROFILE_CATEGORIES[profile]=meta['category']

def coverage(manifest,report=None):
    if sum(t for t,_ in CATEGORIES.values())!=manifest['target']:raise ValueError('target mismatch')
    rows=manifest['sheets']
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('duplicate id')
    if report:
        if report['target']!=manifest['target'] or report['manufacturing_release_allowed'] is not False:raise ValueError('wrong report')
        passed={r['id']:r['pdf_sha256'] for r in report['sheets'] if r['status']=='passed'}
        if len(passed)!=report['verified_training_sheets']:raise ValueError('count mismatch')
        if any(not any(r['id']==k and r['pdf_sha256']==v for r in rows) for k,v in passed.items()):raise ValueError('report revision mismatch')
    else:passed=None
    cats={k:{'label':label,'target':target,'registered':0,'verified':0 if passed is not None else None} for k,(target,label) in CATEGORIES.items()}
    unknown=[]
    for row in rows:
        k=PROFILE_CATEGORIES.get(row['profile'])
        if k is None:unknown.append(row['id']);continue
        cats[k]['registered']+=1
        if passed is not None and row['id'] in passed:cats[k]['verified']+=1
    for v in cats.values():v['remaining_target']=max(0,v['target']-(v['verified'] if passed is not None else v['registered']))
    return {'scope':'portfolio planning only, independent verification report required for checked counts','target':manifest['target'],'registered':len(rows),'verified':len(passed) if passed is not None else None,'categories':cats,'unclassified':unknown}
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    result=coverage(json.loads((root/'examples/corpus-v1.json').read_text()),json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else None)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result['unclassified']:raise SystemExit(2)
