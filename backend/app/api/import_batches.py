"""导入批次 API"""
from flask import Blueprint, request, jsonify
from app.models import ImportBatch, ImportBatchError, EnergyRecord
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

import_batches_bp = Blueprint('import_batches', __name__)


@import_batches_bp.route('/', methods=['GET'])
@login_required
def list_batches():
    """导入批次列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = ImportBatch.query
    if bid_filter is not None:
        if len(bid_filter) == 0:
            q = q.filter(ImportBatch.id < 0)
        else:
            subq = EnergyRecord.query.filter(EnergyRecord.building_id.in_(bid_filter)).with_entities(EnergyRecord.import_batch_id).distinct()
            batch_ids = [r[0] for r in subq.all() if r[0]]
            if batch_ids:
                q = q.filter(ImportBatch.id.in_(batch_ids))
            else:
                q = q.filter(ImportBatch.id < 0)
    q = q.order_by(ImportBatch.id.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id,
            'filename': x.filename,
            'import_time': x.import_time.isoformat() if x.import_time else None,
            'user_id': x.user_id,
            'user_name': x.user.real_name or x.user.username if x.user else None,
            'total_count': x.total_count,
            'success_count': x.success_count,
            'fail_count': x.fail_count,
            'status': x.status,
            'status_text': {0: '失败', 1: '部分成功', 2: '全部成功'}.get(x.status, ''),
        })
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@import_batches_bp.route('/<int:pk>', methods=['GET'])
@login_required
def get_batch(pk):
    """批次详情：含错误明细"""
    batch = ImportBatch.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None:
        has_access = EnergyRecord.query.filter(
            EnergyRecord.import_batch_id == pk,
            EnergyRecord.building_id.in_(bid_filter),
        ).first()
        if not has_access and batch.success_count > 0:
            return jsonify({'code': 403, 'msg': '无权限查看'}), 403
    errors = ImportBatchError.query.filter_by(batch_id=pk).order_by(ImportBatchError.row_num).all()
    records = EnergyRecord.query.filter_by(import_batch_id=pk).limit(500).all()
    return jsonify({
        'code': 0,
        'data': {
            'id': batch.id,
            'filename': batch.filename,
            'import_time': batch.import_time.isoformat() if batch.import_time else None,
            'user_name': batch.user.real_name or batch.user.username if batch.user else None,
            'total_count': batch.total_count,
            'success_count': batch.success_count,
            'fail_count': batch.fail_count,
            'status': batch.status,
            'errors': [{'row_num': e.row_num, 'error_msg': e.error_msg, 'raw_data': e.raw_data} for e in errors],
            'records': [{
                'id': r.id, 'building_name': r.building.name if r.building else None,
                'energy_type_name': r.energy_type.name if r.energy_type else None,
                'value': float(r.value), 'record_date': r.record_date.isoformat() if r.record_date else None,
                'audit_status': r.audit_status,
            } for r in records],
        },
    })
