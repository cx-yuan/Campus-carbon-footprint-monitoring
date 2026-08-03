"""导入批次与错误明细模型"""
from datetime import datetime
from app.extensions import db


class ImportBatch(db.Model):
    """导入批次表"""
    __tablename__ = 'import_batches'
    __table_args__ = {'comment': '导入批次表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    filename = db.Column(db.String(255), nullable=False, comment='导入文件名')
    import_time = db.Column(db.DateTime, nullable=False, comment='导入时间')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, comment='导入人ID')
    total_count = db.Column(db.Integer, nullable=False, default=0, comment='总条数')
    success_count = db.Column(db.Integer, nullable=False, default=0, comment='成功条数')
    fail_count = db.Column(db.Integer, nullable=False, default=0, comment='失败条数')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0失败 1部分成功 2全部成功')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')

    user = db.relationship('User', backref='import_batches')
    errors = db.relationship('ImportBatchError', backref='batch', cascade='all, delete-orphan')


class ImportBatchError(db.Model):
    """导入错误明细表"""
    __tablename__ = 'import_batch_errors'
    __table_args__ = {'comment': '导入错误明细表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    batch_id = db.Column(db.Integer, db.ForeignKey('import_batches.id', ondelete='CASCADE'), nullable=False, comment='批次ID')
    row_num = db.Column(db.Integer, nullable=False, comment='行号')
    error_msg = db.Column(db.String(500), nullable=False, comment='错误信息')
    raw_data = db.Column(db.Text, comment='原始行数据(JSON)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
