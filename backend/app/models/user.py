from datetime import datetime
from app.extensions import db


class Department(db.Model):
    """院系表"""
    __tablename__ = 'departments'
    __table_args__ = {'comment': '院系表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), nullable=False, comment='院系名称')
    code = db.Column(db.String(50), comment='院系编码')
    parent_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True, comment='上级院系ID，NULL表示顶级')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    __table_args__ = {'comment': '用户表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    password = db.Column(db.String(100), nullable=False, comment='密码（明文存储）')
    real_name = db.Column(db.String(50), comment='真实姓名')
    role_id = db.Column(db.Integer, db.ForeignKey('dict_roles.id'), nullable=False, comment='角色ID')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True, comment='院系ID，院系角色可见范围')
    email = db.Column(db.String(100), comment='邮箱')
    is_active = db.Column(db.SmallInteger, default=1, comment='是否启用：0否 1是')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    role = db.relationship('DictRole', backref='users')
    department = db.relationship('Department', backref='users')
