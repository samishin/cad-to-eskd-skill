"""Редактируемый текст TechDraw, остающийся текстом при экспорте PDF."""


def field_size(value, width, preferred):
    try:
        from PySide import QtGui
    except ImportError:
        try:
            from PySide6 import QtGui
        except ImportError:
            from PySide2 import QtGui
    font = QtGui.QFont("DejaVu Sans")
    font.setPixelSize(1000)
    # TechDraw использует высоту знака, а Qt метрики — размер em. Запас
    # учитывает это различие и оставляет место от левой и правой рамок.
    factor = QtGui.QFontMetricsF(font).horizontalAdvance(value) / 1000 * 1.5
    size = min(preferred, width / factor) if factor else preferred
    if size < 2.5:
        raise ValueError("Текст основной надписи не помещается на А4: нужен согласованный шаблон, сокращение не выполняется.")
    return size

def add_text(doc, page, name, text, x, y, size, label=None):
    item = doc.addObject("TechDraw::DrawViewAnnotation", name)
    page.addView(item)
    item.Label = label or name
    item.Font = "DejaVu Sans"
    item.TextSize = size
    item.ScaleType = "Custom"
    item.Scale = 1
    item.Text = [text]
    item.TextColor = (0.0, 0.0, 0.0)
    item.X, item.Y = x, y
    item.LockPosition = True
    return item


def add_form_text(doc, page, fields, dx=0):
    # Координаты центров от верхнего края, в миллиметрах.
    static = (
        ("Rev", "Изм.", 23.5, 259.5), ("RevSheet", "Лист", 32, 259.5),
        ("RevDoc", "№ докум.", 48.5, 259.5), ("RevSignature", "Подп.", 67.5, 259.5),
        ("RevDate", "Дата", 80, 259.5), ("Letter", "Лит.", 162.5, 254.4),
        ("Mass", "Масса", 178.5, 254.4), ("ScaleLabel", "Масштаб", 196, 254.4),
        ("SheetLabel", "Лист", 161, 264.2), ("SheetsLabel", "Листов", 191.5, 264.2),
        ("Author", "Разраб.", 28, 264.5), ("Reviewer", "Пров.", 28, 269.5),
        ("TechnicalReview", "Т. контр.", 28, 274.5),
        ("StandardsReview", "Н. контр.", 28, 284.5), ("Approver", "Утв.", 28, 289.5),
    )
    for name, value, x, top in static:
        add_text(doc, page, "Form" + name, value, x+dx, 297 - top, 2.25)
    add_text(doc, page, "DraftWarning", "СПУРВ · ЧЕРНОВИК. НЕ ДЛЯ ПРОИЗВОДСТВА", 70+dx, 65, 2.7)
    for key, name, label, x, top, size, width in (
        ("designation", "Designation", "Обозначение", 145, 245, 4, 115),
        ("title", "Title", "Наименование", 120, 262, 3, 64),
        ("material", "Material", "Материал", 120, 282, 3, 64),
        ("scale", "Scale", "Масштаб", 196, 259.3, 2.8, 15),
        ("sheets", "SheetTotal", "Листов", 198, 269.2, 2.8, 10),
    ):
        add_text(doc, page, "Field" + name, fields[key], x+dx, 297 - top, field_size(fields[key], width, size), label)


def add_shaft_form_text(doc,page,fields):
    """Shaft-only grid, explicit confirmed fields. Organization/signatures blank."""
    for name,value,x,top in (
        ("Rev","Изм.",23.5,260.5),("RevSheet","Лист",32,260.5),
        ("RevDoc","№ докум.",48.5,260.5),("RevSignature","Подп.",67.5,260.5),("RevDate","Дата",80,260.5),
        ("Author","Разраб.",28.5,265.5),("Reviewer","Пров.",28.5,270.5),
        ("TechnicalReview","Т. контр.",28.5,275.5),("StandardsReview","Н. контр.",28.5,285.5),("Approver","Утв.",28.5,290.5),
        ("Letter","Лит.",162.5,255.7),("Mass","Масса",178.5,255.7),("ScaleLabel","Масштаб",196,255.7),
        ("SheetLabel","Лист  1",165,275.7),("SheetsLabel","Листов  "+fields["sheets"],190,275.7),
        ("VersionLabel","Вер.",200,240.7)):
        add_text(doc,page,"Form"+name,value,x,297-top,2.1)
    add_text(doc,page,"DraftWarning","СПУРВ · ЧЕРНОВИК. НЕ ДЛЯ ПРОИЗВОДСТВА",70,65,2.7)
    for key,name,label,x,top,size,width in (
        ("designation","Designation","Обозначение",140,244.5,4,110),
        ("title","Title","Наименование",120,264.5,3,64),
        ("material","Material","Материал",120,284.5,3,64),
        ("scale","Scale","Масштаб",196,264.5,2.8,15)):
        add_text(doc,page,"Field"+name,fields[key],x,297-top,field_size(fields[key],width,size),label)

    # Графа 26 формы 1: обозначение из подтверждённой графы 2, поворот 180°.
    duplicate = add_text(doc,page,"FieldDesignation26",fields["designation"],55,285,field_size(fields["designation"],65,4),"Обозначение (графа 26)")
    duplicate.Rotation = 180
