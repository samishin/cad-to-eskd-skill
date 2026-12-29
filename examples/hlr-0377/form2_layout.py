"""Form 2, A4 portrait first specification sheet; ГОСТ Р 2.104-2023 Б.2.
Only a blank unsigned educational title block; no fictitious organization/version.
"""
import math
import fitz
U=72/25.4
# Mandatory segments, mm from page top-left.
SEG=[((20,252),(205,252)),((20,292),(205,292)),((20,252),(20,292)),((205,252),(205,292)),
     ((85,252),(85,292)),((85,267),(205,267)),((155,267),(155,292)),
     ((155,272),(205,272)),((155,277),(205,277)),
     ((170,267),(170,277)),((185,267),(185,277)),
     ((160,272),(160,277)),((165,272),(165,277)),
     ((27,252),(27,267)),
     *[((x,252),(x,292)) for x in (37,60,75)],
     *[((20,y),(85,y)) for y in range(257,292,5)]]
def form2(s,designation,name,mutation=None):
    if (s.w,s.h)!=(210,297):raise ValueError("FORM2_A4")
    s.rect(20,252,205,292,.52);s.line((85,252),(85,292),.47)
    for x in (37,60,75):s.line((x,252),(x,292),.24)
    s.line((27,252),(27,267),.24)
    for y in range(257,292,5):s.line((20,y),(85,y),.25)
    for x,t in ((23.5,'Изм.'),(32,'Лист'),(48.5,'№ докум.'),(67.5,'Подп.'),(80,'Дата')):s.text(x,265.8,t,2.1)
    for i,t in enumerate(('Разраб.','Пров.','Т. контр.','Н. контр.','Утв.')):s.text(28.5,270.7+i*5,t,2.15)
    y=262 if mutation=='form2_old_height' else 267
    s.line((85,y),(205,y),.43);s.line((155,y),(155,292),.43)
    s.line((155,272),(205,272),.23);s.line((155,277),(205,277),.43)
    for x in (170,185):s.line((x,y),(x,277),.30)
    for x in (160,165):
        if mutation!='form2_litera_missing' or x!=165:s.line((x,272),(x,277),.24)
    if mutation=='form2_org_split':s.line((175,277),(175,292),.24)
    for x,t in ((162.5,'Лит.'),(177.5,'Лист'),(195,'Листов')):s.text(x,270.7,t,2.3)
    s.text(177.5,275.7,'1',2.8)
    if mutation!='form2_missing_count':s.text(195,275.7,'2' if mutation=='form2_wrong_count' else '1',2.8)
    s.text(145,261.5,designation+(' СБ' if mutation=='form2_wrong_designation' else ''),4.2)
    s.text(120,272,'Образец учебный',2.8)
    s.text(120,277,'с цилиндрическим седлом',2.8)
    s.text(120,282,'и сегментом',2.8)
    s.text(120,288,'Спецификация',3.3)
    if mutation=='form2_org_placeholder':s.text(180,286,'Учебный образец',2.8)
    if mutation=='form2_fake_version':
        s.line((195,252),(195,267),.24);s.line((195,257),(205,257),.24)
        s.text(200,255.7,'Вер.',2.0);s.text(200,264,'01',2.5)
