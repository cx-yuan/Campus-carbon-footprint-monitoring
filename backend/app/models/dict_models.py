from app.extensions import db


class DictRole(db.Model):
    """角色类型表"""
    __tablename__ = 'dict_roles'
    __table_args__ = {'comment': '角色类型表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    code = db.Column(db.String(20), unique=True, nullable=False, comment='编码：admin、department、user')
    name = db.Column(db.String(50), nullable=False, comment='名称：全校管理员、院系管理员、普通用户')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    is_active = db.Column(db.SmallInteger, default=1, comment='是否启用')
    remark = db.Column(db.String(500), comment='备注')


class DictAreaType(db.Model):
    """区域类型表（与 database/campus_carbon.sql 一致，无 is_active/remark 列）"""
    __tablename__ = 'dict_area_types'
    __table_args__ = {'comment': '区域类型表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    code = db.Column(db.String(20), unique=True, nullable=False, comment='编码：teaching、dormitory、canteen、transport、other')
    name = db.Column(db.String(50), nullable=False, comment='名称：教学区、宿舍区、食堂、校园交通、其他')
    sort_order = db.Column(db.Integer, default=0, comment='排序')


class DictEnergyType(db.Model):
    """能耗类型表（与 campus_carbon.sql 一致）"""
    __tablename__ = 'dict_energy_types'
    __table_args__ = {'comment': '能耗类型表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    code = db.Column(db.String(20), unique=True, nullable=False, comment='编码：electricity、water、gas')
    name = db.Column(db.String(50), nullable=False, comment='名称：电力、自来水、燃气')
    unit = db.Column(db.String(20), nullable=False, comment='单位：kWh、m³等')
    sort_order = db.Column(db.Integer, default=0, comment='排序')


class DictRecordSource(db.Model):
    """数据来源表（与 campus_carbon.sql 一致）"""
    __tablename__ = 'dict_record_sources'
    __table_args__ = {'comment': '数据来源表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    code = db.Column(db.String(20), unique=True, nullable=False, comment='编码：manual、import')
    name = db.Column(db.String(50), nullable=False, comment='名称：手工录入、批量导入')
    sort_order = db.Column(db.Integer, default=0, comment='排序')


class DictAlertType(db.Model):
    """预警类型表（与 campus_carbon.sql 一致）"""
    __tablename__ = 'dict_alert_types'
    __table_args__ = {'comment': '预警类型表'}
    id = db.Column(db.Integer, primary_key=True, comment='主键')
    code = db.Column(db.String(20), unique=True, nullable=False, comment='编码：overload、anomaly')
    name = db.Column(db.String(50), nullable=False, comment='名称：超标预警、异常预警')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
