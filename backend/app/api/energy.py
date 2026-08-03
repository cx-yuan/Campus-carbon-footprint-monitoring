from datetime import datetime
from flask import Blueprint, request, jsonify, session
from app.extensions import db
from app.models import EnergyRecord, Building
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

energy_bp = Blueprint('energy', __name__)


@energy_bp.route('/records', methods=['GET'])
@login_required
def list_records():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    building_id = request.args.get('building_id', type=int)
    record_date = request.args.get('record_date')
    energy_type_id = request.args.get('energy_type_id', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = EnergyRecord.query
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': {'items': [], 'total': 0, 'page': page, 'per_page': per_page}})
        q = q.filter(EnergyRecord.building_id.in_(bid_filter))
    if building_id:
        q = q.filter_by(building_id=building_id)
    if record_date:
        q = q.filter_by(record_date=record_date)
    if energy_type_id:
        q = q.filter_by(energy_type_id=energy_type_id)
    audit_status = request.args.get('audit_status', type=int)
    if audit_status is not None:
        q = q.filter(EnergyRecord.audit_status == audit_status)
    q = q.order_by(EnergyRecord.record_date.desc(), EnergyRecord.id.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id, 'building_id': x.building_id, 'building_name': x.building.name if x.building else None,
            'energy_type_id': x.energy_type_id, 'energy_type_name': x.energy_type.name if x.energy_type else None,
            'unit': x.energy_type.unit if x.energy_type else None,
            'value': float(x.value), 'record_date': x.record_date.isoformat() if x.record_date else None,
            'source_id': x.source_id, 'remark': x.remark,
            'audit_status': getattr(x, 'audit_status', 1), 'import_batch_id': getattr(x, 'import_batch_id', None),
        })
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@energy_bp.route('/records', methods=['POST'])
@login_required
@require_write
def create_record():
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求体不能为空'}), 400
    if not data.get('building_id'):
        return jsonify({'code': 400, 'msg': '请选择楼栋'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and data['building_id'] not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限在此楼栋录入能耗'}), 403
    if not data.get('energy_type_id'):
        return jsonify({'code': 400, 'msg': '请选择能耗类型'}), 400
    if data.get('value') is None or data.get('value') == '':
        return jsonify({'code': 400, 'msg': '请输入用量'}), 400
    if not data.get('record_date'):
        return jsonify({'code': 400, 'msg': '请选择记录日期'}), 400
    try:
        record_date = datetime.strptime(data['record_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'code': 400, 'msg': '日期格式错误'}), 400
    source_id = data.get('source_id', 1)
    r = EnergyRecord(
        building_id=data['building_id'],
        energy_type_id=data['energy_type_id'],
        value=data['value'],
        record_date=record_date,
        source_id=source_id,
        audit_status=1,
        remark=data.get('remark'),
        created_by=session.get('user_id'),
    )
    db.session.add(r)
    db.session.flush()
    try:
        from app.services.carbon_calculator import recalc_for_energy_record
        recalc_for_energy_record(r)
    except Exception:
        pass
    db.session.commit()
    return jsonify({'code': 0, 'data': {'id': r.id}, 'msg': '录入成功'})


@energy_bp.route('/records/<int:pk>', methods=['PUT'])
@login_required
@require_write
def update_record(pk):
    r = EnergyRecord.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and r.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限修改此能耗记录'}), 403
    data = request.get_json()
    old_bid, old_etid, old_date = r.building_id, r.energy_type_id, r.record_date
    if 'building_id' in data:
        r.building_id = data['building_id']
    if 'energy_type_id' in data:
        r.energy_type_id = data['energy_type_id']
    if 'value' in data:
        r.value = data['value']
    if 'record_date' in data:
        try:
            r.record_date = datetime.strptime(data['record_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'code': 400, 'msg': '日期格式错误'}), 400
    if 'remark' in data:
        r.remark = data['remark']
    from app.services.carbon_calculator import recalc_for_building_type_date
    recalc_for_building_type_date(old_bid, old_etid, old_date)
    if (r.building_id, r.energy_type_id, r.record_date) != (old_bid, old_etid, old_date):
        recalc_for_building_type_date(r.building_id, r.energy_type_id, r.record_date)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})


@energy_bp.route('/records/<int:pk>', methods=['DELETE'])
@login_required
@require_write
def delete_record(pk):
    r = EnergyRecord.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and r.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限删除此能耗记录'}), 403
    bid, etid, rdate = r.building_id, r.energy_type_id, r.record_date
    db.session.delete(r)
    from app.services.carbon_calculator import recalc_for_building_type_date
    recalc_for_building_type_date(bid, etid, rdate)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})


@energy_bp.route('/records/import/prevalidate', methods=['POST'])
@login_required
@require_write
def prevalidate_import():
    """导入前预校验，不落库"""
    if 'file' not in request.files:
        return jsonify({'code': 400, 'msg': '请选择文件'}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({'code': 400, 'msg': '请选择文件'}), 400
    content = f.read()
    fn = (f.filename or '').lower()
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    try:
        from app.services.import_service import prevalidate_file
        result = prevalidate_file(content, f.filename, bid_filter)
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'预校验失败：{str(e)}'}), 500
    return jsonify({'code': 0, 'data': result})


@energy_bp.route('/records/import', methods=['POST'])
@login_required
@require_write
def import_records():
    if 'file' not in request.files:
        return jsonify({'code': 400, 'msg': '请选择文件'}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({'code': 400, 'msg': '请选择文件'}), 400
    content = f.read()
    fn = (f.filename or '').lower()
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    try:
        if fn.endswith('.xlsx') or fn.endswith('.xls'):
            from app.services.import_service import import_from_excel
            result = import_from_excel(content, session.get('user_id'), bid_filter, f.filename)
        elif fn.endswith('.csv'):
            from app.services.import_service import import_from_csv
            result = import_from_csv(content, session.get('user_id'), bid_filter, f.filename)
        else:
            return jsonify({'code': 400, 'msg': '仅支持 Excel(.xlsx/.xls) 或 CSV 文件'}), 400
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'导入失败：{str(e)}'}), 500
    if not result['ok']:
        return jsonify({'code': 400, 'msg': result['msg'], 'errors': result.get('errors', []), 'data': result}), 400
    return jsonify({
        'code': 0,
        'msg': result['msg'],
        'data': {
            'success': result['success'], 'fail': result['fail'], 'errors': result.get('errors', []),
            'batch_id': result.get('batch_id'), 'prevalidate': result.get('prevalidate'),
        },
    })


