from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import CampusArea, Building, Department, AreaBuilding
from app.utils.decorators import login_required, role_required, require_write, get_current_user, get_dept_building_ids

campus_bp = Blueprint('campus', __name__)


def _paginate(query, page, per_page):
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        'items': [x for x in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
    }


# ========== 院系 ==========

@campus_bp.route('/departments', methods=['GET'])
@login_required
def list_departments():
    items = Department.query.order_by(Department.sort_order, Department.id).all()
    return jsonify({'code': 0, 'data': [{'id': x.id, 'name': x.name, 'code': x.code, 'parent_id': x.parent_id} for x in items]})


@campus_bp.route('/departments', methods=['POST'])
@login_required
@role_required('admin')
def create_department():
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({'code': 400, 'msg': '院系名称不能为空'}), 400
    d = Department(name=data['name'], code=data.get('code'), parent_id=data.get('parent_id'), sort_order=data.get('sort_order', 0))
    db.session.add(d)
    db.session.commit()
    return jsonify({'code': 0, 'data': {'id': d.id, 'name': d.name, 'code': d.code}})


@campus_bp.route('/departments/<int:pk>', methods=['PUT'])
@login_required
@role_required('admin')
def update_department(pk):
    d = Department.query.get_or_404(pk)
    data = request.get_json()
    if data.get('name'):
        d.name = data['name']
    if 'code' in data:
        d.code = data['code']
    if 'parent_id' in data:
        d.parent_id = data['parent_id']
    if 'sort_order' in data:
        d.sort_order = data['sort_order']
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})


@campus_bp.route('/departments/<int:pk>', methods=['DELETE'])
@login_required
@role_required('admin')
def delete_department(pk):
    d = Department.query.get_or_404(pk)
    if d.buildings:
        return jsonify({'code': 400, 'msg': '该院系下存在楼栋，无法删除'}), 400
    db.session.delete(d)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})


# ========== 区域 ==========

@campus_bp.route('/areas', methods=['GET'])
@login_required
def list_areas():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    area_type_id = request.args.get('area_type_id', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = CampusArea.query
    if bid_filter is not None and len(bid_filter) == 0:
        return jsonify({'code': 0, 'data': {'items': [], 'total': 0, 'page': page, 'per_page': per_page}})
    if bid_filter is not None:
        q = q.join(AreaBuilding).filter(AreaBuilding.building_id.in_(bid_filter)).distinct()
    if area_type_id:
        q = q.filter_by(area_type_id=area_type_id)
    q = q.order_by(CampusArea.sort_order, CampusArea.id)
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id, 'name': x.name, 'code': x.code, 'area_type_id': x.area_type_id,
            'area_type_name': x.area_type.name if x.area_type else None,
            'cover_image': x.cover_image, 'description': x.description, 'sort_order': x.sort_order,
        })
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@campus_bp.route('/areas', methods=['POST'])
@login_required
@require_write
@role_required('admin')
def create_area():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('code'):
        return jsonify({'code': 400, 'msg': '区域名称和编码不能为空'}), 400
    if CampusArea.query.filter_by(code=data['code']).first():
        return jsonify({'code': 400, 'msg': '区域编码已存在'}), 400
    a = CampusArea(
        name=data['name'], code=data['code'], area_type_id=data.get('area_type_id', 1),
        cover_image=data.get('cover_image'), description=data.get('description'), sort_order=data.get('sort_order', 0),
    )
    db.session.add(a)
    db.session.commit()
    return jsonify({'code': 0, 'data': {'id': a.id, 'name': a.name, 'code': a.code}})


@campus_bp.route('/areas/<int:pk>', methods=['PUT'])
@login_required
@require_write
@role_required('admin')
def update_area(pk):
    a = CampusArea.query.get_or_404(pk)
    data = request.get_json()
    if data.get('name'):
        a.name = data['name']
    if data.get('code'):
        if CampusArea.query.filter(CampusArea.code == data['code'], CampusArea.id != pk).first():
            return jsonify({'code': 400, 'msg': '区域编码已存在'}), 400
        a.code = data['code']
    if 'area_type_id' in data:
        a.area_type_id = data['area_type_id']
    if 'cover_image' in data:
        a.cover_image = data['cover_image']
    if 'description' in data:
        a.description = data['description']
    if 'sort_order' in data:
        a.sort_order = data['sort_order']
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})


