"""Приёмщик более сложных однолистовых профилей; фиксированные папки, без запуска пути из реестра."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile
PROFILES={"internal_opposite_helical_groove_bushing_independent_finite_channels_cylindrical_development":"0248","civilian_welded_inspection_frame_two_addressed_open_weld_groups_continuous_chain":"0247","lab_cover_fixture_ring_insert_three_fasteners_key_assembly":"0246","civil_housing_nested_asymmetric_triangular_stepped_chamber_equal_volume_unequal_ribs_two_addressed_pads":"0245","civilian_opposite_face_unequal_conical_through_bores_partial_slot_intersection_inspection_plate":"0244","civil_measurement_support_limited_planar_datum_two_orthogonal_sloping_planar_faces":"0243","two_oblique_blind_channels_separate_curved_chamber_housing":"0242","eccentric_torface_true_spherical_cap_independent_analytic_elliptic_to_round_axial_bore_ring":"0241","eccentric_elliptical_through_stepped_shaft_round_end_recess_independent_slot":"0239","three_separate_unequal_annular_sector_lands_two_blind_flat_bottom_holes":"0240","civil_measurement_panel_two_separate_axisymmetric_closed_conical_form_and_through_collar_ideal_normal_gauge":"0237","face_cam_axially_varied_true_surface_different_heights":"0238","civilian_measuring_spindle_opposed_internal_cones_separate_annular_grooves_flat":"0235","asymmetric_unequal_wing_adjustment_nut_tangent_external_rounds_single_open_notch_symbolic_internal_thread":"0236","civilian_eye_adjustment_screw_tangent_neck_asymmetric_boss_symbolic_external_thread_relief_separate_groove":"0231","dual_nonparallel_inclined_pads_offset_spherical_blind_chamber_housing":"0234","civil_measurement_cup_stepped_flange_two_unequal_angular_through_windows_at_separate_axial_levels":"0233","opposed_unequal_polar_blind_hole_arrays_eccentric_octagonal_through_passage_civilian_measurement_flange":"0232","orthogonal_opposed_partial_bends_corner_relief_sensor_bracket":"0229","left_torsion_spring_unequal_tangent_legs":"0230","stepped_hollow_measuring_spindle_eccentric_perpendicular_communicating_ports":"0228","sample_support_fixture_assembly_two_distinct_posts_four_pins":"0227","stepped_unequal_keyhole_aperture_tangent_microfillets_enlarged_views":"0225","civil_measurement_fixture_housing_nested_rectangular_pockets_communicating_opposed_unequal_ports_two_counterbored_holes":"0226","open_bridge_frame_two_unequal_longitudinal_ribs_disconnected_full_sections":"0224","civil_measurement_guide_block_two_opposed_oblique_through_bores_with_true_elliptic_entrances":"0223","asymmetric_cone_torus_conveyor_guide_roller_three_indexed_flats":"0222","wedge_fixture_block_offset_bore_end_half_cylinder_stepped_blind_pocket":"0221","offset_dogleg_hand_indicator_lever_orthogonal_stepped_eyes":"0220","blind_measuring_cup_flange_flat_partial_90_degree_internal_groove":"0219","crossed_separate_v_and_round_bottom_groove_stepped_inspection_rail":"0218","asymmetric_through_step_slot_dual_unequal_flat_support_measuring_table_clamp":"0217","symmetric_gauge_support_half_view_section_bottom_local":"0216","dual_oblique_rounded_slots_nested_step_civilian_inspection_plate":"0215","crossed_unequal_depth_open_stopped_grooves_inspection_block":"0214","flats_slotted_bushing":"0059","radial_ports_bushing":"0060","double_keyway_shaft":"0061","bend_window":"0062","asymmetric_t_slot":"0063","equal_bore_dual_fit":"0064","upright_full_cut":"0065","long_threaded_stud":"0066","v_block_relief":"0067","orthogonal_pocket_housing":"0068","fixture_flat_flange":"0069","asymmetric_channel_bracket":"0070","asymmetric_bearing_cup":"0072","inclined_metrology_seat":"0071","shouldered_fixture_bolt":"0073","adjustable_support_assembly":"0074","cast_dual_rib_bearing_housing":"0076","stepped_l_window_plate":"0077","flange_adjustment_nut":"0075","tangent_arc_adjustment_cam":"0078","cantilever_bearing_roller_assembly":"0080","socket_shoulder_screw":"0082","fixture_pin_cross_hole":"0079","involute_spur_gear":"0081","slotted_adjustment_nut":"0083","asymmetric_bore_fork_support":"0084","adjustable_screw_support_assembly":"0085","split_tab_washer":"0086","adjustable_measurement_stop_assembly":"0089","rectangular_open_constant_gauge_rounded_tray_notch":"0191","inclined_through_bore_bushing_independent_flange_annular_groove":"0190","double_draft_unequal_longitudinal_rib_offset_pad_blind_bore_support":"0192","stepped_dual_external_nominal_metric_left_right_threads_hex_separate_reliefs":"0189","reuleaux_three_arc_asymmetric_bore_rotary_plate":"0187","stepped_pin_rotated_square_through_hole_open_end_rounded_slot":"0188","oblong_flange_eccentric_round_boss_local_sector_groove":"0186","exact_parabolic_saddle_two_unequal_lands_four_blind_bores":"0185","shaft_triangular_intermediate_stage_blind_axial_counterbore_groove":"0184","slanted_face_stepped_cup_longitudinal_nonaxisymmetric_channel_two_blind_bores":"0183","opposed_unequal_level_side_pockets_open_ramp_fixture_body":"0181","open_annular_sector_opposed_toroidal_flanged_lips":"0182","eccentric_pin_square_neck_polygon_stop_open_flat_notch_cross_bore":"0178","independent_dual_v_prism_integral_guide_assembly":"0180","noninvolute_analytic_circular_crest_straight_flank_sector":"0179","half_annular_insert_local_sector_recess_opposite_blind_holes":"0177","orthogonal_offset_planar_seats_toroidal_elbow_open_step_housing":"0173","clipped_flange_nested_spherical_seat_three_true_countersinks":"0176","eccentric_rotated_elliptical_closed_variable_width_cam_groove":"0175","asymmetric_octagonal_collar_hollow_roller_blind_oblique_bore":"0174","asymmetric_single_bend_tapered_fixture_plate":"0172","inclined_stopped_asymmetric_undercut_prismatic_guide":"0171","annular_flange_nut_unequal_same_end_slots_opposing_face_torus":"0170","opposed_dual_cone_shaft_open_round_end_keyway_relief":"0169","unequal_radius_z_offset_web_slot_open_notch":"0168","inclined_link_dual_nominal_vertical_rollers_assembly":"0167","internal_semicircular_torus_stepped_sleeve_asymmetric_end_slot":"0166","shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad":"0165","asymmetric_stepped_semicircular_cover_opposite_blind_bores":"0164","removable_hinge_clamp_arm_mixed_ears_assembly":"0163","dual_open_cylindrical_segment_prismatic_key_oblique_pocket":"0162","spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread":"0161","serial_open_return_hem_cover":"0160","asymmetric_heptagon_flange_adapter_independent_crosschannels":"0159","stepped_annular_sector_whole_inclined_face":"0157","eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore":"0158","dual_nominal_bushing_jig_plate_assembly":"0154","six_tangent_arc_trilobed_inspection_shaft":"0156","asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall":"0155","semicircular_shroud_integral_flanges":"0153","involute_sector_asymmetric_mount":"0152","intersecting_blind_cylindrical_pockets_open_saddle_housing":"0151","asymmetric_t_head_fixture_bolt":"0146","dual_spherical_cap_inspection_plate":"0150","castellated_hex_nut":"0147","asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove":"0149","open_parabolic_track_independent_station_control_civilian_disk":"0148","asymmetric_hex_shaft_oblique_cross_bore_open_slot":"0145","unequal_width_nonuniform_angle_internal_keyed_profile_civilian_bushing":"0143","round_rounded_rectangle_loft_guard":"0144","asymmetric_open_ring_two_ears":"0142","square_instrument_flange_closed_rounded_rectangular_groove":"0141","skew_stepped_rounded_channel_guide":"0140","analytic_ellipses_offset_asymmetric_rounded_window_civilian_flange":"0139","polygon_socket_stepped_inspection_spindle":"0138","dual_crankshaft_distinct_cheeks":"0137","communicating_stepped_pockets_offset_bosses_oblique_rib_civilian_cover":"0136","helical_involute_gear":"0133","asymmetric_insert_holder_conditional_screw":"0135","interleaved_tubular_knuckle_hinge_assembly":"0134","two_left_trapezoid_threads_symbolic_civilian_hand_feed_screw":"0132","asymmetric_flanged_formed_instrument_cup":"0130","variable_pitch_cylindrical_compression_spring":"0129","semitubular_stepped_rivet":"0131","alternating_rounded_slots_civilian_collet":"0128","helical_lubrication_sleeve":"0127","noncollinear_three_center_packaging_cam":"0126","welded_fixture_bracket":"0125","keyed_dual_bush_sleeve_coupling_assembly":"0124","rotary_plate_two_true_arc_slots":"0123","asymmetric_dual_track_toroidal_guide_roller":"0122","circular_positioning_base_assembly":"0121","eccentric_tangent_cam":"0120","conical_adapter_two_radial_slots":"0116","asymmetric_oblique_ribbed_radial_cover":"0119","nested_stepped_sliding_carriage_assembly":"0117","rounded_window_hemisphere_pin":"0118","dual_radial_lubrication_adapter":"0110","three_bend_stepped_sheet_cover":"0115","opposed_unequal_end_slot_fixture_nut":"0114","fixture_square_end_spindle":"0113","asymmetric_bushed_pulley_shaft_assembly":"0112","asymmetric_orthogonal_ears_mounting_flange":"0111","blind_threaded_fixture_pin_two_grooves":"0108","inclined_blind_pocket_instrument_housing":"0109","asymmetric_wedge_two_normal_bores":"0107","fixture_adjustment_pin_screw":"0103","asymmetric_clamp_angle_fixture_assembly":"0106","nonparallel_integral_bent_bracket":"0105","asymmetric_dual_flat_inspection_support":"0104","eccentric_counterbore_instrument_flange":"0102","asymmetric_four_boss_bearing_cover":"0099","asymmetric_hollow_inspection_spindle":"0101","asymmetric_t_slot_nut":"0100","double_supported_bushed_roller_assembly":"0097","labyrinth_groove_sleeve":"0096","asymmetric_educational_straight_rack":"0098","unequal_angle_bent_cable_cover":"0094","internal_straight_spline_sleeve":"0095","asymmetric_milled_reducer_cover":"0092","asymmetric_double_groove_pulley":"0093","asymmetric_oblique_pocket_clamping_shoe":"0091","cast_offset_pocket_rib_housing":"0090","stopped_groove_stepped_guide_housing":"0088","spherical_alignment_washer":"0087"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(root,profile,step,pdf,passport):
    sid=PROFILES[profile]; folder=(root/"examples"/("hlr-"+sid)).resolve()
    expected=[folder/("SPURV-"+sid+".step"),folder/("SPURV-"+sid+".pdf"),folder/"corpus-passport.json"]
    if [q.resolve() for q in (step,pdf,passport)]!=expected:
        raise ValueError("Фиксированному профилю передан другой комплект.")
    req=folder/"requirements.json";p=json.loads(passport.read_text())
    expected={"designation":"СПУРВ."+sid,"step_sha256":sha(step),"profile_requirements_sha256":sha(req),"manufacturing_release_allowed":False,"profile":profile}
    if sid=="0062":
        linked=("prism.step","cut-only.dxf","layout-diagnostic.dxf")
        expected["linked_sha256"]={name:sha(folder/name) for name in linked}
    if sid in {"0074","0080","0085","0089","0097","0106","0112","0121","0180","0167","0163","0154","0135","0134","0125","0124"}:
        expected["linked_sha256"]={name:sha(folder/name) for name in ("specification.pdf","specification.csv")}
    if sid in {"0135","0154","0163"}:
        expected["linked_sha256"]["xcaf-inventory.json"]=sha(folder/"xcaf-inventory.json")
    if sid in {"0227","0246","0247"}:
        expected["linked_sha256"]={name:sha(folder/name) for name in ("specification.pdf","specification.csv","occurrences.csv")}
    if sid=="0117":
        expected["linked_sha256"]={name:sha(folder/name) for name in ("specification.pdf","specification.csv","subassembly-specification.pdf","subassembly-specification.csv")}
    if sid in {"0236","0235","0238","0237","0240","0239","0241","0242","0243","0244","0245","0246","0247","0248","0231","0234","0233","0232","0229","0230","0228","0227","0225","0226","0224","0223","0222","0221","0220","0219","0218","0217","0216","0215","0214","0083","0084","0085","0086","0089","0191","0190","0192","0189","0187","0188","0186","0185","0184","0183","0181","0182","0178","0180","0179","0177","0173","0176","0175","0174","0172","0171","0170","0169","0168","0167","0166","0165","0164","0163","0162","0161","0160","0159","0157","0158","0154","0156","0155","0153","0152","0151","0146","0150","0147","0149","0148","0145","0143","0144","0142","0141","0140","0139","0138","0137","0136","0133","0135","0134","0132","0130","0129","0131","0128","0127","0126","0125","0124","0123","0122","0121","0120","0116","0119","0117","0118","0110","0115","0114","0113","0112","0111","0108","0109","0107","0103","0106","0105","0104","0102","0099","0101","0100","0097","0096","0098","0094","0095","0092","0093","0091","0090","0088","0087"}:
        release_blockers=p.get("release_blockers")
        if not isinstance(release_blockers,list) or not release_blockers or any(not isinstance(x,str) or not x.strip() for x in release_blockers):
            raise ValueError("Не подтверждены блокирующие выпуск обстоятельства.")
        expected.update(revision=json.loads(req.read_text())["revision"],pdf_sha256=sha(pdf),release_blockers=release_blockers)
    if sid=="0248":
        expected.update(report_sha256=sha(folder/"report.json"),halfspace_audit_sha256=sha(folder/"halfspace-audit.json"),glyph_audit_sha256=sha(folder/"glyph-audit.json"),tt_diff_audit_sha256=sha(folder/"tt-diff-audit.json"))
    if sid=="0248":
        aux=folder/"auxiliary-diff-audit.json"
        expected["auxiliary_diff_audit_sha256"]=sha(aux)
        chain=json.loads(aux.read_text())
        previous="1405433d883b16a62c99bfcd3e6cbceee0304a47c25b75fdcb83b5ef14a1f343"
        if chain["old_sha256"]!=previous or chain["new_sha256"]!=sha(pdf) or chain["repeat_sha256"]!=sha(pdf) or chain["manufacturing_release_allowed"] is not False or any(x["outside"] for x in chain["raster"]):
            raise ValueError("Invalid auxiliary graphic migration chain")
        if json.loads((folder/"tt-diff-audit.json").read_text())["new_pdf_sha256"]!=previous:
            raise ValueError("Invalid historical technical text migration chain")
        report=json.loads((folder/"report.json").read_text());glyph=json.loads((folder/"glyph-audit.json").read_text())
        if report["pdf"]["pdf_sha256"]!=sha(pdf) or glyph["pdf_sha256"]!=sha(pdf) or glyph["overlap_cases"] or report["negative_count"]!=42 or report["exact_pdf_replay"] is not True:
            raise ValueError("Invalid exact current graphic verification evidence")
    if sid in {"0060","0061","0063","0064","0066","0067","0068","0069","0071","0072","0073","0075","0076","0077","0078","0081"}:
        # Corrected legacy sheets explicitly bind their revised PDF.
        # The exact expected hash is mandatory, not an optional weaker check.
        expected["pdf_sha256"]=sha(pdf)
    if sid=="0065":
        from datum0065_glyph_gate import validate as validate_0065
        expected=validate_0065(root,folder,step,pdf,req,p,expected)
    if sid=="0063":
        from datum0063_gate import validate as validate_0063
        expected=validate_0063(root,folder,step,pdf,req,p,expected)
    if sid=="0084":
        from fork0084_datum_gate import validate as validate_0084
        expected=validate_0084(root,folder,step,pdf,req,p,expected)
    from terminal_transition_gate import BINDINGS,validate as validate_terminal
    if sid in BINDINGS:expected=validate_terminal(root,sid,expected)
    if p!=expected:
        raise ValueError("Не совпала привязка паспорта к STEP/требованиям; запрет выпуска обязателен.")
    sys.path.insert(0,str(folder))
    import check,drawing
    if sid=="0248":
        solid,records,uv=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs);e["geometry"]=records
    elif sid=="0243":
        solid,gs,records=check.check_model(step);e=check.check_pdf(pdf,solid,gs);e["geometry"]=records
    elif sid=="0239":
        solid,records=check.check_model(step);e=check.verify_pdf(pdf,check.views(solid));e["geometry"]=records
    elif sid=="0230":
        solid,records=check.check_model(step);e=check.verify_pdf(pdf,records);e["geometry"]=records
    elif sid=="0247":
        assembly,occurrences,records=check.check_model(step);e=check.check_pdf(pdf,assembly,occurrences,records);e["geometry"]={k:v for k,v in records.items() if k!="actual_views"}
        sp,cc,oc=(folder/n for n in ("specification.pdf","specification.csv","occurrences.csv"));check.check_spec(sp,cc,oc)
        import fitz
        with fitz.open(sp) as doc:form=check.verify_form2(doc[0],check.R["designation"],check.R["name"])
        e["specification"]={"form2":form,"spec_sha256":sha(sp),"csv_sha256":sha(cc),"occurrences_sha256":sha(oc)}
    elif sid in {"0227","0246"}:
        assembly,occurrences,records=check.check_model(step);e=check.check_pdf(pdf,assembly,occurrences,records);e["geometry"]=records;e["specification"]=check.check_spec(folder/"specification.pdf",folder/"specification.csv",folder/"occurrences.csv",records)
    elif sid=="0059":
        solid,a,b=check.check_model(step);e=check.check_pdf(pdf,solid,a,b)
    elif sid=="0060":
        solid,a,b,_=check.check_model(step);e=check.check_pdf(pdf,solid,a,b)
    elif sid in {"0061","0217"}:
        solid,records=check.check_model(step);e=check.check_pdf(pdf,solid);e["geometry"]=records
    elif sid in {"0172","0177","0182","0186","0191"}:
        solid,records,views=check.check_model(step);e=check.check_pdf(pdf,solid,views);e["geometry"]=records
    elif sid in {"0100","0102","0105"}:
        solid,records=check.geometry(step);e=check.pdfcheck(pdf,solid);e["geometry"]=records
    elif sid in {"0236","0237","0241","0245","0219","0221","0223","0226","0232","0233","0234"}:
        solid,records=check.check_model(step);e=check.check_pdf(pdf,solid,check.views(solid));e["geometry"]=records
    elif sid in {"0235","0238","0240","0242","0243","0244","0246","0247","0248","0231","0229","0228","0225","0224","0222","0220","0218","0216","0215","0214","0063","0064","0065","0066","0067","0068","0069","0070","0072","0071","0073","0074","0076","0077","0075","0078","0080","0082","0079","0081","0083","0084","0085","0086","0089","0191","0190","0192","0189","0187","0188","0186","0185","0184","0183","0181","0182","0178","0180","0179","0177","0173","0176","0175","0174","0172","0171","0170","0169","0168","0167","0166","0165","0164","0163","0162","0161","0160","0159","0157","0158","0154","0156","0155","0153","0152","0151","0146","0150","0147","0149","0148","0145","0143","0144","0142","0141","0140","0139","0138","0137","0136","0133","0135","0134","0132","0130","0129","0131","0128","0127","0126","0125","0124","0123","0122","0121","0120","0116","0119","0117","0118","0110","0115","0114","0113","0112","0111","0108","0109","0107","0103","0106","0105","0104","0102","0099","0101","0100","0097","0096","0098","0094","0095","0092","0093","0091","0090","0088","0087"}:
        solid,records=check.check_model(step)
        e=check.check_pdf(pdf,solid,records,folder/"specification.pdf",folder/"specification.csv") if sid in {"0135","0154","0163","0167","0180"} else check.check_pdf(pdf,solid,records)
        e["geometry"]=records
    else:
        from flat_dxf import audit as flat_audit,create as flat_create
        solid,records=check.check_model(step);e=check.check_pdf(pdf,solid,records);e["geometry"]=records
        bad=check.load_model(folder/"prism.step")
        witnesses=check.end_witness(bad)
        if not (len(witnesses)==2 and check.near(witnesses[1][1],45) and check.near(witnesses[0][1],62.114433)):
            raise ValueError("Негативный образец не подтверждает расхождение внутренней кромки при одинаковом внешнем окончании.")
        try:check.check_model(folder/"prism.step")
        except (ValueError,AssertionError):pass
        else:raise ValueError("Принята неверная призма.")
        e["negative_inner_angle_deg"]=witnesses[0][1]
        e["cut_dxf"]=flat_audit(folder/"cut-only.dxf",records,layout=False)
        e["layout_dxf"]=flat_audit(folder/"layout-diagnostic.dxf",records,layout=True)
        with tempfile.TemporaryDirectory() as work:
            for name,layout in (("cut-only.dxf",False),("layout-diagnostic.dxf",True)):
                target=Path(work)/name;flat_create(target,layout=layout)
                flat_audit(target,records,layout=layout)
    if sid in {"0059","0063"}:
        from pdf_line_weights import audit as weight_audit
        weights=weight_audit(pdf,sid)
        if weights["findings"]:
            raise ValueError("Графическая иерархия линий точного профиля нарушена: "+json.dumps(weights["findings"],ensure_ascii=False))
        e["line_weight_witnesses"]=weights["roles"]
    with tempfile.TemporaryDirectory() as td:
        candidate=Path(td)/"candidate.pdf";drawing.render(step,candidate)
        if sha(candidate)!=sha(pdf):raise ValueError("Хранимый лист отличается от повторной сборки.")
        if sid in {"0074","0080","0085","0089","0097","0106","0112","0121","0180","0167","0163","0154","0135","0134","0125","0124"}:
            spec=Path(td)/"specification.pdf";csv=Path(td)/"specification.csv"
            drawing.specification(spec);drawing.spec_csv(csv)
            for path in (spec,csv):
                if sha(path)!=expected["linked_sha256"][path.name]:raise ValueError("Спецификация или CSV не совпадает с повторной сборкой.")
            e["linked_sha256"]=expected["linked_sha256"]
        if sid in {"0154","0163"}:
            saved=json.loads((folder/"xcaf-inventory.json").read_text())
            if sid=="0154":
                valid=saved.get("step_sha256")==sha(step) and saved.get("manufacturing_release_allowed") is False and saved.get("addresses")==records["xcaf_addresses"]
            else:  # 0163 is a raw address map, bound to this STEP by the exact linked passport hash.
                valid=saved==records["xcaf_addresses"]
            if not valid:raise ValueError("Наблюдаемые адреса XCAF не совпадают с текущим STEP.")
            e["xcaf_inventory_rechecked"]=True
        if sid=="0135":
            import subprocess
            run=subprocess.run([sys.executable,str(root/"scripts"/"assembly_intake.py"),str(step)],capture_output=True,text=True,timeout=60,check=True)
            observed=json.loads(run.stdout);saved=json.loads((folder/"xcaf-inventory.json").read_text())
            if observed!=saved or observed.get("status")!="observed_inventory":
                raise ValueError("Наблюдаемый XCAF-инвентарь не совпадает с текущим STEP.")
            e["xcaf_inventory_rechecked"]=True
        if sid in {"0227","0246"}:
            for name,render_fn in (("specification.pdf",drawing.specification),("specification.csv",drawing.spec_csv),("occurrences.csv",drawing.occurrences_csv)):
                path=Path(td)/name;render_fn(path)
                if sha(path)!=expected["linked_sha256"][name]:raise ValueError("Связанный файл 0227 не совпадает с повторной сборкой: "+name)
            e["linked_sha256"]=expected["linked_sha256"]
        if sid=="0117":
            for child,prefix in ((False,""),(True,"subassembly-")):
                spec=Path(td)/(prefix+"specification.pdf");csv=Path(td)/(prefix+"specification.csv")
                drawing.specification(spec,child=child);drawing.spec_csv(csv,child=child)
                for path in (spec,csv):
                    if sha(path)!=expected["linked_sha256"][path.name]:raise ValueError("СБ/вложенная спецификация или CSV не совпадает с повторной сборкой.")
            e["linked_sha256"]=expected["linked_sha256"]

    return {"pdf_sha256":sha(pdf),"audit":"occt_sections_and_conditional_spring_fixed_fixture" if sid in {"0129","0230"} else "occt_gear_geometry_and_conditional_teeth_fixed_fixture" if sid=="0133" else "occt_hlr_and_raster_fixed_fixture","shape_signature":profile+"_fixed_nominal_01","evidence":e}
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("profile",choices=PROFILES);cli.add_argument("step",type=Path);cli.add_argument("pdf",type=Path);cli.add_argument("passport",type=Path);a=cli.parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1],a.profile,a.step,a.pdf,a.passport),ensure_ascii=False))
