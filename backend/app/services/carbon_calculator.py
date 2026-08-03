"""碳排放自动计算服务"""
from datetime import date
from app.extensions import db
from app.models import EnergyRecord, CarbonRecord, CarbonFactor


def get_factor(energy_type_id, record_date):
    """获取指定日期生效的碳排放因子（考虑 effective_date 与 expire_date）"""
    from sqlalchemy import or_
    q = CarbonFactor.query.filter(
        CarbonFactor.energy_type_id == energy_type_id,
        CarbonFactor.effective_date <= record_date,
        CarbonFactor.is_active == 1,
    )
    q = q.filter(or_(CarbonFactor.expire_date.is_(None), CarbonFactor.expire_date >= record_date))
    cf = q.order_by(CarbonFactor.effective_date.desc()).first()
    return float(cf.factor) if cf else 0


def calculate_and_save(energy_record):
    """根据能耗记录计算并保存碳排放"""
    factor = get_factor(energy_record.energy_type_id, energy_record.record_date)
    carbon_value = float(energy_record.value) * factor
    cr = CarbonRecord(
        building_id=energy_record.building_id,
        energy_type_id=energy_record.energy_type_id,
        energy_value=energy_record.value,
        carbon_value=carbon_value,
        record_date=energy_record.record_date,
    )
    db.session.add(cr)


def recalc_for_energy_record(energy_record):
    """为单条能耗记录计算碳排放（新增时调用）"""
    calculate_and_save(energy_record)


def recalc_batch(energy_records):
    """批量计算并保存碳排放"""
    for er in energy_records:
        calculate_and_save(er)


def recalc_for_building_type_date(building_id, energy_type_id, record_date):
    """根据 building_id、energy_type_id、record_date 重新计算碳排放（更新/删除能耗后调用）"""
    CarbonRecord.query.filter(
        CarbonRecord.building_id == building_id,
        CarbonRecord.energy_type_id == energy_type_id,
        CarbonRecord.record_date == record_date,
    ).delete()
    records = EnergyRecord.query.filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.energy_type_id == energy_type_id,
        EnergyRecord.record_date == record_date,
        EnergyRecord.audit_status == 1,
    ).all()
    for er in records:
        calculate_and_save(er)


def recalc_by_date_range(start_date, end_date, building_ids=None):
    """
    按时间范围重算碳排放。仅统计已审核通过的能耗记录。
    building_ids: None=全部楼栋，[id,...]=指定楼栋
    返回重算的记录数
    """
    q = EnergyRecord.query.filter(
        EnergyRecord.record_date >= start_date,
        EnergyRecord.record_date <= end_date,
        EnergyRecord.audit_status == 1,
    )
    if building_ids is not None:
        if len(building_ids) == 0:
            return 0
        q = q.filter(EnergyRecord.building_id.in_(building_ids))
    records = q.all()
    cr_q = CarbonRecord.query.filter(
        CarbonRecord.record_date >= start_date,
        CarbonRecord.record_date <= end_date,
    )
    if building_ids is not None:
        cr_q = cr_q.filter(CarbonRecord.building_id.in_(building_ids))
    cr_q.delete(synchronize_session=False)
    recalc_batch(records)
    return len(records)


def recalc_by_building(building_id):
    """按楼栋重算该楼栋全部碳排放，返回重算记录数。仅统计已审核通过的能耗记录。"""
    CarbonRecord.query.filter(CarbonRecord.building_id == building_id).delete(synchronize_session=False)
    records = EnergyRecord.query.filter(
        EnergyRecord.building_id == building_id,
        EnergyRecord.audit_status == 1,
    ).all()
    recalc_batch(records)
    return len(records)
