from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(100+2*q[0],165-2*q[1]);A=lambda q:(405+2*q[0],165-2*q[1]);B=lambda q:(130+2*q[0],392-2*q[1]);C=lambda q:(340+2*q[0],392-2*q[1]);G=lambda q:(700+5*(q[0]-19.5),165-5*(q[1]-15))
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,m,label):
 h=g['full'];
 if m!='missing_rear_'+label:outline(s,h,fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;u=(x-5.5*dx,y-5.5*dy);s.poly([q,(u[0]-.85*dy,u[1]+.85*dx),(u[0]+.85*dy,u[1]-.85*dx)],fill=1)
def mark(s,q,d,u,t,xy,m):
 if m=='reverse_'+t:d=(-d[0],-d[1])
 # §6.5: near outward end 2.5mm from the actual sight tip; other end 5.5mm.
 if m=='old_tick':s.line((q[0]-5,q[1]),(q[0]+5,q[1]),.8)
 else:s.line((q[0]+2.5*u[0],q[1]+2.5*u[1]),(q[0]-5.5*u[0],q[1]-5.5*u[1]),.8)
 s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def title(s,x,y,t,suff=None):
 if suff is None:s.text(x,y,t,7);return
 from reportlab.pdfbase import pdfmetrics
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suff,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suff,3.5,False)
def stacked_vd(s,x,a,b,xa,xb,nom,dev,collapsed=False):
 if dev is None:return s.vd(x,a,b,xa,xb,nom)
 from reportlab.pdfbase import pdfmetrics
 for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.30)
 s.line((x,a),(x,b),.30);s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
 s.c.saveState();s.c.translate(*s.p(x-1.8,(a+b)/2));s.c.rotate(90)
 fs=3.5*U/CAP;small=2.5*U/CAP;tw=pdfmetrics.stringWidth(nom,'Drawing',fs);dw=max(pdfmetrics.stringWidth(v,'Drawing',small)for v in dev);st=-(tw+dw+U)/2
 s.c.setFont('Drawing',fs);s.c.drawString(st,0,nom);s.c.setFont('Drawing',small)
 # Actual font comma descender needs more than the legacy 2.75 mm baseline separation.
 s.c.drawString(st+tw+.6*U,(2.1 if collapsed else 3.3)*U,dev[0]);s.c.drawString(st+tw+.6*U,-.65*U,dev[1]);s.c.restoreState()
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,a,b,c=views(solid)
 outline(s,f,F);section(s,a,(lambda q:(405+3*q[0],165-3*q[1])) if m=='wrong_scale_A' else A,m,'A');outline(s,b,B);outline(s,c,C)
 title(s,469,60,'А-А');title(s,130,307,'Б');title(s,340,307,'В')
 # Orthogonal end views are separated for readability; actual view direction from longitudinal F.
 for q,d,lab,xy in [((85,165),(1,0),'Б',(78,152)),((243,165),(-1,0),'В',(250,152))]:
  s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,(-d[0],-d[1])if m=='reverse_'+lab else d);s.text(*xy,lab,7)
 # Actual axial cut through ring diameter, indicated on the left end view.
 for q,xy,u in [((48,392),(43,376),(-1,0)),((212,392),(217,376),(1,0))]:mark(s,q,(0,1),u,'А',xy,m)
 # Full outside form: lengths and two independent shoulder radii/chamfers, no duplicate chains.
 s.hd(100,228,45,95,102,'64' if m!='wrong_L' else '65')
 for x0,y0 in ((116,93),(204,99)):s.line((x0,y0),(x0,60),.30)
 for x0,x1,tx in [(100,116,'8' if m!='wrong_left_len' else '9'),(204,228,'12' if m!='wrong_right_len' else '11')]:s.line((x0,62),(x1,62),.30);s.arrow(x0,62,-1,0);s.arrow(x1,62,1,0);s.dtext((x0+x1)/2,60.4,tx)
 s.vd(70,93,237,108,108,'⌀72' if m!='wrong_left_outer' else '⌀70');s.vd(270,99,231,214,214,'⌀66' if m!='wrong_right_outer' else '⌀68')
 s.leader(F((30,29)),(168,75),(200,75),'⌀58' if m!='wrong_track' else '⌀60')
 s.leader(F((.5,-35.5)),(88,258),(48,258),'1×45°' if m!='wrong_chamfer_left' else '2×45°')
 s.leader(F((63.25,-32.25)),(240,258),(284,258),'1,5×45°' if m!='wrong_chamfer_right' else '1×45°')
 for fn,q,r in [(B,(130,392),72),(C,(340,392),72)]:s.center((q[0]-r-5,q[1]),(q[0]+r+5,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-r-5),(q[0],q[1]+r+5),anchors=[q],solid=m=='solid_axis')
 s.center((90,165),(238,165),anchors=[(164,165)],solid=m=='solid_axis');s.center((395,165),(543,165),anchors=[(469,165)],solid=m=='solid_axis')
 # Two physically independent diameter dimensions with equal nominal value and two distinct stacked deviations.
 left=('+0,025','+0,005');right=('+0,06','+0,03')
 if m=='swap_deviations':left,right=right,left
 if m=='reverse_left_rows':left=left[::-1]
 if m=='reverse_right_rows':right=right[::-1]
 if m=='wrong_left_digit':left=('+0,026',left[1])
 if m=='wrong_right_digit':right=('+0,060','+0,031')
 if m=='noncanonical_P2':right=('+0,060','+0,030')
 stacked_vd(s,375,129,201,405,405,'⌀36' if m!='wrong_left_seat' else '⌀38',None if m=='missing_left_deviations' else left,m=='collapsed_rows')
 stacked_vd(s,565,129,201,533,533,'⌀36' if m!='wrong_right_seat' else '⌀38',None if m=='missing_right_deviations' else right,m=='collapsed_rows')
 # Depths from actual independent end faces to their own shoulders; avoid repeated dimensions.
 s.hd(405,429,139,129,137,'12' if m!='swap_depths' else '8')
 s.hd(517,533,139,137,129,'8' if m!='swap_depths' else '12')
 # Lower axial end-to-step dimensions; left datum is face, not an invented reference base.
 s.hd(405,449,251,201,193,'22' if m!='wrong_left_step' else '23')
 s.hd(493,533,251,193,201,'20' if m!='wrong_right_step' else '21')
 s.line((405,253),(405,269),.30);s.line((441,197),(441,269),.30)
 s.line((405,267),(441,267),.30);s.arrow(405,267,-1,0);s.arrow(441,267,1,0);s.dtext(423,265.4,'18' if m!='wrong_relief_start' else '19')
 # Address actual intermediate and central cylindrical surfaces, not just labels.
 s.leader(A((14,14)),(420,80),(380,80),'S1 ⌀28' if m!='swap_steps' else 'S2 ⌀28')
 s.leader(A((50,14)),(510,80),(552,80),'S2 ⌀28' if m!='swap_steps' else 'S1 ⌀28')
 s.leader(A((32,-10)),(480,278),(530,278),'⌀20' if m!='wrong_bore' else '⌀22')
 # Circular source of actual detail (no imaginary geometry); detail is a real clipped 5:1 projection of the cut.
 s.circle(444,135,12,.30);s.leader((444+12/math.sqrt(2),135-12/math.sqrt(2)),(477,100),(499,100),'Г',7,arrow=False)
 s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(700,165),30*U);s.c.clipPath(clip,stroke=0,fill=0)
 section(s,a,G if m!='wrong_detail_scale' else (lambda q:(700+4*(q[0]-19.5),165-4*(q[1]-15))),m,'G');s.c.restoreState()
 title(s,700,114,'Г','(5:1)'if m!='wrong_detail_caption' else '(3:1)')
 s.hd(692.5,707.5,183,170,170,'3' if m!='wrong_relief_width' else '4')
 s.leader(G((19.5,16)),(721,130),(762,130),'⌀32' if m!='wrong_relief_d' else '⌀34')
 # Separate source authority: explicit numerical deviations, no inferred functional fit class.
 notes=['1. P1 — левое, P2 — правое гнездо.',
        '   Предельные отклонения назначены раздельно.',
        '2. S1 и S2 — самостоятельные ступени.',
        '3. Кольцевая выборка Г только слева.',
        '4. Материал, Ra и прочие допуски не заданы.',
        '   Посадки, нагрузки и технология не определены.',
        '5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Кольцевая выборка Г только справа.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0340.step',ROOT/'SPURV-0340.pdf')
