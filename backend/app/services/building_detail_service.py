"""楼栋详情服务层"""
from datetime import date, timedelta
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Building, EnergyRecord, CarbonRecord, Alert,
    DictEnergyType, CampusArea, AreaBuilding,
)


def _check_access(building_id, bid_filter):
    """校验楼栋访问权限"""
    if bid_filter is not None and building_id not in bid_filter:
        return False
    return True


def get_building_detail(building_id, bid_filter):
    """楼栋详情：基础信息 + 今日/本月/本年能耗与碳排汇总"""
    b = Building.query.get(building_id)
    if not b or not _check_access(building_id, bid_filter):
        return None
    today = date.today()
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    # 能耗汇总（仅已审核）
    energy_today = db.session.query(func.sum(EnergyRecord.value)).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.record_date == today,
        EnergyRecord.audit_status == 1,
    ).scalar() or 0
    energy_month = db.session.query(func.sum(EnergyRecord.value)).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.record_date >= month_start,
        EnergyRecord.record_date <= today,
        EnergyRecord.audit_status == 1,
    ).scalar() or 0
    energy_year = db.session.query(func.sum(EnergyRecord.value)).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.record_date >= year_start,
        EnergyRecord.record_date <= today,
        EnergyRecord.audit_status == 1,
    ).scalar() or 0

    # 碳排汇总
    carbon_today = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.record_date == today,
    ).scalar() or 0
    carbon_month = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.record_date >= month_start,
        CarbonRecord.record_date <= today,
    ).scalar() or 0
    carbon_year = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.record_date >= year_start,
        CarbonRecord.record_date <= today,
    ).scalar() or 0

    # 所属区域
    areas = [{'id': a.id, 'name': a.name, 'code': a.code} for a in b.areas]

    return {
        'id': b.id, 'name': b.name, 'code': b.code,
        'department_id': b.department_id,
        'department_name': b.department.name if b.department else None,
        'areas': areas,
        'floor_count': b.floor_count,
        'area_sqm': float(b.area_sqm) if b.area_sqm else None,
        'cover_image': b.cover_image,
        'floor_plan': b.floor_plan,
        'summary': {
            'energy_today': round(float(energy_today), 2),
            'energy_month': round(float(energy_month), 2),
            'energy_year': round(float(energy_year), 2),
            'carbon_today': round(float(carbon_today), 2),
            'carbon_month': round(float(carbon_month), 2),
            'carbon_year': round(float(carbon_year), 2),
        },
    }


def get_building_trend(building_id, bid_filter, months=12):
    """楼栋能耗与碳排趋势（按月）"""
    if not _check_access(building_id, bid_filter):
        return None
    end = date.today()
    start = end.replace(year=end.year - 1) if months >= 12 else end - timedelta(days=months * 31)

    # 生成月份标签
    labels = []
    d = start.replace(day=1)
    while d <= end:
        labels.append(d.strftime('%Y-%m'))
        if d.month == 12:
            d = d.replace(year=d.year + 1, month=1)
        else:
            d = d.replace(month=d.month + 1)

    # 能耗趋势
    energy_rows = db.session.query(
        EnergyRecord.record_date,
        func.sum(EnergyRecord.value).label('total'),
    ).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.record_date >= start,
        EnergyRecord.record_date <= end,
        EnergyRecord.audit_status == 1,
    ).group_by(EnergyRecord.record_date).all()
    by_month_energy = {}
    for r in energy_rows:
        k = r.record_date.strftime('%Y-%m')
        by_month_energy[k] = by_month_energy.get(k, 0) + float(r.total)
    energy_values = [round(by_month_energy.get(k, 0), 2) for k in labels]

    # 碳排趋势
    carbon_rows = CarbonRecord.query.filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= end,
    ).all()
    by_month_carbon = {}
    for r in carbon_rows:
        k = r.record_date.strftime('%Y-%m')
        by_month_carbon[k] = by_month_carbon.get(k, 0) + float(r.carbon_value)
    carbon_values = [round(by_month_carbon.get(k, 0), 2) for k in labels]

    return {
        'energy': {'labels': labels, 'values': energy_values},
        'carbon': {'labels': labels, 'values': carbon_values},
    }


def get_building_breakdown(building_id, bid_filter, period='month'):
    """分项能耗/碳排占比（按能耗类型）"""
    if not _check_access(building_id, bid_filter):
        return None
    today = date.today()
    if period == 'today':
        start = end = today
    elif period == 'year':
        start = today.replace(month=1, day=1)
        end = today
    else:
        start = today.replace(day=1)
        end = today

    # 能耗分项
    energy_rows = db.session.query(
        DictEnergyType.name,
        func.sum(EnergyRecord.value).label('total'),
    ).join(DictEnergyType, EnergyRecord.energy_type_id == DictEnergyType.id
    ).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.record_date >= start,
        EnergyRecord.record_date <= end,
        EnergyRecord.audit_status == 1,
    ).group_by(EnergyRecord.energy_type_id, DictEnergyType.name).all()
    energy_data = [{'name': r.name, 'value': round(float(r.total), 2)} for r in energy_rows]

    # 碳排分项
    carbon_rows = db.session.query(
        DictEnergyType.name,
        func.sum(CarbonRecord.carbon_value).label('total'),
    ).join(DictEnergyType, CarbonRecord.energy_type_id == DictEnergyType.id
    ).filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= end,
    ).group_by(CarbonRecord.energy_type_id, DictEnergyType.name).all()
    carbon_data = [{'name': r.name, 'value': round(float(r.total), 2)} for r in carbon_rows]

    return {'energy': energy_data, 'carbon': carbon_data}


