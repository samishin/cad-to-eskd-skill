"""Внешняя регрессия закреплённого QIF NIST; не импорт ОТК."""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import xml.etree.ElementTree as ET

NS={"":"http://qifstandards.org/xsd/qif3"}
DIGEST="23267500a369931b1c11467a0f829b6395321211ba6659fa393e359592a2af12"
SOURCE="8523b62a-5bfb-4106-9d22-0824760ddad2"
SAMPLE="f322ce84-308f-4837-8b8f-c3ce8759755e"


def index(nodes):
    result={}
    for node in nodes:
        key=node.get("id")
        if not key or key in result:
            raise ValueError(f"Отсутствует или повторяется ID: {key!r}.")
        result[key]=node
    return result


def scalar(node,path):
    values=node.findall(path,NS)
    if len(values)!=1 or not values[0].text or not values[0].text.strip():
        raise ValueError(f"Неоднозначное поле {path} у ID {node.get('id')}.")
    return values[0].text.strip()


def inspect(doc):
    if scalar(doc,"QPId")!=SOURCE:
        raise ValueError("Не тот QIF-документ.")
    if scalar(doc,"FileUnits/PrimaryUnits/LinearUnit/UnitName")!="mm":
        raise ValueError("Не подтверждены миллиметры.")
    sample,=doc.findall('Results/MeasurementResultsSet/MeasurementResults[@id="636"]',NS)
    if scalar(sample,"ThisResultsInstanceQPId")!=SAMPLE:
        raise ValueError("Не тот блок измерений.")
    char_items=index(doc.findall("Characteristics/CharacteristicItems/PositionCharacteristicItem",NS))
    feature_items=index(doc.findall("Features/FeatureItems/CylinderFeatureItem",NS))
    feature_nominals=index(doc.findall("Features/FeatureNominals/CylinderFeatureNominal",NS))
    actual=index(sample.findall("MeasuredFeatures/CylinderFeatureMeasurement",NS))
    expected={i for i,n in char_items.items() if scalar(n,"CharacteristicNominalId")=="90"}
    seen=set()
    rows={}
    issues={}
    for m in sample.findall("MeasuredCharacteristics/CharacteristicMeasurements/PositionCharacteristicMeasurement",NS):
        item=scalar(m,"CharacteristicItemId")
        if item not in expected:
            continue
        if item in seen:
            raise ValueError(f"Повтор результата для экземпляра требования {item}.")
        seen.add(item)
        feature_by_requirement=scalar(char_items[item],"FeatureItemIds/Id")
        measured=scalar(m,"FeatureMeasurementIds/Id")
        feature_by_measurement=scalar(actual[measured],"FeatureItemId")
        measure_id=m.get("id")
        if feature_by_requirement!=feature_by_measurement:
            issues[measure_id]=(feature_by_requirement,feature_by_measurement)
            continue
        nominal=scalar(feature_items[feature_by_requirement],"FeatureNominalId")
        xyz=scalar(feature_nominals[nominal],"Axis/AxisPoint").split()
        if len(xyz)!=3:
            raise ValueError("Не подтверждена точка оси.")
        rows[scalar(char_items[item],"Name")]=(
            measure_id,feature_by_requirement,tuple(map(Decimal,xyz)),
            scalar(m,"Status/CharacteristicStatusEnum"),Decimal(scalar(m,"Value")))
    if seen!=expected or len(expected)!=4:
        raise ValueError("Не подтверждены четыре экземпляра позиционного допуска.")
    if issues:
        return {},issues  # Группа не принята; FAIL не переносится на соседнее отверстие.
    return rows,issues


def summary(doc):
    statuses=Counter(n.text for n in doc.findall(".//CharacteristicStatusEnum",NS))
    values=Counter(n.text for n in doc.findall(".//PositionCharacteristicMeasurement/Value",NS))
    return statuses,values


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qif",type=Path)
    p=parser.parse_args().qif
    data=p.read_bytes()
    if sha256(data).hexdigest()!=DIGEST:
        parser.error("Нужен закреплённый файл NIST, а не произвольный XML.")
    doc=ET.fromstring(data)
    rows,issues=inspect(doc)
    assert not issues
    assert {k:(v[0],v[1],v[3]) for k,v in rows.items()}=={
        "POSITION5.1":("582","83","PASS"),"POSITION5.2":("585","95","PASS"),
        "POSITION5.3":("600","135","PASS"),"POSITION5.4":("603","143","FAIL"),
    }
    assert rows["POSITION5.4"][4]==Decimal("1.163276270129989")
    assert rows["POSITION5.4"][2][0].quantize(Decimal(".000001"))==Decimal("34.469165")
    assert rows["POSITION5.3"][2][0].quantize(Decimal(".000001"))==Decimal("117.930835")
    before=summary(doc)
    assert before[0]==Counter(PASS=892,FAIL=1)
    first,=doc.findall('.//PositionCharacteristicMeasurement[@id="600"]/CharacteristicItemId',NS)
    second,=doc.findall('.//PositionCharacteristicMeasurement[@id="603"]/CharacteristicItemId',NS)
    first.text,second.text=second.text,first.text
    assert summary(doc)==before
    rows,issues=inspect(doc)
    assert not rows and issues=={"600":("143","135"),"603":("135","143")}
    print("PASS: NIST QIF — четыре связи подтверждены; перестановка 600/603 отклонена.")


if __name__=="__main__":
    main()
