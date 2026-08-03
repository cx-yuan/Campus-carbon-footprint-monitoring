from datetime import datetime
from app.extensions import db


class AreaBuilding(db.Model):
    """区域-楼栋关联表"""
    __tablename__ = 'area_buildings'
    __table_args__ = (db.UniqueConstraint('area_id', 'building_id', name='uk_area_building'), {'comment': '区域-楼栋关联表'})
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='主键')
    area_id = db.Column(db.Integer, db.ForeignKey('campus_areas.id', ondelete='CASCADE'), nullable=False, comment='区域ID')
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id', ondelete='CASCADE'), nullable=False, comment='楼栋ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')


class CampusArea(db.Model):
    """校园区域表"""
    __tablename__ = 'campus_areas'
    __table_args__ = {'comment': '校园区域表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), nullable=False, comment='区域名称')
    code = db.Column(db.String(50), unique=True, nullable=False, comment='区域编码')
    area_type_id = db.Column(db.Integer, db.ForeignKey('dict_area_types.id'), nullable=False, comment='区域类型ID')
    cover_image = db.Column(db.String(255), comment='封面图路径/URL')
    description = db.Column(db.Text, comment='描述')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    area_type = db.relationship('DictAreaType', backref='campus_areas')
    buildings = db.relationship('Building', secondary='area_buildings', backref=db.backref('areas', lazy='dynamic'))


class Building(db.Model):
    """楼栋表"""
    __tablename__ = 'buildings'
    __table_args__ = {'comment': '楼栋表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    name = db.Column(db.String(100), nullable=False, comment='楼栋名称')
    code = db.Column(db.String(50), unique=True, nullable=False, comment='楼栋编码')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False, comment='所属院系ID')
    floor_count = db.Column(db.Integer, comment='楼层数')
    area_sqm = db.Column(db.Numeric(12, 2), comment='建筑面积(㎡)')
    cover_image = db.Column(db.String(255), comment='封面图路径/URL')
    floor_plan = db.Column(db.String(255), comment='平面图路径/URL')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    department = db.relationship('Department', backref='buildings')
