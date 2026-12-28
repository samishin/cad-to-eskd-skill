"""Fixed educational table layout, separate name/symbol/value cells, no guessed control."""
import fitz,re,math
U=72/25.4
ROWS=(
('Модуль, мм','m','2'),('Число зубьев','z','44'),('Угол профиля','α','20°'),('Угол наклона зуба','β','0°'),('Коэфф. головки','ha*','1'),('Коэфф. зазора','c*','0,25'),('Коэфф. смещения','x','0'),('Исходный контур','','Учебный, см. ТТ'),('Коэфф. ножки','hl*','Не назначен'),('Коэфф. скругления','ρf*','Не назначен'),('Точность, сопряжение','','Не назначены'),
('Учебный интервал, мм','W5','27,75...27,85'),('Число зубьев для W','n','5'),('Комплекс контроля','','Не назначен'),
('Делительный диаметр, мм','d','88'),('Основной диаметр*, мм','db','82,693'),('Диаметр впадин*, мм','df','83'))
XS=(479,544,554,589)
YS=tuple(25+103*i/11 for i in range(12))+tuple(128+9*i for i in range(1,4))+tuple(155+8*i for i in range(1,4))
BOUND=(0,11,14,17)
def draw(s,mutation=None):
    for x in XS: s.line((x,YS[0]),(x,YS[-1]),.6 if x in (XS[0],XS[-1]) else .22)
    for j,y in enumerate(YS):s.line((XS[0],y),(XS[-1],y),.6 if j in BOUND else .22)
    for i,(l,m,r) in enumerate(ROWS):
        if i==1 and mutation=='wrong_teeth':r='45'
        if i==2 and mutation=='wrong_alpha':r='21°'
        if i==13 and mutation=='invented_control':r='По ГОСТ'
        if i==11 and mutation=='wrong_span':r='27,70...27,85'
        if i==1 and mutation=='swap_symbol':m='m'
        y=(YS[i]+YS[i+1])/2+1.35
        s.text(XS[0]+2,y,l,2.7,False)
        if m:s.text((XS[1]+XS[2])/2,y,m,2.7)
        s.text((XS[2]+XS[3])/2,y,r,2.7)
    s.text(480,186,'* Справочные размеры модели.',2.7,False)
def check(page):
    def txt(rect):return re.sub(r'\s+','',page.get_text(clip=fitz.Rect(*(v*U for v in rect))))
    for i,row in enumerate(ROWS):
        for j,value in enumerate(row):
            a=(XS[j]+.3,YS[i]+.3,XS[j+1]-.3,YS[i+1]-.3)
            assert txt(a)==re.sub(r'\s+','',value),('table cell',i,j,txt(a),value)
            if value:
                area=fitz.Rect(*(v*U for v in a))
                hits=[t for t in page.get_texttrace() if area.contains(fitz.Rect(t['bbox']))]
                assert len(hits)==1,('table text address',i,j)
                for c in hits[0]['chars']:
                    if chr(c[0]).isspace():continue
                    p=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY)
                    assert sum(x<140 for x in p.samples)>2,('table glyph ink',i,j,chr(c[0]))
    def line(a,b,w):
        def match(q,r):
            return math.dist(a,(q.x/U,q.y/U))<.055 and math.dist(b,(r.x/U,r.y/U))<.055
        return any(abs((dr.get('width') or 0)/U-w)<.025 and any(it[0]=='l' and (match(*it[1:]) or match(*it[1:][::-1])) for it in dr['items']) for dr in page.get_drawings())
    for x in XS:assert line((x,25),(x,179),.6 if x in (479,589) else .22),('table vertical',x)
    for i,y in enumerate(YS):assert line((479,y),(589,y),.6 if i in BOUND else .22),('table horizontal',i)
    return {'table_cells':51,'top_gap_mm':20,'right_gap_mm':0,'columns_mm':[65,10,35],'part_boundaries_mm':[YS[i] for i in BOUND]}
