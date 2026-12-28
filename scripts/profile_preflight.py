"""Маршрут по заявленным признакам; не классификатор STEP и не выпуск КД."""
import argparse
import json
from fixed_reference_guard_0249 import route_fixed_reference

# Признаки семейства не заменяют его геометрический входной контроль.
PROFILES={
    "shaft":("draft","references/shaft.md",{"solid","stepped_cylinders","end_chamfers_45","ring_groove","fit_bands"}),
    "bushing":("draft","references/local-run.md",{"solid","coaxial_through_bore","counterbore","bore_fit"}),
    "flange":("draft","references/flange.md",{"solid","coaxial_hub","through_bore","single_equal_bolt_circle"}),
    "plate":("geometry","references/prismatic.md",{"solid","rectangular_outline","vertical_pocket","straight_slot","vertical_holes"}),
    "bracket":("reference","references/rib-sections.md",{"solid","longitudinal_rib","transverse_rib"}),
    "housing":("reference","references/gearbox.md",{"solid","casting_machined","coaxial_seats","offset_section"}),
    "manifold":("experimental","references/housing.md",{"solid","orthogonal_channels","intersecting_channels","blind_counterbore"}),
    "thread":("reference","references/blind-thread.md",{"solid","blind_thread","plain_hole"}),
    "keyway_spline":("manual","references/machining-coverage.md",set()),
    "gear":("manual","references/machining-coverage.md",set()),
    "grinding_honing":("manual","references/machining-coverage.md",set()),
    "edm":("manual","references/machining-coverage.md",set()),
    "angled_polar":("comparison","references/argon-work-drawing.md",{"angled_hole"}),
    "assembly":("reference","references/assembly.md",{"assembly","roller_support_bom"}),
    "special":("manual","references/machining-coverage.md",set()),
}

SLOT_DATUM_MMC_MARKS={"datum_slot_mmc","shared_position_group_mmc"}
SLOT_DATUM_PLATE={
    "solid","rectangular_outline","straight_rounded_slot","through_holes",
    "lower_counterbores","rear_ledge",
}|SLOT_DATUM_MMC_MARKS


def slot_datum_plate_route(feature_set):
    # Семантические коды добавляет вызывающая сторона после проверки рамки,
    # не классификатор геометрии, OCR или этот предварительный фильтр.
    missing=sorted(SLOT_DATUM_PLATE-feature_set)
    extra=sorted(feature_set-SLOT_DATUM_PLATE)
    return {
        "family":"plate","route":"manual" if missing or extra else "reference",
        "profile_reference":"references/slot-datum-group.md",
        "unhandled_features":extra,"missing_required_features":missing,
        "auto_draft_candidate":False,"release_allowed":False,
        "next_check":(
            "Сверить общую рамку, обе ячейки Ⓜ и ревизию требований со STEP. "
            "Различить подтверждённое отсутствие знака и неразборчивую ячейку; "
            "до уточнения или проверки лишних признаков оставить ручной маршрут."
            if missing or extra else
            "Использовать СПУРВ.0040 только как эталон проверки; сверить общую рамку, "
            "обе ячейки Ⓜ и ревизию требований со STEP. Не генерировать лист этим маршрутом."
        ),
    }


UPRIGHT_CUT_REF={"solid","rectangular_outline","rear_upright_full_cut","upper_counterbore","through_vertical_seat","bottom_entry_chamfer","two_mount_holes","blind_side_thread","confirmed_thread_extent","conical_drill_bottom"}
EQUAL_BORE_REF={"solid","rectangular_outline","equal_nominal_seats","distinct_confirmed_fits","opposite_counterbore_entries","different_counterbore_depths","through_holes","opposite_entry_chamfers","confirmed_roughness"}
T_SLOT_REF={"solid","rectangular_outline","through_asymmetric_t_slot","distinct_mouth_undercut_offsets","mouth_chamfers","lower_counterbores","through_holes","confirmed_mouth_fit"}
BEND_WINDOW_REF={"solid","sheet_constant_thickness","single_cylindrical_bend","wrapped_window_across_bend","verified_window_edge_perpendicular","author_K_confirmed","closed_cut_contours"}
KEYWAY_REF={"solid","stepped_cylinders","two_prismatic_keyways","confirmed_normal_key_connection","distinct_depth_reference","signed_keyway_angle","floor_fillets","end_chamfers_45"}
HLR_BUSH_REF={"solid","coaxial_through_bore","counterbore","indexed_flats","axial_thread_pair","rounded_milled_slot","bolt_pattern","ring_groove"}
RADIAL_PORT_REF={"solid","coaxial_through_bore","indexed_flats","two_radial_pads","signed_radial_angles","through_thread_port","blind_plain_conical_port"}
def fixed_reference(family,features,needed,ref):
    miss=sorted(needed-features);extra=sorted(features-needed)
    return {"family":family,"route":"manual" if miss or extra else "reference","profile_reference":ref,
            "unhandled_features":extra,"missing_required_features":miss,"auto_draft_candidate":False,"release_allowed":False,
            "next_check":"Сверить точную ревизию учебной пары, реальный STEP и требования; произвольные номиналы не поддерживаются."}

