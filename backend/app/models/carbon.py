from datetime import datetime
from app.extensions import db


class CarbonFactor(db.Model):
    """碳排放因子表"""
    __tablename__ = 'carbon_factors'
    __table_args__ = {'comment': '碳排放因子表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), comment='因子名称')
    energy_type_id = db.Column(db.Integer, db.ForeignKey('dict_energy_types.id'), nullable=False, comment='能耗类型ID')
    factor = db.Column(db.Numeric(10, 6), nullable=False, comment='碳排放因子(kgCO2/单位)')
    unit = db.Column(db.String(20), nullable=False, comment='对应单位')
    source = db.Column(db.String(100), comment='数据来源说明')
    effective_date = db.Column(db.Date, nullable=False, comment='生效日期')
    expire_date = db.Column(db.Date, nullable=True, comment='失效日期，NULL表示长期有效')
    is_active = db.Column(db.SmallInteger, default=1, comment='状态：0停用 1启用')
    version = db.Column(db.Integer, default=1, comment='版本号')
    remark = db.Column(db.String(500), comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    energy_type = db.relationship('DictEnergyType', backref='carbon_factors')


class CarbonRecord(db.Model):
    """碳排放记录表"""
    __tablename__ = 'carbon_records'
    __table_args__ = {'comment': '碳排放记录表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False, comment='楼栋ID')
    energy_type_id = db.Column(db.Integer, db.ForeignKey('dict_energy_types.id'), nullable=False, comment='能耗类型ID')
    energy_value = db.Column(db.Numeric(14, 4), nullable=False, comment='能耗值')
    carbon_value = db.Column(db.Numeric(14, 4), nullable=False, comment='碳排放量(kgCO2)')
    record_date = db.Column(db.Date, nullable=False, comment='记录日期')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='计算时间')

    building = db.relationship('Building', backref='carbon_records')
    energy_type = db.relationship('DictEnergyType', backref='carbon_records')
