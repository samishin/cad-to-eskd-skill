"""A4 first text document title block, GOST R 2.104-2023 appendix B.2.
Fixed educational layout without unconfirmed version, organisation or signatures.
"""
from math import hypot,ceil
from assembly_sheet import U

# Absolute top-left page mm. 185x40 at x20 y252, paper frame right/bottom 205/292.
# Figure B.2: top designation 15 mm; right lower header 5 + values 5 + org 15.
MAIN_LINES=[((85,252),(85,292),.47),((85,267),(205,267),.43),((155,267),(155,292),.43),((155,272),(205,272),.23),((155,277),(205,277),.43)]
MAIN_LINES += [((x,267),(x,277),.30) for x in (170,185)]
MAIN_LINES += [((x,272),(x,277),.24) for x in (160,165)]
LEFT_LINES=[((x,252),(x,292),.24) for x in (37,60,75)]+[((27,252),(27,267),.24)]+[((20,y),(85,y),.25) for y in range(257,292,5)]
def draw_form2(s,designation,name):
    s.rect(20,252,205,292,.52)
    for a,b,w in MAIN_LINES+LEFT_LINES:s.line(a,b,w)
    for x,t in ((23.5,'Изм.'),(32,'Лист'),(48.5,'№ докум.'),(67.5,'Подп.'),(80,'Дата')):s.text(x,265.8,t,2.35)
    for i,t in enumerate(('Разраб.','Пров.','Т. контр.','Н. контр.','Утв.')):s.text(28.5,270.7+i*5,t,2.4)
    for x,t in ((162.5,'Лит.'),(177.5,'Лист'),(195,'Листов')):s.text(x,270.7,t,2.4)
    for x in (177.5,195):s.text(x,275.5,'1',3.2)
    s.text(145,262,designation,4.6)
    s.text(120,281,name,3.6)
    # Graph 9 blank. No approved version (field 35 optional in B.2/B.6).
    # Field 32 may be omitted for A4 textual KDs (table 1, graph 32).

