"""Conservative source questionnaire for GOST R 2.104-2023 Form 1.
No signing, release, inferred material, organization, or mass.
Stdlib only. See README for the input contract.
"""
from __future__ import annotations
import argparse
import datetime as dt
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import hashlib
import json
from pathlib import Path
import re
from typing import Any

SCHEMA="spurv.form1.requirements.v1"
RULE="ГОСТ Р 2.104-2023, табл. 1"
MASS_RULE="ГОСТ Р 2.109-2023, п. 5.17"
KINDS={"part","assembly","installation","outline"}
MEDIUMS={"paper","electronic"}
STAGES={"prototype","O1_or_later","other"}
STATES={"confirmed","unknown","not_applicable","blank_allowed"}
PLACEHOLDERS={"","-","—","?","??","???","n/a","na","none","null","unknown","tbd","неизвестно",
 "уточнить","не задано","не указано","нет данных","не определено","учебный образец","учебный лист",
 "учебный пример","не для производства","без названия","фамилия","подпись","дата","организация",
 "название организации","разработчик"}
SCALES={"1:1"}|{"1:"+v for v in ("2","2,5","4","5","10","15","20","25","40","50","75","100","200","400","500","800","1000")}|{v+":1" for v in ("2","2,5","4","5","10","20","40","50","100")}
SHA=re.compile(r"[0-9a-f]{64}")
def meaningful(v):
    return isinstance(v,str) and bool(v.strip()) and ' '.join(v.lower().strip().split()) not in PLACEHOLDERS
def ref(v):return meaningful(v)
def digest(p):
    with open(p,"rb") as f:
        h=hashlib.sha256()
        while block:=f.read(1024*1024):h.update(block)
    return h.hexdigest()
def valid_scale(v):
    if not isinstance(v,str):return False
    if v in SCALES:return True
    # ГОСТ 2.302-68 p. 2: multiples of 100 only when needed.
    return bool(re.fullmatch(r"[1-9][0-9]*00:1",v))
def posint(v):return type(v) is int and v>0
def valid_date(v,medium):
    if not isinstance(v,str):return False
    # GOST permits two-digit year in paper graph 13; no century is inferred.
    if not re.fullmatch(r"\d{2}\.\d{2}\.(?:\d{4}" + (r"|\d{2}" if medium=="paper" else "") + r")",v):return False
    try:
        d,m,y=map(int,v.split("."))
        dt.date(y if len(v.split(".")[-1])==4 else 2000+y,m,d)
        return True
    except ValueError:return False
def positive_decimal(v):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,10})?",v):raise ValueError("Нужно положительное десятичное число строкой.")
    try:d=Decimal(v)
    except InvalidOperation as e:raise ValueError("Некорректное число.") from e
    if d<=0:raise ValueError("Масса/объём/плотность должны быть положительными.")
    return d

class Review:
    def __init__(self):
        self.questions=[];self.fields={};self.errors=[]
    def issue(self,field,code,question,basis,phase="drawing_inputs"):
        self.questions.append({"field":field,"code":code,"question":question,"basis":basis,"phase":phase})
    def field(self,key,state,graph=None,**meta):
        self.fields[key]={"state":state,**({"graph":graph} if graph is not None else {}),**meta}
    def read(self,c,key,graph,question,check=meaningful,basis=RULE,phase="drawing_inputs",
             allow_blank=None,allow_na=None):
        value=c.get(key)
        if value is None:value={"state":"unknown"}
        if not isinstance(value,dict) or not isinstance(value.get("state"),str) or value.get("state") not in STATES:
            self.field(key,"invalid",graph);self.issue(key,"INVALID_STATE",question,basis,phase);return None
        state=value["state"]
        if state=="unknown":
            if "value" in value:self.field(key,"invalid",graph);self.issue(key,"UNKNOWN_WITH_VALUE","Удалите неподтверждённое значение или подтвердите его с источником.",basis,phase)
            else:self.field(key,"unknown",graph);self.issue(key,"UNKNOWN",question,basis,phase)
            return None
        if state in ("blank_allowed","not_applicable"):
            allowed=allow_blank if state=="blank_allowed" else allow_na
            if (not allowed or "value" in value or not isinstance(value.get("basis"),str) or value.get("basis") not in allowed
                    or not ref(value.get("source_ref"))):
                self.field(key,"invalid",graph);self.issue(key,"INVALID_OMISSION",question,basis,phase)
            else:self.field(key,state,graph,basis=value["basis"],authority_ref_supplied=True)
            return None
        try: valid=check(value.get("value"))
        except (ValueError,TypeError,KeyError,AttributeError):valid=False
        if not ref(value.get("source_ref")) or not valid:
            self.field(key,"invalid",graph)
            self.issue(key,"INVALID_VALUE_OR_SOURCE",question,basis,phase)
            return None
        self.field(key,"confirmed",graph,authority_ref_supplied=True,authority_verified_independently=False)
        return value["value"]

