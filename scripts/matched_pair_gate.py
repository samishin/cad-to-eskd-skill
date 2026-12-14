"""Приёмка номера пары и отдельная плоская проверка цилиндра."""
def pair_identity(rows,designation,revision):
    """Два наблюдения маркировки, не номинальный паспорт пары."""
    if len(rows)!=2:return "unverified_quantity"
    if {r.get("half") for r in rows}!={"upper","lower"}:return "unverified_roles"
    if any((r.get("designation"),r.get("revision"))!=(designation,revision) for r in rows):
        return "unverified_document"
    ids=[r.get("observed_pair_id") for r in rows]
    if not all(isinstance(s,str) and s.strip() and s==s.strip() for s in ids):
        return "unverified_marking"
    return "pair_id_matches" if ids[0]==ids[1] else "do_not_mix"

def in_seam_fit(half_diameters_um, centers_um, probe_um):
    """Параллельная ось в плоскости стыка; величины строго в мкм."""
    if (len(half_diameters_um)!=2 or len(centers_um)!=2
        or any(type(v) is not int for v in (*half_diameters_um,*centers_um,probe_um))
        or min(*half_diameters_um,probe_um)<=0):
        raise ValueError("Нужны целые микрометры и два полупрофиля.")
    # Храним удвоенные координаты, чтобы не терять половины мкм.
    intervals=[(2*x-d,2*x+d) for x,d in zip(centers_um,half_diameters_um)]
    chord2=min(b for _,b in intervals)-max(a for a,_ in intervals)
    allowed=[(a+probe_um,b-probe_um) for a,b in intervals]
    a=max(lo for lo,_ in allowed);b=min(hi for _,hi in allowed)
    return dict(chord_um=max(0,chord2)/2,intervals_um=[(v/2,w/2) for v,w in allowed],
                feasible=a<=b,axis_gap_um=max(0,a-b)/2,available_shift_um=max(0,b-a)/2,
                manufacturing_release_allowed=False)
