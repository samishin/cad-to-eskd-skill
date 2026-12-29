"""Одна учебная проба Ø16H7: предварительное ограничение метода, не приёмка."""
from decimal import Decimal
import re

LIMIT_UM = Decimal('5')
LOW_UM = Decimal('16000')
HIGH_UM = Decimal('16018')
PARAMETER = 'local_two_point_internal_diameter'
SPEC = {
    'source_kind': 'explicit_educational_requirement',
    'requirement_ref': 'EDU-D16H7-V1',
    'nominal_um': '16000', 'fit': 'H7',
    'field_um': ['16000', '16018'], 'parameter': PARAMETER,
}
BODY_KEYS = {'schema', 'specification', 'rule', 'method'}
RULE_KEYS = {'id', 'applicability', 'reference'}
METHOD_KEYS = {'range', 'parameter', 'error'}
VALUE_KEYS = {'unit', 'lower', 'upper', 'status', 'reference'}
PARAM_KEYS = {'quantity', 'status', 'reference'}
ERROR_KEYS = {'unit', 'quantity', 'value', 'status', 'reference'}
STATUSES = {'declared_confirmed', 'unknown', 'declared_mismatch'}
QUANTITIES = {'whole_scheme_max_error', 'instrument_accuracy', 'resolution',
              'repeatability', 'expanded_uncertainty', 'standard_uncertainty'}


def _keys(obj, expected):
    if type(obj) is not dict or set(obj) != expected:
        raise ValueError('Неверные поля; неизвестные и пропущенные поля не игнорируются.')


def _num(value):
    # Не принимаем двоичные float, bool, NaN, знак, экспоненту, скрытые единицы.
    if type(value) is not str or re.fullmatch(r'(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?', value) is None:
        raise ValueError('Число должно быть неотрицательной десятичной строкой в мкм.')
    return Decimal(value)


def _evidence(status, reference):
    if type(status) is not str or status not in STATUSES:
        raise ValueError('Неизвестный статус доказательства.')
    if status == 'unknown':
        if reference is not None:
            raise ValueError('Непроверенный факт нельзя представлять ссылкой подтверждения.')
    elif type(reference) is not str or not reference.strip() or reference != reference.strip():
        raise ValueError('Для заявленного подтверждения или несоответствия нужна явная ссылка.')


def evaluate(record):
    """Только один учебный пример; входные ссылки не проверяются и не подтверждают метод сами собой."""
    _keys(record, BODY_KEYS)
    if type(record['schema']) is not int or record['schema'] != 1:
        raise ValueError('Неизвестная схема.')
    spec = record['specification']
    _keys(spec, set(SPEC))
    if spec != SPEC:
        raise ValueError('Поддерживается только явно заданный учебный Ø16H7; не выводить из STEP.')
    rule = record['rule']; _keys(rule, RULE_KEYS)
    if rule['id'] not in ('GOST 8.051-81:1.1-1.2:table:10-18:IT7', None):
        raise ValueError('Другая норма не исследовалась данной пробой.')
    _evidence(rule['applicability'], rule['reference'])
    if rule['applicability'] == 'declared_confirmed' and rule['id'] is None:
        raise ValueError('Нельзя подтвердить применимость без указания нормы.')
    method = record['method']; _keys(method, METHOD_KEYS)
    ran = method['range']; _keys(ran, VALUE_KEYS)
    par = method['parameter']; _keys(par, PARAM_KEYS)
    err = method['error']; _keys(err, ERROR_KEYS)
    for item in (ran, par, err):
        _evidence(item['status'], item['reference'])
    if ran['unit'] != 'um' or err['unit'] != 'um':
        raise ValueError('В этой пробе единицы входа только um (мкм).')
    if (ran['lower'] is None) != (ran['upper'] is None):
        raise ValueError('Диапазон требует обе границы либо обе отсутствуют.')
    if ran['lower'] is None:
        lo = hi = None
        if ran['status'] != 'unknown':
            raise ValueError('Диапазон без чисел нельзя подтвердить или опровергнуть.')
    else:
        lo, hi = _num(ran['lower']), _num(ran['upper'])
        if lo > hi:
            raise ValueError('Границы диапазона переставлены.')
    if par['quantity'] not in (PARAMETER, 'three_point_bore_diameter', 'other', None):
        raise ValueError('Неизвестный измеряемый параметр.')
    if ((par['status'] == 'declared_confirmed' and par['quantity'] != PARAMETER)
            or (par['status'] == 'declared_mismatch' and par['quantity'] in (None, PARAMETER))):
        raise ValueError('Параметр противоречит заявленному статусу.')
    if err['quantity'] is None or err['value'] is None:
        if err['quantity'] is not None or err['value'] is not None or err['status'] != 'unknown':
            raise ValueError('Неполная характеристика погрешности.')
        error = None
    else:
        if type(err['quantity']) is not str or err['quantity'] not in QUANTITIES:
            raise ValueError('Неизвестная величина для погрешности.')
        error = _num(err['value'])
    # Только логика предварительного фильтра. Ни одна ветвь не допускает КД/приёмку.
    result = {'scope': 'one_educational_method_screen',
              'field_um': ['16000', '16018'], 'scheme_limit_um_if_applicable': '5',
              'measurement_taken': False, 'part_conformity_established': False,
              'method_approved': False, 'manufacturing_release_allowed': False,
              'drawing_change_allowed': False}
    if rule['applicability'] != 'declared_confirmed':
        state = 'rule_not_established'
    elif ran['status'] == 'unknown':
        state = 'range_not_established'
    elif ran['status'] == 'declared_mismatch' or not lo <= LOW_UM <= HIGH_UM <= hi:
        state = 'range_does_not_cover_field'
    elif par['status'] != 'declared_confirmed':
        state = 'parameter_not_established' if par['status'] == 'unknown' else 'parameter_mismatch'
    elif err['status'] != 'declared_confirmed' or err['quantity'] != 'whole_scheme_max_error':
        state = 'scheme_error_not_established'
    elif error > LIMIT_UM:
        state = 'scheme_error_exceeds_limit'
    else:
        state = 'candidate_for_review_only'
    return {**result, 'state': state}
