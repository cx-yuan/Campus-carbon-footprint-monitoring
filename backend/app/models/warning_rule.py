"""预警规则模型"""
from datetime import datetime
from app.extensions import db


class WarningRule(db.Model):
    """预警规则表"""
    __tablename__ = 'warning_rules'
    __table_args__ = {'comment': '预警规则表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), nullable=False, comment='规则名称')
    rule_type = db.Column(db.String(30), nullable=False, comment='规则类型：threshold/yoy/mom/night/holiday')
    scope_type = db.Column(db.String(20), default='all', comment='适用范围：all/department/building/specific')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True, comment='院系ID')
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=True, comment='楼栋ID')
    energy_type_id = db.Column(db.Integer, db.ForeignKey('dict_energy_types.id'), nullable=True, comment='能耗类型ID')
    threshold_value = db.Column(db.Numeric(14, 4), nullable=True, comment='阈值数值')
    compare_op = db.Column(db.String(10), default='gt', comment='比较方式：gt/lt/gte/lte')
    consecutive_count = db.Column(db.Integer, default=1, comment='连续触发次数')
    level = db.Column(db.SmallInteger, default=2, comment='预警等级：1-5')
    extra_params = db.Column(db.Text, comment='扩展参数JSON')
    is_active = db.Column(db.SmallInteger, default=1, comment='是否启用')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    remark = db.Column(db.String(500), comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    department = db.relationship('Department', backref='warning_rules')
    building = db.relationship('Building', backref='warning_rules')
    energy_type = db.relationship('DictEnergyType', backref='warning_rules')
