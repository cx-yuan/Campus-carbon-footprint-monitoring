from flask import Blueprint, request, jsonify, session
from app.extensions import db
from app.models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求体不能为空'}), 400
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'}), 400
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'code': 401, 'msg': '用户名或密码错误'}), 401
    if user.is_active != 1:
        return jsonify({'code': 401, 'msg': '账号已禁用'}), 401
    if user.password != password:
        return jsonify({'code': 401, 'msg': '用户名或密码错误'}), 401
    session['user_id'] = user.id
    return jsonify({
        'code': 0,
        'msg': '登录成功',
        'data': {
            'id': user.id,
            'username': user.username,
            'real_name': user.real_name or user.username,
            'role_id': user.role_id,
            'role_code': user.role.code if user.role else None,
            'department_id': user.department_id,
        }
    })


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'code': 0, 'msg': '已退出登录'})


@auth_bp.route('/password', methods=['PUT'])
def change_password():
    """修改密码（明文更新）"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'code': 401, 'msg': '未登录'}), 401
    data = request.get_json()
    if not data or not data.get('password'):
        return jsonify({'code': 400, 'msg': '新密码不能为空'}), 400
    user = User.query.get(user_id)
    if not user:
        return jsonify({'code': 401, 'msg': '用户不存在'}), 401
    user.password = data['password']
    from app.extensions import db
    db.session.commit()
    return jsonify({'code': 0, 'msg': '密码已修改'})


@auth_bp.route('/me', methods=['GET'])
def me():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'code': 401, 'msg': '未登录'}), 401
    user = User.query.get(user_id)
    if not user or user.is_active != 1:
        session.pop('user_id', None)
        return jsonify({'code': 401, 'msg': '登录已过期'}), 401
    return jsonify({
        'code': 0,
        'data': {
            'id': user.id,
            'username': user.username,
            'real_name': user.real_name or user.username,
            'role_id': user.role_id,
            'role_code': user.role.code if user.role else None,
            'department_id': user.department_id,
        }
    })
