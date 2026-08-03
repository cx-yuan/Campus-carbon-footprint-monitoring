"""报表中心 API"""
from datetime import date
from flask import Blueprint, request, jsonify, send_file
from app.services.report_service import get_report
from app.services.report_export import export_to_excel
from app.utils.decorators import login_required, get_current_user, get_dept_building_ids

reports_bp = Blueprint('reports', __name__)

REPORT_TYPES = {
    'energy': '能耗统计报表',
    'carbon': '碳排放统计报表',
    'ranking': '楼栋排名报表',
    'anomaly': '异常预警报表',
    'potential': '节能潜力分析报表',
}


def _collect_params():
    """从 request 收集报表查询参数"""
    data = request.get_json() if request.is_json else None
    if data:
        return {
            'start_date': data.get('start_date') or request.args.get('start_date'),
            'end_date': data.get('end_date') or request.args.get('end_date'),
            'department_id': data.get('department_id') or request.args.get('department_id', type=int),
            'area_id': data.get('area_id') or request.args.get('area_id', type=int),
            'building_ids': data.get('building_ids') or (request.args.getlist('building_ids') or request.args.get('building_id', type=int)),
            'energy_type_id': data.get('energy_type_id') or request.args.get('energy_type_id', type=int),
            'months': data.get('months') or request.args.get('months', 12, type=int),
            'limit': data.get('limit') or request.args.get('limit', 500, type=int),
        }
    return {
        'start_date': request.args.get('start_date'),
        'end_date': request.args.get('end_date'),
        'department_id': request.args.get('department_id', type=int),
        'area_id': request.args.get('area_id', type=int),
        'building_ids': request.args.getlist('building_ids') or ([request.args.get('building_id', type=int)] if request.args.get('building_id') else None),
        'energy_type_id': request.args.get('energy_type_id', type=int),
        'months': request.args.get('months', 12, type=int),
        'limit': request.args.get('limit', 500, type=int),
    }


@reports_bp.route('', methods=['GET', 'POST'])
@login_required
def query_report():
    """
    统一报表查询接口
    GET: ?report_type=energy&start_date=2024-01-01&end_date=2024-12-31&...
    POST: { report_type, start_date, end_date, department_id, area_id, building_ids, energy_type_id, months }
    """
    report_type = request.args.get('report_type') or (request.get_json() or {}).get('report_type')
    if not report_type or report_type not in REPORT_TYPES:
        return jsonify({'code': 400, 'msg': f'report_type 必填，可选: {", ".join(REPORT_TYPES.keys())}'}), 400

    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    params = _collect_params()

    result = get_report(report_type, params, bid_filter)
    if result.get('error'):
        return jsonify({'code': 400, 'msg': result['error']}), 400

    return jsonify({
        'code': 0,
        'data': {
            'report_type': report_type,
            'report_title': REPORT_TYPES[report_type],
            'columns': result['columns'],
            'rows': result['rows'],
            'summary': result.get('summary', {}),
        },
    })


@reports_bp.route('/export', methods=['GET', 'POST'])
@login_required
def export_report():
    """
    报表导出（Excel）
    format=xlsx（默认）
    预留：format=pdf 可扩展
    """
    report_type = request.args.get('report_type') or (request.get_json() or {}).get('report_type')
    if not report_type or report_type not in REPORT_TYPES:
        return jsonify({'code': 400, 'msg': f'report_type 必填'}), 400

    fmt = request.args.get('format', 'xlsx').lower()
    if fmt == 'pdf':
        # 预留 PDF 扩展点
        return jsonify({'code': 501, 'msg': 'PDF 导出功能待实现'}), 501

    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    params = _collect_params()

    result = get_report(report_type, params, bid_filter)
    if result.get('error'):
        return jsonify({'code': 400, 'msg': result['error']}), 400

    title = REPORT_TYPES[report_type]
    buf = export_to_excel(result, report_title=title, sheet_name=title[:31])
    filename = f'{title}_{date.today().isoformat()}.xlsx'
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename,
    )
