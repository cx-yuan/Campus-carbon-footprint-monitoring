"""系统配置 API"""
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import SystemConfig
from app.utils.decorators import login_required, role_required, require_write

config_bp = Blueprint('system_config', __name__)

# 预定义配置项（用于前端表单与校验）
CONFIG_KEYS = {
    'site_name': {'label': '站点名称', 'type': 'text'},
    'site_logo': {'label': '站点Logo', 'type': 'text'},
    'page_size_default': {'label': '默认分页大小', 'type': 'number'},
    'theme_primary_color': {'label': '主题主色', 'type': 'text'},
    'carbon_unit_default': {'label': '默认碳排放单位', 'type': 'text'},
    'alert_threshold_default': {'label': '预警默认阈值', 'type': 'text'},
}


@config_bp.route('', methods=['GET'])
@login_required
def get_config():
    """获取全部配置（key-value）"""
    items = SystemConfig.query.all()
    data = {c.config_key: c.config_value for c in items}
    # 补充预定义项的默认值
    for k, meta in CONFIG_KEYS.items():
        if k not in data:
            data[k] = _default_value(k)
    return jsonify({'code': 0, 'data': data})


@config_bp.route('', methods=['PUT'])
@login_required
@require_write
@role_required('admin')
def update_config():
    """批量更新配置"""
    data = request.get_json() or {}
    for k, v in data.items():
        if k not in CONFIG_KEYS:
            continue
        c = SystemConfig.query.filter_by(config_key=k).first()
        val_str = str(v) if v is not None else ''
        if c:
            c.config_value = val_str
        else:
            meta = CONFIG_KEYS.get(k, {})
            c = SystemConfig(config_key=k, config_value=val_str, description=meta.get('label', ''))
            db.session.add(c)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '保存成功'})


def _default_value(key):
    defaults = {
        'site_name': '校园碳足迹监测平台',
        'site_logo': '',
        'page_size_default': '20',
        'theme_primary_color': '#a8d8ea',
        'carbon_unit_default': 'kgCO2',
        'alert_threshold_default': '1.3',
    }
    return defaults.get(key, '')
