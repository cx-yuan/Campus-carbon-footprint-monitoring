"""报表中心服务层：统一报表数据查询与导出"""
from datetime import date, timedelta
from sqlalchemy import func
from app.extensions import db
from app.models import (
    EnergyRecord, CarbonRecord, Building, DictEnergyType,
    Alert, CampusArea, AreaBuilding, Department,
)


def _parse_date(s):
    if not s:
        return None
    try:
        from datetime import datetime
        return datetime.strptime(str(s), '%Y-%m-%d').date()
    except ValueError:
        return None


def _build_building_ids(bid_filter, department_id=None, area_id=None, building_ids=None):
    """
    根据筛选条件构建楼栋 ID 列表。
    bid_filter: 用户权限范围内的楼栋（None=全部）
    """
    q = Building.query
    if bid_filter is not None and len(bid_filter) == 0:
        return []
    if bid_filter is not None:
        q = q.filter(Building.id.in_(bid_filter))
    if department_id:
        q = q.filter(Building.department_id == department_id)
    if area_id:
        ab = db.session.query(AreaBuilding.building_id).filter(AreaBuilding.area_id == area_id).subquery()
        q = q.filter(Building.id.in_(db.session.query(ab.c.building_id)))
    if building_ids:
        ids = [int(x) for x in (building_ids if isinstance(building_ids, (list, tuple)) else [building_ids])]
        q = q.filter(Building.id.in_(ids))
    return [b.id for b in q.all()]


def get_energy_report(start_date, end_date, building_ids, energy_type_id=None):
    """
    能耗统计报表：按楼栋、能耗类型、日期汇总
    返回: { columns: [...], rows: [...] }
    """
    if not building_ids:
        return {'columns': [], 'rows': [], 'summary': {}}
    q = db.session.query(
        Building.name.label('building_name'),
        Building.code.label('building_code'),
        DictEnergyType.name.label('energy_type_name'),
        DictEnergyType.unit.label('unit'),
        EnergyRecord.record_date,
        func.sum(EnergyRecord.value).label('total_value'),
    ).join(Building, EnergyRecord.building_id == Building.id
    ).join(DictEnergyType, EnergyRecord.energy_type_id == DictEnergyType.id
    ).filter(
        EnergyRecord.building_id.in_(building_ids),
        EnergyRecord.record_date >= start_date,
        EnergyRecord.record_date <= end_date,
        EnergyRecord.audit_status == 1,
    )
    if energy_type_id:
        q = q.filter(EnergyRecord.energy_type_id == energy_type_id)
    rows_raw = q.group_by(
        EnergyRecord.building_id, EnergyRecord.energy_type_id, EnergyRecord.record_date
    ).order_by(EnergyRecord.record_date.desc(), Building.name).all()

    # 按楼栋+能耗类型聚合（合并多日）
    by_key = {}
    for r in rows_raw:
        k = (r.building_name, r.building_code, r.energy_type_name, r.unit)
        if k not in by_key:
            by_key[k] = {'building_name': r.building_name, 'building_code': r.building_code,
                         'energy_type_name': r.energy_type_name, 'unit': r.unit, 'total_value': 0}
        by_key[k]['total_value'] += float(r.total_value)
    rows = [{'building_name': v['building_name'], 'building_code': v['building_code'],
             'energy_type_name': v['energy_type_name'], 'unit': v['unit'],
             'total_value': round(v['total_value'], 2)} for v in by_key.values()]
    rows.sort(key=lambda x: (-x['total_value'], x['building_name']))

    total = sum(r['total_value'] for r in rows)
    return {
        'columns': [
            {'prop': 'building_name', 'label': '楼栋名称'},
            {'prop': 'building_code', 'label': '楼栋编码'},
            {'prop': 'energy_type_name', 'label': '能耗类型'},
            {'prop': 'total_value', 'label': '用量'},
            {'prop': 'unit', 'label': '单位'},
        ],
        'rows': rows,
        'summary': {'total_value': round(total, 2), 'row_count': len(rows)},
    }


def get_carbon_report(start_date, end_date, building_ids, energy_type_id=None):
    """
    碳排放统计报表：按楼栋汇总碳排放
    """
    if not building_ids:
        return {'columns': [], 'rows': [], 'summary': {}}
    q = db.session.query(
        Building.name.label('building_name'),
        Building.code.label('building_code'),
        func.sum(CarbonRecord.carbon_value).label('total_carbon'),
    ).join(Building, CarbonRecord.building_id == Building.id
    ).filter(
        CarbonRecord.building_id.in_(building_ids),
        CarbonRecord.record_date >= start_date,
        CarbonRecord.record_date <= end_date,
    )
    if energy_type_id:
        q = q.filter(CarbonRecord.energy_type_id == energy_type_id)
    rows_raw = q.group_by(Building.id, Building.name, Building.code
    ).order_by(func.sum(CarbonRecord.carbon_value).desc()).all()

    rows = [{'building_name': r.building_name, 'building_code': r.building_code,
             'total_carbon': round(float(r.total_carbon), 2)} for r in rows_raw]
    total = sum(r['total_carbon'] for r in rows)
    return {
        'columns': [
            {'prop': 'building_name', 'label': '楼栋名称'},
            {'prop': 'building_code', 'label': '楼栋编码'},
            {'prop': 'total_carbon', 'label': '碳排放(kgCO₂)'},
        ],
        'rows': rows,
        'summary': {'total_carbon': round(total, 2), 'row_count': len(rows)},
    }


