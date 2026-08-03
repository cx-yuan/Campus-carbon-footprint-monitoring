"""碳排放因子管理服务层"""
from datetime import date, datetime
from app.extensions import db
from app.models import CarbonFactor, EnergyRecord, CarbonRecord


class CarbonFactorConflictError(Exception):
    """同一能源类型同一时间段只能有一个启用因子"""
    pass


def _check_time_conflict(energy_type_id, effective_date, expire_date, exclude_id=None):
    """
    校验同一能源类型、同一时间段是否已有启用的因子。
    若存在冲突则抛出 CarbonFactorConflictError。
    """
    q = CarbonFactor.query.filter(
        CarbonFactor.energy_type_id == energy_type_id,
        CarbonFactor.is_active == 1,
    )
    if exclude_id:
        q = q.filter(CarbonFactor.id != exclude_id)
    factors = q.all()
    for f in factors:
        f_start = f.effective_date
        f_end = f.expire_date or date(9999, 12, 31)
        new_start = effective_date
        new_end = expire_date or date(9999, 12, 31)
        # 时间段重叠：(f_start <= new_end) and (new_start <= f_end)
        if f_start <= new_end and new_start <= f_end:
            raise CarbonFactorConflictError(
                f'该能源类型在 {f_start} 至 {f_end or "长期"} 已有启用因子，请调整生效/失效日期或先停用冲突因子'
            )


def list_factors(energy_type_id=None, status=None, page=1, per_page=20):
    """分页查询因子列表"""
    q = CarbonFactor.query
    if energy_type_id is not None:
        q = q.filter(CarbonFactor.energy_type_id == energy_type_id)
    if status is not None:
        q = q.filter(CarbonFactor.is_active == status)
    q = q.order_by(CarbonFactor.energy_type_id, CarbonFactor.effective_date.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id,
            'name': x.name,
            'energy_type_id': x.energy_type_id,
            'energy_type_name': x.energy_type.name if x.energy_type else None,
            'energy_type_code': x.energy_type.code if x.energy_type else None,
            'factor_value': float(x.factor),
            'unit': x.unit,
            'effective_date': x.effective_date.isoformat() if x.effective_date else None,
            'expire_date': x.expire_date.isoformat() if x.expire_date else None,
            'status': x.is_active,
            'version': x.version,
            'remark': x.remark,
            'created_at': x.created_at.isoformat() if x.created_at else None,
            'updated_at': x.updated_at.isoformat() if x.updated_at else None,
        })
    return {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}


def _parse_date(v):
    if v is None:
        return None
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        return datetime.strptime(v[:10], '%Y-%m-%d').date()
    return v


def create_factor(data):
    """新增因子，校验时间冲突"""
    effective_date = _parse_date(data['effective_date'])
    expire_date = _parse_date(data.get('expire_date'))
    _check_time_conflict(
        data['energy_type_id'],
        effective_date,
        expire_date,
    )
    cf = CarbonFactor(
        name=data.get('name'),
        energy_type_id=data['energy_type_id'],
        factor=data['factor_value'],
        unit=data['unit'],
        source=data.get('source'),
        effective_date=effective_date,
        expire_date=expire_date,
        is_active=data.get('status', 1),
        version=data.get('version', 1),
        remark=data.get('remark'),
    )
    db.session.add(cf)
    db.session.commit()
    return cf


def update_factor(factor_id, data):
    """更新因子，若启用则校验时间冲突"""
    cf = CarbonFactor.query.get_or_404(factor_id)
    effective_date = _parse_date(data.get('effective_date')) or cf.effective_date
    expire_date = _parse_date(data.get('expire_date')) if 'expire_date' in data else cf.expire_date
    if data.get('status', cf.is_active) == 1:
        _check_time_conflict(cf.energy_type_id, effective_date, expire_date, exclude_id=factor_id)
    if 'name' in data:
        cf.name = data['name']
    if 'energy_type_id' in data:
        cf.energy_type_id = data['energy_type_id']
    if 'factor_value' in data:
        cf.factor = data['factor_value']
    if 'unit' in data:
        cf.unit = data['unit']
    if 'source' in data:
        cf.source = data['source']
    if 'effective_date' in data:
        cf.effective_date = _parse_date(data['effective_date'])
    if 'expire_date' in data:
        cf.expire_date = _parse_date(data['expire_date'])
    if 'status' in data:
        cf.is_active = data['status']
    if 'version' in data:
        cf.version = data['version']
    if 'remark' in data:
        cf.remark = data['remark']
    db.session.commit()
    return cf


def toggle_status(factor_id):
    """启用/停用因子，切换时校验时间冲突"""
    cf = CarbonFactor.query.get_or_404(factor_id)
    new_status = 0 if cf.is_active == 1 else 1
    if new_status == 1:
        _check_time_conflict(
            cf.energy_type_id,
            cf.effective_date,
            cf.expire_date,
            exclude_id=factor_id,
        )
    cf.is_active = new_status
    db.session.commit()
    return cf


def delete_factor(factor_id):
    """删除因子"""
    cf = CarbonFactor.query.get_or_404(factor_id)
    db.session.delete(cf)
    db.session.commit()
