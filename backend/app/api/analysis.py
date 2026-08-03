"""分析模块 API"""
from datetime import date, timedelta, datetime
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from app.extensions import db
from app.models import CarbonRecord, EnergyRecord, Building, DictEnergyType, Alert, DictAlertType
from app.utils.decorators import login_required, require_write, get_current_user, get_dept_building_ids

analysis_bp = Blueprint('analysis', __name__)


@analysis_bp.route('/time-dimension', methods=['GET'])
@login_required
def time_dimension():
    """时间维度分析：day/week/month/year，支持 start_date、end_date 下钻"""
    dim = request.args.get('dim', 'month')
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')
    today = date.today()
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)

    def parse_date(s):
        if not s:
            return None
        try:
            return datetime.strptime(s, '%Y-%m-%d').date()
        except ValueError:
            return None

    start_override = parse_date(start_str)
    end_override = parse_date(end_str)

    if dim == 'day':
        start = today - timedelta(days=30)
        end = today
        if start_override:
            start = start_override
        if end_override:
            end = end_override
        days = []
        vals = []
        d = start
        while d <= end:
            q = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(CarbonRecord.record_date == d)
            if bid_filter is not None:
                if len(bid_filter) == 0:
                    s = 0
                else:
                    s = q.filter(CarbonRecord.building_id.in_(bid_filter)).scalar() or 0
            else:
                s = q.scalar() or 0
            days.append(d.strftime('%m-%d'))
            vals.append(round(float(s), 2))
            d += timedelta(days=1)
        return jsonify({'code': 0, 'data': {'labels': days, 'values': vals}})
    elif dim == 'week':
        start = today - timedelta(weeks=12)
        end = today
        if start_override:
            start = start_override
        if end_override:
            end = end_override
        weeks = []
        vals = []
        d = start
        while d <= end:
            week_end = d + timedelta(days=6)
            if week_end > end:
                week_end = end
            q = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
                CarbonRecord.record_date >= d,
                CarbonRecord.record_date <= week_end,
            )
            if bid_filter is not None:
                s = 0 if len(bid_filter) == 0 else (q.filter(CarbonRecord.building_id.in_(bid_filter)).scalar() or 0)
            else:
                s = q.scalar() or 0
            weeks.append(d.strftime('%m-%d'))
            vals.append(round(float(s), 2))
            d += timedelta(days=7)
        return jsonify({'code': 0, 'data': {'labels': weeks, 'values': vals}})
    elif dim == 'year':
        start = today.replace(year=today.year - 5)
        end = today
        if start_override:
            start = start_override
        if end_override:
            end = end_override
        years = []
        vals = []
        for y in range(start.year, end.year + 1):
            ys = date(y, 1, 1)
            ye = date(y, 12, 31) if y < end.year else end
            q = db.session.query(func.sum(CarbonRecord.carbon_value)).filter(
                CarbonRecord.record_date >= ys,
                CarbonRecord.record_date <= ye,
            )
            if bid_filter is not None:
                s = 0 if len(bid_filter) == 0 else (q.filter(CarbonRecord.building_id.in_(bid_filter)).scalar() or 0)
            else:
                s = q.scalar() or 0
            years.append(str(y))
            vals.append(round(float(s), 2))
        return jsonify({'code': 0, 'data': {'labels': years, 'values': vals}})
    else:
        months = request.args.get('months', 12, type=int)
        start = today.replace(month=1, day=1) if today.month - months < 1 else today.replace(month=today.month - months, day=1)
        end = today
        if start_override:
            start = start_override
        if end_override:
            end = end_override
        q = CarbonRecord.query.filter(
            CarbonRecord.record_date >= start,
            CarbonRecord.record_date <= end,
        )
        if bid_filter is not None:
            if len(bid_filter) == 0:
                return jsonify({'code': 0, 'data': {'labels': [], 'values': []}})
            q = q.filter(CarbonRecord.building_id.in_(bid_filter))
        rows = q.all()
        by_month = {}
        for r in rows:
            k = r.record_date.strftime('%Y-%m')
            by_month[k] = by_month.get(k, 0) + float(r.carbon_value)
        keys = sorted(by_month.keys())
        return jsonify({'code': 0, 'data': {'labels': keys, 'values': [round(by_month[k], 2) for k in keys]}})


def _alert_to_dict(x):
    title = x.title
    if not title and x.message:
        title = x.message[:100] if len(x.message) > 100 else x.message
    return {
        'id': x.id, 'title': title, 'building_id': x.building_id, 'building_name': x.building.name if x.building else None,
        'rule_id': x.rule_id, 'rule_name': x.rule.name if x.rule else None,
        'alert_type_id': x.alert_type_id, 'alert_type_name': x.alert_type.name if x.alert_type else None,
        'level': x.level or 2, 'message': x.message, 'threshold': float(x.threshold) if x.threshold else None,
        'actual_value': float(x.actual_value) if x.actual_value else None,
        'alert_date': x.alert_date.isoformat() if x.alert_date else None,
        'status': x.status if x.status is not None else (2 if x.is_handled else 0),
        'handled_at': x.handled_at.isoformat() if x.handled_at else None,
        'handled_by': x.handled_by, 'handle_remark': x.handle_remark,
        'created_at': x.created_at.isoformat() if x.created_at else None,
    }


