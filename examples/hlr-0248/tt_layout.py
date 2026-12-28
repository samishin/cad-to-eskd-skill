"""One exact source-qualified continuous TT column above the Form-1 stamp.
ГОСТ Р 2.316-2023 §§6.2–6.3; no general TT recognizer or industrial release.
"""
import math
import fitz
U=72/25.4
# Independent authority of exact existing text, not imported from the renderer.
EXPECTED=(
 '1. * Размер для справок.',
 '2. X — от левого торца; φ=0° — наружная лыска (+Y).',
 '    Угол φ возрастает от +Y к +Z. Сечение И–И:',
 '    шов φ=0° (360°), взгляд радиально от оси.',
 '3. Начало и конец — координаты центролиний канавок.',
 '    Знак φ определяет направление при росте X.',
 '    Центролинии лежат на цилиндре ⌀40.',
 '4. Радиусы профилей заданы в нормальных плоскостях.',
 '    Концы канавок — плоскости, нормальные к центролиниям.',
 '    Разрез Б–Б: x=21; Д–Д: x=63; плоскости нормальные.',
 '5. Материал, допуски, шероховатость и технология не заданы.',
 '6. Канавки не резьбовые. Учебная геометрия.',
 '    Не для производства.',
)
def tt_trace(page):
 out=[]
 for s in EXPECTED:
  seq=[t for t in page.get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])==s]
  assert len(seq)==1,('TT exact source text once',s,len(seq))
  out.append(seq[0])
 return out
def verify_tt_layout(page):
 traces=tt_trace(page);bboxes=[];baseline=[]
 for i,t in enumerate(traces):
  x0,y0,x1,y1=[v/U for v in t['bbox']]
  ox,oy=[v/U for v in t['chars'][0][2]]
  assert abs(ox-718)<.035 and abs(oy-(449+i*6.5))<.035,('TT directly above Form1',i,ox,oy)
  assert 717<x0<x1<836 and 440<y0<y1<534,('TT column bounds',i)
  assert x1-x0<185,('TT max column width',i)
  bboxes.append((x0,y0,x1,y1));baseline.append(oy)
 assert all(bboxes[i][3]<bboxes[i+1][1] for i in range(len(bboxes)-1)),'TT lines overlap'
 top=bboxes[0][1];bottom=bboxes[-1][3]
 # Exact table lower border 440; Form1 top at 534. Entire unobstructed corridor to stamped title block.
 assert top-440>3 and 534-bottom>3,('TT clearance',top,bottom)
 assert 836-max(q[2] for q in bboxes)>=2.8,'TT right frame clearance'
 for a,b in [(440+.5,top-.5),(bottom+.5,533.5)]:
  clip=fitz.Rect(651*U,a*U,835.5*U,b*U)
  z=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=clip,colorspace=fitz.csGRAY,alpha=False)
  assert min(z.samples)>=245,('TT blank corridor',a,b)
 # Along the change-table field x651..716, leave a continuous free strip above form1.
 z=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(651.5*U,440.5*U,715.5*U,533.5*U),colorspace=fitz.csGRAY,alpha=False)
 assert min(z.samples)>=245,'TT changes-table continuation clearance'
 # old placement must be clear after relocation; no duplicate text/ghost
 old=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(318*U,452*U,440*U,571*U),colorspace=fitz.csGRAY,alpha=False)
 assert min(old.samples)>=245,'TT obsolete location not blank'
 return {'current_gost':'ГОСТ Р 2.316-2023 §§6.2–6.3','lines':len(traces),'column_bounds_mm':[min(q[0] for q in bboxes),top,max(q[2] for q in bboxes),bottom],'baselines_mm':baseline,'above_form1':True,'right_frame_clearance_mm':836-max(q[2] for q in bboxes),'table_clearance_mm':top-440,'stamp_clearance_mm':534-bottom,'unobstructed_corridor_to_form1':True,'old_location_blank':True,'changes_table_continuation_clear':True}
