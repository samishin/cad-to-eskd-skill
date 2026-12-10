from pathlib import Path
import runpy

check=runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts/casting_links.py"))["check_casting_links"]
surfaces={"cast_left":"unmachined","cast_right":"unmachined",
          "machined_a":"machined","machined_b":"machined"}
rows=[{"id":"cast_axial","axis":"X","ends":["cast_left","machined_a"],"role":"working"},
      {"id":"machined_pitch","axis":"X","ends":["machined_a","machined_b"],"role":"working"},
      {"id":"cast_axial_summary","axis":"X","ends":["machined_b","cast_right"],"role":"reference"},
      {"id":"cast_vertical","axis":"Z","ends":["cast_left","machined_b"],"role":"working"}]
assert check(rows,surfaces)["status"]=="unverified"
assert check(rows,surfaces,scope_confirmed=True)["status"]=="listed_checks_pass"
bad=[dict(r) for r in rows];bad[2]["role"]="working"
assert check(bad,surfaces,scope_confirmed=True)["conflicts"]=={"X":["cast_axial","cast_axial_summary"]}
del surfaces["cast_left"]
assert check(rows,surfaces,scope_confirmed=True)["unknown_surface_states"]==["cast_axial","cast_vertical"]
print("PASS: второй рабочий переход по X отклонён; справочный не учитывается; неизвестное не засчитывается.")