def get_building_ranking_history(building_id, bid_filter, months=12):
    """历史排名变化（按月）"""
    if not _check_access(building_id, bid_filter):
        return None
    end = date.today()
    start = end.replace(year=end.year - 1) if months >= 12 else end - timedelta(days=months * 31)

    # 每月楼栋碳排排名
    from datetime import datetime
    labels = []
    ranks = []
    values = []
    d = start.replace(day=1)
    while d <= end:
        month_end = d.replace(day=28) + timedelta(days=4)
        month_end = month_end.replace(day=1) - timedelta(days=1)
        if month_end > end:
            month_end = end
        q = db.session.query(
            Building.id,
            func.sum(CarbonRecord.carbon_value).label('total'),
        ).join(CarbonRecord, Building.id == CarbonRecord.building_id
        ).filter(
            CarbonRecord.record_date >= d,
            CarbonRecord.record_date <= month_end,
        )
        if bid_filter is not None:
            q = q.filter(Building.id.in_(bid_filter))
        rows = q.group_by(Building.id).order_by(
            func.sum(CarbonRecord.carbon_value).desc()
        ).all()
        building_totals = [(r.id, float(r.total)) for r in rows]
        rank = 0
        val = 0
        for i, (bid, total) in enumerate(building_totals, 1):
            if bid == building_id:
                rank = i
                val = total
                break
        labels.append(d.strftime('%Y-%m'))
        ranks.append(rank if rank > 0 else None)
        values.append(round(val, 2) if rank > 0 else 0)
        if d.month == 12:
            d = d.replace(year=d.year + 1, month=1)
        else:
            d = d.replace(month=d.month + 1)
    return {'labels': labels, 'ranks': ranks, 'values': values}


def get_building_alerts(building_id, bid_filter, limit=20):
    """楼栋预警记录"""
    if not _check_access(building_id, bid_filter):
        return None
    items = Alert.query.filter_by(building_id=building_id
    ).order_by(Alert.alert_date.desc(), Alert.id.desc()).limit(limit).all()
    status_map = {0: '待处理', 1: '处理中', 2: '已处理', 3: '已忽略'}
    level_map = {1: '低', 2: '中', 3: '高', 4: '严重', 5: '紧急'}
    return [{
        'id': a.id, 'title': a.title, 'alert_type_name': a.alert_type.name if a.alert_type else '-',
        'level': level_map.get(a.level or 2, '中'), 'message': a.message,
        'alert_date': a.alert_date.isoformat() if a.alert_date else None,
        'status': status_map.get(a.status if a.status is not None else 0, '待处理'),
    } for a in items]


def get_building_records(building_id, bid_filter, limit=50, start_date=None, end_date=None):
    """近期能耗明细"""
    if not _check_access(building_id, bid_filter):
        return None
    q = EnergyRecord.query.filter_by(building_id=building_id, audit_status=1)
    if start_date:
        q = q.filter(EnergyRecord.record_date >= start_date)
    if end_date:
        q = q.filter(EnergyRecord.record_date <= end_date)
    rows = q.order_by(EnergyRecord.record_date.desc(), EnergyRecord.id.desc()).limit(limit).all()
    return [{
        'id': r.id, 'energy_type_name': r.energy_type.name if r.energy_type else '-',
        'value': float(r.value), 'unit': r.energy_type.unit if r.energy_type else '',
        'record_date': r.record_date.isoformat() if r.record_date else None,
    } for r in rows]


def get_building_potential(building_id, bid_filter):
    """楼栋节能潜力建议"""
    if not _check_access(building_id, bid_filter):
        return None
    from app.services.energy_analyzer import get_energy_potential
    result = get_energy_potential(months=12)
    items = result.get('items', [])
    for x in items:
        if x['building_id'] == building_id:
            return {
                'total_carbon': x['total_carbon'],
                'potential_save': x['potential_save'],
                'save_rate_percent': x.get('save_rate_percent', 15),
                'suggestion': f'基于近12个月数据，预估节能率{x.get("save_rate_percent", 15)}%可节约碳排放约{x["potential_save"]} kgCO₂',
            }
    return {'total_carbon': 0, 'potential_save': 0, 'save_rate_percent': 15, 'suggestion': '暂无足够数据评估'}
