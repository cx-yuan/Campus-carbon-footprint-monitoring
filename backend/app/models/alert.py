from datetime import datetime
from app.extensions import db


class Alert(db.Model):
    """预警记录表"""
    __tablename__ = 'alerts'
    __table_args__ = {'comment': '预警记录表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    title = db.Column(db.String(200), comment='预警标题')
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False, comment='楼栋ID')
    rule_id = db.Column(db.Integer, db.ForeignKey('warning_rules.id'), nullable=True, comment='触发规则ID')
    alert_type_id = db.Column(db.Integer, db.ForeignKey('dict_alert_types.id'), nullable=False, comment='预警类型ID')
    level = db.Column(db.SmallInteger, default=2, comment='预警等级：1-5')
    message = db.Column(db.Text, comment='预警描述')
    threshold = db.Column(db.Numeric(14, 4), comment='阈值')
    actual_value = db.Column(db.Numeric(14, 4), comment='实际值')
    alert_date = db.Column(db.Date, nullable=False, comment='预警日期')
    is_handled = db.Column(db.SmallInteger, default=0, comment='兼容：0否 1是')
    status = db.Column(db.SmallInteger, default=0, comment='状态：0待处理 1处理中 2已处理 3已忽略')
    handled_at = db.Column(db.DateTime, comment='处理时间')
    handled_by = db.Column(db.Integer, db.ForeignKey('users.id'), comment='处理人ID')
    handle_remark = db.Column(db.String(500), comment='处理意见')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')

    building = db.relationship('Building', backref='alerts')
    alert_type = db.relationship('DictAlertType', backref='alerts')
    rule = db.relationship('WarningRule', backref='alerts', foreign_keys=[rule_id])
