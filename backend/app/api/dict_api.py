from flask import Blueprint, jsonify, request
from app.models import DictRole, DictAreaType, DictEnergyType, DictRecordSource, DictAlertType
from app.utils.decorators import login_required

dict_bp = Blueprint('dict', __name__)

# 简单内存缓存：{code: (data, timestamp)}，60秒过期
_dict_cache = {}
CACHE_TTL = 60


def _get_cached(code, fetch_fn):
    import time
    now = time.time()
    if code in _dict_cache:
        data, ts = _dict_cache[code]
        if now - ts < CACHE_TTL:
            return data
    data = fetch_fn()
    _dict_cache[code] = (data, now)
    return data


def _clear_dict_cache():
    _dict_cache.clear()


@dict_bp.route('/roles', methods=['GET'])
@login_required
def roles():
    use_cache = request.args.get('cache', '1') == '1'
    data = _get_cached('roles', _fetch_roles) if use_cache else _fetch_roles()
    return jsonify({'code': 0, 'data': data})


@dict_bp.route('/area-types', methods=['GET'])
@login_required
def area_types():
    use_cache = request.args.get('cache', '1') == '1'
    data = _get_cached('area_types', _fetch_area_types) if use_cache else _fetch_area_types()
    return jsonify({'code': 0, 'data': data})


@dict_bp.route('/energy-types', methods=['GET'])
@login_required
def energy_types():
    use_cache = request.args.get('cache', '1') == '1'
    data = _get_cached('energy_types', _fetch_energy_types) if use_cache else _fetch_energy_types()
    return jsonify({'code': 0, 'data': data})


@dict_bp.route('/record-sources', methods=['GET'])
@login_required
def record_sources():
    use_cache = request.args.get('cache', '1') == '1'
    data = _get_cached('record_sources', _fetch_record_sources) if use_cache else _fetch_record_sources()
    return jsonify({'code': 0, 'data': data})


@dict_bp.route('/alert-types', methods=['GET'])
@login_required
def alert_types():
    use_cache = request.args.get('cache', '1') == '1'
    data = _get_cached('alert_types', _fetch_alert_types) if use_cache else _fetch_alert_types()
    return jsonify({'code': 0, 'data': data})


def _q_filter_active(q, model):
    """过滤启用项，若模型无 is_active 则不过滤"""
    if hasattr(model, 'is_active'):
        try:
            return q.filter(model.is_active == 1)
        except Exception:
            pass
    return q


def _fetch_roles():
    q = _q_filter_active(DictRole.query, DictRole)
    items = q.order_by(DictRole.sort_order).all()
    return [{'id': x.id, 'code': x.code, 'name': x.name} for x in items]


def _fetch_area_types():
    q = _q_filter_active(DictAreaType.query, DictAreaType)
    items = q.order_by(DictAreaType.sort_order).all()
    return [{'id': x.id, 'code': x.code, 'name': x.name} for x in items]


def _fetch_energy_types():
    q = _q_filter_active(DictEnergyType.query, DictEnergyType)
    items = q.order_by(DictEnergyType.sort_order).all()
    return [{'id': x.id, 'code': x.code, 'name': x.name, 'unit': x.unit} for x in items]


def _fetch_record_sources():
    q = _q_filter_active(DictRecordSource.query, DictRecordSource)
    items = q.order_by(DictRecordSource.sort_order).all()
    return [{'id': x.id, 'code': x.code, 'name': x.name} for x in items]


def _fetch_alert_types():
    q = _q_filter_active(DictAlertType.query, DictAlertType)
    items = q.order_by(DictAlertType.sort_order).all()
    return [{'id': x.id, 'code': x.code, 'name': x.name} for x in items]


_FETCHERS = {
    'roles': _fetch_roles,
    'area_types': _fetch_area_types,
    'energy_types': _fetch_energy_types,
    'record_sources': _fetch_record_sources,
    'alert_types': _fetch_alert_types,
}


@dict_bp.route('/all', methods=['GET'])
@login_required
def all_dicts():
    """统一获取多个字典（供下拉框使用，带缓存）"""
    codes = request.args.get('codes', '')
    if not codes:
        return jsonify({'code': 400, 'msg': 'codes 参数必填，如 codes=roles,energy_types'}), 400
    code_list = [c.strip() for c in codes.split(',') if c.strip()]
    result = {}
    for c in code_list:
        if c in _FETCHERS:
            result[c] = _get_cached(c, _FETCHERS[c])
        else:
            result[c] = []
    return jsonify({'code': 0, 'data': result})
