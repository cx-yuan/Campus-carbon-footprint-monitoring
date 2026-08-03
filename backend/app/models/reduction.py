"""减排方案模板"""
from datetime import datetime
from app.extensions import db


class ReductionTemplate(db.Model):
    """减排方案模板表"""
    __tablename__ = 'reduction_templates'
    __table_args__ = {'comment': '减排方案模板表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), nullable=False, comment='方案名称')
    code = db.Column(db.String(50), comment='方案编码')
    energy_type_id = db.Column(db.Integer, db.ForeignKey('dict_energy_types.id'), nullable=False, comment='关联能耗类型ID')
    default_save_rate = db.Column(db.Numeric(5, 2), comment='默认节能率(%)')
    params_schema = db.Column(db.Text, comment='参数定义JSON')
    description = db.Column(db.Text, comment='方案说明')
    cover_image = db.Column(db.String(255), comment='方案展示图路径/URL')
    before_image = db.Column(db.String(255), comment='改造前对比图')
    after_image = db.Column(db.String(255), comment='改造后对比图')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    energy_type = db.relationship('DictEnergyType', backref='reduction_templates')
