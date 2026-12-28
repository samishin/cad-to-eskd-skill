# Civil double-thread adjustment pin, new rev02
Route: civil_adjustment_pin_lateral_twoflat_socket_separate_blind_internal_external_threads_rev02.
Run integrated repo or isolated stage with SPURV_SCRIPTS/PYTHONPATH pointing at frozen scripts:
1. python geometry.py (new STEP copy only; exporter timestamp may vary).
2. python drawing.py
3. python check.py (actual positive and 39 negative mutations, byte-exact PDF replay)
4. python glyph_audit.py, python spacing_audit.py, python hatch_audit.py (two additional physical negative cases).
No release allowed, native KOMPAS and physical plotter not checked. SHA report and passport are revision-specific. Do not mix with lost rev01.
