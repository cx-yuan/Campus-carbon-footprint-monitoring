"""用户管理 API - 仅 admin"""
from flask import Blueprint, request, jsonify, session
from app.extensions import db
from app.models import User, DictRole, Department

users_bp = Blueprint('users', __name__)


def _require_admin():
    user_id = session.get('user_id')
    if not user_id:
        return None
    user = User.query.get(user_id)
    if not user or not user.role or user.role.code != 'admin':
        return None
    return user


@users_bp.route('/', methods=['GET'])
def list_users():
    admin = _require_admin()
    if not admin:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    q = User.query.order_by(User.id)
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    items = [{
        'id': x.id, 'username': x.username, 'real_name': x.real_name,
        'role_id': x.role_id, 'role_name': x.role.name if x.role else None,
        'department_id': x.department_id, 'department_name': x.department.name if x.department else None,
        'email': x.email, 'is_active': x.is_active,
    } for x in pagination.items]
    return jsonify({'code': 0, 'data': {'items': items, 'total': pagination.total, 'page': page, 'per_page': per_page}})


@users_bp.route('/', methods=['POST'])
def create_user():
    admin = _require_admin()
    if not admin:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'}), 400
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'code': 400, 'msg': '用户名已存在'}), 400
    u = User(
        username=data['username'],
        password=data['password'],
        real_name=data.get('real_name'),
        role_id=data.get('role_id', 2),
        department_id=data.get('department_id'),
        email=data.get('email'),
        is_active=data.get('is_active', 1),
    )
    db.session.add(u)
    db.session.commit()
    return jsonify({'code': 0, 'data': {'id': u.id, 'username': u.username}})


@users_bp.route('/<int:pk>', methods=['PUT'])
def update_user(pk):
    admin = _require_admin()
    if not admin:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    u = User.query.get_or_404(pk)
    data = request.get_json()
    if data.get('username') and data['username'] != u.username:
        if User.query.filter(User.username == data['username'], User.id != pk).first():
            return jsonify({'code': 400, 'msg': '用户名已存在'}), 400
        u.username = data['username']
    if data.get('password'):
        u.password = data['password']
    if 'real_name' in data:
        u.real_name = data['real_name']
    if 'role_id' in data:
        u.role_id = data['role_id']
    if 'department_id' in data:
        u.department_id = data['department_id']
    if 'email' in data:
        u.email = data['email']
    if 'is_active' in data:
        u.is_active = data['is_active']
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})


@users_bp.route('/<int:pk>', methods=['DELETE'])
def delete_user(pk):
    admin = _require_admin()
    if not admin:
        return jsonify({'code': 403, 'msg': '无权限'}), 403
    if pk == admin.id:
        return jsonify({'code': 400, 'msg': '不能删除当前登录用户'}), 400
    u = User.query.get_or_404(pk)
    db.session.delete(u)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '删除成功'})
