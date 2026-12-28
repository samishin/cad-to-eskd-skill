"""Fixed current exact 298 next wave font addresses; no CAD and no corpus rewrite."""
from pathlib import Path
import json,sys,copy,tempfile,math
import fitz
import physical_font_core as core
H=core.H;L=core.L;need=core.need;U=core.U
PIN={
'0320':('72264d6b911a54c849dcdd3b221bf28876a074f85a3b670ad37988b7fb0981c2','4042dfc18797b1a99f9085958c56ca6df95e4acf7875761d64262778b5776f50','0664fc8a95bd3a6b460d84b0a335a687e073c5b305472fdf7251445c70a491f7','94a5f40c622092ac7519b82bc5b6945b768f927ba67337ee231937f647c721fb'),
'0325':('c11a27992c38524bd79f26a212746e79446a8897ee18d8e2f08c00cfa1faa7a8','3ed226e91ea3e3560e6c80f69396fd9e685669c68e7b95ff3e4fa0e364ce604a','d1865da48be15391d3c9dc824e16b61564387bc90494d8694649276c6d6da205','b158c0427b56ed66ac6c02d47441b541a2dea87e64844d3f9f477bc80ad83314'),
'0317':('8bdd8c8702d325a37ed021fca0622f3ebcd7c9d7a948ea01adc7ab0dfac8f6be','ba4b251fb92795dbd9de3b36d35d55b75a230ccd30261112d108ed9251726069','3c5cd33efc42eb6140b8962232a390e9cbe0c3487314f78e204072421982d012','2edc183795a8b16d13cd5026b8e0b1d3c4342f1a35e2f9be206c1870ae8609e1'),
'0327':('8057a7f555e7ef111de5e4b3955eff91d6dcfc32f339e2d6f508d146615535f0','c3a3b12efcba7c4628a6f9d7dddfc38ee60f391e1b4b08248bfb17b5a02133af','c46b73143c88a74a481a93fcb84e6536cc384364789dd76a331a3f408cbef24b','972ac0e445afec829be9f0fd15b408fafa81c0389182bb9595fe9b87971b8172')}
PIN.update({
'0309':('ad40b943d6170897fa09b2fdf99b8587487d28f393a8e37f6cf2989d8fe5c5ef','9db280c19305cc4dbee01bc89315b43908408a7bb49d739145e3e68a4dfb7c39','6149975929a4e4c194a90a81e294ae191398016e550a3bba417b34975eabcd1c','9468f4291fc5ab8d4db9d9f2527f14284b006378f12b7f1a21a6dd4d1aca3e7e'),
'0312':('9e929a0505636cf7b2395f7aa63e2acbb8a49b40f10301e61b0386cdd8c2ec12','1f8585fdcefd079baf2d782d36db4b6c8d00f2254bfd1531e46f8c1ba1631353','bace406a8a734eb20b6f52ceb400f768fea886f601d1ba5214171da9543bd67d','3ef57bafbbe0801abff3ea0152e3ecd14ba2c522376dc73c1e9aa3fc35ee6cc1'),
'0314':('b0c09012d75b3ecb443f4f0e1789617fe197bd827b5bcba7539b68aca3c3c1ec','4d3cc176ecd5ac1e7ce529f61d41fb9e1b91be80a3057c9e0391a1125b188f41','5a84c7dfb0ba9899395143addc686d7402b184e05ea4d2869b1b5de7ed9c43ed','4aacf7fa5def750f8e58f9dd1967fa2a571c40ac7c492cf01718b9e42f8eb7c5'),
'0323':('9c111bdc07a54d6467dbd91ef0841bcfa2f60c0ed841887196279ec4ddde3e66','dad8310df5bd410d54839c768749c4e15efba0974757fe1e83c25422c5385787','24b2b8183dadb2eca62139db47c5c25d63317acff7a16270439d22de21109989','71fd87731e2f50efebcd78b6d3160db1ba8b3345aecc3879cf5d576dd22cc20f')})
PIN.update({
'0310':('96ab888f9afd979aaccee45557a2f6f5d5f4a3fd9a3e30abe286af26fe3b179c','320b0e6601e58a846e83a91e10ee3453845a5382cd020a20d33d38ca5b96c8a7','014e5610d9085f4b347a4958da5ffb2e590099733d87d8cc701d448d856983d5','dd76c994d1b31cec260d6065b65a73061de740159c402a2c67a0036b54421c09'),
'0313':('8f4c88af155222615829f694cd3a977a36aa5075f848d83266b81cc77ae8eab0','017180226044ba3878ba39bcf93d6ffb1db3a8ccfd39ae6c25f04a92838cdfa4','7a1eea2c1227e62ff3a9484f8c1ee82caafd742e0f93fb73d7ca63b99d4616f9','119eaf53d4e63b7ec0ecb26299ebf0529a49d4199835b88d3a4199d7a3546ae1'),
'0316':('035ffcfcd1f6ad7b46abd542383ee4e54a40d4e22967b865d19706cbd9db5083','c401f8f61e9aebd95f800b3bf08755035e8cb6bb8d10c9731cf9232bdc11dfb3','19e723a570eaf57adc895cf0cf85d3b2dad67f4c52f7570da0e37bbb262eae44','f1a9aff927b77d0fdfa5bf4787d7351bdd6a8d70a83ed14d2cfeb5a079185f0a'),
'0321':('66c85697900e21fed33b9c71a05dc3d0a2676ff84d630f1380caa634e9ec0a91','9840b2246f173c9a22f3d60125ef171645dd8e0df22f979bca5d97e8208c7aeb','e472358f8c2924362cabfd8a351132a54be617eca5e6833d138e8d5259fb4ebf','a3708bcec984674e180a5037d5b19883e3dfda28b6111442222f9bae344df6cd'),
'0322':('c17d6db6b1c3d865908b8c6d765f3e51c7ff70a1685640b2cd9460aafe6693ab','c8f5aced796c17f3fb8b2c78f0b20ad8983136849ef8dc986812b6edc3f40f18','831d5217e30b5b1f347beb549584e30a513a7455e152c2ef547c97b16cbef0cd','6a4bb0df0e61710f10af8fbc0b384a17c56ac2cc413fab37f01030c6c8a8b01f'),
'0324':('f0069442910f55598619ebc34af5405f95040b2797a07767e87e4a1bfb151846','15a57f6beebf4973033d606519a28b8b14d5e506b352ec141e47b2ce3f174105','1b6284ef4db7eb31132bcfbe4f9f513a9b0063a1d00d5d29da50ffbccc458af8','1ad9a922184d7242890dc532d27cfcbb2fcaee5d295cd797483489d87c19c48b'),
'0328':('855ae2251f05f1230d2786711abe34962a488b463d59ee47a46d31895bfc7bb1','d3a4634f6d1a0d9c08f1eb4f935a5def5800959e4b43de1c44db5df59d38030d','645cecc3405cac871f7be3ac0b2834cfd4dcb1b32f611ab7947341b59632c4e3','02ff37d3b3999c8ad44bfaa3f78d25677f0e13dfbdec747d145c12873e653536')})
PIN.update({
'0311':('4a318802b7af96ca886dd05b0d8d300e4e2b1fa7dcad30062b284464ae0f2863','cbfdf3af1c64be99b0ac1c9bad8497f2974b38162dc9ac86848ecc8efcba78fe','cfd16598f4b6d0d3641d45cf51ddcc9f2d82cd42cfd0cda7b2db1dcbdbb67f94','f75f2457a8903b93dcc66f07425a5d7a7a29594f2e75e7d264691e024ce2de6c'),
'0315':('2cda835a89d4d3539ee06a0a75301fab89a9b776c4f1fd30c502d772558c8631','867a8bc4645773a5d8ecf18493f95616db85450f4848fe4be6b73eecb9e99145','430f79d84442fdf77f024c7a507d177975a85978f0f56bf5967260858b947c71','e7e248aca06864188c39f2033d2a374092ced8b4eb906b97f05b04deac423197'),
'0318':('e9ecfbd7504fca01f96185926e89d4adde194a4fc69a45506b97911a3c99934f','0838ec7c7317715cd9143736ef5ea46d2c23a5b476fd81053367bdf03dda01fc','ce07bd4091e359c189f31db4d42baf4d6e84db16dcb34f14a1cd5781bc6f8e41','30c2923618883e62d47cbc9e9b0b41341cb2dc4013115ad7c7dbacd2308f3f1b'),
'0319':('b42d02b4613115009932b5592d940e758fc813a37a65be5b2969f9402c946585','7ba27949e02c81b7451fc431deb9b7693f3de549f543b1f587e393a1b22d26e5','078a17919f853b0786f1b17b802e7eeee079d1f3a7dc41683f7f5bdc7d1337c7','e1484913533df9cace18750f2da415a4373e537c28b23c56a4abe83e6160079b'),
'0326':('1236cb9845bb058185dfcfc6737ccb3413fc409f25c862ee61710bc9a3e3cc6d','f4b247447daf6fafe92ea39ab4121183ee13e521851a3f5b2f31da91dd5bc51d','dd29f8e6268325e793c0321289c1a89a46f925bf0aea2aa32f292295d5555789','9f6ada114a0efbb9f333ffe048878494e7265a6d7bf00ed2b56a98882d3b1a5d')})
def declarations(id):
 dims=[];labels=[];markers=[];detail=None
 def hd(n,tx,a,b,y):dims.append({'id':f'H{n}:{tx}','role':'dimension_number','trace':n,'text':tx,'a':(a,y),'b':(b,y),'baseline':((a+b)/2,y-1.6),'dir':(1,0)})
 def vd(n,tx,x,a,b):dims.append({'id':f'V{n}:{tx}','role':'dimension_number','trace':n,'text':tx,'a':(x,a),'b':(x,b),'baseline':(x-1.8,(a+b)/2),'dir':(0,-1)})
 def label(n,tx,xy,role='image_caption'):labels.append({'id':f'{role}:{n}:{tx}','trace':n,'role':role,'text':tx,'baseline':xy,'dir':(1,0)})
 def marker(n,tx,xy,t,d,h=4,stem=13,o=None):
  label(n,tx,xy,'cut_trace_letter');markers.append({'trace':n,'tip':t,'dir':d,'trace_dir':o or (-d[1],d[0]),'half_length':h if isinstance(h,tuple) else (h,h),'stem':stem})
 if id=='0320':
  for n,t,a,b,y in [(6,'130',50,310,65),(8,'26',50,102,370),(9,'78',102,258,370)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(7,'80',30,180,340),(10,'20',350,300,340),(11,'11',350,278,300),(12,'18',350,242,278),(13,'17',350,208,242)]:vd(n,t,x,a,b)
  for n,t,xy in [(4,'А-А',(550,70)),(5,'Б-Б',(500,242))]:label(n,t,xy)
  for n,t,xy,p,d in [(0,'А',(40,283),(40,260),(0,-1)),(1,'А',(328,271),(320,260),(0,-1)),(2,'Б',(203,173),(178,170),(-1,0)),(3,'Б',(203,352),(178,349),(-1,0))]:marker(n,t,xy,p,d)
 elif id=='0325':
  for n,t,a,b,y in [(14,'32',665,729,188),(17,'15',200,230,412),(18,'21',490,532,412)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(11,'50',45,50,150),(12,'22',477,106,150),(13,'⌀70',555,30,170)]:vd(n,t,x,a,b)
  for n,t,xy in [(6,'А-А',(390,35)),(7,'Б-Б',(195.632,235)),(9,'В-В',(485.629,235))]:label(n,t,xy)
  for n,x in [(0,585),(1,739)]:marker(n,'А',(x,124),(x,100),(0,-1))
  for n,l,y in [(2,'Б',128),(4,'В',78)]:
   for j,x in [(n,65),(n+1,220)]:marker(j,l,(x,y-16),(x,y),(0,1))
 elif id=='0317':
  vd(3,'50',38,155,255);hd(4,'74*',65,213,129)
  dims.append({'id':'V8:2','role':'dimension_number','trace':8,'text':'2','a':(331,108),'b':(331,112),'line':((331,103),(331,123)),'outside':True,'baseline':(329.2,119),'dir':(0,-1)})
  for n,t,xy in [(0,'А–А',(430,25)),(1,'Б–Б',(420,190)),(2,'В–В',(420,219))]:label(n,t,xy)
  for n,x in [(9,52),(10,226)]:marker(n,'А',(x,222),(x,205),(0,-1),3,9)
  for n,l,x in [(11,'Б',89),(13,'В',201)]:
   for j,y in [(n,142),(n+1,268)]:marker(j,l,(x+16,y+1),(x,y),(-1,0),3,9)
 elif id=='0327':
  for n,t,a,b,y in [(12,'100',80,280,130),(13,'50*',80,180,152),(14,'42,4*',450,534.8,150),(15,'45,4*',650,740.8,150),(16,'53,6*',450,557.2,290)]:hd(n,t,a,b,y)
  for n,t,xy in [(0,'А–А',(492,45)),(1,'Б–Б',(695,45)),(2,'В–В',(503,185)),(3,'Г–Г',(180,342))]:label(n,t,xy)
  for n,l,x in [(4,'А',120),(6,'Б',170),(8,'В',240)]:
   for j,y in [(n,175),(n+1,312)]:marker(j,l,(x+16,y+1),(x,y),(-1,0),3,9)
  for n,x in [(10,65),(11,295)]:marker(n,'Г',(x,75),(x,90),(0,1),3,9)
 elif id=='0309':
  hd(3,'⌀100',75,275,166)
  for n,t,x,a,b in [(4,'36',55,73,145),(5,'12',778,73,97),(6,'8',778,129,145)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А–А',(650,45)),(1,'Б–Б',(510,273))]:label(n,t,xy)
  for n,x in [(7,61),(8,289)]:marker(n,'А',(x,322),(x,305),(0,-1),3,9)
  for n,x in [(9,64),(10,286)]:marker(n,'Б',(x,70),(x,85),(0,1),3,9)
 elif id=='0312':
  for n,t,a,b,y in [(4,'⌀60',40,160,43),(10,'26',300,352,228),(11,'27',426,480,38)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(3,'64',26,67,195),(6,'6,5',384,182,195),(7,'3,5',398,67,74)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А–А',(300,24)),(1,'Б–Б',(480,24))]:label(n,t,xy)
  for n,x in [(12,26),(13,174)]:marker(n,'А',(x,332),(x,315),(0,-1),3,9)
  for n,y in [(14,241),(15,389)]:marker(n,'Б',(116,y+1),(100,y),(-1,0),3,9)
 elif id=='0314':
  hd(3,'100',85,285,119)
  for n,t,x,a,b in [(2,'24',58,52,100),(4,'66',48,140,272),(14,'10*',518,255,275)]:vd(n,t,x,a,b)
  for n,l,y in [(0,'А',157),(1,'Б',240)]:label(n,l+'–'+l,(426,y))
  for n,l,x in [(10,'А',187),(12,'Б',215)]:
   for j,y in [(n,130),(n+1,283)]:marker(j,l,(x+16,y+1),(x,y),(-1,0),3,9)
 elif id=='0323':
  hd(9,'110*',80,300,350);vd(10,'80*',48,160,320);vd(11,'20*',320,70,110)
  for n,l,xy in [(0,'А',(190,395)),(1,'Б',(600,255)),(2,'В',(500,395))]:label(n,l+'–'+l,xy)
  for n,x in [(3,65),(4,315)]:marker(n,'А',(x,259),(x,242),(0,-1),3,9)
  for n,l,x in [(5,'Б',250),(7,'В',190)]:
   for j,y in [(n,148),(n+1,332)]:marker(j,l,(x+16,y+1),(x,y),(-1,0),3,9)
 elif id=='0310':
  for n,t,a,b,y in [(2,'80',160,320,181),(3,'10',160,180,37),(4,'6',180,192,37),(5,'9',192,210,37),(6,'30',210,270,37),(14,'40',160,240,198),(16,'18',434,470,143)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(7,'⌀28',145,85,141),(8,'⌀24',338,89,137),(9,'⌀34',144,226,294)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(240,191)),(1,'Б-Б',(470,129))]:label(n,t,xy)
  for n,x in [(10,151),(11,329)]:marker(n,'А',(x,131),(x,113),(0,-1),3,12)
  for n,y in [(12,57),(13,169)]:marker(n,'Б',(258,y),(240,y),(-1,0),3,12)
 elif id=='0313':
  for n,t,a,b,y in [(2,'72',51,195,103),(5,'42',51,135,300),(17,'29',281,339,37),(18,'6',339,351,37)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(3,'20',35,43,83),(4,'68',31,147,283),(6,'34',221,215,283),(19,'4',365,56,64)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(365,19)),(1,'Б-Б',(365,181))]:label(n,t,xy)
  for n,l,xy,p in [(13,'А',(43,249),(43,231)),(15,'А',(205,249),(205,231)),(14,'Б',(36,205),(43,191)),(16,'Б',(213,205),(205,191))]:marker(n,l,xy,p,(0,-1),3,12)
 elif id=='0316':
  for n,t,a,b,y in [(9,'120',85,325,26),(10,'14',85,113,45),(11,'36',113,185,45),(12,'36',229,301,45),(13,'12',301,325,45),(14,'6',141,153,62),(15,'28',85,141,163),(16,'12',85,109,420),(17,'40',109,189,420),(18,'68',85,221,204),(19,'40',221,301,204)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(20,'18',35,104,140),(21,'10',60,92,112),(22,'14',60,112,140),(23,'80',35,230,390)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А–А',(620,58)),(1,'Б–Б',(580,218)),(2,'В–В',(580,370))]:label(n,t,xy)
  for n,t,xy,p,d,o in [(3,'А',(71,405),(73,380),(0,-1),(-1,0)),(4,'А',(339,405),(337,380),(0,-1),(1,0)),(5,'Б',(123,225),(145,218),(1,0),(0,-1)),(6,'Б',(123,411),(145,402),(1,0),(0,1)),(7,'В',(239,225),(261,218),(1,0),(0,-1)),(8,'В',(239,411),(261,402),(1,0),(0,1))]:marker(n,t,xy,p,d,(2.5,5.5),15,o)
 elif id=='0321':
  hd(2,'140*',60,340,410)
  for n,t,x,a,b in [(3,'80*',40,225,385),(4,'34*',360,62,130),(5,'12*',606,291,315),(6,'16*',630,259,291)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(530,65)),(1,'Б-Б',(500,210))]:label(n,t,xy)
  for n,x in [(7,48),(8,352)]:marker(n,'А',(x,363),(x,345),(0,-1),5,13)
  for n,y in [(9,212),(10,398)]:marker(n,'Б',(300,y+2),(280,y),(-1,0),5,13)
 elif id=='0322':
  for n,t,a,b,y in [(2,'120*',40,280,167),(5,'31*',40,102,448),(6,'57*',102,216,448)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(3,'40*',293,65,145),(4,'80*',29,270,430),(7,'22*',294,326,370),(8,'30*',294,370,430)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(430,30)),(1,'Б-Б',(690,30))]:label(n,t,xy)
  for n,x in [(9,32),(11,288)]:
   marker(n,'А',(x,388),(x,370),(0,-1),3,12);marker(n+1,'Б',(x,308),(x,326),(0,1),3,12)
 elif id=='0324':
  hd(8,'150*',75,375,392);vd(9,'80*',37,200,360);vd(10,'30*',55,65,125)
  for n,t,xy in [(0,'А–А',(550,60)),(1,'Б–Б',(550,240))]:label(n,t,xy)
  for n,l,x,xc in [(2,'А',145,166),(4,'Б',275,296)]:
   marker(n,l,(xc,186),(x,188),(-1,0),(2.5,5.5),15,(0,-1));marker(n+1,l,(xc,374),(x,372),(-1,0),(2.5,5.5),15,(0,1))
 elif id=='0328':
  for n,t,a,b,y in [(3,'140',110,390,187),(6,'8',110,126,445),(7,'8',374,390,445),(26,'10',450,470,455)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(4,'44',404,77,165),(5,'80',91,270,430),(8,'10',104,270,290),(9,'10',104,410,430),(10,'36',526,77,149),(11,'28',630,77,133),(12,'20',730,77,117),(27,'10',548,490,510)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(630,48)),(1,'Б-Б',(630,246)),(2,'В-В',(460,435))]:label(n,t,xy)
  for n,x in [(13,100),(15,400)]:
   marker(n,'А',(x,368),(x,350),(0,-1),3,12);marker(n+1,'Б',(x,300),(x,318),(0,1),3,12)
  for n,y in [(17,260),(18,440)]:marker(n,'В',(222,y),(204,y),(-1,0),3,12)
 elif id=='0311':
  hd(2,'⌀80',95,255,128)
  for n,t,x,a,b in [(3,'18',275,74,110),(4,'4',130,66,74),(10,'12',542,149,173),(11,'8',750,149,165)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(435,100)),(1,'Б-Б',(655,100))]:label(n,t,xy)
  for n,x in [(6,85),(7,265)]:marker(n,'А',(x+4,271),(x,250),(0,-1),5,12,(1,0))
  for n,y in [(8,338),(9,162)]:marker(n,'Б',(158,y+6),(139,y),(-1,0),5,12,(0,1))
  label(15,'В',(566,212),'detail_reference_letter');label(16,'В (5:1)',(450,327),'detail_caption')
  c=(509,159);p=(c[0]+19/math.sqrt(2),c[1]+19/math.sqrt(2));detail={'letter':'В','source_trace':15,'caption_trace':16,'source_center':c,'source_radius':19,'detail_center':(450,390),'detail_radius':47.5,'shelf_lines':[(p,(554,215)),((554,215),(578,215))]}
 elif id=='0315':
  for n,t,a,b,y in [(3,'100',75,275,155),(4,'44',75,163,78)]:hd(n,t,a,b,y)
  for n,t,x,a,b in [(5,'18',55,99,135),(6,'28',300,43,99),(7,'60',55,190,310)]:vd(n,t,x,a,b)
  for n,t,xy in [(0,'А-А',(480,108)),(1,'Б-Б',(681,215))]:label(n,t,xy)
  for n,y in [(9,326),(10,174)]:marker(n,'А',(111,y+6),(91,y),(-1,0),5,12,(0,1))
  q=math.sqrt(.5);cu=(44*56+18*28)/math.hypot(56,28)+25;z=(350+2*(cu-12*q),470-2*(35-12*q));o=(-q,q);d=(q,q)
  for n,sg in [(14,-1),(15,1)]:
   t=(z[0]+sg*110*o[0],z[1]+sg*110*o[1]);xy=(t[0]-20*d[0]+4*o[0],t[1]-20*d[1]+4*o[1]+2);marker(n,'Б',xy,t,d,5,12,o)
 elif id=='0318':
  vd(16,'14',486,50,78);vd(17,'10',488,237,257)
  dims.append({'id':'H18:2','role':'dimension_number','trace':18,'text':'2','a':(463,40),'b':(467,40),'line':((458,40),(482,40)),'outside':True,'baseline':(476,38.4),'dir':(1,0)})
  for n,t,xy in [(0,'А-А',(385,24)),(1,'Б-Б',(385,159))]:label(n,t,xy)
  for offset,l,p,E,sg,st in [(2,'А',(-30,-24),(6,48),1,16),(3,'Б',(30,-24),(-12,48),-1,math.hypot(12,48)-16)]:
   le=math.hypot(*E);e=(E[0]/le,E[1]/le);n=(-sg*e[1],sg*e[0]);d=(-sg*e[0],sg*e[1])
   for j,dis in [(offset,-70),(offset+2,12)]:
    w=(p[0]+st*e[0]+dis*n[0],p[1]+st*e[1]+dis*n[1]);t=(125+2*w[0],245-2*w[1]);xy=(t[0]-18*d[0],t[1]-18*d[1]);marker(j,l,xy,t,d,3,12)
 elif id=='0319':
  vd(15,'16',789,88,152);vd(16,'13',486,357,409)
  dims.append({'id':'V17:2','role':'dimension_number','trace':17,'text':'2','a':(775,349),'b':(775,357),'line':((775,343),(775,363)),'outside':True,'baseline':(773.2,340),'dir':(0,-1)})
  for n,t,xy in [(0,'А–А (4:1)',(640,76)),(1,'Б–Б (4:1)',(640,269))]:label(n,t,xy)
  for i,l,a in [(7,'А',27),(9,'Б',78)]:
   th=math.radians(a);v=(math.cos(th),-math.sin(th));d=(v[1],-v[0])
   for j,r,sg in [(i,24,-1),(i+1,202,1)]:
    t=(220+r*v[0],325+r*v[1]);o=(v[0]*sg,v[1]*sg);xy=(t[0]-21*d[0]+3*o[0],t[1]-21*d[1]+3*o[1]);marker(j,l,xy,t,d,(2.5,5.5),15,o)
 elif id=='0326':
  r=28+3*math.sin(math.radians(110));hd(3,'⌀120',55,295,150);vd(4,'18',315,89,125);hd(15,'6',440+2*(r-3),440+2*(r+3),75);hd(16,'4',664,672,145)
  for n,t,xy in [(0,'А-А',(440,60)),(1,'Б-Б',(700,60))]:label(n,t,xy)
  q=math.sqrt(.5);u=(q,-q);d=(-q,-q)
  for n,sg in [(10,-1),(11,1)]:
   t=(175+sg*135*u[0],300+sg*135*u[1]);xy=(t[0]-20*d[0]+4*u[0],t[1]-20*d[1]+4*u[1]+2);marker(n,'А',xy,t,d,5,12,u)
  for n,x in [(12,353),(13,617)]:marker(n,'Б',(x+4,290),(x,308),(0,1),5,12,(1,0))
 else:raise ValueError(id)
 out={'dimensions':dims,'labels':labels,'markers':markers}
 if detail is not None:out['detail']=detail
 return out
