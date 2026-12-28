"""Generate exact source patch only after bulk acceptance; no direct modification."""
from pathlib import Path
import sys,difflib
root=Path(sys.argv[1]).resolve();p=root/'scripts/spurv.py';old=p.read_text();s=old
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
replace("        if sha(step)!=before or sha(model)!=before:raise ValueError('Исходный STEP изменился при выполнении.')", """        # Forward gate for actual generator routes selecting auxiliary Form1.
        # This is selected paper address/ink review, not applicability or release.
        form1_aux_profiles={'flange','pocket','slotted_plate','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft'}
        if a.profile in form1_aux_profiles or getattr(a,'require_form1_aux',False):
            from pdf_form1_aux_gate import review as verify_form1_aux
            aux=verify_form1_aux(stage/'drawing.pdf',req['designation'],required=True)
            write_json(stage/'form1-aux-review.json',aux)
        if sha(step)!=before or sha(model)!=before:raise ValueError('Исходный STEP изменился при выполнении.')""")
replace("    s=sub.add_parser('normcheck',help='Предварительный текстовый нормоконтроль PDF');s.add_argument('pdf',type=Path)","""    s=sub.add_parser('normcheck',help='Предварительный текстовый нормоконтроль PDF');s.add_argument('pdf',type=Path)
    s=sub.add_parser('form1-aux-review',help='Физический адрес и видимые графы 19–26 формы 1; не полная проверка ЕСКД');s.add_argument('pdf',type=Path);s.add_argument('--designation',required=True,help='Полное подтверждённое обозначение документа включая СБ');s.add_argument('--diagnostic-only',action='store_true',help='При отсутствии вернуть NOT_OBSERVED, не допуск')""")
replace("if name=='draw':s.add_argument('--out',type=Path,required=True);s.add_argument('--experimental-headless',action='store_true')","if name=='draw':s.add_argument('--out',type=Path,required=True);s.add_argument('--experimental-headless',action='store_true');s.add_argument('--require-form1-aux',action='store_true',help='Блокировать черновик без подтверждённых граф 19–26')")
replace("s.add_argument('--experimental-headless',action='store_true');deps(s)","s.add_argument('--experimental-headless',action='store_true');s.add_argument('--require-form1-aux',action='store_true',help='Блокировать черновик без подтверждённых граф 19–26');deps(s)")
replace("        if a.command=='normcheck':","""        if a.command=='form1-aux-review':
            from pdf_form1_aux_gate import review
            result=review(a.pdf,a.designation,required=not a.diagnostic_only);emit(result)
            return 0 if result['status']=='CHECKED_SELECTED_GRAPH19_26' else 3
        if a.command=='normcheck':""")
compile(s,str(p),'exec')
out=Path(__file__).with_name('spurv-forward-aux.patch')
out.write_text(''.join(difflib.unified_diff(old.splitlines(keepends=True),s.splitlines(keepends=True),fromfile='a/scripts/spurv.py',tofile='b/scripts/spurv.py')))
print(out)