@energy_bp.route('/records/export', methods=['GET'])
@login_required
def export_records():
    """导出能耗数据（CSV）"""
    from flask import make_response
    from io import StringIO
    building_id = request.args.get('building_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = EnergyRecord.query
    if bid_filter is not None:
        if len(bid_filter) == 0:
            from flask import make_response
            from io import StringIO
            buf = StringIO()
            buf.write('\ufeff楼栋,能耗类型,用量,单位,记录日期,备注\n')
            resp = make_response(buf.getvalue())
            resp.headers['Content-Type'] = 'text/csv; charset=utf-8'
            resp.headers['Content-Disposition'] = 'attachment; filename=energy_records.csv'
            return resp
        q = q.filter(EnergyRecord.building_id.in_(bid_filter))
    if building_id:
        q = q.filter_by(building_id=building_id)
    if start_date:
        try:
            q = q.filter(EnergyRecord.record_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    if end_date:
        try:
            q = q.filter(EnergyRecord.record_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    q = q.order_by(EnergyRecord.record_date.desc(), EnergyRecord.id.desc())
    rows = q.limit(5000).all()
    buf = StringIO()
    buf.write('\ufeff')  # BOM for Excel
    buf.write('楼栋,能耗类型,用量,单位,记录日期,备注\n')
    for r in rows:
        bname = r.building.name if r.building else ''
        ename = r.energy_type.name if r.energy_type else ''
        unit = r.energy_type.unit if r.energy_type else ''
        date_str = r.record_date.strftime('%Y-%m-%d') if r.record_date else ''
        remark = (r.remark or '').replace(',', '，').replace('\n', ' ')
        buf.write(f'{bname},{ename},{r.value},{unit},{date_str},{remark}\n')
    resp = make_response(buf.getvalue())
    resp.headers['Content-Type'] = 'text/csv; charset=utf-8'
    resp.headers['Content-Disposition'] = 'attachment; filename=energy_records.csv'
    return resp
