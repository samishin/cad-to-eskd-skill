#!/bin/bash
set -e
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD/scripts"
base=tests/opposed_inner_cone_live
mkdir -p verification/live-opposed-inner "$base/historical"
python scripts/spurv.py demo --profile opposed_inner_cone_spindle --out actual/opposed-demo --freecad-lib /usr/lib/freecad-python3/lib --cad-python /usr/bin/python3 >actual/opposed-demo.log 2>&1
python scripts/spurv.py verify actual/opposed-demo >actual/opposed-demo-verify.log 2>&1
for c in novel boundary; do
 python scripts/spurv.py draw "$base/$c.step" --profile opposed_inner_cone_spindle --requirements "$base/$c-requirements.json" --out "verification/live-opposed-inner/$c-output" --freecad-lib /usr/lib/freecad-python3/lib --cad-python /usr/bin/python3 >"actual/opposed-$c.log" 2>&1
 python scripts/spurv.py verify "verification/live-opposed-inner/$c-output" >"actual/opposed-$c-verify.log" 2>&1
 if [ ! -e "$base/historical/$c.pdf" ]; then mv "$base/$c.pdf" "$base/historical/$c.pdf"; else rm "$base/$c.pdf"; fi
 if [ ! -e "$base/historical/$c-package" ]; then mv "$base/$c-package" "$base/historical/$c-package"; else mv "$base/$c-package" "$base/historical/$c-package-restored-copy"; fi
 cp "verification/live-opposed-inner/$c-output/drawing.pdf" "$base/$c.pdf"
 cp -a "verification/live-opposed-inner/$c-output" "$base/$c-package"
done
python "$base/test_opposed_inner_live.py" >actual/opposed-full.log 2>&1