BATCH_27DEC_FIXED = {
    "slotted_adjustment_nut": ({"thread","bushing"}, "0083", {"solid","slotted_adjustment_nut","coaxial_through_bore","internal_thread_spec","six_end_slots","entry_chamfers","confirmed_slot_angle"}),
    "asymmetric_bore_fork_support": ({"bracket","plate"}, "0084", {"solid","asymmetric_bore_fork_support","coaxial_ears","distinct_confirmed_fits","counterbore","countersunk_holes","base_mounts","central_slot"}),
    "adjustable_screw_support_assembly": ({"assembly"}, "0085", {"assembly","adjustable_screw_support_assembly","named_occurrences","confirmed_bom","blind_thread_envelopes","unsectioned_fasteners","confirmed_nominal_clearance"}),
    "adjustable_measurement_stop_assembly": ({"assembly"}, "0089", {"assembly","adjustable_measurement_stop_assembly","named_occurrences","confirmed_bom","slotted_adjustment","five_occurrences"}),
    'spherical_alignment_washer': ({'special', 'bushing'}, '0087', {'analytic_sphere', 'confirmed_bore_fit', 'solid', 'spherical_alignment_washer', 'coaxial_through_bore', 'lower_counterbore'}),
    'stopped_groove_stepped_guide_housing': ({'housing', 'bracket'}, '0088', {'stopped_groove', 'confirmed_bore_fit', 'intersecting_bore', 'solid', 'blind_bore', 'stepped_guide_bores', 'stopped_groove_stepped_guide_housing'}),
    'cast_offset_pocket_rib_housing': ({'housing', 'bracket'}, '0090', {'confirmed_roughness', 'three_unequal_ribs', 'solid', 'offset_blind_stepped_pocket', 'cast_offset_pocket_rib_housing'}),
    'asymmetric_oblique_pocket_clamping_shoe': ({'bracket', 'plate'}, '0091', {'counterbore', 'confirmed_bore_fit', 'asymmetric_mounts', 'oblique_blind_pocket', 'solid', 'asymmetric_oblique_pocket_clamping_shoe'}),
    'asymmetric_double_groove_pulley': ({'special', 'shaft'}, '0093', {'confirmed_bore_fit', 'asymmetric_double_groove_pulley', 'keyed_hub', 'solid', 'coaxial_bore', 'two_unequal_grooves'}),
    'asymmetric_milled_reducer_cover': ({'plate', 'housing'}, '0092', {'rounded_pocket', 'confirmed_bore_fit', 'internal_ribs', 'asymmetric_milled_reducer_cover', 'solid', 'asymmetrical_mounts'}),
    'internal_straight_spline_sleeve': ({'special', 'shaft'}, '0095', {'solid', 'confirmed_shank_fit', 'end_chamfers', 'outer_step', 'internal_straightsided_spline', 'internal_straight_spline_sleeve'}),
    'unequal_angle_bent_cable_cover': ({'bracket', 'plate'}, '0094', {'two_unequal_bends', 'unequal_angle_bent_cable_cover', 'solid', 'confirmed_ready_shape', 'integral_eye', 'slots_on_three_planes'}),
    'asymmetric_educational_straight_rack': ({'gear', 'plate'}, '0098', {'confirmed_bore_fit', 'asymmetrical_mounts', 'asymmetric_educational_straight_rack', 'straight_rack_teeth', 'solid', 'opposing_counterbores'}),
    'labyrinth_groove_sleeve': ({'bushing', 'shaft'}, '0096', {'solid', 'labyrinth_groove_sleeve', 'toroidal_radius', 'outer_chamfers', 'coaxial_internal_steps', 'labyrinth_multiple_grooves'}),
    'double_supported_bushed_roller_assembly': ({'assembly'}, '0097', {'two_equal_bushings', 'transverse_axle_section', 'double_supported_bushed_roller_assembly', 'six_occurrences', 'named_occurrences', 'confirmed_bom', 'assembly'}),
    'asymmetric_t_slot_nut': ({'plate', 'thread'}, '0100', {'internal_thread_envelope', 'solid', 't_nut_stepped_profile', 'confirmed_thread_spec', 'asymmetric_chamfer', 'asymmetric_t_slot_nut'}),
    'asymmetric_hollow_inspection_spindle': ({'shaft', 'bushing'}, '0101', {'stepped_hollow_spindle', 'solid', 'longitudinal_keyway', 'radial_channel', 'asymmetric_hollow_inspection_spindle', 'conical_bore', 'confirmed_fits'}),
    'asymmetric_four_boss_bearing_cover': ({'flange', 'housing'}, '0099', {'stopped_groove', 'asymmetric_four_boss_bearing_cover', 'toroidal_transition', 'solid', 'four_unequal_bosses', 'asymmetric_blind_holes'}),
    'eccentric_counterbore_instrument_flange': ({'flange', 'plate'}, '0102', {'independent_bore', 'eccentric_counterbore_instrument_flange', 'asymmetric_flat', 'solid', 'offcenter_stepped_bore', 'confirmed_fits'}),
    'asymmetric_dual_flat_inspection_support': ({'shaft', 'special'}, '0104', {'blind_cross_hole', 'dual_orthogonal_flats', 'solid', 'axial_offset_cut', 'asymmetric_dual_flat_inspection_support', 'confirmed_fits', 'stepped_cylinders'}),
    'nonparallel_integral_bent_bracket': ({'bracket', 'plate'}, '0105', {'unequal_bend_angles', 'confirmed_ready_shape', 'orthogonal_bends', 'holes_different_planes', 'solid', 'nonparallel_integral_bent_bracket', 'open_slot'}),
    'asymmetric_clamp_angle_fixture_assembly': ({'assembly'}, '0106', {'seven_occurrences', 'named_occurrences', 'two_unequal_clamps', 'repeated_fasteners', 'asymmetric_clamp_angle_fixture_assembly', 'confirmed_bom', 'assembly'}),
    'fixture_adjustment_pin_screw': ({'shaft', 'thread'}, '0103', {'solid', 'fixture_adjustment_pin_screw', 'cross_pin_hole', 'toroidal_relief', 'confirmed_fit', 'conditional_external_thread', 'hexagon_stepped_shank'}),
    'asymmetric_wedge_two_normal_bores': ({'plate', 'bracket'}, '0107', {'asymmetric_wedge_two_normal_bores', 'inclined_surface', 'lower_step', 'two_normal_bores', 'solid', 'confirmed_bore_fit', 'open_window'}),
    'inclined_blind_pocket_instrument_housing': ({'housing', 'bracket'}, '0109', {'three_addressed_bores', 'solid', 'inclined_blind_pocket_instrument_housing', 'conical_chamfers', 'outer_step', 'inclined_blind_pocket'}),
    'blind_threaded_fixture_pin_two_grooves': ({'shaft', 'thread'}, '0108', {'confirmed_shank_fits', 'two_distinct_grooves', 'stepped_pin', 'blind_threaded_fixture_pin_two_grooves', 'solid', 'blind_internal_thread_envelope'}),
    'asymmetric_orthogonal_ears_mounting_flange': ({'bracket', 'flange'}, '0111', {'solid', 'asymmetric_orthogonal_ears_mounting_flange', 'unequal_mounting_ears', 'true_root_fillets', 'central_bore', 'asymmetric_mounts'}),
    'asymmetric_bushed_pulley_shaft_assembly': ({'assembly'}, '0112', {'confirmed_bom', 'asymmetric_bushed_pulley_shaft_assembly', 'named_occurrences', 'eight_occurrences', 'assembly', 'repeated_rings', 'distinct_bushes'}),
    'fixture_square_end_spindle': ({'shaft', 'special'}, '0113', {'confirmed_fit', 'axial_blind_center_hole', 'square_end_shaft', 'fixture_square_end_spindle', 'solid', 'toroidal_transitions'}),
    'opposed_unequal_end_slot_fixture_nut': ({'bushing', 'thread'}, '0114', {'two_flats', 'opposed_unequal_end_slot_fixture_nut', 'unequal_opposed_end_slots', 'solid', 'conditional_internal_thread'}),
    'three_bend_stepped_sheet_cover': ({'plate', 'bracket'}, '0115', {'confirmed_ready_shape', 'three_bend_stepped_sheet_cover', 'solid', 'four_flanges', 'holes_different_planes', 'three_equal_thickness_bends'}),
    'dual_radial_lubrication_adapter': ({'bushing', 'thread'}, '0110', {'two_radial_channels', 'dual_radial_lubrication_adapter', 'confirmed_bore_fit', 'conditional_external_thread', 'solid', 'stepped_axial_bore'}),
    'rounded_window_hemisphere_pin': ({'thread', 'shaft'}, '0118', {'hemisphere_head', 'solid', 'rounded_rectangular_window', 'rounded_window_hemisphere_pin', 'confirmed_shank_fit', 'retaining_groove'}),
    'nested_stepped_sliding_carriage_assembly': ({'assembly'}, '0117', {'repeated_pins', 'named_occurrences', 'confirmed_bom', 'two_insert_types', 'assembly', 'nested_stepped_sliding_carriage_assembly', 'nested_carriage'}),
    'asymmetric_oblique_ribbed_radial_cover': ({'flange', 'housing'}, '0119', {'solid', 'radial_blind_boss', 'two_oblique_ribs', 'asymmetric_oblique_ribbed_radial_cover', 'confirmed_bore_fit', 'symmetric_mounts'}),
    'conical_adapter_two_radial_slots': ({'special', 'bushing'}, '0116', {'solid', 'independent_end_hole', 'conical_adapter_two_radial_slots', 'conical_outer_face', 'unequal_radial_slots', 'stepped_bore'}),
    'eccentric_tangent_cam': ({'gear', 'plate'}, '0120', {'solid', 'tangent_two_arc_cam', 'radial_bore', 'eccentric_tangent_cam', 'confirmed_fit', 'stepped_center_bore'}),
    'circular_positioning_base_assembly': ({'assembly'}, '0121', {'named_occurrences', 'indexed_disc', 'repeated_pins', 'circular_positioning_base_assembly', 'six_occurrences', 'assembly', 'confirmed_bom'}),
    'asymmetric_dual_track_toroidal_guide_roller': ({'shaft', 'bushing'}, '0122', {'unequal_counterbores', 'asymmetric_dual_track_toroidal_guide_roller', 'solid', 'toroidal_groove'}),
    'rotary_plate_two_true_arc_slots': ({'plate', 'fixture'}, '0123', {'arc_slot', 'angular_address', 'rotary_plate_two_true_arc_slots', 'solid', 'counterbore'}),
    'keyed_dual_bush_sleeve_coupling_assembly': ({'assembly'}, '0124', {'named_occurrences', 'assembly', 'keyed_coupling', 'keyed_dual_bush_sleeve_coupling_assembly', 'confirmed_bom', 'repeated_pins'}),
    'welded_fixture_bracket': ({'assembly'}, '0125', {'confirmed_bom', 'named_occurrences', 'rib', 'welded_fixture_bracket', 'welded_joint', 'assembly'}),
    'noncollinear_three_center_packaging_cam': ({'special'}, '0126', {'noncollinear_three_center_packaging_cam', 'keyway', 'solid', 'tangent_arc', 'three_center_cam'}),
    'helical_lubrication_sleeve': ({'bushing', 'special'}, '0127', {'cylindrical_bore', 'solid', 'radial_access', 'helical_groove', 'helical_lubrication_sleeve'}),
    'alternating_rounded_slots_civilian_collet': ({'bushing', 'special'}, '0128', {'alternating_rounded_slots_civilian_collet', 'alternating_axial_slots', 'cylindrical_bore', 'conical_outer_face', 'solid'}),
    'semitubular_stepped_rivet': ({'special'}, '0131', {'spherical_head', 'blind_hemisphere', 'solid', 'semitubular_stepped_rivet'}),
    'variable_pitch_cylindrical_compression_spring': ({'special'}, '0129', {'conditional_representation', 'variable_pitch_cylindrical_compression_spring', 'variable_pitch', 'solid', 'helical_wire', 'actual_sections'}),
    'asymmetric_flanged_formed_instrument_cup': ({'special', 'sheet_metal'}, '0130', {'formed_wall', 'solid', 'flange_notch', 'asymmetric_flanged_formed_instrument_cup', 'thickness_witness'}),
    'two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw': ({'shaft', 'special'}, '0132', {'symbolic_thread', 'solid', 'trapezoidal_thread', 'relief_groove', 'two_thread_zones', 'two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw', 'square_end'}),
    'interleaved_tubular_knuckle_hinge_assembly': ({'assembly'}, '0134', {'interleaved_knuckles', 'named_occurrences', 'assembly', 'interleaved_tubular_knuckle_hinge_assembly', 'repeated_washers', 'confirmed_bom'}),
    'asymmetric_insert_holder_conditional_screw': ({'assembly'}, '0135', {'confirmed_bom', 'named_occurrences', 'asymmetric_insert', 'asymmetric_insert_holder_conditional_screw', 'assembly', 'conditional_screw'}),
    'helical_involute_gear': ({'special', 'gear'}, '0133', {'solid', 'helical_involute_gear', 'helical_involute', 'conditional_teeth', 'gear_table'}),
    'communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover': ({'special', 'housing'}, '0136', {'solid', 'oblique_rib', 'stepped_through_bores', 'connected_pockets', 'communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover', 'asymmetric_bosses'}),
    'dual_crankshaft_distinct_cheeks': ({'special', 'shaft'}, '0137', {'dual_crankshaft_distinct_cheeks', 'phase', 'eccentric_axes', 'dual_crank', 'distinct_cheeks', 'solid'}),
    'polygon_socket_stepped_inspection_spindle': ({'shaft', 'special'}, '0138', {'polygon_socket', 'polygon_socket_stepped_inspection_spindle', 'asymmetric_flat', 'solid', 'stepped_channel'}),
    'analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange': ({'special', 'flange'}, '0139', {'counterbores', 'analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange', 'elliptical_contour', 'rounded_window', 'solid'}),
    'skew_stepped_rounded_channel_guide': ({'special', 'housing'}, '0140', {'mounting_pocket', 'skew_stepped_rounded_channel_guide', 'skew_rounded_channel', 'solid', 'step_exit'}),
    'square_instrument_flange_closed_rounded_rectangular_groove': ({'flange', 'special'}, '0141', {'square_instrument_flange_closed_rounded_rectangular_groove', 'blind_and_stepped_holes', 'solid', 'noncircular_closed_groove'}),
    'asymmetric_open_ring_two_ears': ({'special'}, '0142', {'single_chamfer', 'asymmetric_ears', 'solid', 'open_ring', 'asymmetric_open_ring_two_ears', 'asymmetric_holes'}),
    'round_rounded_rectangle_loft_guard': ({'flange', 'special'}, '0144', {'round_rounded_rectangle_loft_guard', 'flange_holes', 'solid', 'rounded_rectangular_bore', 'loft_transition'}),
    'unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing': ({'bushing', 'special'}, '0143', {'solid', 'asymmetric_internal_key_slots', 'unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing', 'multiple_angular_groups', 'filleted_roots'}),
    'asymmetric_hex_shaft_oblique_cross_bore_open_slot': ({'shaft', 'special'}, '0145', {'open_key_slot', 'asymmetric_hex_shaft_oblique_cross_bore_open_slot', 'hex_journal', 'oblique_cross_bore', 'solid'}),
    'open_parabolic_track_independent_station_control_civilian_disk': ({'plate', 'flange'}, '0148', {'solid', 'parabolic_track', 'real_bspline', 'open_parabolic_track_independent_station_control_civilian_disk', 'open_slot', 'asymmetric_hole_pattern', 'independent_station_table'}),
    'asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove': ({'guide', 'plate'}, '0149', {'solid', 'stepped_groove', 'open_end', 'sloped_top_slot', 'opposed_side_groove', 'asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove'}),
    'castellated_hex_nut': ({'thread', 'special'}, '0147', {'castellated_hex_nut', 'internal_thread_spec', 'hexagonal_flats', 'angular_partition', 'castellated_slots', 'solid'}),
    'dual_spherical_cap_inspection_plate': ({'plate', 'special'}, '0150', {'recess_centers', 'dual_spherical_cap_inspection_plate', 'unequal_recess_depth', 'solid', 'unilateral_holes', 'spherical_caps'}),
    'asymmetric_t_head_fixture_bolt': ({'thread', 'shaft'}, '0146', {'solid', 'head_flat_end', 'head_semicircle_end', 'head_chamfers', 'underhead_fillet', 'asymmetric_t_head', 'asymmetric_t_head_fixture_bolt', 'external_thread_spec', 'relief_groove'}),
    'intersecting_blind_cylindrical_pockets_open_saddle_housing': ({'special', 'housing'}, '0151', {'open_cylindrical_saddle', 'intersecting_blind_pockets', 'intersecting_blind_cylindrical_pockets_open_saddle_housing', 'independent_counterbore', 'solid'}),
    'involute_sector_asymmetric_mount': ({'special', 'gear'}, '0152', {'two_counterbores', 'asymmetric_mount', 'solid', 'partial_tooth_count', 'involute_sector', 'gear_table', 'involute_sector_asymmetric_mount'}),
    'semicircular_shroud_integral_flanges': ({'sheet_metal', 'special'}, '0153', {'solid', 'constant_thickness', 'angular_holes', 'tangent_flanges', 'semicircular_shroud_integral_flanges', 'asymmetric_notches', 'true_cylindrical_shell'}),
    'asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall': ({'special', 'housing'}, '0155', {'solid', 'asymmetric_cutout', 'inclined_ribbed_wall', 'asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall', 'real_fillet', 'split_semicircular_seats'}),
    'six_tangent_arc_trilobed_inspection_shaft': ({'shaft', 'special'}, '0156', {'solid', 'radial_cross_hole', 'circular_journal', 'six_tangent_arc_trilobed_inspection_shaft', 'groove_and_chamfer', 'tangent_lobed_profile'}),
    'dual_nominal_bushing_jig_plate_assembly': ({'assembly'}, '0154', {'named_occurrences', 'confirmed_bom', 'distinct_bushes', 'assembly', 'side_stop', 'repeated_conditional_ties', 'dual_nominal_bushing_jig_plate_assembly', 'two_nominal_bushing_seats'}),
    'eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore': ({'bushing', 'special'}, '0158', {'open_and_closed_slot', 'two_azimuthal_longitudinal_slots', 'eccentric_bore', 'stepped_bore', 'end_chamfer', 'eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore', 'solid'}),
    'stepped_annular_sector_whole_inclined_face': ({'special', 'flange', 'housing'}, '0157', {'normal_through_bore', 'normal_blind_cone', 'solid', 'stepped_annular_sector_whole_inclined_face', 'inclined_plane', 'stepped_outer_arc', 'annular_sector'}),
    'asymmetric_heptagon_flange_adapter_independent_crosschannels': ({'special', 'flange'}, '0159', {'blind_end_counterbore', 'independent_crosschannels', 'two_polygon_sections', 'asymmetric_heptagon_flange_adapter_independent_crosschannels', 'solid', 'asymmetric_heptagon', 'stepped_flat'}),
    'serial_open_return_hem_cover': ({'special', 'sheet_metal'}, '0160', {'solid', 'serial_open_return_hem_cover', 'two_real_bends', 'constant_thickness', 'true_open_return_hem', 'independent_wall_holes'}),
    'spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread': ({'shaft', 'thread'}, '0161', {'cross_end_recess', 'solid', 'spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread', 'true_hemisphere', 'symbolic_thread', 'unequal_ring_grooves', 'conditional_length'}),
    'dual_open_cylindrical_segment_prismatic_key_oblique_pocket': ({'special', 'plate'}, '0162', {'solid', 'true_transverse_section', 'dual_open_cylindrical_segment_prismatic_key_oblique_pocket', 'two_open_cylindrical_segments', 'oblique_pocket'}),
    'removable_hinge_clamp_arm_mixed_ears_assembly': ({'assembly'}, '0163', {'named_occurrences', 'distinct_ears', 'pivot_pin', 'confirmed_bom', 'assembly', 'independent_spacers', 'removable_hinge_clamp_arm_mixed_ears_assembly'}),
    'asymmetric_stepped_semicircular_cover_opposite_blind_bores': ({'special', 'housing'}, '0164', {'opposite_blind_counterbores', 'inclined_local_plane', 'true_semicircle', 'solid', 'asymmetric_stepped_semicircular_cover_opposite_blind_bores', 'stepped_asymmetric_polygon'}),
    'shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad': ({'thread', 'special'}, '0165', {'stepped_pad', 'solid', 'D_profile', 'open_radial_notch', 'shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad', 'unequal_ears'}),
    'internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot': ({'bushing', 'special'}, '0166', {'asymmetric_end_slot', 'true_internal_torus', 'outer_journals', 'solid', 'internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot', 'stepped_bore'}),
    'inclined_link_dual_nominal_vertical_rollers_assembly': ({'assembly'}, '0167', {'separate_roller_axes', 'named_occurrences', 'confirmed_bom', 'inclined_link_dual_nominal_vertical_rollers_assembly', 'inclined_link', 'independent_spacers', 'assembly'}),
    'unequal_radius_z_offset_web_slot_open_notch': ({'special', 'sheet_metal'}, '0168', {'unequal_radius_z_offset_web_slot_open_notch', 'open_notch', 'two_real_bends', 'unequal_bend_radii', 'constant_thickness', 'oblique_web_slot', 'solid'}),
    'opposed_dual_cone_shaft_open_round_end_keyway_relief': ({'shaft', 'special'}, '0169', {'independent_conical_angles', 'opposed_dual_cone_shaft_open_round_end_keyway_relief', 'annular_relief', 'solid', 'round_end_keyway', 'two_opposed_cones'}),
    'annular_flange_nut_unequal_same_end_slots_opposing_face_torus': ({'bushing', 'thread'}, '0170', {'solid', 'opposing_face_toroid', 'independent_chamfer', 'annular_flange_nut_unequal_same_end_slots_opposing_face_torus', 'symbolic_internal_thread', 'unequal_same_end_slots'}),
    'inclined_stopped_asymmetric_undercut_prismatic_guide': ({'plate', 'special'}, '0171', {'stopped_undercut', 'independent_holes', 'asymmetric_section', 'oblique_surface', 'solid', 'inclined_stopped_asymmetric_undercut_prismatic_guide'}),
    'asymmetric_single_bend_tapered_fixture_plate': ({'sheet_metal', 'special'}, '0172', {'independent_holes', 'one_real_bend', 'asymmetric_single_bend_tapered_fixture_plate', 'solid', 'tapered_asymmetric_flange', 'constant_thickness'}),
    'asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore': ({'shaft', 'special'}, '0174', {'blind_oblique_bore', 'true_octagonal_collar', 'two_roller_tracks', 'solid', 'axial_counterbore', 'asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore'}),
    'eccentric_rotated_elliptical_closed_variable_width_cam_groove': ({'special'}, '0175', {'variable_normal_width', 'eccentric_rotated_elliptical_closed_variable_width_cam_groove', 'solid', 'true_elliptical_groove', 'eccentric_rotated_ellipse', 'independent_holes'}),
    'clipped_flange_nested_spherical_seat_three_true_countersinks': ({'flange', 'special'}, '0176', {'solid', 'clipped_corner', 'clipped_flange_nested_spherical_seat_three_true_countersinks', 'three_true_countersinks', 'stepped_seat', 'true_sphere'}),
    'orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing': ({'special', 'housing', 'manifold'}, '0173', {'orthogonal_seats', 'unequal_counterbores', 'true_toroid_channel', 'open_step', 'independent_mount_holes', 'orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing', 'solid'}),
    'half_annular_insert_local_sector_recess_opposite_blind_holes': ({'bushing', 'special'}, '0177', {'solid','true_half_cylindrical_surface','local_sector_recess','opposite_blind_holes','half_annular_insert_local_sector_recess_opposite_blind_holes'}),
    'noninvolute_analytic_circular_crest_straight_flank_sector': ({'gear', 'special'}, '0179', {'direct_chord_flanks', 'independent_holes', 'angular_sector', 'noninvolute_analytic_circular_crest_straight_flank_sector', 'true_noninvolute_arc_teeth', 'solid'}),
    'independent_dual_v_prism_integral_guide_assembly': ({'assembly'}, '0180', {'confirmed_bom', 'assembly', 'distinct_V_prisms', 'named_occurrences', 'integral_guide', 'independent_dual_v_prism_integral_guide_assembly', 'independent_channels'}),
    'eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore': ({'shaft', 'special'}, '0178', {'radial_through_hole', 'square_neck', 'polygonal_stop', 'solid', 'local_flat_notch', 'eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore', 'true_eccentric_journal'}),
    'open_annular_sector_opposed_toroidal_flanged_lips': ({'special', 'sheet_metal'}, '0182', {'opposite_cylindrical_lips', 'solid', 'true_toroidal_flanged_lips', 'polar_holes', 'open_annular_sector_opposed_toroidal_flanged_lips', 'constant_thickness'}),
    'opposed_unequal_level_side_pockets_open_ramp_fixture_body': ({'special', 'plate', 'housing'}, '0181', {'opposed_unequal_level_side_pockets_open_ramp_fixture_body', 'independent_blind_holes', 'open_ramp', 'opposed_level_pockets', 'solid', 'unequal_corner_radii'}),
    'slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores': ({'bushing', 'special'}, '0183', {'solid', 'slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores', 'inclined_end_plane', 'two_independent_blind_holes', 'longitudinal_channel', 'true_elliptical_edges'}),
    'shaft_triangular_intermediate_stage_blind_axial_counterbore_groove': ({'shaft', 'special'}, '0184', {'shaft_triangular_intermediate_stage_blind_axial_counterbore_groove', 'true_triangular_step', 'stepped_cylinders', 'true_chamfers', 'solid', 'blind_axial_counterbore', 'ring_groove'}),
    'exact_parabolic_saddle_two_unequal_lands_four_blind_bores': ({'housing', 'special'}, '0185', {'true_parabolic_extrusion', 'unequal_planar_lands', 'solid', 'four_blind_bores', 'real_conical_floors', 'exact_parabolic_saddle_two_unequal_lands_four_blind_bores'}),
    'oblong_flange_eccentric_round_boss_local_sector_groove': ({'flange', 'special'}, '0186', {'local_sector_groove', 'oblong_slot', 'independent_holes', 'solid', 'true_oblong', 'ecc_round_boss', 'oblong_flange_eccentric_round_boss_local_sector_groove'}),
    'stepped_pin_rotated_square_through_hole_open_end_rounded_slot': ({'shaft', 'special'}, '0188', {'ring_groove', 'stepped_pin', 'stepped_pin_rotated_square_through_hole_open_end_rounded_slot', 'open_round_end_slot', 'rotated_square_through_hole', 'solid'}),
    'reuleaux_three_arc_asymmetric_bore_rotary_plate': ({'special'}, '0187', {'eccentric_counterbore', 'reuleaux_three_arc_asymmetric_bore_rotary_plate', 'two_true_sections', 'independent_holes', 'solid', 'true_reuleaux_arcs'}),
    'stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs': ({'shaft', 'thread'}, '0189', {'hexagonal_middle', 'two_symbolic_external_threads', 'solid', 'stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs', 'left_right_thread_address', 'author_confirmed_6g', 'independent_grooves', 'unequal_nominal_threads'}),
    'asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp': ({'special','plate','housing'}, '0217', {'solid','asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp','asymmetric_through_step_slot','unequal_flat_supports','two_actual_sections','true_chamfers'}),
    'blind_measuring_cup_flange_flat_partial_90_degree_internal_groove': ({'special','bushing','flange'}, '0219', {'solid','blind_measuring_cup_flange_flat_partial_90_degree_internal_groove','partial_sector_internal_groove','flange_flat','blind_axial_bore','two_actual_sections','true_chamfers'}),
    'offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes': ({'special','plate','housing'}, '0220', {'two_actual_sections', 'offset_contour', 'stepped_bores', 'solid', 'offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes', 'true_chamfers', 'orthogonal_eyes'}),
    'wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket': ({'special','plate','housing'}, '0221', {'two_actual_sections', 'offset_through_bore', 'stepped_blind_pocket', 'wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket', 'solid', 'end_half_cylinder', 'inclined_surface'}),
    'asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats': ({'special','shaft','housing'}, '0222', {'solid', 'three_cones', 'asymmetric_bore', 'asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats', 'actual_section', 'true_torus', 'indexed_flats'}),
    'civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances': ({'special','shaft','housing'}, '0223', {'true_elliptic_entrances', 'two_actual_sections', 'two_oblique_through_bores', 'civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances', 'true_chamfer', 'solid'}),
    'civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes': ({'special','housing','plate'}, '0226', {'solid','civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes','nested_rectangular_pockets','communicating_unequal_ports','counterbored_holes','two_actual_sections'}),
    'stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views': ({'special','plate'}, '0225', {'solid','stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views','tangent_microfillets','stepped_aperture','two_actual_sections','enlarged_details'}),
    'sample_support_fixture_assembly_two_distinct_posts_four_pins': ({'special','assembly'}, '0227', {'assembly','sample_support_fixture_assembly_two_distinct_posts_four_pins','named_occurrences','six_definitions','two_full_sections','linked_specification'}),
    'stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports': ({'special','shaft'}, '0228', {'solid','stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports','stepped_hollow_spindle','communicating_perpendicular_ports','eccentric_bore','full_cut_and_removed_section'}),
    'left_torsion_spring_unequal_tangent_legs': ({'special'}, '0230', {'solid','left_torsion_spring_unequal_tangent_legs','left_hand_coil','unequal_tangent_legs','actual_normal_section','conditional_spring_views'}),
    'orthogonal_opposed_partial_bends_corner_relief_sensor_bracket': ({'special','plate','bracket'}, '0229', {'solid','orthogonal_opposed_partial_bends_corner_relief_sensor_bracket','orthogonal_bends','opposite_bend_directions','corner_relief','inclined_auxiliary_view','two_actual_sections'}),
    'opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange': ({'special','flange'}, '0232', {'solid','opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange','opposed_blind_hole_arrays','eccentric_polygonal_passage','true_rotated_full_cuts'}),
    'civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels': ({'special','bushing'}, '0233', {'solid','civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels','two_level_arc_windows','true_radial_sections','enlarged_chamfer','cylindrical_cup'}),
    'dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing': ({'special','housing'}, '0234', {'solid','dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing','dual_nonparallel_inclined_pads','offset_spherical_blind_chamber','two_actual_sections'}),
    'civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove': ({'special','shaft','thread'}, '0231', {'solid','civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove','tangent_eye','asymmetric_boss','symbolic_external_thread','separate_relief'}),
    'asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread': ({'thread', 'special'}, '0236', {'unequal_wings', 'single_open_notch', 'solid', 'tangent_rounds', 'asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread', 'symbolic_internal_thread', 'actual_full_section'}),
    'civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat': ({'shaft', 'bushing', 'special'}, '0235', {'separate_annular_grooves', 'solid', 'civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat', 'full_cut_and_removed_section', 'opposed_internal_cones', 'external_flat', 'central_bore'}),
    'face_cam_axially_varied_true_surface_different_heights': ({'special'}, '0238', {'solid','face_cam_axially_varied_true_surface_different_heights','three_axial_plateaux','true_tangent_transitions','full_cut_and_removed_section','reference_height_table'}),
    'civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge': ({'plate', 'special'}, '0237', {'independent_toroidal_through_flange', 'constant_normal_thickness', 'enlarged_elements', 'civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge', 'closed_conical_form', 'actual_full_sections', 'solid'}),
    'three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes': ({'flange', 'special'}, '0240', {'solid', 'polar_tables', 'three_radial_full_cuts', 'unequal_heights', 'three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes', 'two_blind_flat_bottom_holes', 'separate_sector_lands'}),
    'eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot': ({'special', 'shaft', 'bushing'}, '0239', {'concentric_circular_end_recess', 'eccentric_elliptical_passage', 'solid', 'eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot', 'external_longitudinal_slot', 'full_cut_and_two_removed_sections'}),
    'eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring': ({'bushing', 'special'}, '0241', {'solid', 'independent_end_views', 'eccentric_spherical_end_relief', 'true_ellipse_to_round_step', 'eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring', 'actual_full_cut'}),
    'two_oblique_blind_channels_separate_curved_chamber_housing': ({'special', 'housing'}, '0242', {'true_elliptical_entrances', 'solid', 'two_oblique_blind_channels_separate_curved_chamber_housing', 'two_noncommunicating_oblique_blind_channels', 'auxiliary_views', 'actual_full_cuts', 'separate_curved_chamber'}),
    'civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces': ({'plate', 'special', 'housing'}, '0243', {'limited_planar_datum', 'solid', 'theoretically_exact_dimensions', 'orthogonal_sloping_planar_faces', 'true_oblique_cut', 'civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces'}),
    'civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate': ({'special', 'plate'}, '0244', {'unequal_cones', 'three_actual_full_cuts', 'opposite_conical_through_bores', 'partial_slot_intersection', 'solid', 'civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate'}),
    'civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads': ({'special', 'housing'}, '0245', {'equal_volume_unequal_ribs', 'two_addressed_pads', 'nested_asymmetric_triangular_stepped_chamber', 'civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads', 'solid', 'actual_full_cut'}),
    'lab_cover_fixture_ring_insert_three_fasteners_key_assembly': ({'special', 'assembly'}, '0246', {'lab_cover_fixture_ring_insert_three_fasteners_key_assembly', 'assembly', 'named_occurrences', 'ring_insert', 'key_three_pins', 'actual_full_cuts', 'linked_specification'}),
    'civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain': ({'assembly', 'special'}, '0247', {'welded_assembly', 'named_occurrences', 'assembly', 'civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain', 'continuous_and_intermittent_welds', 'face_back_symbol_authority', 'linked_specification', 'actual_full_cut'}),
    'internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development': ({'special', 'shaft', 'bushing'}, '0248', {'auxiliary_views', 'solid', 'actual_cylindrical_development', 'internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development', 'two_true_normal_full_cuts', 'opposite_helical_finite_grooves'}),
    'open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections': ({'special','housing','plate'}, '0224', {'solid','open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections','disconnected_section_figures','actual_full_cuts','longitudinal_rib_exemption','transverse_rib_hatch'}),
    'crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail': ({'special','plate','housing'}, '0218', {'solid','crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail','separate_v_u_grooves','two_support_levels','stopped_slot','blind_end_bore','two_actual_sections'}),
    'symmetric_gauge_support_half_view_section_bottom_local': ({'special','bushing','housing'}, '0216', {'solid','symmetric_gauge_support_half_view_section_bottom_local','symmetric_half_view_cut','local_bottom_view','opposed_bottom_pockets','true_chamfers','stepped_bores'}),
    'dual_oblique_rounded_slots_nested_step_civilian_inspection_plate': ({'special','plate','housing'}, '0215', {'solid','dual_oblique_rounded_slots_nested_step_civilian_inspection_plate','dual_oblique_slots','nested_slot_step','two_independent_bores','oblique_sections'}),
    'crossed_unequal_depth_open_stopped_grooves_inspection_block': ({'special','plate','housing'}, '0214', {'solid','crossed_unequal_depth_open_stopped_grooves_inspection_block','intersecting_unequal_depth_grooves','open_stopped_groove','stepped_through_bore','blind_bore'}),
    'double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support': ({'special', 'bracket', 'housing'}, '0192', {'unequal_seats', 'double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support', 'analytic_drafted_planes', 'solid', 'independent_longitudinal_ribs', 'blind_bores'}),
    'inclined_through_bore_bushing_independent_flange_annular_groove': ({'bushing', 'special'}, '0190', {'inclined_through_bore_bushing_independent_flange_annular_groove', 'stepped_outer_body', 'independent_chamfers', 'solid', 'annular_groove', 'actual_elliptical_projection', 'true_oblique_through_bore'}),
    'rectangular_open_constant_gauge_rounded_tray_notch': ({'special', 'sheet_metal'}, '0191', {'asymmetric_notch', 'constant_gauge_tray', 'solid', 'rectangular_open_constant_gauge_rounded_tray_notch', 'rounded_bottom_blends', 'true_toroidal_corners', 'independent_holes'}),
    "split_tab_washer": ({"special","plate","thread"}, "0086", {"solid","split_tab_washer","constant_thickness_ring","radial_slit","internal_tongue","three_asymmetric_tabs","tab_registration_hole","confirmed_angular_table"}),
    "involute_spur_gear": ({"gear"}, "0081", {"solid","involute_spur_gear","confirmed_tooth_profile","straight_teeth","gear_parameter_table","central_bore_fit","keyway","end_chamfers_45"}),
    "fixture_pin_cross_hole": ({"shaft","thread"}, "0079", {"solid","fixture_pin_cross_hole","stepped_cylinders","retaining_groove","cross_hole","two_flats","end_chamfers_45","confirmed_shank_fits"}),
    'cantilever_bearing_roller_assembly': ({'assembly'}, '0080', {'confirmed_nominal_clearance', 'cantilever_bearing_roller_assembly', 'stepped_axle', 'standard_bearing_pair', 'assembly', 'spacer', 'roller', 'named_occurrences', 'confirmed_bom'}),
    'socket_shoulder_screw': ({'shaft', 'thread'}, '0082', {'socket_shoulder_screw', 'stepped_cylinders', 'socket_entry_chamfers', 'confirmed_shank_fit', 'external_thread_spec', 'blind_socket', 'end_chamfers_45', 'hex_socket', 'solid', 'relief_groove'}),
    'shouldered_fixture_bolt': ({'shaft', 'thread'}, '0073', {'hex_head', 'confirmed_shank_fit', 'head_chamfers', 'external_thread_spec', 'stepped_cylinders', 'shouldered_fixture_bolt', 'relief_groove', 'solid', 'end_chamfers_45'}),
    'adjustable_support_assembly': ({'assembly'}, '0074', {'named_occurrences', 'adjustable_support_assembly', 'washers', 'assembly', 'confirmed_bom', 'confirmed_nominal_travel', 'slotted_slider', 'threaded_fasteners'}),
    'flange_adjustment_nut': ({'thread', 'bushing'}, '0075', {'flange_adjustment_nut', 'hexagonal_flats', 'coaxial_counterbore', 'internal_thread_spec', 'confirmed_bore_fit', 'bolt_pattern', 'solid', 'entry_chamfers'}),
    'cast_dual_rib_bearing_housing': ({'housing', 'bracket'}, '0076', {'two_different_ribs', 'cast_dual_rib_bearing_housing', 'coaxial_seats', 'longitudinal_rib', 'confirmed_roughness', 'mount_holes', 'solid', 'transverse_rib'}),
    'stepped_l_window_plate': ({'plate'}, '0077', {'open_side_notch', 'rectangular_outline', 'counterbored_hole', 'countersunk_hole', 'stepped_l_window_plate', 'unequal_thickness', 'confirmed_roughness', 'rounded_l_window', 'solid'}),
    'tangent_arc_adjustment_cam': ({'special', 'gear', 'plate'}, '0078', {'tangent_arc_adjustment_cam', 'opposed_counterbore_entries', 'common_tangents', 'blind_pin_bore', 'entry_chamfer', 'confirmed_bore_fits', 'two_outer_arcs', 'central_pivot_bore', 'solid'}),
    "inclined_metrology_seat": ({"bracket","plate"}, "0071", {"solid","rectangular_outline","inclined_metrology_seat","inclined_plane","normal_blind_counterbore","normal_entrance_chamfer","two_mount_holes","cross_bore","confirmed_seat_fit"}),
    'threaded_stud_long_break': ({'thread', 'shaft'}, '0066', {'stepped_cylinders', 'confirmed_shank_deviation', 'end_chamfers_45', 'threaded_stud_long_break', 'two_relief_grooves', 'solid', 'two_external_thread_specs'}),
    'v_block_transverse_relief': ({'bracket', 'plate'}, '0067', {'v_block_transverse_relief', 'rectangular_outline', 'solid', 'four_upper_counterbores', 'longitudinal_v_groove', 'through_holes', 'confirmed_roughness', 'bottom_entry_chamfers'}),
    'orthogonal_two_pockets': ({'manifold', 'housing'}, '0068', {'conical_drill_bottoms', 'bottom_entry_chamfer', 'rectangular_outline', 'solid', 'front_blind_bore', 'top_pocket_bore', 'top_blind_bore', 'orthogonal_two_pockets', 'confirmed_bore_fit'}),
    'single_flat_flange': ({'flange'}, '0069', {'boss_chamfer', 'round_flange', 'single_flat_flange', 'external_boss', 'asymmetric_mount_pattern', 'solid', 'bore_entrance_chamfer', 'single_flat', 'one_mount_counterbore', 'central_stepped_bore'}),
    'two_asymmetric_bends': ({'bracket', 'plate'}, '0070', {'two_mount_holes', 'sheet_constant_thickness', 'two_bend_radii', 'solid', 'two_asymmetric_bends', 'two_slots_different_planes', 'confirmed_ready_shape'}),
    'asymmetric_bearing_cup': ({'housing', 'bracket', 'bushing'}, '0072', {'two_equal_mount_different_requirements', 'bottom_entry_chamfer', 'rectangular_outline', 'asymmetric_bearing_cup', 'solid', 'two_equal_width_slots_different_requirements', 'offset_boss', 'central_stepped_bore', 'confirmed_roughness'}),
}

