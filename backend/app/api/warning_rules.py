"""预警规则 API"""
import json
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import WarningRule, Building, Department, DictEnergyType
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

warning_rules_bp = Blueprint('warning_rules', __name__)


def _rule_to_dict(r):
    return {
        'id': r.id, 'name': r.name, 'rule_type': r.rule_type, 'scope_type': r.scope_type,
        'department_id': r.department_id, 'department_name': r.department.name if r.department else None,
        'building_id': r.building_id, 'building_name': r.building.name if r.building else None,
        'energy_type_id': r.energy_type_id, 'energy_type_name': r.energy_type.name if r.energy_type else None,
        'threshold_value': float(r.threshold_value) if r.threshold_value is not None else None,
        'compare_op': r.compare_op, 'consecutive_count': r.consecutive_count, 'level': r.level,
        'extra_params': json.loads(r.extra_params) if isinstance(r.extra_params, str) and r.extra_params else (r.extra_params or {}),
        'is_active': r.is_active, 'sort_order': r.sort_order, 'remark': r.remark,
        'created_at': r.created_at.isoformat() if r.created_at else None,
    }


@warning_rules_bp.route('', methods=['GET'])
@login_required
def list_rules():
    """预警规则列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    rule_type = request.args.get('rule_type')
    is_active = request.args.get('is_active', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = WarningRule.query
    if rule_type:
        q = q.filter_by(rule_type=rule_type)
    if is_active is not None:
        q = q.filter_by(is_active=is_active)
    if bid_filter is not None and len(bid_filter) > 0:
        q = q.filter(
            (WarningRule.scope_type == 'all') |
            ((WarningRule.scope_type.in_(['building', 'specific'])) & (WarningRule.building_id.in_(bid_filter))) |
            ((WarningRule.scope_type == 'department') & (WarningRule.department_id == user.department_id))
        )
    q = q.order_by(WarningRule.sort_order, WarningRule.id)
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = [_rule_to_dict(x) for x in pagination.items]
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@warning_rules_bp.route('/all', methods=['GET'])
@login_required
def list_all_rules():
    """全部规则（不分页，用于下拉等）"""
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = WarningRule.query.filter_by(is_active=1)
    if bid_filter is not None and len(bid_filter) > 0:
        q = q.filter(
            (WarningRule.scope_type == 'all') |
            ((WarningRule.scope_type.in_(['building', 'specific'])) & (WarningRule.building_id.in_(bid_filter))) |
            ((WarningRule.scope_type == 'department') & (WarningRule.department_id == user.department_id))
        )
    q = q.order_by(WarningRule.sort_order, WarningRule.id)
    items = [_rule_to_dict(x) for x in q.all()]
    return jsonify({'code': 0, 'data': items})


@warning_rules_bp.route('/<int:pk>', methods=['GET'])
@login_required
def get_rule(pk):
    """获取单条规则"""
    r = WarningRule.query.get_or_404(pk)
    return jsonify({'code': 0, 'data': _rule_to_dict(r)})


@warning_rules_bp.route('', methods=['POST'])
@login_required
@require_write
def create_rule():
    """新增预警规则"""
    data = request.get_json() or {}
    name = data.get('name')
    rule_type = data.get('rule_type')
    if not name or not rule_type:
        return jsonify({'code': 400, 'msg': '规则名称和规则类型必填'}), 400
    r = WarningRule(
        name=name,
        rule_type=rule_type,
        scope_type=data.get('scope_type', 'all'),
        department_id=data.get('department_id'),
        building_id=data.get('building_id'),
        energy_type_id=data.get('energy_type_id'),
        threshold_value=data.get('threshold_value'),
        compare_op=data.get('compare_op', 'gt'),
        consecutive_count=data.get('consecutive_count', 1),
        level=data.get('level', 2),
        extra_params=json.dumps(data.get('extra_params')) if isinstance(data.get('extra_params'), dict) else data.get('extra_params'),
        is_active=data.get('is_active', 1),
        sort_order=data.get('sort_order', 0),
        remark=data.get('remark'),
    )
    db.session.add(r)
    db.session.commit()
    return jsonify({'code': 0, 'data': _rule_to_dict(r), 'msg': '创建成功'})


@warning_rules_bp.route('/<int:pk>', methods=['PUT'])
@login_required
@require_write
def update_rule(pk):
    """编辑预警规则"""
    r = WarningRule.query.get_or_404(pk)
    data = request.get_json() or {}
    for k in ('name', 'rule_type', 'scope_type', 'department_id', 'building_id', 'energy_type_id',
              'threshold_value', 'compare_op', 'consecutive_count', 'level', 'is_active', 'sort_order', 'remark'):
        if k in data:
            setattr(r, k, data[k])
    if 'extra_params' in data:
        r.extra_params = json.dumps(data['extra_params']) if isinstance(data['extra_params'], dict) else data['extra_params']
    db.session.commit()
    return jsonify({'code': 0, 'data': _rule_to_dict(r), 'msg': '更新成功'})


@warning_rules_bp.route('/<int:pk>', methods=['DELETE'])
@login_required
@require_write
def delete_rule(pk):
    """删除预警规则"""
    r = WarningRule.query.get_or_404(pk)
    db.session.delete(r)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})


@warning_rules_bp.route('/<int:pk>/toggle', methods=['PUT'])
@login_required
@require_write
def toggle_rule(pk):
    """启用/停用规则"""
    r = WarningRule.query.get_or_404(pk)
    r.is_active = 0 if r.is_active else 1
    db.session.commit()
    return jsonify({'code': 0, 'data': {'is_active': r.is_active}, 'msg': '已停用' if r.is_active == 0 else '已启用'})