def verify_form2(page,designation,name):
    if page.rotation or abs(page.rect.width/U-210)>.05 or abs(page.rect.height/U-297)>.05:raise ValueError('FORM2_A4')
    lines=[]
    for dr in page.get_drawings():
        if dr.get('type') not in ('s','fs') or dr.get('color') is None or all(x>.8 for x in dr['color']):continue
        for it in dr['items']:
            if it[0]=='l':lines.append(tuple((v.x/U,v.y/U) for v in it[1:]))
            elif it[0]=='re':
                a,b,c,d=tuple(v/U for v in it[1]);ps=[(a,b),(c,b),(c,d),(a,d),(a,b)];lines.extend(zip(ps,ps[1:]))
    near=lambda p,q:math.dist(p,q)<.06
    def exact(a,b):return any(near(a,p) and near(b,q) or near(a,q) and near(b,p) for p,q in lines)
    # Mandatory geometry; also reject any additional line in the stamp interior.
    if not all(exact(*pair) for pair in SEG):raise ValueError('FORM2_GRID_MISSING')
    for a,b in lines:
        if (min(a[0],b[0])>=20-.06 and max(a[0],b[0])<=205+.06 and min(a[1],b[1])>=252-.06 and max(a[1],b[1])<=292+.06):
            if not any((near(a,p) and near(b,q)) or (near(a,q) and near(b,p)) for p,q in SEG):raise ValueError('FORM2_GRID_EXTRA')
    # Raster witnesses of all mandatory segments and visible text.
    pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
    def ink(x,y,rad=1):
        col,row=round(x*U*3),round(y*U*3)
        return any(buf[rr*pix.stride+cc]<150 for rr in range(max(0,row-rad),min(pix.height,row+rad+1))
                   for cc in range(max(0,col-rad),min(pix.width,col+rad+1)))
    for a,b in SEG:
        if sum(ink(a[0]+(b[0]-a[0])*i/20,a[1]+(b[1]-a[1])*i/20,2) for i in range(1,20))<19:
            raise ValueError('FORM2_GRID_MASKED')
    cells=[
        ('1',(85,267,155,292),name+' Спецификация'),
        ('2',(85,252,205,267),designation),
        ('4head',(155,267,170,272),'Лит.'),('4',(155,272,170,277),''),
        ('7head',(170,267,185,272),'Лист'),('7',(170,272,185,277),'1'),
        ('8head',(185,267,205,272),'Листов'),('8',(185,272,205,277),'1'),
        ('9',(155,277,205,292),''),
        ('10dev',(20,267,37,272),'Разраб.'),('10verify',(20,272,37,277),'Пров.'),
        ('10tech',(20,277,37,282),'Т. контр.'),('10norm',(20,282,37,287),'Н. контр.'),
        ('10approve',(20,287,37,292),'Утв.'),('11',(37,267,60,292),''),
        ('12',(60,267,75,292),''),('13',(75,267,85,292),'')]
    words=page.get_text('words')
    for tag,(x,y,X,Y),expected in cells:
        inside=[w for w in words if x<(w[0]+w[2])/2/U<X and y<(w[1]+w[3])/2/U<Y]
        actual=' '.join(w[4] for w in inside)
        if actual!=' '.join(expected.split()):raise ValueError('FORM2_FIELD_'+tag+': '+repr(actual))
        for w in inside:
            # Text extracted but completely masked: check an inner 3× raster area.
            a,b,c,d=[v/U for v in w[:4]];x0,y0,x1,y1=[round(q*U*3) for q in (a+.1,b+.1,c-.1,d-.1)]
            if not any(v<145 for row in range(y0,y1) for v in buf[row*pix.stride+x0:row*pix.stride+x1]):
                raise ValueError('FORM2_TEXT_MASKED_'+tag)
        # Exact glyph boxes may include font ascender/descender beyond physical ink.
        # Full glyph bounds checked for designation/name; small headers checked by rendering visually.
        if tag in ('1','2') and any(w[0]/U<x+.3 or w[2]/U>X-.3 or w[1]/U<y+.2 or w[3]/U>Y-.2 for w in inside):
            raise ValueError('FORM2_TEXT_OVERFLOW_'+tag)
        if tag.startswith('10') and any(w[0]/U<x+.2 or w[2]/U>X-.2 or w[1]/U<y+.2 or w[3]/U>Y-.2 for w in inside):
            raise ValueError('FORM2_ROLE_OVERFLOW_'+tag)
    # Blank graph 9 must contain no rendered ink (within margin; avoids boundary strokes).
    if any(ink(x/3,y/3,0) for x in range(156*3,204*3) for y in range(278*3,291*3)):
        raise ValueError('FORM2_ORG_NOT_BLANK')
    return {'form2_mm':[185,40],'checked_graphs':['1','2','4','7','8','9','10','11','12','13'],
            'graph9':'unknown_blank_blocker','graph35':'not_inserted_without_authority',
            'required_segments':len(SEG),'organization_verified':False,'release_allowed':False}
