"""为旧版 SQL 导入的库补齐 ORM 所需列（仅 ADD COLUMN，不删数据）。"""
from sqlalchemy import inspect, text

from app.extensions import db


def ensure_alerts_extended_columns():
    """campus_carbon.sql 中 alerts 无 title/rule_id/level/status/handle_remark 时补齐。"""
    insp = inspect(db.engine)
    if not insp.has_table('alerts'):
        return
    cols = {c['name'] for c in insp.get_columns('alerts')}
    alters = []
    if 'title' not in cols:
        alters.append(
            "ALTER TABLE `alerts` ADD COLUMN `title` VARCHAR(200) NULL COMMENT '预警标题' AFTER `id`"
        )
    if 'rule_id' not in cols:
        alters.append(
            "ALTER TABLE `alerts` ADD COLUMN `rule_id` INT NULL COMMENT '触发规则ID' AFTER `building_id`"
        )
    if 'level' not in cols:
        alters.append(
            "ALTER TABLE `alerts` ADD COLUMN `level` SMALLINT NULL DEFAULT 2 COMMENT '预警等级' AFTER `alert_type_id`"
        )
    if 'status' not in cols:
        alters.append(
            "ALTER TABLE `alerts` ADD COLUMN `status` SMALLINT NULL DEFAULT 0 COMMENT '状态' AFTER `is_handled`"
        )
    if 'handle_remark' not in cols:
        alters.append(
            "ALTER TABLE `alerts` ADD COLUMN `handle_remark` VARCHAR(500) NULL COMMENT '处理意见' AFTER `handled_by`"
        )
    for sql in alters:
        db.session.execute(text(sql))
    if alters:
        db.session.commit()
