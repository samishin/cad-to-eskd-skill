"""Приёмка зарегистрированных учебных листов из одного архива."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
ROUTES={"native_shaft","native_manifold","section_rib","flange","pocket","slotted_plate","bearing_cup","stepped_section","bent_section","polar_flange","eccentric_bush","conical_sleeve","dovetail_guide","two_gear_shaft","straight_spline","reworked_assembly","grouped_plate","inclined_window","honed_sleeve","z_bracket","partial_datum","cz_beam","mmc_shoe","matched_guide","runout_shaft","selective_support","balanced_rotor","seal_journal","slot_datum_plate","back_counterbore","blind_depth_plate","indexed_flats","cross_channel","inclined_bores","leaf_spring","external_adapter","external_upright","external_insert","keyed_ring","split_instrument_holder","opposite_cones","opposed_bores","coating_address","ramp_pocket","island_pocket"}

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

def _run(base,script,*arguments,interpreter=sys.executable):
    p=subprocess.run([interpreter,str(base/script),*map(str,arguments)],capture_output=True,text=True,timeout=100)
    if p.returncode:
        raise ValueError(f"{script}: {(p.stdout+p.stderr)[-1800:]}")
    return p.stdout

def _measure_archived(row,base,lib,cad_python,folder):
    kind=row["profile"]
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
            result={k:row[k] for k in ("id","profile","pdf_sha256")}
            try:
                if row["profile"] in {"native_shaft","native_manifold"} and error_native:
                    raise ValueError(error_native)
                folder=Path(work)/str(i);folder.mkdir()
                evidence=_measure_archived(row,base,lib,cad_python,folder)
                if evidence.get("pdf_sha256")!=row["pdf_sha256"]:
                    raise ValueError("Аудитор не подтвердил хеш хранимого PDF.")
                if sig:=evidence.get("shape_signature"):
                    k=(row["profile"],sig)
                    if k in shapes:raise ValueError("Номинальная геометрия уже зарегистрирована под другим номером.")
                    shapes.add(k)
                result.update(status="passed",evidence=evidence)
            except BindingError as exc:
                result.update(status="blocked",reason=str(exc),findings=[exc.finding])
            except (ValueError,TypeError,KeyError,OSError,EOFError,subprocess.TimeoutExpired) as exc:
                result.update(status="blocked",reason=str(exc))
            sheets.append(result)
    return {"target":m["target"],"verified_training_sheets":sum(r["status"]=="passed" for r in sheets),
            "sheets":sheets,"manufacturing_release_allowed":False}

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