def main(root,out):
 core.PIN={id:('',*d) for id,d in PIN.items()};core.declarations=declarations
 font_screen=root/'verification/font-label-current.json';screen=L(font_screen);unknown=[]
 for s in screen['sheets']:
  id=s['id'][-4:]
  if id.isdigit() and 309<=int(id)<=328:
   for w in s['witnesses']:
    if w['classification']=='unknown_embedded_metrics_or_sample':unknown.append({'id':id,'pdf_sha256':s['pdf_sha256'],'label':w['label'],'bbox_mm':w['bbox_mm']})
 need(len(unknown)==48,'expected exact 48 next-wave UNKNOWN queue')
 reports=[];converted=[];neg=[];blocked=[]
 for id,info in PIN.items():
  local=root/f'examples/hlr-{id}';p=local/f'SPURV-{id}.pdf';need(H(p)==info[0],'different exact PDF')
  for n,d in zip(['requirements.json','check.py','report.json'],info[1:]):need(H(local/n)==d,'authority/source proof SHA mismatch')
  raw=L(local/'requirements.json');need(raw['designation']=='СПУРВ.'+id and raw['revision']=='01' and raw['manufacturing_release_allowed'] is False,'source identity')
  prior=L(local/'report.json');pd=prior.get('sha256',{}).get(p.name) or prior.get('pdf_sha256') or prior.get('pdf',{}).get('pdf_sha256');need(pd==info[0],'prior physical report bound to actual PDF')
  try:r=core.inspect(p,id,expected_sha=info[0])
  except ValueError as e:blocked.append({'id':id,'reason':str(e)});print('BLOCK',id,e,flush=True);continue
  r['source_bindings']={'requirements_sha256':info[1],'checker_sha256':info[2],'prior_profile_report_sha256':info[3]}
  for a in r['labels']:
   if a['role'] not in ('image_caption','detail_caption'):continue
   matches=[q for q in unknown if q['id']==id and q['pdf_sha256']==info[0] and q['label']==a['text'] and math.dist(q['bbox_mm'],a['bbox_mm'])<.01]
   need(len(matches)==1,'historical unknown row actual address mismatch');converted.append(matches[0])
  reports.append(r)
  print(id,r['dimension_count'],r['digit_count'],r['label_count'],r['letter_count'],r['all_pair_ratio_min_max'],flush=True)
 def reject(n,fn):
  try:fn()
  except ValueError as e:neg.append({'mutation':n,'reason':str(e)})
  else:raise AssertionError(n)
 id='0325';p=root/f'examples/hlr-{id}/SPURV-{id}.pdf'
 need(any(r['pdf_sha256']==PIN[id][0] for r in reports),'cannot test negative without actual selected positive')
 reject('stale_pdf_sha',lambda:core.inspect(p,id,expected_sha='0'*64))
 wrong=copy.deepcopy(declarations(id));wrong['dimensions'][0]['trace']=24
 reject('numeric_table_wrong_role',lambda:core.inspect(p,id,wrong,expected_sha=PIN[id][0]))
 wrong=copy.deepcopy(declarations(id));wrong['labels'][0]['baseline']=(200,235)
 reject('wrong_caption_address',lambda:core.inspect(p,id,wrong,expected_sha=PIN[id][0]))
 for name,trace,charindex in [('actual_masked_label',7,0),('actual_masked_numeric',14,0)]:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td)/'masked.pdf'
   with fitz.open(p) as doc:
    s=doc[0].get_texttrace()[trace];r=fitz.Rect(s['chars'][charindex][3]);doc[0].draw_rect(r,color=None,fill=(1,1,1),overlay=True);doc.save(tmp)
   reject(name,lambda:core.inspect(tmp,id,internal_mutation=True))
 reject('synthetic_wrong_ratio_1x',lambda:core.all_pair_ratio([3.5],[3.5]))
 remaining=[x for x in unknown if x not in converted]
 out.write_text(json.dumps({'historical_screen_sha256':H(font_screen),'unknown_initial':len(unknown),'converted_selected_only':len(converted),'converted_rows':converted,'remaining_unknown_count':len(remaining),'remaining_unknown':remaining,'blocked':blocked,'reports':reports,'negatives':neg,'negative_count':len(neg),'actual_CAD_rerun':False,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
