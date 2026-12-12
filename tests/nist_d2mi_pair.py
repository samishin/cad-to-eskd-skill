"""Проверка внешнего набора NIST D2MI с зафиксированным архивом, без сети."""

import hashlib
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

import fitz

ZIP_SHA = 'f20e36fb68633129dfedadf209ba4836bb0e42e18f12e7a2c28140ecdfb26cf3'
FILES = {
    '827-9999-906': ('a955c0fc0823aae7ea8545891c78732dd709c70b3c11a71938e854b27c867766',
                    '1327cf9c4668b1d5bf15553ba4bba803abe93d1aa55d716eafedfa3daf6ac443','203'),
    '827-9999-908': ('d4340410798141c3becac2ce57c6ea6d59912e4f13a919bf2a6e87ffedf9a360',
                    '121f75c0aae5d690475ee712eec121b975558266205a6b8612667689cacd9330','203'),
    '827-9999-904 rev c': ('d99a4371f4266ef3ffd64a1248aa020040730e340c4cf60ff2700d0cf9b3af7c',
                          '2b64cfca8286d694bb1ab8150f7856012c0e40eef6280abed425efcc2f2e5696','242'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def check(name,pdf,step):
    hp,hs,ap=FILES[name]
    require(pdf is not None and sha(pdf)==hp,'D2MI_PDF: иной или отсутствующий PDF.')
    require(step is not None and sha(step)==hs,'D2MI_STEP: иной или отсутствующий STEP.')
    doc_id=name.split()[0]
    with fitz.open(stream=pdf,filetype='pdf') as doc:
        require(len(doc)==3 and all(doc_id+'.prt' in p.get_text() for p in doc),
                'D2MI_PDF: не совпали страницы или подпись исходного CAD.')
    src=step.decode('ascii')
    require(re.search(r"FILE_NAME\s*\([^']*'"+doc_id+r"\.stp'",src,re.S) is not None,
            'D2MI_STEP: иное имя STEP в заголовке.')
    require(re.search(r"FILE_SCHEMA\s*\(\('AP"+ap,src) is not None,
            'D2MI_STEP: иная схема.')
    # Активный контекст, а не упоминание миллиметров при определении inch.
    ids=re.findall(r'GLOBAL_UNIT_ASSIGNED_CONTEXT\(\((#\d+),#\d+,#\d+\)\)',src)
    inch_ids=re.findall(r"(?m)^(#\d+)=\(\s*CONVERSION_BASED_UNIT\('INCH',#\d+\)",src)
    require(ids and ids[0] in inch_ids,'D2MI_STEP: дюймовая единица не привязана к контексту.')
    return src


def run(bundle,lib):
    require(sha(bundle.read_bytes())==ZIP_SHA,'D2MI_ZIP: другой архив.')
    sys.path.insert(0,str(lib))
    import FreeCAD,Part
    with ZipFile(bundle) as z, tempfile.TemporaryDirectory() as work:
        data={}
        for name in FILES:
            pair=[z.read(f'NIST-D2MI-Models/{name}.{ext}') for ext in ('pdf','stp')]
            src=check(name,*pair)
            dest=Path(work)/f'{name}.stp'
            dest.write_bytes(pair[1])
            shape=Part.read(str(dest))
            require(shape.isValid() and len(shape.Solids)==1,'D2MI_STEP: импорт не дал одного валидного тела.')
            data[name]=(pair,src,shape)
            print(name, f'AP{FILES[name][2]}', 'in → mm', len(shape.Faces), round(shape.Volume,6))
        left,right,mbd=(data[k] for k in FILES)
        # Полное сравнение AP203 DATA после нормализации лишь двух имён.
        def norm(src,num,label):
            return src.split('DATA;',1)[1].replace('827-9999-'+num,'PART_ID').replace(label,'CAD_ID')
        require(norm(left[1],'906','tama123C0503uf84')==norm(right[1],'908','tama2344DF8Bw5hc'),
                'D2MI_STEP: AP203 DATA различаются не только известными идентификаторами.')
        for wrong in (None,left[0][1],mbd[0][1],right[0][1].replace(b'INCH',b'YARD',1)):
            try:
                check('827-9999-908',right[0][0],wrong)
            except ValueError as exc:
                require(str(exc).startswith('D2MI_STEP'),str(exc))
            else:
                raise ValueError('D2MI_STEP: пропущена подмена.')
        # Геометрия именно двух мест рис. 12 и только для проверенной модели.
        cylinders=[f for f in right[2].Faces if isinstance(f.Surface,Part.Cylinder)]
        pins=[f for f in cylinders if abs(f.Surface.Radius/25.4-.09375)<1e-8
              and abs(f.BoundBox.ZMax/25.4-.50625)<1e-8]
        corner=[f for f in cylinders if f.BoundBox.ZMin<-.7 and f.BoundBox.ZMax<1e-8
                and f.Surface.Center.x/25.4>2 and abs(f.Surface.Radius/25.4-.135)<1e-8]
        centers={(round(f.Surface.Center.x/25.4,6),round(f.Surface.Center.y/25.4,6)) for f in pins}
        require(centers=={(.25,1),(.25,1.75),(.825,1),(.825,1.75)}
                and len(pins)==4 and len(corner)==1,
                'D2MI_STEP: нет ожидаемых четырёх штифтов и дуги.')
    print('PASS: три оригинальных комплекта, тождественная геометрия AP203, четыре подмены STEP.')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
