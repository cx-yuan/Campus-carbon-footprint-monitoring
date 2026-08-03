from datetime import datetime
from app.extensions import db


class EnergyRecord(db.Model):
    """能耗数据表"""
    __tablename__ = 'energy_records'
    __table_args__ = {'comment': '能耗数据表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False, comment='楼栋ID')
    energy_type_id = db.Column(db.Integer, db.ForeignKey('dict_energy_types.id'), nullable=False, comment='能耗类型ID')
    value = db.Column(db.Numeric(14, 4), nullable=False, comment='用量数值')
    record_date = db.Column(db.Date, nullable=False, comment='记录日期')
    source_id = db.Column(db.Integer, db.ForeignKey('dict_record_sources.id'), nullable=False, comment='来源ID：手工/导入')
    audit_status = db.Column(db.SmallInteger, default=1, comment='审核状态：0待审核 1已通过 2已驳回')
    audit_remark = db.Column(db.String(500), comment='审核备注')
    audit_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, comment='审核人ID')
    audit_at = db.Column(db.DateTime, comment='审核时间')
    import_batch_id = db.Column(db.Integer, db.ForeignKey('import_batches.id'), nullable=True, comment='导入批次ID')
    remark = db.Column(db.String(200), comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, comment='录入人ID')

    building = db.relationship('Building', backref='energy_records')
    energy_type = db.relationship('DictEnergyType', backref='energy_records')
    source = db.relationship('DictRecordSource', backref='energy_records')
