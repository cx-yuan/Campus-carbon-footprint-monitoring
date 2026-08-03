"""数据查询 API - 高级多条件组合查询"""
from datetime import datetime, date
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from app.extensions import db
from app.models import EnergyRecord, CarbonRecord, Building, DictEnergyType
from app.utils.decorators import login_required, get_current_user, get_dept_building_ids

query_bp = Blueprint('query', __name__)


@query_bp.route('/advanced', methods=['POST'])
@login_required
def advanced_query():
    """高级查询：多条件组合，返回能耗与碳足迹"""
    data = request.get_json() or {}
    building_ids = data.get('building_ids') or data.get('building_id')
    if isinstance(building_ids, int):
        building_ids = [building_ids]
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if building_ids and bid_filter is not None:
        building_ids = [x for x in building_ids if x in bid_filter]
    elif bid_filter is not None and len(bid_filter) == 0:
        building_ids = []
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    energy_type_id = data.get('energy_type_id')
    data_type = data.get('data_type', 'both')  # energy, carbon, both

    try:
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'code': 400, 'msg': '日期格式错误'}), 400

    result = {'energy': [], 'carbon': []}

    if data_type in ('energy', 'both'):
        q = EnergyRecord.query.filter(EnergyRecord.audit_status == 1)
        if bid_filter is not None:
            if len(bid_filter) == 0:
                q = q.filter(EnergyRecord.id < 0)
            else:
                q = q.filter(EnergyRecord.building_id.in_(bid_filter))
        if building_ids:
            q = q.filter(EnergyRecord.building_id.in_(building_ids))
        if start_date:
            q = q.filter(EnergyRecord.record_date >= start_date)
        if end_date:
            q = q.filter(EnergyRecord.record_date <= end_date)
        if energy_type_id:
            q = q.filter(EnergyRecord.energy_type_id == energy_type_id)
        rows = q.order_by(EnergyRecord.record_date.desc()).limit(500).all()
        result['energy'] = [{
            'id': r.id, 'building_name': r.building.name if r.building else None,
            'energy_type_name': r.energy_type.name if r.energy_type else None,
            'value': float(r.value), 'unit': r.energy_type.unit if r.energy_type else None,
            'record_date': r.record_date.isoformat() if r.record_date else None,
        } for r in rows]

    if data_type in ('carbon', 'both'):
        q = CarbonRecord.query
        if bid_filter is not None:
            if len(bid_filter) > 0:
                q = q.filter(CarbonRecord.building_id.in_(bid_filter))
            else:
                q = q.filter(CarbonRecord.id < 0)  # empty
        if building_ids:
            q = q.filter(CarbonRecord.building_id.in_(building_ids))
        if start_date:
            q = q.filter(CarbonRecord.record_date >= start_date)
        if end_date:
            q = q.filter(CarbonRecord.record_date <= end_date)
        if energy_type_id:
            q = q.filter(CarbonRecord.energy_type_id == energy_type_id)
        rows = q.order_by(CarbonRecord.record_date.desc()).limit(500).all()
        result['carbon'] = [{
            'id': r.id, 'building_name': r.building.name if r.building else None,
            'energy_type_name': r.energy_type.name if r.energy_type else None,
            'carbon_value': float(r.carbon_value), 'record_date': r.record_date.isoformat() if r.record_date else None,
        } for r in rows]

    return jsonify({'code': 0, 'data': result})