def resolve_mass(r,c,kind,stage,step_hash,designation):
    key="mass"; graph=5
    entry=c.get(key,{"state":"unknown"})
    if not isinstance(entry,dict):
        r.field(key,"invalid",graph);r.issue(key,"MASS_STATE","Укажите статус и источник массы.",MASS_RULE);return None
    state=entry.get("state")
    omission=set()
    if kind in {"installation","outline"}:omission.add("installation_or_outline")
    if kind=="part" and stage=="prototype":omission.add("prototype_part")
    # Piece production is an independent condition, only a part drawing can omit.
    production=c.get("production_context",{})
    if kind=="part" and isinstance(production,dict) and production.get("state")=="confirmed" and production.get("value")=="one_off" and ref(production.get("source_ref")):
        omission.add("one_off_part")
    value=r.read(c,key,graph,"Подтвердите массу изделия или допустимое основание оставить поле пустым; для расчёта нужны объём/плотность, для фактической — результат взвешивания.",
                 check=lambda v:isinstance(v,dict),basis=MASS_RULE,allow_blank=omission)
    if value is None:return None
    try:
        if value.get("step_sha256")!=step_hash or step_hash is None or value.get("designation")!=designation or designation is None:
            raise ValueError("Масса не привязана к этому STEP и обозначению.")
        method=value.get("method")
        if method not in {"calculated","weighed"}:raise ValueError("Укажите подтверждённый метод: расчёт или взвешивание.")
        if kind in {"part","assembly"} and stage not in STAGES:raise ValueError("Подтвердите стадию перед выбором метода определения массы.")
        if kind in {"part","assembly"} and stage=="other":raise ValueError("Для иной стадии метод требует отдельной проверки человеком.")
        if method=="calculated":
            if stage=="O1_or_later":
                if value.get("exception") not in {"one_off","heavy","oversize","weighing_difficult"} or not ref(value.get("exception_ref")):
                    raise ValueError("С О₁ требуется взвешивание или документированное исключение.")
                if type(value.get("government_order")) is not bool:raise ValueError("Подтвердите применимость согласования государственного заказчика.")
                if value["government_order"] and not ref(value.get("customer_approval_ref")):raise ValueError("Нет ссылки на согласование заказчика.")
            if not ref(value.get("volume_ref")) or not ref(value.get("density_ref")):raise ValueError("Не подтверждены источник объёма и плотности.")
            with localcontext() as ctx:
                ctx.prec=60;kg=positive_decimal(value.get("volume_mm3"))*positive_decimal(value.get("density_kg_m3"))/Decimal(10**9)
        else:
            if stage=="prototype":raise ValueError("Для данного чертежа опытного образца нужен расчёт.")
            if not ref(value.get("measurement_ref")):raise ValueError("Нет источника результата взвешивания.")
            unit=value.get("unit")
            if unit not in {"kg","g","t"}:raise ValueError("Укажите единицу результата kg/g/t.")
            with localcontext() as ctx:
                ctx.prec=60;kg=positive_decimal(value.get("quantity"))*{"kg":Decimal(1),"g":Decimal("0.001"),"t":Decimal(1000)}[unit]
        unit=value.get("display_unit");places=value.get("decimal_places")
        if unit not in {"kg","g","t"} or type(places) is not int or not 0<=places<=6:
            raise ValueError("Укажите согласованные единицу записи и число десятичных знаков 0–6.")
        with localcontext() as ctx:
            ctx.prec=60
            number=(kg*{"kg":Decimal(1),"g":Decimal(1000),"t":Decimal("0.001")}[unit]).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)
        if number<=0:raise ValueError("Выбранная точность округлила положительную массу до нуля.")
        display=format(number,"f").replace(".",",")+{"kg":"","g":" г","t":" т"}[unit]
        return display
    except (ValueError,InvalidOperation,TypeError) as e:
        r.field(key,"invalid",graph)
        r.issue(key,"MASS_SOURCE",str(e),MASS_RULE)
        return None