def get_ranking_report(start_date, end_date, building_ids, energy_type_id=None, limit=100):
    """
    楼栋排名报表：按碳排放排序
    """
    if not building_ids:
        return {'columns': [], 'rows': [], 'summary': {}}
    q = db.session.query(
        Building.name.label('building_name'),
        Building.code.label('building_code'),
        func.sum(CarbonRecord.carbon_value).label('total_carbon'),
    ).join(Building, CarbonRecord.building_id == Building.id
    ).filter(
        CarbonRecord.building_id.in_(building_ids),
        CarbonRecord.record_date >= start_date,
        CarbonRecord.record_date <= end_date,
    )
    if energy_type_id:
        q = q.filter(CarbonRecord.energy_type_id == energy_type_id)
    rows_raw = q.group_by(Building.id, Building.name, Building.code
    ).order_by(func.sum(CarbonRecord.carbon_value).desc()).limit(limit).all()

    rows = []
    for i, r in enumerate(rows_raw, 1):
        rows.append({
            'rank': i,
            'building_name': r.building_name,
            'building_code': r.building_code,
            'total_carbon': round(float(r.total_carbon), 2),
        })
    return {
        'columns': [
            {'prop': 'rank', 'label': '排名'},
            {'prop': 'building_name', 'label': '楼栋名称'},
            {'prop': 'building_code', 'label': '楼栋编码'},
            {'prop': 'total_carbon', 'label': '碳排放(kgCO₂)'},
        ],
        'rows': rows,
        'summary': {'row_count': len(rows)},
    }


def get_anomaly_report(start_date, end_date, building_ids, limit=500):
    """
    异常预警报表
    """
    if not building_ids:
        return {'columns': [], 'rows': [], 'summary': {}}
    q = Alert.query.filter(
        Alert.building_id.in_(building_ids),
        Alert.alert_date >= start_date,
        Alert.alert_date <= end_date,
    ).order_by(Alert.alert_date.desc(), Alert.id.desc()).limit(limit)
    items = q.all()

    status_map = {0: '待处理', 1: '处理中', 2: '已处理', 3: '已忽略'}
    level_map = {1: '低', 2: '中', 3: '高', 4: '严重', 5: '紧急'}
    rows = []
    for a in items:
        rows.append({
            'title': a.title or '-',
            'alert_type_name': a.alert_type.name if a.alert_type else '-',
            'level': level_map.get(a.level or 2, '中'),
            'building_name': a.building.name if a.building else '-',
            'alert_date': a.alert_date.isoformat() if a.alert_date else '-',
            'message': a.message or '-',
            'status': status_map.get(a.status if a.status is not None else 0, '待处理'),
            'handle_remark': a.handle_remark or '-',
        })
    return {
        'columns': [
            {'prop': 'title', 'label': '标题'},
            {'prop': 'alert_type_name', 'label': '预警类型'},
            {'prop': 'level', 'label': '等级'},
            {'prop': 'building_name', 'label': '楼栋'},
            {'prop': 'alert_date', 'label': '时间'},
            {'prop': 'message', 'label': '描述'},
            {'prop': 'status', 'label': '状态'},
            {'prop': 'handle_remark', 'label': '处理意见'},
        ],
        'rows': rows,
        'summary': {'row_count': len(rows)},
    }


def get_potential_report(months, building_ids):
    """
    节能潜力分析报表
    """
    from app.services.energy_analyzer import get_energy_potential
    result = get_energy_potential(months=months)
    items = result.get('items', [])
    if building_ids:
        items = [x for x in items if x['building_id'] in building_ids]
    rows = [{
        'building_name': x['building_name'],
        'building_code': x.get('building_code', ''),
        'total_carbon': x['total_carbon'],
        'potential_save': x['potential_save'],
        'save_rate_percent': x.get('save_rate_percent', 15),
    } for x in items]
    return {
        'columns': [
            {'prop': 'building_name', 'label': '楼栋名称'},
            {'prop': 'building_code', 'label': '楼栋编码'},
            {'prop': 'total_carbon', 'label': '碳排放(kgCO₂)'},
            {'prop': 'potential_save', 'label': '节能潜力(kgCO₂)'},
            {'prop': 'save_rate_percent', 'label': '预估节能率(%)'},
        ],
        'rows': rows,
        'summary': {'row_count': len(rows), 'period': result.get('period', {})},
    }


def get_report(report_type, params, bid_filter):
    """
    统一报表查询入口
    params: start_date, end_date, department_id, area_id, building_ids, energy_type_id, months
    """
    department_id = params.get('department_id')
    area_id = params.get('area_id')
    building_ids_param = params.get('building_ids') or params.get('building_id')
    building_ids = _build_building_ids(bid_filter, department_id, area_id, building_ids_param)

    start_date = _parse_date(params.get('start_date'))
    end_date = _parse_date(params.get('end_date'))
    today = date.today()
    if not start_date:
        start_date = today.replace(day=1)
    if not end_date:
        end_date = today

    if report_type == 'energy':
        return get_energy_report(start_date, end_date, building_ids, params.get('energy_type_id'))
    if report_type == 'carbon':
        return get_carbon_report(start_date, end_date, building_ids, params.get('energy_type_id'))
    if report_type == 'ranking':
        return get_ranking_report(start_date, end_date, building_ids, params.get('energy_type_id'), limit=params.get('limit', 100))
    if report_type == 'anomaly':
        return get_anomaly_report(start_date, end_date, building_ids, limit=params.get('limit', 500))
    if report_type == 'potential':
        months = params.get('months', 12)
        return get_potential_report(months, building_ids)
    return {'columns': [], 'rows': [], 'summary': {}, 'error': f'未知报表类型: {report_type}'}
