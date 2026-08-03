"""能耗分析与节能潜力服务"""
from datetime import date, timedelta
from decimal import Decimal
from app.extensions import db
from app.models import EnergyRecord, CarbonRecord, Building, DictEnergyType
from sqlalchemy import func


def get_energy_potential(months=12):
    """
    节能潜力分析：按楼栋统计近期能耗与碳排放，识别高耗能楼栋及潜在节能空间
    返回：楼栋能耗排名、碳排排名、可节约潜力估算
    """
    today = date.today()
    start = today.replace(month=1, day=1) if today.month <= months else today.replace(month=today.month - months, day=1)

    # 按楼栋汇总能耗（仅已审核通过）
    energy_by_building = db.session.query(
        EnergyRecord.building_id,
        EnergyRecord.energy_type_id,
        func.sum(EnergyRecord.value).label('total_value'),
    ).filter(
        EnergyRecord.record_date >= start,
        EnergyRecord.record_date <= today,
        EnergyRecord.audit_status == 1,
    ).group_by(EnergyRecord.building_id, EnergyRecord.energy_type_id).all()

    # 按楼栋汇总碳排放
    carbon_by_building = db.session.query(
        CarbonRecord.building_id,
        func.sum(CarbonRecord.carbon_value).label('total_carbon'),
    ).filter(
        CarbonRecord.record_date >= start,
        CarbonRecord.record_date <= today,
    ).group_by(CarbonRecord.building_id).all()

    carbon_map = {r.building_id: float(r.total_carbon) for r in carbon_by_building}

    # 按能耗类型分组
    energy_types = {et.id: {'id': et.id, 'code': et.code, 'name': et.name, 'unit': et.unit} for et in DictEnergyType.query.all()}
    building_energy = {}
    for r in energy_by_building:
        bid = r.building_id
        if bid not in building_energy:
            building_energy[bid] = {'building_id': bid, 'energy_by_type': {}, 'total_carbon': carbon_map.get(bid, 0)}
        building_energy[bid]['energy_by_type'][r.energy_type_id] = float(r.total_value)

    # 获取楼栋信息并计算节能潜力（假设平均节能率 15%）
    SAVE_RATE = 0.15
    items = []
    for b in Building.query.all():
        data = building_energy.get(b.id, {'total_carbon': 0, 'energy_by_type': {}})
        total_carbon = data['total_carbon']
        potential_save = total_carbon * SAVE_RATE
        items.append({
            'building_id': b.id,
            'building_name': b.name,
            'building_code': b.code,
            'total_carbon': round(total_carbon, 2),
            'potential_save': round(potential_save, 2),
            'save_rate_percent': 15,
        })
    items.sort(key=lambda x: x['total_carbon'], reverse=True)

    return {
        'period': {'start': start.isoformat(), 'end': today.isoformat(), 'months': months},
        'energy_types': list(energy_types.values()),
        'items': items[:50],
    }


def run_simulation(template_id, building_id, save_rate=None, area_sqm=None, investment=None, **params):
    """
    减排方案模拟：根据模板和参数预测碳减排量、投资回收期
    返回：预测碳减排量(kgCO2)、年节约能耗、投资回收期(年)
    """
    from app.models import ReductionTemplate
    tpl = ReductionTemplate.query.get_or_404(template_id)
    rate = float(save_rate) if save_rate is not None else (float(tpl.default_save_rate or 0) / 100)

    # 获取该楼栋在模板能耗类型下的近期用量
    today = date.today()
    start = today - timedelta(days=365)
    q = db.session.query(func.sum(EnergyRecord.value)).filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.energy_type_id == tpl.energy_type_id,
        EnergyRecord.record_date >= start,
        EnergyRecord.record_date <= today,
    )
    total_energy = q.scalar() or 0
    total_energy = float(total_energy)

    # 若有面积参数，可按面积比例折算（简化：按建筑面积占比）
    if area_sqm is not None and area_sqm > 0:
        b = Building.query.get(building_id)
        if b and b.area_sqm and float(b.area_sqm) > 0:
            ratio = min(1.0, float(area_sqm) / float(b.area_sqm))
            total_energy = total_energy * ratio

    saved_energy = total_energy * rate
    # 获取碳排放因子计算减排量
    from app.services.carbon_calculator import get_factor
    factor = get_factor(tpl.energy_type_id, today)
    carbon_reduction = saved_energy * factor

    # 投资回收期（简化：假设电价 0.6 元/kWh，仅电力类型）
    payback_years = None
    if investment and float(investment) > 0 and tpl.energy_type and tpl.energy_type.code == 'electricity':
        # 年节约电费 ≈ saved_energy * 0.6
        annual_saving = saved_energy * 0.6
        if annual_saving > 0:
            payback_years = round(float(investment) / annual_saving, 1)

    unit = tpl.energy_type.unit if tpl.energy_type else 'kWh'
    return {
        'template_id': template_id,
        'template_name': tpl.name,
        'building_id': building_id,
        'save_rate': round(rate * 100, 1),
        'annual_energy_saved': round(saved_energy, 2),
        'energy_unit': unit,
        'annual_carbon_reduction': round(carbon_reduction, 2),
        'investment': float(investment) if investment else None,
        'payback_years': payback_years,
    }