def route(family,features):
    feature_set=set(features)
    if not family or not feature_set or any(not isinstance(f,str) or not f.strip() for f in features):
        raise ValueError("Укажи семейство и список наблюдаемых признаков.")
    # Historical markers fail closed even if mixed with a supported live family.
    exact_fixed=route_fixed_reference(family,feature_set)
    if exact_fixed is not None:return exact_fixed
    arc_live={'solid','rotary_plate_two_true_arc_slots','two_true_arc_slots','single_flat','coaxial_through_bore','two_entry_chamfers_45','two_addressed_counterbores','angular_address'}
    if family in ('plate','fixture') and 'rotary_plate_two_true_arc_slots' in feature_set and feature_set & (arc_live-{'solid','rotary_plate_two_true_arc_slots','angular_address'}):
        missing=sorted(arc_live-feature_set);extra=sorted(feature_set-arc_live);ok=not missing and not extra
        return {'family':family,'route':'draft' if ok else 'manual','profile_reference':'references/arc-slot-plate.md','unhandled_features':extra,'missing_required_features':missing,'auto_draft_candidate':ok,'draft_entrypoint':'spurv.py prepare --profile arc_slot_plate; затем spurv.py draw --profile arc_slot_plate' if ok else None,'release_allowed':False,'next_check':'Геометрический входной контроль STEP и отдельные утвержденные требования обязательны.'}
    sphere_live={'solid','clipped_flange_nested_spherical_seat_three_true_countersinks','clipped_corner','stepped_seat','true_sphere','three_true_countersinks','nested_sphere_step','two_negative_y_centers','signed_cartesian_addresses'}
    if family in ('plate','flange','special') and 'clipped_flange_nested_spherical_seat_three_true_countersinks' in feature_set and feature_set & {'nested_sphere_step','two_negative_y_centers','signed_cartesian_addresses'}:
        missing=sorted(sphere_live-feature_set);extra=sorted(feature_set-sphere_live);ok=not missing and not extra
        return {'family':family,'route':'draft' if ok else 'manual','profile_reference':'references/spherical-plate.md','unhandled_features':extra,'missing_required_features':missing,'auto_draft_candidate':ok,'draft_entrypoint':'spurv.py prepare --profile spherical_plate; затем spurv.py draw --profile spherical_plate' if ok else None,'release_allowed':False,'next_check':'Геометрический входной контроль STEP и отдельные подтвержденные требования обязательны.'}
    dual_cone_live={'solid','opposed_dual_cone_shaft_open_round_end_keyway_relief','two_opposed_cones','independent_conical_angles','round_end_keyway','annular_relief','signed_opposed_cones','verified_open_round_end_slot','independent_station_addresses'}
    if family in ('shaft','special') and 'opposed_dual_cone_shaft_open_round_end_keyway_relief' in feature_set and feature_set & {'signed_opposed_cones','verified_open_round_end_slot','independent_station_addresses'}:
        missing=sorted(dual_cone_live-feature_set);extra=sorted(feature_set-dual_cone_live);ok=not missing and not extra
        return {'family':family,'route':'draft' if ok else 'manual','profile_reference':'references/dual-cone-shaft.md','unhandled_features':extra,'missing_required_features':missing,'auto_draft_candidate':ok,'draft_entrypoint':'spurv.py prepare --profile dual_cone_shaft; затем spurv.py draw --profile dual_cone_shaft' if ok else None,'release_allowed':False,'next_check':'Геометрический входной контроль STEP и отдельные подтвержденные требования обязательны.'}
    opposed_inner_live={'solid','civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat','separate_annular_grooves','full_cut_and_removed_section','opposed_internal_cones','external_flat','central_bore','signed_internal_cones','verified_independent_annular_grooves','verified_positive_z_flat','signed_bore_and_station_addresses'}
    if family in ('shaft','bushing','special') and 'civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat' in feature_set and feature_set & {'signed_internal_cones','verified_independent_annular_grooves','verified_positive_z_flat','signed_bore_and_station_addresses'}:
        missing=sorted(opposed_inner_live-feature_set);extra=sorted(feature_set-opposed_inner_live);ok=not missing and not extra
        return {'family':family,'route':'draft' if ok else 'manual','profile_reference':'references/opposed-inner-cone-spindle.md','unhandled_features':extra,'missing_required_features':missing,'auto_draft_candidate':ok,'draft_entrypoint':'spurv.py prepare --profile opposed_inner_cone_spindle; затем spurv.py draw --profile opposed_inner_cone_spindle' if ok else None,'release_allowed':False,'next_check':'Геометрический входной контроль STEP и отдельно подтверждённые требования обязательны.'}
    for marker,(families,sid,needed) in BATCH_27DEC_FIXED.items():
        if family in families and marker in feature_set:
            return fixed_reference(family,feature_set,needed,"examples/hlr-"+sid+"/profile.md")
    if family in {"plate","bracket"} and "rear_upright_full_cut" in feature_set:
        return fixed_reference(family,feature_set,UPRIGHT_CUT_REF,"examples/hlr-0065/profile.md")
    if family=="plate" and "equal_nominal_seats" in feature_set:
        return fixed_reference(family,feature_set,EQUAL_BORE_REF,"examples/hlr-0064/profile.md")
    if family=="plate" and "through_asymmetric_t_slot" in feature_set:
        return fixed_reference(family,feature_set,T_SLOT_REF,"examples/hlr-0063/profile.md")
    if family=="plate" and "wrapped_window_across_bend" in feature_set:
        return fixed_reference(family,feature_set,BEND_WINDOW_REF,"examples/hlr-0062/profile.md")
    if family in {"shaft","keyway_spline"} and "two_prismatic_keyways" in feature_set:
        return fixed_reference(family,feature_set,KEYWAY_REF,"examples/hlr-0061/profile.md")
    if family=="bushing" and "two_radial_pads" in feature_set:
        return fixed_reference(family,feature_set,RADIAL_PORT_REF,"examples/hlr-0060/profile.md")
    if family=="bushing" and "rounded_milled_slot" in feature_set:
        return fixed_reference(family,feature_set,HLR_BUSH_REF,"examples/hlr-0059/profile.md")
    if family=="plate" and (
        SLOT_DATUM_MMC_MARKS & feature_set
        or {"lower_counterbores","rear_ledge"} <= feature_set
        or ("straight_rounded_slot" in feature_set
            and {"lower_counterbores","rear_ledge"} & feature_set)
    ):
        return slot_datum_plate_route(feature_set)
    status,ref,known=PROFILES.get(family,("manual","references/production-completeness.md",set()))
    if family=="plate" and {"blind_rounded_pocket","pocket_floor_fillet"} <= feature_set:
        status,ref,known=("draft","references/pocket.md",
                         {"solid","rectangular_outline","blind_rounded_pocket","pocket_floor_fillet"})
    elif family=="plate" and {"dovetail_prism","opposed_hole_entries"} <= feature_set:
        status,ref,known=("draft","references/dovetail-guide.md",
                         {"solid","dovetail_prism","opposed_hole_entries","two_top_counterbores","two_bottom_blind_flat","straight_extrusion"})
    elif family=="plate" and {"offset_counterbores","stepped_cut"} <= feature_set:
        status,ref,known=("draft","references/stepped-section.md",
                         {"solid","rectangular_outline","offset_counterbores","stepped_cut","through_hole","blind_flat_hole"})
    elif family=="plate" and {"round_outline","bent_cut"} <= feature_set:
        status,ref,known=("draft","references/bent-section.md",
                         {"solid","round_outline","bent_cut","through_hole","blind_flat_hole","counterbore"})
    elif family=="flange" and {"two_circular_patterns","clocking_hole"} <= feature_set:
        status,ref,known=("draft","references/polar-pattern.md",
                         {"solid","round_outline","through_bore","two_circular_patterns","clocking_hole","through_holes"})
    elif family=="bushing" and {"internal_ring_groove","four_axial_through_holes"} <= feature_set:
        status,ref,known=("draft","references/bearing-cup.md",
                         {"solid","stepped_outer","stepped_coaxial_through_bore","internal_ring_groove","four_axial_through_holes"})
    elif family=="bushing" and {"eccentric_bore","thin_wall_counterbore"} <= feature_set:
        status,ref,known=("draft","references/eccentric-bush.md",
                         {"solid","stepped_outer","eccentric_bore","thin_wall_counterbore","through_bore"})
    elif family=="bushing" and "external_taper" in feature_set:
        status,ref,known=("draft","references/conical-sleeve.md",
                         {"solid","external_taper","fixed_control_plane","coaxial_through_bore","counterbore","flange"})
    elif family=="plate" and "straight_rounded_slot" in feature_set:
        status,ref,known=("draft","references/slots.md",
                         {"solid","rectangular_outline","straight_rounded_slot","through_holes","blind_slot","through_slot"})
    residual=sorted(feature_set-known)
    # Do not recommend a generator merely because a subset of its admissible
    # features was supplied. Geometry is still not an approved requirement set.
    geometry_required={
        "references/shaft.md":{"solid","stepped_cylinders","end_chamfers_45","ring_groove"},
        "references/local-run.md":{"solid","coaxial_through_bore","counterbore"},
        "references/flange.md":{"solid","coaxial_hub","through_bore","single_equal_bolt_circle"},
        "references/pocket.md":{"solid","rectangular_outline","blind_rounded_pocket","pocket_floor_fillet"},
        "references/housing.md":{"solid","orthogonal_channels","intersecting_channels","blind_counterbore"},
        "references/slots.md":{"solid","rectangular_outline","straight_rounded_slot"},
        "references/eccentric-bush.md":{"solid","stepped_outer","eccentric_bore","thin_wall_counterbore","through_bore"},
        "references/bent-section.md":{"solid","round_outline","bent_cut","through_hole","blind_flat_hole","counterbore"},
        "references/conical-sleeve.md":{"solid","external_taper","coaxial_through_bore","counterbore","flange"},
        "references/stepped-section.md":{"solid","rectangular_outline","offset_counterbores","stepped_cut","through_hole","blind_flat_hole"},
        "references/dovetail-guide.md":{"solid","dovetail_prism","opposed_hole_entries","two_top_counterbores","two_bottom_blind_flat","straight_extrusion"},
        "references/bearing-cup.md":{"solid","stepped_outer","stepped_coaxial_through_bore","internal_ring_groove","four_axial_through_holes"},
        "references/polar-pattern.md":{"solid","round_outline","through_bore","two_circular_patterns","clocking_hole","through_holes"},
    }
    missing=sorted(geometry_required.get(ref,set())-feature_set)
    selected="manual" if residual or missing else status
    entry={"references/shaft.md":"spurv.py draw --profile shaft","references/local-run.md":"spurv.py draw --profile bushing","references/flange.md":"spurv.py draw --profile flange","references/pocket.md":"spurv.py draw --profile pocket","references/housing.md":"spurv.py draw --profile manifold --experimental-headless","references/slots.md":"spurv.py prepare --profile slotted_plate; затем spurv.py draw --profile slotted_plate","references/eccentric-bush.md":"spurv.py prepare --profile eccentric_bush; затем spurv.py draw --profile eccentric_bush","references/polar-pattern.md":"spurv.py prepare --profile polar_flange; затем spurv.py draw --profile polar_flange","references/conical-sleeve.md":"spurv.py prepare --profile conical_sleeve; затем spurv.py draw --profile conical_sleeve","references/bearing-cup.md":"spurv.py prepare --profile bearing_cup; затем spurv.py draw --profile bearing_cup","references/dovetail-guide.md":"spurv.py prepare --profile dovetail_guide; затем spurv.py draw --profile dovetail_guide","references/stepped-section.md":"spurv.py prepare --profile stepped_section; затем spurv.py draw --profile stepped_section","references/bent-section.md":"spurv.py prepare --profile bent_section; затем spurv.py draw --profile bent_section"}.get(ref)
    return {"family":family,"route":selected,"profile_reference":ref,
            "unhandled_features":residual,"missing_required_features":missing,
            "auto_draft_candidate":selected=="draft", "draft_entrypoint":entry if selected in {"draft","experimental"} else None,
            "release_allowed":False,"next_check":(
              "Подтвердить обязательные геометрические признаки и проверить непокрытые." if missing or residual else
              "Экспериментальная ветка заблокирована по умолчанию; проверить явно в среде CAD." if selected=="experimental" else
              "Сверить входной STEP и требования; для неизвестного признака не выдавать лист как полностью размеренный.")}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("family");cli.add_argument("features",nargs="+")
    p=cli.parse_args();print(json.dumps(route(p.family,p.features),ensure_ascii=False,indent=2))