@campus_bp.route('/areas/<int:pk>', methods=['DELETE'])
@login_required
@require_write
@role_required('admin')
def delete_area(pk):
    a = CampusArea.query.get_or_404(pk)
    AreaBuilding.query.filter_by(area_id=pk).delete()
    db.session.delete(a)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})


@campus_bp.route('/areas/<int:pk>/buildings', methods=['GET'])
@login_required
def list_area_buildings(pk):
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    a = CampusArea.query.get_or_404(pk)
    if bid_filter is not None and len(bid_filter) == 0:
        return jsonify({'code': 0, 'data': []})
    if bid_filter is not None:
        items = [{'id': b.id, 'name': b.name, 'code': b.code} for b in a.buildings if b.id in bid_filter]
    else:
        items = [{'id': b.id, 'name': b.name, 'code': b.code} for b in a.buildings]
    return jsonify({'code': 0, 'data': items})


@campus_bp.route('/areas/<int:pk>/buildings', methods=['POST'])
@login_required
@require_write
def add_area_building(pk):
    data = request.get_json()
    building_id = data.get('building_id')
    if not building_id:
        return jsonify({'code': 400, 'msg': '楼栋ID不能为空'}), 400
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限关联此楼栋'}), 403
    if AreaBuilding.query.filter_by(area_id=pk, building_id=building_id).first():
        return jsonify({'code': 400, 'msg': '该楼栋已关联'}), 400
    ab = AreaBuilding(area_id=pk, building_id=building_id)
    db.session.add(ab)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '关联成功'})


@campus_bp.route('/areas/<int:pk>/buildings/<int:building_id>', methods=['DELETE'])
@login_required
@require_write
def remove_area_building(pk, building_id):
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and building_id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限解除此楼栋关联'}), 403
    AreaBuilding.query.filter_by(area_id=pk, building_id=building_id).delete()
    db.session.commit()
    return jsonify({'code': 0, 'msg': '已解除关联'})


# ========== 楼栋 ==========

@campus_bp.route('/buildings', methods=['GET'])
@login_required
def list_buildings():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    department_id = request.args.get('department_id', type=int)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    q = Building.query
    if bid_filter is not None:
        if len(bid_filter) == 0:
            return jsonify({'code': 0, 'data': {'items': [], 'total': 0, 'page': page, 'per_page': per_page}})
        q = q.filter(Building.id.in_(bid_filter))
    if department_id:
        q = q.filter_by(department_id=department_id)
    q = q.order_by(Building.sort_order, Building.id)
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for x in pagination.items:
        items.append({
            'id': x.id, 'name': x.name, 'code': x.code, 'department_id': x.department_id,
            'department_name': x.department.name if x.department else None,
            'floor_count': x.floor_count, 'area_sqm': float(x.area_sqm) if x.area_sqm else None,
            'cover_image': x.cover_image, 'floor_plan': x.floor_plan, 'sort_order': x.sort_order,
        })
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@campus_bp.route('/buildings', methods=['POST'])
@login_required
@require_write
def create_building():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('code'):
        return jsonify({'code': 400, 'msg': '楼栋名称和编码不能为空'}), 400
    if not data.get('department_id'):
        return jsonify({'code': 400, 'msg': '请选择所属院系'}), 400
    user = get_current_user()
    if user.role and user.role.code == 'department' and user.department_id != data.get('department_id'):
        return jsonify({'code': 403, 'msg': '无权限在此院系创建楼栋'}), 403
    if Building.query.filter_by(code=data['code']).first():
        return jsonify({'code': 400, 'msg': '楼栋编码已存在'}), 400
    b = Building(
        name=data['name'], code=data['code'], department_id=data['department_id'],
        floor_count=data.get('floor_count'), area_sqm=data.get('area_sqm'),
        cover_image=data.get('cover_image'), floor_plan=data.get('floor_plan'), sort_order=data.get('sort_order', 0),
    )
    db.session.add(b)
    db.session.commit()
    return jsonify({'code': 0, 'data': {'id': b.id, 'name': b.name, 'code': b.code}})


