"""能耗异常检测：基于预警规则执行检测"""
import json
import statistics
from datetime import date, timedelta
from decimal import Decimal
from app.extensions import db
from app.models import EnergyRecord, Alert, DictAlertType, DictEnergyType, WarningRule, Building


def _get_alert_type(rule_type):
    """根据规则类型获取预警类型"""
    code_map = {'threshold': 'overload', 'yoy': 'anomaly', 'mom': 'anomaly', 'night': 'anomaly', 'holiday': 'anomaly'}
    code = code_map.get(rule_type, 'anomaly')
    return DictAlertType.query.filter_by(code=code).first() or DictAlertType.query.first()


def _parse_extra_params(extra):
    if extra is None:
        return {}
    if isinstance(extra, dict):
        return extra
    if isinstance(extra, str):
        try:
            return json.loads(extra) if extra else {}
        except Exception:
            return {}
    return {}


def _get_target_buildings(rule, building_ids):
    """获取规则适用的楼栋ID列表"""
    if building_ids is not None and len(building_ids) == 0:
        return []
    if rule.scope_type == 'all':
        q = Building.query
        if building_ids:
            q = q.filter(Building.id.in_(building_ids))
        return [b.id for b in q.all()]
    if rule.scope_type == 'department' and rule.department_id:
        q = Building.query.filter_by(department_id=rule.department_id)
        if building_ids:
            q = q.filter(Building.id.in_(building_ids))
        return [b.id for b in q.all()]
    if rule.scope_type in ('building', 'specific') and rule.building_id:
        if building_ids and rule.building_id not in building_ids:
            return []
        return [rule.building_id]
    return []


def _check_threshold(actual, threshold, compare_op):
    """检查阈值比较"""
    if actual is None or threshold is None:
        return False
    a, t = float(actual), float(threshold)
    if compare_op == 'gt':
        return a > t
    if compare_op == 'gte':
        return a >= t
    if compare_op == 'lt':
        return a < t
    if compare_op == 'lte':
        return a <= t
    return False


def _exists_alert(building_id, alert_date, rule_id, alert_type_id):
    """检查是否已存在相同预警（去重）"""
    q = Alert.query.filter_by(building_id=building_id, alert_date=alert_date, alert_type_id=alert_type_id)
    if rule_id:
        q = q.filter_by(rule_id=rule_id)
    else:
        q = q.filter(Alert.rule_id.is_(None))
    return q.first() is not None


def _create_alert(rule, building_id, alert_date, title, message, threshold, actual_value, alert_type_id):
    """创建预警记录"""
    if _exists_alert(building_id, alert_date, rule.id if rule else None, alert_type_id):
        return False
    a = Alert(
        title=title,
        building_id=building_id,
        rule_id=rule.id if rule else None,
        alert_type_id=alert_type_id,
        level=rule.level if rule else 2,
        message=message,
        threshold=threshold,
        actual_value=actual_value,
        alert_date=alert_date,
        status=0,
    )
    db.session.add(a)
    return True


def _run_threshold_rule(rule, building_ids, start_date, end_date):
    """阈值预警：能耗超过/低于阈值"""
    added = 0
    alert_type = _get_alert_type('threshold')
    energy_type_id = rule.energy_type_id if rule.scope_type == 'specific' else None
    targets = _get_target_buildings(rule, building_ids)
    if not targets:
        return added
    threshold_val = float(rule.threshold_value) if rule.threshold_value else None
    if threshold_val is None:
        return added
    for bid in targets:
        for d in _date_range(start_date, end_date):
            q = EnergyRecord.query.filter_by(building_id=bid, record_date=d, audit_status=1)
            if energy_type_id:
                q = q.filter_by(energy_type_id=energy_type_id)
            rows = q.all()
            total = sum(float(r.value) for r in rows)
            if _check_threshold(total, threshold_val, rule.compare_op):
                title = f'{rule.name}：{Building.query.get(bid).name if Building.query.get(bid) else bid}'
                msg = f'当日用量 {total:.2f} {"超过" if rule.compare_op in ("gt","gte") else "低于"}阈值 {threshold_val}'
                if _create_alert(rule, bid, d, title, msg, threshold_val, total, alert_type.id):
                    added += 1
    return added