def check_form2(page,designation,name):
    """Independent geometric and raster checks; no comparison against renderer."""
    import fitz
    if page.rotation or abs(page.rect.width/U-210)>.05 or abs(page.rect.height/U-297)>.05:
        raise ValueError('FORM2_FORMAT: ожидается А4 без поворота.')
    if max(abs(a-b) for a,b in zip(page.mediabox,page.cropbox))>.1:raise ValueError('FORM2_FORMAT: обрезан PDF.')
    seg=[]
    for path in page.get_drawings():
        if path.get('color') is None or max(path['color'])>.12:continue
        for item in path['items']:
            if item[0]=='l': pairs=[item[1:3]]
            elif item[0]=='re':
                b=item[1];corners=[b.tl,b.tr,b.br,b.bl,b.tl];pairs=list(zip(corners,corners[1:]))
            else:continue
            for a,b in pairs:seg.append(((a.x/U,a.y/U),(b.x/U,b.y/U),(path.get('width') or 0)/U))
    def near(a,b):return hypot(a[0]-b[0],a[1]-b[1])<.055
    def has(a,b):return any((near(a,c) and near(b,d)) or (near(a,d) and near(b,c)) for c,d,_ in seg)
    # Explicit independent coordinates from the dimensioned drawing, not emitted segment inventory.
    expected=[((20,252),(205,252)),((205,252),(205,292)),((205,292),(20,292)),((20,292),(20,252)),
       ((85,252),(85,292)),((85,267),(205,267)),((155,267),(155,292)),((155,272),(205,272)),((155,277),(205,277)),
       ((160,272),(160,277)),((165,272),(165,277)),((170,267),(170,277)),((185,267),(185,277))]
    expected += [((x,252),(x,292)) for x in (37,60,75)]+[((27,252),(27,267))]+[((20,y),(85,y)) for y in (257,262,267,272,277,282,287)]
    if not all(has(a,b) for a,b in expected):raise ValueError('FORM2_GRID: отсутствует линия нормативной сетки 185×40.')
    # Any horizontal old divider y262 across the right field (or vertical x155/170/185
    # entering the designation field) is invalid, even if correct lines are also present.
    for a,b,w in seg:
        if abs(a[1]-b[1])<.06 and abs(a[1]-262)<.06 and max(a[0],b[0])>85.1 and min(a[0],b[0])<204.9:
            raise ValueError('FORM2_GRID: устаревшая граница графы 2 на y262.')
        if abs(a[0]-b[0])<.06 and any(abs(a[0]-x)<.06 for x in (155,160,165,170,185)) and max(a[1],b[1])>252.1 and min(a[1],b[1])<266.9:
            raise ValueError('FORM2_GRID: перегородка пересекает графу 2.')
    pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
    def ink(pt,rad=2):
        x,y=[round(q*U*3) for q in pt];return any(buf[(y+j)*pix.stride+x+i]<150 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
    for a,b in expected:
        n=max(2,ceil(hypot(b[0]-a[0],b[1]-a[1])/.8))
        checks=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(1,n)]
        if not all(ink(q) for q in checks):raise ValueError('FORM2_GRID: линия сетки есть в PDF, но закрыта.')
    def field(box,val):
        clip=fitz.Rect(*[q*U for q in box]);words=page.get_text('words',clip=clip);t=' '.join(w[4] for w in words)
        if t!=val:raise ValueError('FORM2_FIELD: ожидалось '+repr(val)+', получено '+repr(t))
        for w in words:
            r=fitz.Rect(*w[:4]);im=page.get_pixmap(matrix=fitz.Matrix(3,3),clip=r,colorspace=fitz.csGRAY,alpha=False)
            if not any(x<150 for x in im.samples):raise ValueError('FORM2_FIELD: скрытая надпись '+repr(val))
    for box,val in [((85.3,252.3,204.7,266.7),designation),((85.3,267.3,154.7,291.7),name),((155.3,267.3,169.7,271.7),'Лит.'),((170.3,267.3,184.7,271.7),'Лист'),((185.3,267.3,204.7,271.7),'Листов'),((170.3,272.3,184.7,276.8),'1'),((185.3,272.3,204.7,276.8),'1'),((155.5,277.5,204.5,291.5),'')]:field(box,val)
    # Graph 10 occupies x20..37. Require actual glyph boxes inside their own
    # 5 mm row; a left-aligned text at x28.5 previously contaminated graph 11.
    roles=['Разраб.','Пров.','Т. контр.','Н. контр.','Утв.']
    pdf_spans=[s for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
    for i,role in enumerate(roles):
        matches=[s for s in pdf_spans if s['text']==role and 20<float(s['bbox'][0])/U<37 and 267<float(s['bbox'][1])/U<292]
        if len(matches)!=1:raise ValueError('FORM2_FIELD10: отсутствует или повторяется роль '+role)
        x,y,X,Y=[v/U for v in matches[0]['bbox']]
        if not (20.2<=x<X<=36.8 and 267.1+i*5<=y<Y<=271.9+i*5):raise ValueError('FORM2_FIELD10: надпись выходит за графу или строку '+role)
        if abs((x+X)/2-28.5)>.15:raise ValueError('FORM2_FIELD10: надпись не центрирована '+role)
        field((20.2,267.1+i*5,36.8,271.9+i*5),role)
    graph9=fitz.Rect(*[v*U for v in (155.8,277.8,204.2,291.2)])
    if min(page.get_pixmap(matrix=fitz.Matrix(4,4),clip=graph9,colorspace=fitz.csGRAY,alpha=False).samples)<200:raise ValueError('FORM2_FIELD9: графа 9 должна быть пустой.')
    return {'format':'А4','frame_mm':[185,40],'designation_height_mm':15,'right_row_heights_mm':[5,5,15],'liter_cell_widths_mm':[5,5,5],'graph9_blank':True,'graph35_not_assigned':True,'grid_line_count':len(expected),'graph10_roles_checked':5,'manufacturing_release_allowed':False}