@analysis_bp.route('/anomaly', methods=['GET'])
@login_required
def list_anomaly():
    """能耗异常/预警列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    is_handled = request.args.get('is_handled', type=int)
    status = request.args.get('status', type=int)
    level = request.args.get('level', type=int)
    building_id = request.args.get('building_id', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = Alert.query
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': {'items': [], 'total': 0, 'page': page, 'per_page': per_page}})
        q = q.filter(Alert.building_id.in_(bid_filter))
    if is_handled is not None:
        q = q.filter_by(is_handled=is_handled)
    if status is not None:
        q = q.filter(Alert.status == status)
    if level is not None:
        q = q.filter(Alert.level == level)
    if building_id is not None:
        q = q.filter(Alert.building_id == building_id)
    q = q.order_by(Alert.alert_date.desc(), Alert.id.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = [_alert_to_dict(x) for x in pagination.items]
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@analysis_bp.route('/anomaly/<int:pk>', methods=['GET'])
@login_required
def get_anomaly(pk):
    """获取预警详情"""
    a = Alert.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and a.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    return jsonify({'code': 0, 'data': _alert_to_dict(a)})


@analysis_bp.route('/anomaly/<int:pk>/handle', methods=['PUT'])
@login_required
@require_write
def handle_anomaly(pk):
    """处理预警：支持设置状态、处理意见"""
    from flask import session
    from datetime import datetime
    a = Alert.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and a.building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限处理此预警'}), 403
    data = request.get_json() or {}
    status_val = data.get('status')
    if status_val is not None:
        a.status = int(status_val)
    if data.get('handle_remark') is not None:
        a.handle_remark = data.get('handle_remark')
    if status_val in (1, 2, 3):
        a.handled_at = datetime.utcnow()
        a.handled_by = session.get('user_id')
        a.is_handled = 1 if status_val == 2 else a.is_handled
    db.session.commit()
    return jsonify({'code': 0, 'data': _alert_to_dict(a), 'msg': '已更新'})


@analysis_bp.route('/anomaly/detect', methods=['POST'])
@login_required
@require_write
def detect_anomaly():
    """执行异常检测，支持时间范围"""
    from app.services.anomaly_detector import run_detection
    from datetime import datetime
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    data = request.get_json() or {}
    start_str = data.get('start_date')
    end_str = data.get('end_date')
    start_date = end_date = None
    if start_str:
        try:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    if end_str:
        try:
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    result = run_detection(building_ids=bid_filter, start_date=start_date, end_date=end_date)
    return jsonify({'code': 0, 'data': result, 'msg': f'检测完成，新增 {result.get("added", 0)} 条预警'})


@analysis_bp.route('/energy-potential', methods=['GET'])
@login_required
def energy_potential():
    """节能潜力分析"""
    from app.services.energy_analyzer import get_energy_potential
    months = request.args.get('months', 12, type=int)
    result = get_energy_potential(months=months)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and result.get('items'):
        result['items'] = [x for x in result['items'] if x['building_id'] in bid_filter]
    return jsonify({'code': 0, 'data': result})


@analysis_bp.route('/templates', methods=['GET'])
@login_required
def list_templates():
    """减排方案模板列表"""
    from app.models import ReductionTemplate
    items = ReductionTemplate.query.order_by(ReductionTemplate.sort_order, ReductionTemplate.id).all()
    return jsonify({
        'code': 0,
        'data': [{
            'id': x.id, 'name': x.name, 'code': x.code,
            'energy_type_id': x.energy_type_id,
            'energy_type_name': x.energy_type.name if x.energy_type else None,
            'default_save_rate': float(x.default_save_rate) if x.default_save_rate else None,
            'description': x.description,
            'cover_image': x.cover_image, 'before_image': x.before_image, 'after_image': x.after_image,
        } for x in items]
    })


@analysis_bp.route('/simulation', methods=['POST'])
@login_required
def run_simulation():
    """减排方案模拟"""
    from app.services.energy_analyzer import run_simulation as do_sim
    data = request.get_json() or {}
    template_id = data.get('template_id')
    building_id = data.get('building_id')
    if not template_id or not building_id:
        return jsonify({'code': 400, 'msg': '请选择方案和楼栋'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and int(building_id) not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限模拟此楼栋'}), 403
    try:
        result = do_sim(
            template_id=int(template_id),
            building_id=int(building_id),
            save_rate=data.get('save_rate'),
            area_sqm=data.get('area_sqm'),
            investment=data.get('investment'),
            **{k: v for k, v in data.items() if k not in ('template_id', 'building_id', 'save_rate', 'area_sqm', 'investment')}
        )
        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


