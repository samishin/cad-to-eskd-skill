"""Фактический CLI, из чужого рабочего каталога: узкий эталон и ручной отказ."""
import json
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
cli=root/"scripts"/"profile_preflight.py"
geometry=("solid","rectangular_outline","straight_rounded_slot","through_holes",
          "lower_counterbores","rear_ledge")
datum,feature="datum_slot_mmc","shared_position_group_mmc"
ref="references/slot-datum-group.md"


def test(work, features, route, reference, missing=(), extra=()):
    r=json.loads(check_output([sys.executable,str(cli),"plate",*features],cwd=work))
    assert r["route"]==route and r["profile_reference"]==reference,r
    assert (root/reference).is_file()
    assert r.get("missing_required_features",[])==sorted(missing),r
    assert r["unhandled_features"]==sorted(extra),r
    assert r["auto_draft_candidate"] is (route=="draft"),r
    assert r["release_allowed"] is False,r


with TemporaryDirectory() as work:
    full=geometry+(datum,feature)
    test(work,full,"reference",ref)
    test(work,geometry+(datum,),"manual",ref,missing=(feature,))
    test(work,geometry+(feature,),"manual",ref,missing=(datum,))
    test(work,geometry,"manual",ref,missing=(datum,feature))
    test(work,full+("angled_hole",),"manual",ref,extra=("angled_hole",))
    test(work,geometry[:-1]+(datum,feature),"manual",ref,missing=("rear_ledge",))
    test(work,geometry[:4],"draft","references/slots.md")
    test(work,("solid","rectangular_outline","offset_counterbores","stepped_cut",
               "through_hole","blind_flat_hole"),"reference","references/stepped-section.md")
    test(work,("solid",datum),"manual",ref,missing=geometry[1:]+(feature,))
print("PASS: 9 вызовов CLI; эталон не открывает генерацию или выпуск.")