@campus_bp.route('/buildings/<int:pk>', methods=['PUT'])
@login_required
@require_write
def update_building(pk):
    b = Building.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and b.id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限修改此楼栋'}), 403
    data = request.get_json()
    if data.get('name'):
        b.name = data['name']
    if data.get('code'):
        if Building.query.filter(Building.code == data['code'], Building.id != pk).first():
            return jsonify({'code': 400, 'msg': '楼栋编码已存在'}), 400
        b.code = data['code']
    if 'department_id' in data:
        b.department_id = data['department_id']
    if 'floor_count' in data:
        b.floor_count = data['floor_count']
    if 'area_sqm' in data:
        b.area_sqm = data['area_sqm']
    if 'cover_image' in data:
        b.cover_image = data['cover_image']
    if 'floor_plan' in data:
        b.floor_plan = data['floor_plan']
    if 'sort_order' in data:
        b.sort_order = data['sort_order']
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})


@campus_bp.route('/buildings/<int:pk>', methods=['DELETE'])
@login_required
@require_write
def delete_building(pk):
    b = Building.query.get_or_404(pk)
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    if bid_filter is not None and b.id not in bid_filter:
        return jsonify({'code': 403, 'msg': '无权限删除此楼栋'}), 403
    AreaBuilding.query.filter_by(building_id=pk).delete()
    db.session.delete(b)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})


# ========== 楼栋详情 ==========

@campus_bp.route('/buildings/<int:pk>/detail', methods=['GET'])
@login_required
def building_detail(pk):
    """楼栋详情：基础信息 + 今日/本月/本年汇总"""
    from app.services.building_detail_service import get_building_detail
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    result = get_building_detail(pk, bid_filter)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/trend', methods=['GET'])
@login_required
def building_trend(pk):
    """楼栋能耗与碳排趋势"""
    from app.services.building_detail_service import get_building_trend
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    months = request.args.get('months', 12, type=int)
    result = get_building_trend(pk, bid_filter, months=months)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/breakdown', methods=['GET'])
@login_required
def building_breakdown(pk):
    """分项能耗/碳排占比"""
    from app.services.building_detail_service import get_building_breakdown
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    period = request.args.get('period', 'month')
    result = get_building_breakdown(pk, bid_filter, period=period)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/ranking-history', methods=['GET'])
@login_required
def building_ranking_history(pk):
    """历史排名变化"""
    from app.services.building_detail_service import get_building_ranking_history
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    months = request.args.get('months', 12, type=int)
    result = get_building_ranking_history(pk, bid_filter, months=months)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/alerts', methods=['GET'])
@login_required
def building_alerts(pk):
    """楼栋预警记录"""
    from app.services.building_detail_service import get_building_alerts
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    limit = request.args.get('limit', 20, type=int)
    result = get_building_alerts(pk, bid_filter, limit=limit)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/records', methods=['GET'])
@login_required
def building_records(pk):
    """近期能耗明细"""
    from app.services.building_detail_service import get_building_records
    from datetime import datetime
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    limit = request.args.get('limit', 50, type=int)
    start_date = end_date = None
    if request.args.get('start_date'):
        try:
            start_date = datetime.strptime(request.args.get('start_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    if request.args.get('end_date'):
        try:
            end_date = datetime.strptime(request.args.get('end_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    result = get_building_records(pk, bid_filter, limit=limit, start_date=start_date, end_date=end_date)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})


@campus_bp.route('/buildings/<int:pk>/potential', methods=['GET'])
@login_required
def building_potential(pk):
    """楼栋节能潜力"""
    from app.services.building_detail_service import get_building_potential
    user = get_current_user()
    bid_filter = get_dept_building_ids(user)
    result = get_building_potential(pk, bid_filter)
    if result is None:
        return jsonify({'code': 403, 'msg': '无权限或楼栋不存在'}), 403
    return jsonify({'code': 0, 'data': result})
