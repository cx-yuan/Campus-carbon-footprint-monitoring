"""碳排放因子管理 API"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.utils.decorators import login_required, role_required, require_write
from app.services.carbon_factor_service import (
    list_factors,
    create_factor,
    update_factor,
    toggle_status,
    delete_factor,
    CarbonFactorConflictError,
)
from app.services.carbon_calculator import recalc_batch, recalc_by_date_range, recalc_by_building
from app.models import EnergyRecord, CarbonRecord

factors_bp = Blueprint('factors', __name__)


@factors_bp.route('/', methods=['GET'])
@login_required
@role_required('admin')
def get_list():
    """分页查询因子列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    energy_type_id = request.args.get('energy_type_id', type=int)
    status = request.args.get('status', type=int)
    if status is not None and status not in (0, 1):
        status = None
    data = list_factors(energy_type_id=energy_type_id, status=status, page=page, per_page=per_page)
    return jsonify({'code': 0, 'data': data})


@factors_bp.route('/', methods=['POST'])
@login_required
@role_required('admin')
@require_write
def create():
    """新增因子"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求体不能为空'}), 400
    required = ['energy_type_id', 'factor_value', 'unit', 'effective_date']
    for k in required:
        if k not in data or data[k] is None:
            return jsonify({'code': 400, 'msg': f'缺少必填项：{k}'}), 400
    try:
        cf = create_factor(data)
        return jsonify({'code': 0, 'data': {'id': cf.id}, 'msg': '新增成功'})
    except CarbonFactorConflictError as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400


@factors_bp.route('/<int:pk>', methods=['PUT'])
@login_required
@role_required('admin')
@require_write
def update(pk):
    """更新因子"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求体不能为空'}), 400
    try:
        update_factor(pk, data)
        return jsonify({'code': 0, 'msg': '更新成功'})
    except CarbonFactorConflictError as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400


@factors_bp.route('/<int:pk>/toggle', methods=['PUT'])
@login_required
@role_required('admin')
@require_write
def toggle(pk):
    """启用/停用因子"""
    try:
        toggle_status(pk)
        return jsonify({'code': 0, 'msg': '操作成功'})
    except CarbonFactorConflictError as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400


@factors_bp.route('/<int:pk>', methods=['DELETE'])
@login_required
@role_required('admin')
@require_write
def delete(pk):
    """删除因子"""
    delete_factor(pk)
    return jsonify({'code': 0, 'msg': '删除成功'})


@factors_bp.route('/recalc', methods=['POST'])
@login_required
@role_required('admin')
@require_write
def recalc():
    """
    因子变更后触发碳排放重算。
    mode: full | date_range | building
    - full: 全量重算
    - date_range: 需传 start_date, end_date
    - building: 需传 building_id
    """
    from app.utils.decorators import get_current_user, get_dept_building_ids
    data = request.get_json() or {}
    mode = data.get('mode', 'full')
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)

    if mode == 'full':
        if bid_filter is not None:
            records = EnergyRecord.query.filter(
                EnergyRecord.building_id.in_(bid_filter),
                EnergyRecord.audit_status == 1,
            ).all()
            CarbonRecord.query.filter(CarbonRecord.building_id.in_(bid_filter)).delete(synchronize_session=False)
        else:
            records = EnergyRecord.query.filter(EnergyRecord.audit_status == 1).all()
            CarbonRecord.query.delete()
        recalc_batch(records)
        db.session.commit()
        count = len(records)
        return jsonify({'code': 0, 'msg': f'已全量重算 {count} 条能耗对应的碳排放', 'data': {'count': count}})

    if mode == 'date_range':
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        if not start_date or not end_date:
            return jsonify({'code': 400, 'msg': '请提供 start_date 和 end_date'}), 400
        try:
            start_date = datetime.strptime(start_date[:10], '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date[:10], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'code': 400, 'msg': '日期格式错误'}), 400
        count = recalc_by_date_range(start_date, end_date, bid_filter)
        db.session.commit()
        return jsonify({'code': 0, 'msg': f'已重算 {count} 条能耗对应的碳排放', 'data': {'count': count}})

    if mode == 'building':
        building_id = data.get('building_id')
        if not building_id:
            return jsonify({'code': 400, 'msg': '请提供 building_id'}), 400
        if bid_filter is not None and int(building_id) not in bid_filter:
            return jsonify({'code': 403, 'msg': '无权限重算该楼栋'}), 403
        count = recalc_by_building(int(building_id))
        db.session.commit()
        return jsonify({'code': 0, 'msg': f'已重算该楼栋 {count} 条能耗对应的碳排放', 'data': {'count': count}})

    return jsonify({'code': 400, 'msg': '无效的 mode，支持：full、date_range、building'}), 400
