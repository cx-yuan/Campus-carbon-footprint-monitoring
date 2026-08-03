"""RBAC 权限装饰器"""
from functools import wraps
from flask import session, jsonify
from app.models import User, Building


def get_current_user():
    """从 session 获取当前用户，未登录返回 None"""
    user_id = session.get('user_id')
    if not user_id:
        return None
    return User.query.get(user_id)


def get_dept_building_ids(user):
    """获取院系管理员/普通用户可见的楼栋 ID 列表；admin 返回 None 表示不限制。

    院系已绑定但该院系下没有任何楼栋、或院系管理员未绑定院系时，返回 None（不按楼栋过滤），
    避免异常预警、能耗列表等接口因 bid_filter=[] 恒为空。"""
    if not user or not user.role:
        return []
    if user.role.code == 'admin':
        return None
    if user.role.code == 'department':
        if not user.department_id:
            return None
        ids = [b.id for b in Building.query.filter_by(department_id=user.department_id).all()]
        return ids if ids else None
    if user.role.code == 'user':
        if user.department_id:
            ids = [b.id for b in Building.query.filter_by(department_id=user.department_id).all()]
            return ids if ids else None
        return None
    return []


def login_required(f):
    """登录校验装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'code': 401, 'msg': '请先登录'}), 401
        if user.is_active != 1:
            session.pop('user_id', None)
            return jsonify({'code': 401, 'msg': '账号已禁用'}), 401
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """角色校验装饰器，允许多个角色"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({'code': 401, 'msg': '请先登录'}), 401
            if user.is_active != 1:
                session.pop('user_id', None)
                return jsonify({'code': 401, 'msg': '账号已禁用'}), 401
            role_code = user.role.code if user.role else None
            if role_code not in roles:
                return jsonify({'code': 403, 'msg': '无权限访问'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def require_write(f):
    """禁止 viewer 写操作（新增、修改、删除、导入、重算等）"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'code': 401, 'msg': '请先登录'}), 401
        if user.is_active != 1:
            session.pop('user_id', None)
            return jsonify({'code': 401, 'msg': '账号已禁用'}), 401
        if user.role and user.role.code == 'user':
            return jsonify({'code': 403, 'msg': '无权限执行此操作'}), 403
        return f(*args, **kwargs)
    return decorated
