"""Actual address-bound equilateral symbols; no arbitrary source addresses."""
from pathlib import Path
import copy,hashlib,sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_datum_address import audit
p=ROOT/'examples/hlr-0240/SPURV-0240.pdf'
SHA=hashlib.sha256(p.read_bytes()).hexdigest()
A={'pdf_sha256':SHA,'kind':'full_plane','label':'А','base_center':(390,130),'frame':(386.5,139,393.5,146),'stem_end':(390,139),'support':((350,130),(430,130)),'support_width':.6,'thin_width':.3,'triangle_height_mm':3.5,'triangle_apex_angle_deg':60,'frame_height_mm':7}
B={'pdf_sha256':SHA,'kind':'axis_extension','label':'Б','base_center':(517,152),'frame':(528,148.5,535,155.5),'stem_end':(528,152),'dimension':((430,152),(510,152)),'thin_width':.3,'triangle_height_mm':3.5,'triangle_apex_angle_deg':60,'frame_height_mm':7}
def main():
    report={'positive':[audit(p,A),audit(p,B)],'negative':[],'scope':'selected actual datum addresses and declared physical symbol sizes only'}
    for sid,record in [
        ('0173',{'kind':'full_plane','label':'А','base_center':(130,84),'frame':(126.5,69,133.5,76),'stem_end':(130,76),'support':((94,84),(178,84)),'support_width':.6,'thin_width':.24,'stem_width':.22}),
        ('0069',{'kind':'full_plane','label':'А','base_center':(350,130),'frame':(346.5,138,353.5,145),'stem_end':(350,138),'support':((333,130),(354.5,130)),'support_width':.6,'thin_width':.24,'stem_width':.22})]:
        pp=ROOT/f'examples/hlr-{sid}/SPURV-{sid}.pdf'
        record.update(pdf_sha256=hashlib.sha256(pp.read_bytes()).hexdigest(),triangle_height_mm=3.5,triangle_apex_angle_deg=60,frame_height_mm=7)
        report['positive'].append(audit(pp,record))
    variants=[(A,'label','Б'),(A,'support_width',.3),(A,'base_center',(391,130)),(A,'stem_end',(390,138)),(A,'pdf_sha256','0'*64),(A,'triangle_height_mm',3),(A,'triangle_apex_angle_deg',67),(A,'frame_height_mm',8),(B,'dimension',((430,152),(508,152)))]
    for src,key,value in variants:
        r=copy.deepcopy(src);r[key]=value
        try:audit(p,r)
        except ValueError as e:report['negative'].append({'key':key,'reason':str(e)})
        else:raise AssertionError('accepted false address '+key)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
