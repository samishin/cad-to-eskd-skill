# Civil opposed blind chambers, new rev02
Route: civil_opposed_round_rectangular_blind_chambers_single_oblique_connection_rev02.
Run integrated repo or isolated stage with SPURV_SCRIPTS/PYTHONPATH pointing at frozen scripts:
1. python geometry.py (new STEP copy only; exporter timestamp may vary).
2. python drawing.py
3. python check.py (actual positive and 33 negatives, byte-exact PDF replay)
4. python glyph_audit.py and python spacing_audit.py
No release allowed, native KOMPAS and physical plotter not checked. SHA report and passport are revision-specific. Do not mix with lost rev01.
