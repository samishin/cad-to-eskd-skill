# New revision: civilian selective tang hardness exception
Route: civil_asymmetric_measurement_stop_rectangular_tang_selective_four_face_hardness_exception_rev02.
Run from an integrated repo or isolated stage with SPURV_SCRIPTS/PYTHONPATH pointing at the frozen scripts:
1. python geometry.py (only to regenerate a new copy of STEP; its export timestamp may change).
2. python drawing.py
3. python check.py (actual positive and 36 negative cases, deterministic PDF only).
4. python glyph_audit.py and python spacing_audit.py
No release allowed, native KOMPAS and physical plotter not checked. SHA report and passport are revision-specific. Do not mix with lost rev01.
