from pathlib import Path
from hashlib import sha256
import math, json, copy
from bend_table import unfold,confirm_length,Reject
ROOT=Path(__file__).parent
D=ROOT/'fixtures';D.mkdir(exist_ok=True)
S=2;R=8;P=36;Q=28
def truth(a,k=.4):
    return P+Q+(R+S*k)*math.pi*a/180
def table_value(a,kind,basis,k=.4):
    ba=truth(a,k)-P-Q
    if kind=='K':return k
    if kind=='BA':return ba
    outside=(R+S)*math.tan(math.pi*a/360) if basis=='virtual_apex' or a<=90 else (R+S)
    return 2*outside-ba
def file(name,kind,basis=None,conv='turn',angle_rows=(60,90,120),k=.4):
    rows=sorted((a if conv=='turn' else 180-a,table_value(a,kind,basis,k)) for a in angle_rows)
    path=D/(name+'.loa')
    path.write_text('# Synthetic educational data; not a factory table\n'+str({'K':1,'BA':2,'BD':3}[kind])+'\n0\n<2> 8\n'+'\n'.join(f'{a} {v:.12f}' for a,v in rows)+'\n')
    passport={'embedded_export_confirmed':True,'embedded_table_sha256':sha256(path.read_bytes()).hexdigest(),'model_revision':'synthetic-r1','table_revision':'synthetic-t1','tooling_profile':'synthetic-only','units':'mm_deg','kind':kind,'angle_convention':conv,'bd_basis':basis}
    return path,passport
def request(a):
    return {'thickness_mm':2,'radius_mm':8,'turn_deg':a,'left_tangent_mm':36,'right_tangent_mm':28,'model_revision':'synthetic-r1','tooling_profile':'synthetic-only'}
def run():
    rows=[]
    def case(name,paths,a,expected=None,p=None,r=None,error=None,k=.4):
        path,passport=paths;passport={**passport,**(p or {})}
        req={**request(a),**(r or {})}
        try:
            result=unfold(path,passport,req)
            confirm_length(result,truth(a,k) if expected is None else expected)
            got=None
        except Reject as e:result=None;got=str(e)
        if got!=error:raise AssertionError((name,error,got))
        rows.append({'test':name,'file':path.name,'accepted':got is None,'rejection':got,'result':result})
    source={}
    for kind,basis,conv in [('K',None,'turn'),('BA',None,'turn'),('BD','virtual_apex','turn'),('BD','kompas25','turn'),('BD','kompas25','opening')]:
        name='_'.join(str(x) for x in (kind,basis,conv))
        source[name]=file(name,kind,basis,conv)
        for a in (60,90,120):case(name+str(a),source[name],a)
    negative=file('BD_negative','BD','kompas25',angle_rows=(135,),k=.49)
    case('signed_BD',negative,135,k=.49)
    vk=source['BD_virtual_apex_turn'];kp=source['BD_kompas25_turn'];op=source['BD_kompas25_opening'];ka=source['K_None_turn']
    # Incorrect raw BD yields either wrong witness or an impossible neutral-axis position.
    case('virtual_to_kompas',vk,120,p={'bd_basis':'kompas25'},error='BA outside fixture envelope')
    case('kompas_to_virtual',kp,120,p={'bd_basis':'virtual_apex'},error='BA outside fixture envelope')
    case('opening_as_turn',op,120,p={'angle_convention':'turn'},error='flat length witness')
    case('wrong_kind',kp,120,p={'kind':'BA'},error='kind mismatch')
    case('unknown_basis',kp,120,p={'bd_basis':None},error='BD basis')
    case('unknown_angle',kp,120,p={'angle_convention':None},error='angle convention')
    case('missing_node',kp,100,error='no exact table node')
    case('unitless',ka,90,p={'units':None},error='unit convention')
    case('wrong_model',ka,90,r={'model_revision':'synthetic-r2'},error='model revision')
    case('wrong_tooling',ka,90,r={'tooling_profile':'other'},error='tooling context')
    case('not_applied',ka,90,p={'embedded_export_confirmed':False},error='unconfirmed applied table')
    case('different_external_table',ka,90,p={'embedded_table_sha256':kp[1]['embedded_table_sha256']},error='table revision')
    z=D/'clamped_negative.loa';z.write_text('3\n0\n<2> 8\n135 0\n')
    pp={**negative[1],'embedded_table_sha256':sha256(z.read_bytes()).hexdigest()}
    case('clamped_negative',(z,pp),135,k=.49,error='flat length witness')
    bad=D/'interpolation.loa';bad.write_text('1\n1\n<2> 8\n60 0.4\n90 0.4\n')
    case('interpolation_not_supported',(bad,{**ka[1],'embedded_table_sha256':sha256(bad.read_bytes()).hexdigest()}),90,error='exact-node profile only')
    # Explicitly show the raw mistaken lengths analytically, regardless of earlier envelope gate.
    theta=math.radians(120);a_virtual=10*math.tan(theta/2);a_kompas=10
    bd_v=table_value(120,'BD','virtual_apex');bd_k=table_value(120,'BD','kompas25')
    report={'tests':len(rows),'accepted':sum(x['accepted'] for x in rows),'rejected':sum(not x['accepted'] for x in rows),'analytical':{'correct_120':truth(120),'wrong_virtual_to_kompas':64+2*a_kompas-bd_v,'wrong_kompas_to_virtual':64+2*a_virtual-bd_k,'negative_bd_135':table_value(135,'BD','kompas25',.49)},'scope':'synthetic exact-node file parsing; no native CAD or production test','cases':rows}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print({k:v for k,v in report.items() if k!='cases'})
if __name__=='__main__':run()
