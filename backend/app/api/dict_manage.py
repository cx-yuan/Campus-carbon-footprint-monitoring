"""字典管理 API（类型 + 字典项 CRUD）"""
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.api.dict_api import _dict_cache
from app.models import DictRole, DictAreaType, DictEnergyType, DictRecordSource, DictAlertType
from app.utils.decorators import login_required, role_required, require_write

dict_manage_bp = Blueprint('dict_manage', __name__)

# 字典 code 到 cache key 的映射
_CODE_TO_CACHE = {'roles': 'roles', 'area_types': 'area_types', 'energy_types': 'energy_types',
                  'record_sources': 'record_sources', 'alert_types': 'alert_types'}

# 字典类型映射：code -> (model, name, extra_fields)
DICT_TYPES = {
    'roles': (DictRole, '角色', []),
    'area_types': (DictAreaType, '区域类型', []),
    'energy_types': (DictEnergyType, '能耗类型', ['unit']),
    'record_sources': (DictRecordSource, '数据来源', []),
    'alert_types': (DictAlertType, '预警类型', []),
}


def _item_to_dict(model, obj, extra_fields):
    d = {'id': obj.id, 'code': obj.code, 'name': obj.name, 'sort_order': getattr(obj, 'sort_order', 0)}
    if hasattr(obj, 'is_active'):
        d['is_active'] = obj.is_active
    if hasattr(obj, 'remark'):
        d['remark'] = obj.remark
    for f in extra_fields:
        if hasattr(obj, f):
            d[f] = getattr(obj, f)
    return d


@dict_manage_bp.route('/types', methods=['GET'])
@login_required
def list_types():
    """字典类型列表"""
    items = [{'code': k, 'name': v[1]} for k, v in DICT_TYPES.items()]
    return jsonify({'code': 0, 'data': items})


@dict_manage_bp.route('/types/<code>/items', methods=['GET'])
@login_required
def list_items(code):
    """字典项列表"""
    if code not in DICT_TYPES:
        return jsonify({'code': 400, 'msg': '未知字典类型'}), 400
    model, _, extra = DICT_TYPES[code]
    q = model.query
    if hasattr(model, 'is_active'):
        only_active = request.args.get('active_only', type=int)
        if only_active == 1:
            q = q.filter(model.is_active == 1)
    q = q.order_by(model.sort_order, model.id)
    rows = q.all()
    items = [_item_to_dict(model, r, extra) for r in rows]
    return jsonify({'code': 0, 'data': items})


@dict_manage_bp.route('/types/<code>/items', methods=['POST'])
@login_required
@require_write
@role_required('admin')
def create_item(code):
    """新增字典项"""
    if code not in DICT_TYPES:
        return jsonify({'code': 400, 'msg': '未知字典类型'}), 400
    model, _, extra = DICT_TYPES[code]
    data = request.get_json() or {}
    if not data.get('code') or not data.get('name'):
        return jsonify({'code': 400, 'msg': '编码和名称必填'}), 400
    if model.query.filter_by(code=data['code']).first():
        return jsonify({'code': 400, 'msg': '编码已存在'}), 400
    kwargs = {'code': data['code'], 'name': data['name'], 'sort_order': data.get('sort_order', 0)}
    if hasattr(model, 'is_active'):
        kwargs['is_active'] = data.get('is_active', 1)
    if hasattr(model, 'remark'):
        kwargs['remark'] = data.get('remark')
    for f in extra:
        kwargs[f] = data.get(f) or ''
    obj = model(**kwargs)
    db.session.add(obj)
    db.session.commit()
    if code in _CODE_TO_CACHE:
        _dict_cache.pop(_CODE_TO_CACHE[code], None)
    return jsonify({'code': 0, 'data': _item_to_dict(model, obj, extra), 'msg': '新增成功'})


@dict_manage_bp.route('/types/<code>/items/<int:pk>', methods=['PUT'])
@login_required
@require_write
@role_required('admin')
def update_item(code, pk):
    """编辑字典项"""
    if code not in DICT_TYPES:
        return jsonify({'code': 400, 'msg': '未知字典类型'}), 400
    model, _, extra = DICT_TYPES[code]
    obj = model.query.get_or_404(pk)
    data = request.get_json() or {}
    for k in ('name', 'sort_order', 'is_active', 'remark'):
        if k in data and hasattr(obj, k):
            setattr(obj, k, data[k])
    for f in extra:
        if f in data:
            setattr(obj, f, data[f])
    if 'code' in data:
        if model.query.filter(model.code == data['code'], model.id != pk).first():
            return jsonify({'code': 400, 'msg': '编码已存在'}), 400
        obj.code = data['code']
    db.session.commit()
    if code in _CODE_TO_CACHE:
        _dict_cache.pop(_CODE_TO_CACHE[code], None)
    return jsonify({'code': 0, 'data': _item_to_dict(model, obj, extra), 'msg': '更新成功'})


@dict_manage_bp.route('/types/<code>/items/<int:pk>', methods=['DELETE'])
@login_required
@require_write
@role_required('admin')
def delete_item(code, pk):
    """删除字典项"""
    if code not in DICT_TYPES:
        return jsonify({'code': 400, 'msg': '未知字典类型'}), 400
    model, _, _ = DICT_TYPES[code]
    obj = model.query.get_or_404(pk)
    db.session.delete(obj)
    db.session.commit()
    if code in _CODE_TO_CACHE:
        _dict_cache.pop(_CODE_TO_CACHE[code], None)
    return jsonify({'code': 0, 'msg': '删除成功'})


@dict_manage_bp.route('/types/<code>/items/<int:pk>/toggle', methods=['PUT'])
@login_required
@require_write
@role_required('admin')
def toggle_item(code, pk):
    """启用/停用字典项"""
    if code not in DICT_TYPES:
        return jsonify({'code': 400, 'msg': '未知字典类型'}), 400
    model, _, extra = DICT_TYPES[code]
    if not hasattr(model, 'is_active'):
        return jsonify({'code': 400, 'msg': '该类型不支持启用/停用'}), 400
    obj = model.query.get_or_404(pk)
    obj.is_active = 0 if obj.is_active else 1
    db.session.commit()
    if code in _CODE_TO_CACHE:
        _dict_cache.pop(_CODE_TO_CACHE[code], None)
    return jsonify({'code': 0, 'data': {'is_active': obj.is_active}, 'msg': '已停用' if obj.is_active == 0 else '已启用'})
