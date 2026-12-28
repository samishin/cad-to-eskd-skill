# Civil annular thin-wall corrugations
Route: civil_bellows_like_annular_thin_wall_three_axial_corrugations_nonuniform_root_profile.
Run integrated repo or isolated stage with SPURV_SCRIPTS/PYTHONPATH pointing at frozen scripts:
1. python geometry.py (new STEP copy only; exporter timestamp may vary).
2. python drawing.py
3. python check.py (actual positive and 39 negative mutations, byte-exact PDF replay)
4. python glyph_audit.py, python spacing_audit.py, python hatch_audit.py (two additional physical negative cases).
No pressure/seal/fatigue/process or manufacturing release allowed. Native KOMPAS and physical plotter not checked. SHA report and passport are revision-specific.