def _run_yoy_rule(rule, building_ids, start_date, end_date):
    """同比异常：与去年同期相比偏差过大"""
    added = 0
    alert_type = _get_alert_type('yoy')
    extra = _parse_extra_params(rule.extra_params)
    ratio = float(extra.get('ratio', 1.3))  # 默认同比超30%则预警
    energy_type_id = rule.energy_type_id if rule.scope_type == 'specific' else None
    targets = _get_target_buildings(rule, building_ids)
    if not targets:
        return added
    for bid in targets:
        for d in _date_range(start_date, end_date):
            last_year = d.replace(year=d.year - 1)
            curr = _sum_energy(bid, d, energy_type_id)
            prev = _sum_energy(bid, last_year, energy_type_id)
            if prev and prev > 0 and curr is not None:
                r = curr / prev
                if r >= ratio or (ratio < 1 and r <= ratio):
                    title = f'{rule.name}：{Building.query.get(bid).name if Building.query.get(bid) else bid}'
                    msg = f'当日用量 {curr:.2f}，同比去年 {prev:.2f}，比值 {r:.2f}'
                    if _create_alert(rule, bid, d, title, msg, prev, curr, alert_type.id):
                        added += 1
    return added


def _run_mom_rule(rule, building_ids, start_date, end_date):
    """环比异常：与上一周期相比偏差过大"""
    added = 0
    alert_type = _get_alert_type('mom')
    extra = _parse_extra_params(rule.extra_params)
    ratio = float(extra.get('ratio', 1.3))
    energy_type_id = rule.energy_type_id if rule.scope_type == 'specific' else None
    targets = _get_target_buildings(rule, building_ids)
    if not targets:
        return added
    for bid in targets:
        for d in _date_range(start_date, end_date):
            prev_d = d - timedelta(days=1)
            curr = _sum_energy(bid, d, energy_type_id)
            prev = _sum_energy(bid, prev_d, energy_type_id)
            if prev and prev > 0 and curr is not None:
                r = curr / prev
                if r >= ratio or (ratio < 1 and r <= ratio):
                    title = f'{rule.name}：{Building.query.get(bid).name if Building.query.get(bid) else bid}'
                    msg = f'当日用量 {curr:.2f}，环比前日 {prev:.2f}，比值 {r:.2f}'
                    if _create_alert(rule, bid, d, title, msg, prev, curr, alert_type.id):
                        added += 1
    return added


def _run_night_rule(rule, building_ids, start_date, end_date):
    """夜间异常：夜间时段用电异常（需能耗数据有时段字段，此处简化为日均对比）"""
    added = 0
    alert_type = _get_alert_type('night')
    energy_type_id = rule.energy_type_id if rule.scope_type == 'specific' else None
    targets = _get_target_buildings(rule, building_ids)
    if not targets:
        return added
    extra = _parse_extra_params(rule.extra_params)
    threshold_val = float(rule.threshold_value) if rule.threshold_value else float(extra.get('threshold', 0))
    for bid in targets:
        for d in _date_range(start_date, end_date):
            val = _sum_energy(bid, d, energy_type_id)
            if val is not None and threshold_val and val > threshold_val:
                title = f'{rule.name}：{Building.query.get(bid).name if Building.query.get(bid) else bid}'
                msg = f'当日用量 {val:.2f} 超过夜间阈值 {threshold_val}'
                if _create_alert(rule, bid, d, title, msg, threshold_val, val, alert_type.id):
                    added += 1
    return added


def _run_holiday_rule(rule, building_ids, start_date, end_date):
    """节假日异常：节假日用电与平日对比异常"""
    added = 0
    alert_type = _get_alert_type('holiday')
    extra = _parse_extra_params(rule.extra_params)
    ratio = float(extra.get('ratio', 1.5))  # 节假日超平日1.5倍预警
    energy_type_id = rule.energy_type_id if rule.scope_type == 'specific' else None
    targets = _get_target_buildings(rule, building_ids)
    if not targets:
        return added
    for bid in targets:
        for d in _date_range(start_date, end_date):
            if d.weekday() < 5:  # 简化：仅对周末(5,6)做节假日检测
                continue
            curr = _sum_energy(bid, d, energy_type_id)
            if curr is None:
                continue
            # 取最近工作日均值
            work_vals = []
            for i in range(1, 8):
                pd = d - timedelta(days=i)
                if pd.weekday() < 5:
                    v = _sum_energy(bid, pd, energy_type_id)
                    if v is not None:
                        work_vals.append(v)
            if not work_vals:
                continue
            avg = sum(work_vals) / len(work_vals)
            if avg > 0 and curr / avg >= ratio:
                title = f'{rule.name}：{Building.query.get(bid).name if Building.query.get(bid) else bid}'
                msg = f'周末用量 {curr:.2f}，平日均 {avg:.2f}，比值 {curr/avg:.2f}'
                if _create_alert(rule, bid, d, title, msg, avg, curr, alert_type.id):
                    added += 1
    return added


