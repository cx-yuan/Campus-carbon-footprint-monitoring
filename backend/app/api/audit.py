"""能耗数据审核 API"""
from datetime import datetime
from flask import Blueprint, request, jsonify, session
from app.extensions import db
from app.models import EnergyRecord
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

audit_bp = Blueprint('audit', __name__)


@audit_bp.route('/pending', methods=['GET'])
@login_required
@require_write
def list_pending():
    """待审核能耗记录列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    building_id = request.args.get('building_id', type=int)
    batch_id = request.args.get('batch_id', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = EnergyRecord.query.filter(EnergyRecord.audit_status == 0)
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': {'items': [], 'total': 0, 'page': page, 'per_page': per_page}})
        q = q.filter(EnergyRecord.building_id.in_(bid_filter))
    if building_id:
        q = q.filter_by(building_id=building_id)
    if batch_id:
        q = q.filter_by(import_batch_id=batch_id)
    q = q.order_by(EnergyRecord.record_date.desc(), EnergyRecord.id.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id,
            'building_id': x.building_id,
            'building_name': x.building.name if x.building else None,
            'energy_type_id': x.energy_type_id,
            'energy_type_name': x.energy_type.name if x.energy_type else None,
            'unit': x.energy_type.unit if x.energy_type else None,
            'value': float(x.value),
            'record_date': x.record_date.isoformat() if x.record_date else None,
            'import_batch_id': x.import_batch_id,
            'created_at': x.created_at.isoformat() if x.created_at else None,
        })
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@audit_bp.route('/approve', methods=['POST'])
@login_required
@require_write
def batch_approve():
    """批量通过"""
    data = request.get_json() or {}
    ids = data.get('ids') or []
    remark = data.get('remark', '')
    if not ids:
        return jsonify({'code': 400, 'msg': '请选择要审核的记录'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = EnergyRecord.query.filter(EnergyRecord.id.in_(ids), EnergyRecord.audit_status == 0)
    if bid_filter is not None:
        q = q.filter(EnergyRecord.building_id.in_(bid_filter))
    records = q.all()
    for r in records:
        r.audit_status = 1
        r.audit_remark = remark
        r.audit_by = session.get('user_id')
        r.audit_at = datetime.utcnow()
    db.session.commit()
    from app.services.carbon_calculator import recalc_for_building_type_date
    keys = set((r.building_id, r.energy_type_id, r.record_date) for r in records)
    for bid, etid, rdate in keys:
        recalc_for_building_type_date(bid, etid, rdate)
    db.session.commit()
    return jsonify({'code': 0, 'msg': f'已通过 {len(records)} 条', 'data': {'count': len(records)}})


@audit_bp.route('/reject', methods=['POST'])
@login_required
@require_write
def batch_reject():
    """批量驳回"""
    data = request.get_json() or {}
    ids = data.get('ids') or []
    remark = data.get('remark', '')
    if not ids:
        return jsonify({'code': 400, 'msg': '请选择要审核的记录'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = EnergyRecord.query.filter(EnergyRecord.id.in_(ids), EnergyRecord.audit_status == 0)
    if bid_filter is not None:
        q = q.filter(EnergyRecord.building_id.in_(bid_filter))
    records = q.all()
    for r in records:
        r.audit_status = 2
        r.audit_remark = remark
        r.audit_by = session.get('user_id')
        r.audit_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'code': 0, 'msg': f'已驳回 {len(records)} 条', 'data': {'count': len(records)}})


@audit_bp.route('/<int:pk>/approve', methods=['PUT'])
@login_required
@require_write
def single_approve(pk):
    """单条通过"""
    r = EnergyRecord.query.get_or_404(pk)
    if r.audit_status != 0:
        return jsonify({'code': 400, 'msg': '该记录已审核'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and r.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    data = request.get_json() or {}
    r.audit_status = 1
    r.audit_remark = data.get('remark', '')
    r.audit_by = session.get('user_id')
    r.audit_at = datetime.utcnow()
    db.session.commit()
    from app.services.carbon_calculator import recalc_for_building_type_date
    recalc_for_building_type_date(r.building_id, r.energy_type_id, r.record_date)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '已通过'})


@audit_bp.route('/<int:pk>/reject', methods=['PUT'])
@login_required
@require_write
def single_reject(pk):
    """单条驳回"""
    r = EnergyRecord.query.get_or_404(pk)
    if r.audit_status != 0:
        return jsonify({'code': 400, 'msg': '该记录已审核'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and r.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    data = request.get_json() or {}
    r.audit_status = 2
    r.audit_remark = data.get('remark', '')
    r.audit_by = session.get('user_id')
    r.audit_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'code': 0, 'msg': '已驳回'})
