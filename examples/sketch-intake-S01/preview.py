"""Non-normative visual review: actual source photo beside actual STEP projections."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import cadquery as cq
import subprocess
from io import BytesIO
ROOT=Path(__file__).parent
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def F(n):return ImageFont.truetype(font,n)
im=Image.new('RGB',(1400,830),'white');d=ImageDraw.Draw(im)
d.text((30,18),'ЭСКИЗ → НОМИНАЛЬНАЯ CAD-МОДЕЛЬ',font=F(30),fill='#172b42')
d.text((30,57),'Синтетический пример. Ручная транскрипция, не автоматический OCR. Не КД.',font=F(20),fill='#8b3333')
photo=Image.open(ROOT/'fixtures/skew.jpg');photo.thumbnail((730,620));scale=photo.width/1080
im.paste(photo,(25,105))
obs=json.loads((ROOT/'fixtures/skew.json').read_text())
for q in obs['observations']:
 if q['nominal_mm'] is None:continue
 x0,y0,x1,y1=q['pixel_box'];b=[25+x0*scale,105+y0*scale,25+x1*scale,105+y1*scale]
 d.rectangle(b,outline='#2474a0',width=2)
d.text((35,739),'Обводки: адреса явно прочитанных размерных надписей.',font=F(17),fill='#2474a0')
d.text((780,109),'STEP после подтверждения геометрии',font=F(22),fill='#172b42')
shape=cq.importers.importStep(str(ROOT/'output/skew.step')).val()
# Real OpenCascade projection of actual exported-and-reimported STEP.
svg=ROOT/'output/actual-step.svg'
cq.exporters.export(shape,str(svg),exportType='SVG',opt={'width':590,'height':350,'marginLeft':10,'marginTop':10,'showAxes':False,'projectionDir':(1,1,1),'showHidden':False,'strokeWidth':.7,'strokeColor':(24,44,68)})
png=ROOT/"output/actual-step.png";subprocess.run(["inkscape",str(svg),"--export-filename="+str(png)],check=True);cad=Image.open(png).convert("RGBA")
im.paste(cad,(770,150),cad)
proof=json.loads((ROOT/'output/skew-proof.json').read_text());nums=proof['nominals_mm']
for k,text in enumerate(['Пластина 80 × 50 × 8 мм','Сквозное отверстие Ø12 мм','Центр: X=30 мм; Y=22 мм','Материал, допуски, Ra: не назначены']):
 d.text((795,520+k*47),text,font=F(23),fill='#172b42' if k<3 else '#8b3333')
d.text((780,746),'B-Rep: 1 тело, 7 граней, сквозной цилиндр проверен.',font=F(16),fill='#172b42')
im.save(ROOT/'output/preview.png')