def _sum_energy(building_id, d, energy_type_id=None):
    q = EnergyRecord.query.filter_by(building_id=building_id, record_date=d, audit_status=1)
    if energy_type_id:
        q = q.filter_by(energy_type_id=energy_type_id)
    rows = q.all()
    return sum(float(r.value) for r in rows) if rows else None


def _date_range(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def run_detection(building_ids=None, start_date=None, end_date=None):
    """
    执行异常检测。
    - building_ids: 楼栋范围，None 表示全部
    - start_date, end_date: 检测日期范围，默认仅当日
    """
    if start_date is None:
        start_date = date.today()
    if end_date is None:
        end_date = start_date
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    rules = WarningRule.query.filter_by(is_active=1).order_by(WarningRule.sort_order).all()
    if not rules:
        return _run_legacy_detection(building_ids, start_date)
    added = 0
    for rule in rules:
        if rule.rule_type == 'threshold':
            added += _run_threshold_rule(rule, building_ids, start_date, end_date)
        elif rule.rule_type == 'yoy':
            added += _run_yoy_rule(rule, building_ids, start_date, end_date)
        elif rule.rule_type == 'mom':
            added += _run_mom_rule(rule, building_ids, start_date, end_date)
        elif rule.rule_type == 'night':
            added += _run_night_rule(rule, building_ids, start_date, end_date)
        elif rule.rule_type == 'holiday':
            added += _run_holiday_rule(rule, building_ids, start_date, end_date)
    db.session.commit()
    return {'added': added}


def _run_legacy_detection(building_ids, start_date):
    """无规则时使用原有逻辑：超过历史均值+2σ则预警"""
    import statistics
    overload_type = DictAlertType.query.filter_by(code='overload').first() or DictAlertType.query.first()
    if not overload_type:
        return {'added': 0}
    if building_ids is not None and len(building_ids) == 0:
        return {'added': 0}
    added = 0
    for et in DictEnergyType.query.all():
        et_id = et.id
        q = EnergyRecord.query.filter_by(energy_type_id=et_id).filter(
            EnergyRecord.record_date < start_date,
            EnergyRecord.record_date >= start_date - timedelta(days=60),
            EnergyRecord.audit_status == 1,
        )
        if building_ids is not None:
            q = q.filter(EnergyRecord.building_id.in_(building_ids))
        rows = q.all()
        by_building = {}
        for r in rows:
            k = r.building_id
            if k not in by_building:
                by_building[k] = []
            by_building[k].append(float(r.value))
        tq = EnergyRecord.query.filter_by(energy_type_id=et_id, record_date=start_date).filter(EnergyRecord.audit_status == 1)
        if building_ids is not None:
            tq = tq.filter(EnergyRecord.building_id.in_(building_ids))
        today_rows = tq.all()
        today_by_building = {}
        for r in today_rows:
            today_by_building[r.building_id] = today_by_building.get(r.building_id, 0) + float(r.value)
        for bid, vals in by_building.items():
            if len(vals) < 3:
                continue
            mean = statistics.mean(vals)
            stdev = statistics.stdev(vals) if len(vals) > 1 else 0
            threshold = mean + 2 * stdev if stdev > 0 else mean * 1.5
            today_val = today_by_building.get(bid, 0)
            if today_val > threshold and threshold > 0:
                if Alert.query.filter_by(building_id=bid, alert_date=start_date, alert_type_id=overload_type.id).first():
                    continue
                b = Building.query.get(bid)
                a = Alert(
                    title=f'能耗超标：{b.name if b else bid}',
                    building_id=bid,
                    alert_type_id=overload_type.id,
                    level=2,
                    message=f'当日用量 {today_val:.0f} 超过阈值 {threshold:.0f}，存在异常',
                    threshold=threshold,
                    actual_value=today_val,
                    alert_date=start_date,
                    status=0,
                )
                db.session.add(a)
                added += 1
    db.session.commit()
    return {'added': added}
