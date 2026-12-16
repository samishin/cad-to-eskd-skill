"""Маршрут по заявленным признакам; не классификатор STEP и не выпуск КД."""
import argparse
import json

# Признаки семейства не заменяют его геометрический входной контроль.
PROFILES={
    "shaft":("draft","references/shaft.md",{"solid","stepped_cylinders","end_chamfers_45","ring_groove","fit_bands"}),
    "bushing":("draft","references/local-run.md",{"solid","coaxial_through_bore","counterbore","bore_fit"}),
    "flange":("draft","references/flange.md",{"solid","coaxial_hub","through_bore","single_equal_bolt_circle"}),
    "plate":("geometry","references/prismatic.md",{"solid","rectangular_outline","vertical_pocket","straight_slot","vertical_holes"}),
    "bracket":("reference","references/rib-sections.md",{"solid","longitudinal_rib","transverse_rib"}),
    "housing":("reference","references/gearbox.md",{"solid","casting_machined","coaxial_seats","offset_section"}),
    "manifold":("draft","references/housing.md",{"solid","orthogonal_channels","intersecting_channels","blind_counterbore"}),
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


def route(family,features):
    feature_set=set(features)
    if not family or not feature_set or any(not isinstance(f,str) or not f.strip() for f in features):
        raise ValueError("Укажи семейство и список наблюдаемых признаков.")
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
    elif family=="plate" and {"offset_counterbores","stepped_cut"} <= feature_set:
        status,ref,known=("reference","references/stepped-section.md",
                         {"solid","rectangular_outline","offset_counterbores","stepped_cut","through_hole","blind_flat_hole"})
    elif family=="plate" and {"round_outline","bent_cut"} <= feature_set:
        status,ref,known=("reference","references/bent-section.md",
                         {"solid","round_outline","bent_cut","through_hole","blind_flat_hole","counterbore"})
    elif family=="flange" and {"two_circular_patterns","clocking_hole"} <= feature_set:
        status,ref,known=("reference","references/polar-pattern.md",
                         {"solid","round_outline","through_bore","two_circular_patterns","clocking_hole","through_holes"})
    elif family=="bushing" and {"eccentric_bore","thin_wall_counterbore"} <= feature_set:
        status,ref,known=("reference","references/eccentric-bush.md",
                         {"solid","stepped_outer","eccentric_bore","thin_wall_counterbore","through_bore"})
    elif family=="bushing" and {"external_taper","fixed_control_plane"} <= feature_set:
        status,ref,known=("reference","references/conical-sleeve.md",
                         {"solid","external_taper","fixed_control_plane","coaxial_through_bore","counterbore","flange"})
    elif family=="plate" and "straight_rounded_slot" in feature_set:
        status,ref,known=("draft","references/slots.md",
                         {"solid","rectangular_outline","straight_rounded_slot","through_holes","blind_slot","through_slot"})
    residual=sorted(feature_set-known)
    # Простой фланец без подтверждения обязательных признаков не кандидат.
    # Эталон двух массивов и остальные профили имеют отдельные границы.
    if family=="flange" and ref=="references/flange.md":
        missing=sorted(known-feature_set)
        return {"family":family,"route":"manual" if missing or residual else status,
                "profile_reference":ref,"unhandled_features":residual,
                "missing_required_features":missing,
                "auto_draft_candidate":not missing and not residual,
                "release_allowed":False,
                "next_check":("Подтвердить обязательные признаки и проверить непокрытые."
                              if missing or residual else
                              "Проверить реальный STEP и требования перед построением черновика.")}
    return {"family":family,"route":"manual" if residual else status,"profile_reference":ref,
            "unhandled_features":residual,"auto_draft_candidate":status=="draft" and not residual,
            "release_allowed":False,"next_check":"Сверить входной STEP и требования; для неизвестного признака не выдавать лист как полностью размеренный."}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("family");cli.add_argument("features",nargs="+")
    p=cli.parse_args();print(json.dumps(route(p.family,p.features),ensure_ascii=False,indent=2))
