"""系统配置模型"""
from datetime import datetime
from app.extensions import db


class SystemConfig(db.Model):
    """系统配置表"""
    __tablename__ = 'system_config'
    __table_args__ = {'comment': '系统配置表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    config_key = db.Column(db.String(100), unique=True, nullable=False, comment='配置键')
    config_value = db.Column(db.Text, comment='配置值')
    description = db.Column(db.String(200), comment='说明')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