def assess(contract,path=None):
    if not isinstance(contract,dict):raise ValueError("Нужен JSON-объект.")
    if contract.get("schema")!=SCHEMA:raise ValueError("Неизвестная версия контракта.")
    c=contract;r=Review();display={}
    s=c.get("step_sha256")
    actual=None
    if s is None:
        r.field("step_sha256","unknown");r.issue("step_sha256","STEP_HASH_UNKNOWN","Укажите SHA-256 исходного STEP.", "Связь задания с исходной геометрией")
    elif not isinstance(s,str) or not SHA.fullmatch(s):
        r.field("step_sha256","invalid");r.issue("step_sha256","STEP_HASH_INVALID","Укажите корректный SHA-256 исходного STEP.", "Связь задания с исходной геометрией")
    elif path is None:
        r.field("step_sha256","unknown");r.issue("step_sha256","STEP_NOT_READ","Предоставьте исходный STEP, чтобы сверить хеш.","Связь задания с исходной геометрией")
    elif Path(path).suffix.lower() not in {".step",".stp"}:
        r.field("step_sha256","invalid");r.issue("step_sha256","STEP_EXTENSION","Предоставьте исходный STEP (.step или .stp).","Связь задания с исходной геометрией")
    else:
        try:actual=digest(path)
        except OSError:
            r.field("step_sha256","unknown");r.issue("step_sha256","STEP_NOT_READ","Предоставьте доступный исходный файл STEP.","Связь задания с исходной геометрией")
        else:
            if actual!=s:
                r.field("step_sha256","invalid");r.issue("step_sha256","STEP_HASH_MISMATCH","STEP не соответствует этому заданию. Подтвердите исходную модель и её версию.","Связь задания с исходной геометрией")
            else:r.field("step_sha256","confirmed",hash_verified=True,binding_only=True)
    bound_hash=s if actual==s and isinstance(s,str) else None
    kind=r.read(c,"document_kind",None,"Какой вид документа: чертёж детали, СБ, монтажный или габаритный?",lambda v:isinstance(v,str) and v in KINDS)
    medium=r.read(c,"medium",None,"КД бумажный или электронный? Это определяет способ удостоверения.",lambda v:isinstance(v,str) and v in MEDIUMS,phase="release_records")
    for key,graph,question in [("name",1,"Каково утверждённое наименование КД?"),
      ("designation",2,"Каково подтверждённое обозначение документа, включая код вида при применимости?"),
      ("organization",9,"Какая организация разработала документ? Укажите подтверждённое наименование или установленный код.")]:
        val=r.read(c,key,graph,question)
        if val is not None:display[str(graph)]=val
    if kind=="assembly" and display.get("2") and not display["2"].endswith("СБ"):
        # No auto append: designated document code is context-sensitive.
        r.issue("designation","ASSEMBLY_DESIGNATION_REVIEW","Проверьте код сборочного чертежа в утверждённом обозначении; не дописываем автоматически.", "ГОСТ Р 2.104-2023, табл.1, графа 2; ГОСТ Р 2.201",phase="design_review")
    if kind and kind!="part" and ("material" not in c or c.get("material")=={"state":"unknown"}):
        r.field("material","not_applicable",3,basis="not_a_part_drawing")
    else:
        material=r.read(c,"material",3,"Укажите материал детали по стандарту или ТУ; не определяем по STEP.",
                        basis="ГОСТ Р 2.109-2023, п. 6.3",
                        allow_na={"not_a_part_drawing"} if kind and kind!="part" else None)
        if material is not None:
            if kind=="part":display["3"]=material
            else:
                r.field("material","invalid",3);r.issue("material","MATERIAL_SCOPE","Для СБ/монтажного/габаритного чертежа не переносите материал одной детали в общую графу 3; подтвердите неприменимость.","ГОСТ Р 2.109-2023, п. 6.3")
    scale=r.read(c,"scale",6,"Каков основной масштаб изображения по ГОСТ 2.302-68?",valid_scale)
    if scale is not None:
        display["6"]=scale
        if scale not in SCALES:r.issue("scale","SPECIAL_SCALE_REVIEW","Подтвердите необходимость специального увеличенного масштаба.", "ГОСТ 2.302-68, п.2",phase="design_review")
    count=r.read(c,"sheet_count",8,"Сколько листов в документе?",posint)
    if count is not None:display["8"]=str(count)
    if count==1 and ("sheet_number" not in c or c.get("sheet_number")=={"state":"unknown"}):r.field("sheet_number","blank_allowed",7,basis="single_sheet")
    else:
        n=r.read(c,"sheet_number",7,"Укажите номер листа в документе (для единственного листа можно оставить пустым).",lambda v:posint(v) and count is not None and v<=count,
                 allow_blank={"single_sheet"} if count==1 else None)
        if n is not None:display["7"]=str(n)
    if kind in {"installation","outline"} and "stage" not in c and isinstance(c.get("mass"),dict) and c["mass"].get("state")=="blank_allowed":
        stage=None;r.field("stage","not_applicable",basis="mass_omitted_for_installation_or_outline")
    else:
        stage=r.read(c,"stage",None,"Какова стадия разработки (опытный образец, О₁ и далее либо иная)? Уточните её для выбора литеры и массы.",
                     lambda v:isinstance(v,str) and v in STAGES,phase="design_review",
                     allow_na={"mass_omitted_for_installation_or_outline"} if kind in {"installation","outline"} else None)
    # The field-4 requirement is policy-dependent; do not make a letter mandatory by default.
    policy=r.read(c,"litera_policy",None,"Нужно ли указывать литеру именно на этом чертеже? Укажите подтверждённую применимость по стандарту организации или заказу.",
                  lambda v:isinstance(v,str) and v in {"required_here","not_required_here"},phase="design_review")
    if policy is None and "litera" not in c:r.field("litera","unknown",4,basis="resolve_policy_first")
    elif policy=="not_required_here" and ("litera" not in c or c.get("litera")=={"state":"unknown"}):r.field("litera","blank_allowed",4,basis="not_required_here")
    else:
        litera=r.read(c,"litera",4,"Укажите присвоенную литеру, если она должна быть на этом документе (не номер ревизии).",
                      phase="design_review",allow_blank={"not_required_here"} if policy=="not_required_here" else None)
        if litera is not None:display["4"]=litera
    mass=resolve_mass(r,c,kind,stage,bound_hash,display.get("2"))
    if mass is not None:display["5"]=mass
    if "revision" not in c or c.get("revision")=={"state":"unknown"}:r.field("revision","blank_allowed",35,basis="optional_graph")
    else:
        rev=r.read(c,"revision",35,"Если применяете графу версии, укажите её подтверждённое значение.",allow_blank={"optional_graph"},phase="design_review")
        if rev is not None:display["35"]=rev
    # Graphs 10–13: only check declaration of an actual signed action. Never render/generate a signature.
    roles=c.get("signed_actions",{})
    if not isinstance(roles,dict):roles={}
    for role,ru in (("developer","Разработчик"),("norm_controller","Нормоконтролёр")):
        def check_action(v):
            if not isinstance(v,dict) or not meaningful(v.get("surname")) or not valid_date(v.get("date"),medium):return False
            if v.get("status")!="signed" or not ref(v.get("record_ref")) or not ref(v.get("document_version_ref")):return False
            if v.get("designation")!=display.get("2") or v.get("step_sha256")!=bound_hash or not bound_hash:return False
            allowed={"handwritten"} if medium=="paper" else ({"electronic","attestation_sheet"} if medium=="electronic" else set())
            return v.get("method") in allowed and not any(k in v for k in ("signature","signature_image","signature_text","signature_data"))
        key="signed_"+role
        # The signed action is a separate release record, not a condition for drafting.
        r.read({key:roles.get(role)},key,"10–13",f"{ru}: подтвердите реально завершённое подписание этой версии КД, фамилию, дату и ссылку на запись. Не присылайте изображение подписи.",
               check_action,basis="ГОСТ Р 2.104-2023, табл.1, графы 10–13; А.6, приложение Г",phase="release_records")
        if r.fields[key]["state"]=="confirmed":r.fields[key]["signature_evidence_status"]="declared_unverified"
    # Never echo names, signature evidence or synthesize the signature glyph or an EP indicator.
    relevant=[q for q in r.questions if q["phase"]=="drawing_inputs"]
    missing=[q for q in r.questions if q["phase"]!="release_records"]
    return {"schema":SCHEMA,"step_sha256_verified":bound_hash is not None,"fields":r.fields,
            "questions":r.questions,"drawing_inputs_complete":not relevant,
            "ready_for_review":not missing,
            "may_generate_unsigned_preview":bound_hash is not None,
            "form1_display_candidates":display if bound_hash is not None else {},
            "signature_rendering_allowed":False,"manufacturing_release_allowed":False,
            "release_blocker":"Нормоконтроль полного комплекта, подтверждение реквизитов и фактическое подписание выполняет уполномоченный человек. Этот модуль никогда не разрешает выпуск.",
            "scope":"Проверка наличия и внутренней согласованности исходного задания, не проверка подлинности источников, STEP-геометрии, электронных подписей или нормативного соответствия всего чертежа."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contract',type=Path,required=True);p.add_argument('--step',type=Path)
    p.add_argument('--out',type=Path)
    a=p.parse_args(argv)
    try:r=assess(json.loads(a.contract.read_text(encoding="utf-8")),a.step)
    except (OSError,ValueError,TypeError) as e:
        r={"schema":SCHEMA,"manufacturing_release_allowed":False,"signature_rendering_allowed":False,"may_generate_unsigned_preview":False,
           "error":str(e)}
    text=json.dumps(r,ensure_ascii=False,indent=2)
    if a.out:a.out.write_text(text+"\n",encoding="utf-8")
    else:print(text)
    return 0 if r.get("ready_for_review") else 2
if __name__=="__main__":raise SystemExit(main())
