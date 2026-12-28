"""Selected geometry-addressed records; no OCR or manufacturing release."""
from pathlib import Path
import math,json,fitz
from geometry import ROOT,sha,R
U=72/25.4
def emit(path):
 report=json.loads((ROOT/'report.json').read_text());need=lambda a: a or (_ for _ in ()).throw(AssertionError('verified exact report/authority required'))
 need(report['pdf_byte_exact_repeat'] and report['sha256']['SPURV-0355.pdf']==sha(path) and report['sha256']['requirements.json']==sha(ROOT/'requirements.json') and report['revision']==R['revision']=='01')
 with fitz.open(str(path)) as doc:
  tr=doc[0].get_texttrace()
  def find(v,x,y,vert=False,left=False):
   hits=[]
   for q in tr:
    if ''.join(chr(c[0]) for c in q['chars'])!=v:continue
    pt=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else (q['chars'][0][2][0]/U if left else (q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
    if math.dist(pt,(x,y))<.2:hits.append(q)
   need(len(hits)==1);q=hits[0];return {'text':v,'bbox_mm':[round(x/U,5) for x in q['bbox']],'glyph_origins_mm':[[round(t/U,5) for t in c[2]] for c in q['chars']],'orientation':list(q['dir'])}
  rows=[
   ('body_width','120',120,(200,123.4),False,[(80,125),(320,125)],'/shell/bottom_half_x*2'),
   ('body_height','24',24,(51.2,86),True,[(53,62),(53,110)],'/shell/z_open'),
   ('BA_x','30',30,(170,380.4),False,[(140,382),(200,382)],'/bosses/0/center_xy/0 (negative X)'),
   ('BB_x','25',25,(225,396.4),False,[(200,398),(250,398)],'/bosses/1/center_xy/0'),
   ('BA_y','15',15,(103.2,285),True,[(105,270),(105,300)],'/bosses/0/center_xy/1 (negative Y)'),
   ('BB_y','16',16,(288.2,254),True,[(290,238),(290,270)],'/bosses/1/center_xy/1'),
   ('rib1_thickness','2,4',2.4,(187.2,259),True,[(189,271.6),(189,276.4)],'/ribs/0/thickness'),
   ('rib2_thickness','2,8',2.8,(224.2,291),True,[(226,303.2),(226,308.8)],'/ribs/1/thickness'),
   ('rib3_thickness','2',2,(147,256.4),False,[(158,258),(162,258)],'/ribs/2/thickness'),
   ('BA_top','⌀15',15,(505,40.4),False,[(490,42),(520,42)],'/bosses/0/top_radius*2'),
   ('BA_base','⌀17',17,(505,101.4),False,[(488,103),(522,103)],'/bosses/0/base_radius*2'),
   ('S1_height','18±0,1',18,(430.2,74),True,[(432,56),(432,92)],'/explicit_educational_requirements/0'),
   ('BA_depth','11',11,(528.2,67),True,[(530,56),(530,78)],'/bosses/0/top_z - blind_bore_floor_z'),
   ('BA_bore','⌀8',8,(565,70.5),False,[(513,67)],'/bosses/0/blind_bore_radius*2'),
   ('BB_top','⌀13',13,(615,129.4),False,[(602,131),(628,131)],'/bosses/1/top_radius*2'),
   ('BB_base','⌀15',15,(615,190.4),False,[(600,192),(630,192)],'/bosses/1/base_radius*2'),
   ('BB_height','15',15,(642.2,166),True,[(644,151),(644,181)],'/bosses/1/top_z'),
   ('BB_depth','6',6,(588.2,157),True,[(590,151),(590,163)],'/bosses/1/top_z - blind_bore_floor_z'),
   ('BB_bore','⌀6',6,(664,131.5),False,[(621,157)],'/bosses/1/blind_bore_radius*2'),
   ('floor','3',3,(430.2,166),True,[(432,175),(432,181)],'/shell/floor_thickness'),
   ('rib1_height','15',15,(463.2,255),True,[(465,240),(465,270)],'/ribs/0/wall_top_z'),
   ('rib1_tip','8',8,(557,281.4),False,[(549,283),(565,283)],'/ribs/0/floor_tip (negative X)'),
   ('rib2_height','13',13,(663.2,346),True,[(665,333),(665,359)],'/ribs/1/wall_top_z'),
   ('rib2_tip','18',18,(583,370.4),False,[(565,372),(601,372)],'/ribs/1/floor_tip'),
   ('rib3_height','11',11,(476.2,437),True,[(478,426),(478,448)],'/ribs/2/wall_top_z'),
   ('rib3_tip','12',12,(553,459.4),False,[(541,461),(565,461)],'/ribs/2/floor_tip'),
   ('base_y','80',80,(565,473.4),False,[(485,475),(645,475)],'/shell/bottom_half_y*2')]
  out=[]
  for key,v,nom,(x,y),vert,ends,auth in rows:out.append({'id':key,'nominal_mm':nom,'reference_only':False,'individual_tolerance':{'upper_mm':.1,'lower_mm':-.1,'display':'symmetric_plusminus'} if key=='S1_height' else None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(v,x,y,vert)})
  from drawing import A
  c=math.cos(math.radians(2));k=math.sin(math.radians(2));q=(-60-18*math.tan(math.radians(2)),18);r=(q[0]+3*c,q[1]+3*k);a=A((q[0]-11*k,q[1]+11*c));b=A((r[0]-11*k,r[1]+11*c))
  out.append({'id':'normal_wall_thickness','nominal_mm':3,'individual_tolerance':None,'reference_only':False,'arrow_tips_mm':[a,b],'authority_json_address':'/shell/wall_normal_thickness','actual_wall_plane_contacts_mm':[A(q),A(r)],**find('3',a[0]-10,a[1]-1.5)})
  rf={'id':'RA_S1','parameter':'Ra','value_um':3.2,'formation':'material_removal_required','surface':'BA top annular z18','authority_json_address':'/explicit_educational_requirements/1','arrow_tips_mm':[(516,56)],**find('Ra 3,2',544+8.75/math.sqrt(3)+1,31-8.75+4.2,left=True)}
 return {'schema':'selected_physical_addresses_edu_v1','designation':R['designation'],'revision':R['revision'],'step_sha256':report['sha256']['SPURV-0355.step'],'pdf_sha256':sha(path),'requirements_sha256':sha(ROOT/'requirements.json'),'coordinates':'paper_mm_top_left','selected_dimension_addresses':out,'selected_roughness_addresses':[rf],'selected_section_addresses':[{'axis':ax,'coordinate_mm':x,'observer':-1,'kind':'full_cut','rear_only_raster_points':r,'longitudinal_rib_exemption':ex} for (ax,x,ex),r in zip([('Y',-15,None),('Y',16,None),('Y',-2,'R1'),('Y',-18,'R2'),('X',-20,'R3')],report['pdf']['full_cut_rear_only_raster_points'])],'explicit_source_notes':['four 2° wall inclinations','rib midplane coordinates -2/-18/-20 from geometric axes','ГОСТ 25349-88 reference 20 °C/50 %; actual measurement not done; conditional stabilization only on confirmed injection/pressing'],'manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':(ROOT/'structured-raw.json').write_text(json.dumps(emit(ROOT/'SPURV-0355.pdf'),ensure_ascii=False,indent=2)+'\n')
