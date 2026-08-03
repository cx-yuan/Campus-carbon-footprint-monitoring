"""碳足迹 API"""
from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from app.extensions import db
from app.models import CarbonRecord, EnergyRecord, Building, DictEnergyType
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

carbon_bp = Blueprint('carbon', __name__)


@carbon_bp.route('/overview', methods=['GET'])
@login_required
def overview():
    """碳足迹总览：今日、本月、本年"""
    today = date.today()
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None:
        today_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date == today, CarbonRecord.building_id.in_(bid_filter)
        ).scalar() or 0
        month_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date >= month_start, CarbonRecord.record_date <= today,
            CarbonRecord.building_id.in_(bid_filter)
        ).scalar() or 0
        year_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date >= year_start, CarbonRecord.record_date <= today,
            CarbonRecord.building_id.in_(bid_filter)
        ).scalar() or 0
        building_count = Building.query.filter(Building.id.in_(bid_filter)).count()
    else:
        today_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date == today
        ).scalar() or 0
        month_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date >= month_start,
            CarbonRecord.record_date <= today,
        ).scalar() or 0
        year_sum = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
            CarbonRecord.record_date >= year_start,
            CarbonRecord.record_date <= today,
        ).scalar() or 0
        building_count = Building.query.count()
    return jsonify({
        'code': 0,
        'data': {
            'today': round(float(today_sum), 2),
            'month': round(float(month_sum), 2),
            'year': round(float(year_sum), 2),
            'building_count': building_count,
        },
    })


@carbon_bp.route('/by-source', methods=['GET'])
@login_required
def by_source():
    """按能耗类型分布（饼图），支持 start_date、end_date 联动"""
    period = request.args.get('period', 'month')
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')
    today = date.today()
    if period == 'today':
        start = today
        end_date = today
    elif period == 'year':
        start = today.replace(month=1, day=1)
        end_date = today
    else:
        start = today.replace(day=1)
        end_date = today
    if start_str:
        try:
            start = datetime.strptime(start_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    if end_str:
        try:
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = db.session.query(
        CarbonRecord.energy_type_id,
        DictEnergyType.name,
        func.sum(CarbonRecord.carbon_value).label('total'),
    ).join(DictEnergyType, CarbonRecord.energy_type_id == DictEnergyType.id).filter(
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= end_date,
    )
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': []})
        q = q.filter(CarbonRecord.building_id.in_(bid_filter))
    rows = q.group_by(CarbonRecord.energy_type_id, DictEnergyType.name).all()
    data = [{'name': r.name, 'value': round(float(r.total), 2), 'energy_type_id': r.energy_type_id} for r in rows]
    return jsonify({'code': 0, 'data': data})


@carbon_bp.route('/trend', methods=['GET'])
@login_required
def trend():
    """月度趋势（折线图），支持 energy_type_id、start_date、end_date 联动筛选"""
    months = request.args.get('months', 12, type=int)
    energy_type_id = request.args.get('energy_type_id', type=int)
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')
    end = date.today()
    start = end.replace(year=end.year - 1) if months >= 12 else end - timedelta(days=months * 31)
    if start_str:
        try:
            start = datetime.strptime(start_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    if end_str:
        try:
            end = datetime.strptime(end_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = CarbonRecord.query.filter(
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= end,
    )
    if energy_type_id:
        q = q.filter(CarbonRecord.energy_type_id == energy_type_id)
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': {'months': [], 'values': []}})
        q = q.filter(CarbonRecord.building_id.in_(bid_filter))
    rows = q.all()
    by_month = {}
    for r in rows:
        k = r.record_date.strftime('%Y-%m')
        by_month[k] = by_month.get(k, 0) + float(r.carbon_value)
    keys = sorted(by_month.keys())
    return jsonify({
        'code': 0,
        'data': {
            'months': keys,
            'values': [round(by_month[k], 2) for k in keys],
        },
    })


@carbon_bp.route('/by-building', methods=['GET'])
@login_required
def by_building():
    """按楼栋统计碳足迹"""
    period = request.args.get('period', 'month')
    today = date.today()
    if period == 'today':
        start = today
    elif period == 'year':
        start = today.replace(month=1, day=1)
    else:
        start = today.replace(day=1)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = db.session.query(
        Building.id.label('building_id'),
        Building.name,
        Building.code,
        func.sum(CarbonRecord.carbon_value).label('total'),
    ).join(CarbonRecord, Building.id == CarbonRecord.building_id).filter(
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= today,
    )
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': []})
        q = q.filter(CarbonRecord.building_id.in_(bid_filter))
    rows = q.group_by(Building.id, Building.name, Building.code).order_by(
        func.sum(CarbonRecord.carbon_value).desc()
    ).all()
    data = [{'building_id': r.building_id, 'name': r.name, 'code': r.code, 'value': round(float(r.total), 2)} for r in rows]
    return jsonify({'code': 0, 'data': data})


@carbon_bp.route('/calculate', methods=['POST'])
@login_required
@require_write
def calculate():
    """触发碳足迹重算（根据能耗记录重新计算）"""
    from app.models import EnergyRecord
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    from app.services.carbon_calculator import recalc_batch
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
    return jsonify({'code': 0, 'msg': f'已重算 {len(records)} 条能耗对应的碳排放'})


@carbon_bp.route('/ranking', methods=['GET'])
@login_required
def ranking():
    """楼栋碳足迹排名，支持 energy_type_id、start_date、end_date 联动筛选，返回 building_id 供下钻"""
    period = request.args.get('period', 'month')
    limit = request.args.get('limit', 10, type=int)
    energy_type_id = request.args.get('energy_type_id', type=int)
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')
    today = date.today()
    if period == 'today':
        start = today
    elif period == 'year':
        start = today.replace(month=1, day=1)
    else:
        start = today.replace(day=1)
    end_date = today
    if start_str:
        try:
            start = datetime.strptime(start_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    if end_str:
        try:
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = db.session.query(
        Building.id.label('building_id'),
        Building.name,
        Building.code,
        func.sum(CarbonRecord.carbon_value).label('total'),
    ).join(CarbonRecord, Building.id == CarbonRecord.building_id).filter(
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= end_date,
    )
    if energy_type_id:
        q = q.filter(CarbonRecord.energy_type_id == energy_type_id)
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': []})
        q = q.filter(CarbonRecord.building_id.in_(bid_filter))
    rows = q.group_by(Building.id, Building.name, Building.code).order_by(
        func.sum(CarbonRecord.carbon_value).desc()
    ).limit(limit).all()
    data = [{'building_id': r.building_id, 'name': r.name, 'code': r.code, 'value': round(float(r.total), 2)} for r in rows]
    return jsonify({'code': 0, 'data': data})
