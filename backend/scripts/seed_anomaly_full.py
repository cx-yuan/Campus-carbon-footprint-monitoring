"""
异常预警演示 + 各表补数（幂等：可重复执行）。
依赖 campus_carbon 基础数据（buildings 1/4/7/8、dict 主数据、users.id=1）。

运行（在 backend 目录）:
  python -m scripts.seed_anomaly_full

说明：Cursor 中 user-mysql-rw MCP 未注册 SQL 执行工具时，请用本脚本代替「MCP 执行」。
"""
from __future__ import annotations

import os
import sys
from datetime import date, datetime
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import inspect, text

from app import create_app
from app.extensions import db

DEMO_DATE = date(2026, 6, 1)
REMARK_TAG = "SEED_ANOMALY_DEMO"


def _exec(sql: str, **params):
    db.session.execute(text(sql), params)
    db.session.commit()


def _table_cols(table: str) -> set[str]:
    dbname = db.engine.url.database
    r = db.session.execute(
        text(
            """
            SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = :db AND TABLE_NAME = :t
            """
        ),
        {"db": dbname, "t": table},
    )
    return {row[0] for row in r}


def seed_dict_rows_fixed():
    inserts = [
        (
            "dict_alert_types",
            {"code": "seed_alert_x", "name": "种子-预警类型", "sort_order": 97},
        ),
        ("dict_area_types", {"code": "seed_area_x", "name": "种子-区域类型", "sort_order": 97}),
        (
            "dict_energy_types",
            {
                "code": "seed_steam_x",
                "name": "蒸汽(演示)",
                "unit": "GJ",
                "sort_order": 97,
            },
        ),
        ("dict_record_sources", {"code": "seed_src_x", "name": "种子-来源", "sort_order": 97}),
        ("dict_roles", {"code": "seed_role_x", "name": "种子-角色", "sort_order": 97}),
    ]
    for table, row in inserts:
        cols = _table_cols(table)
        if "code" not in cols:
            continue
        if db.session.execute(
            text(f"SELECT 1 FROM `{table}` WHERE code=:c LIMIT 1"), {"c": row["code"]}
        ).first():
            continue
        keys = [k for k in row if k in cols]
        vals = {k: row[k] for k in keys}
        if "is_active" in cols and "is_active" not in vals:
            keys.append("is_active")
            vals["is_active"] = 1
        klist = ", ".join(f"`{k}`" for k in keys)
        plist = ", ".join(f":{k}" for k in keys)
        db.session.execute(text(f"INSERT INTO `{table}` ({klist}) VALUES ({plist})"), vals)
    db.session.commit()


def seed_department_user_area():
    _exec(
        """
        INSERT INTO departments (name, code, parent_id, sort_order)
        SELECT '种子院系', 'SEED_DEPT', 1, 990 FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM departments WHERE code='SEED_DEPT')
        """
    )
    dept_id = db.session.execute(
        text("SELECT id FROM departments WHERE code='SEED_DEPT' LIMIT 1")
    ).scalar()
    _exec(
        """
        INSERT INTO buildings (name, code, department_id, floor_count, area_sqm, sort_order)
        SELECT '种子实验楼', 'SEED_B001', :did, 4, 3200.00, 990 FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM buildings WHERE code='SEED_B001')
        """,
        did=dept_id,
    )
    _exec(
        """
        INSERT INTO users (username, password, real_name, role_id, department_id, email, is_active)
        SELECT 'seed_demo', '123456', '种子只读用户', 3, :did, 'seed@demo.test', 1 FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM users WHERE username='seed_demo')
        """,
        did=dept_id,
    )
    _exec(
        """
        INSERT INTO campus_areas (name, code, area_type_id, sort_order)
        SELECT '种子演示区', 'SEED_AREA', 1, 990 FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM campus_areas WHERE code='SEED_AREA')
        """
    )
    aid = db.session.execute(
        text("SELECT id FROM campus_areas WHERE code='SEED_AREA' LIMIT 1")
    ).scalar()
    _exec(
        """
        INSERT INTO area_buildings (area_id, building_id)
        SELECT :aid, 1 FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM area_buildings WHERE area_id=:aid AND building_id=1)
        """,
        aid=aid,
    )


def seed_import_batch():
    if db.session.execute(
        text("SELECT 1 FROM import_batches WHERE filename=:f LIMIT 1"),
        {"f": "seed_demo_import.xlsx"},
    ).first():
        return
    db.session.execute(
        text(
            """
            INSERT INTO import_batches (filename, import_time, user_id, total_count, success_count, fail_count, status)
            VALUES ('seed_demo_import.xlsx', NOW(), 1, 5, 3, 2, 1)
            """
        )
    )
    db.session.commit()
    bid = db.session.execute(text("SELECT LAST_INSERT_ID()")).scalar()
    db.session.execute(
        text(
            """
            INSERT INTO import_batch_errors (batch_id, row_num, error_msg, raw_data)
            VALUES
            (:bid, 2, '楼栋编码不存在', '{"col":"B999"}'),
            (:bid, 4, '日期格式错误', '{}')
            """
        ),
        {"bid": bid},
    )
    db.session.commit()


def seed_energy_carbon():
    _exec(f"DELETE FROM energy_records WHERE remark = '{REMARK_TAG}'")
    rows = [
        (1, 1, Decimal("15000"), DEMO_DATE, 1, 1),
        (4, 2, Decimal("2500"), DEMO_DATE, 1, 1),
        (7, 3, Decimal("950"), DEMO_DATE, 1, 1),
        (8, 1, Decimal("45"), DEMO_DATE, 1, 1),
        (2, 1, Decimal("900"), DEMO_DATE, 2, 1),
    ]
    for building_id, etid, val, rdate, src, uid in rows:
        db.session.execute(
            text(
                """
                INSERT INTO energy_records
                (building_id, energy_type_id, value, record_date, source_id, created_by, audit_status, remark)
                VALUES (:b, :e, :v, :d, :s, :u, 1, :r)
                """
            ),
            {
                "b": building_id,
                "e": etid,
                "v": val,
                "d": rdate,
                "s": src,
                "u": uid,
                "r": REMARK_TAG,
            },
        )
    db.session.commit()

    db.session.execute(
        text(
            """
            DELETE FROM carbon_records
            WHERE record_date = :d
              AND (building_id, energy_type_id) IN ((1,1),(4,2),(7,3),(8,1),(2,1))
            """
        ),
        {"d": DEMO_DATE},
    )
    db.session.commit()
    fac = {
        1: Decimal("0.5839"),
        2: Decimal("0.329"),
        3: Decimal("2.2"),
    }
    for building_id, etid, val, _, _, _ in rows:
        cv = (val * fac[etid]).quantize(Decimal("0.0001"))
        db.session.execute(
            text(
                """
                INSERT INTO carbon_records (building_id, energy_type_id, energy_value, carbon_value, record_date)
                VALUES (:b, :e, :ev, :cv, :d)
                """
            ),
            {"b": building_id, "e": etid, "ev": val, "cv": cv, "d": DEMO_DATE},
        )
    db.session.commit()


def seed_carbon_factor_template():
    if not db.session.execute(
        text("SELECT 1 FROM carbon_factors WHERE remark='SEED_V2' LIMIT 1")
    ).first():
        db.session.execute(
            text(
                """
                INSERT INTO carbon_factors
                (name, energy_type_id, factor, unit, source, effective_date, is_active, version, remark)
                VALUES ('电力因子V2(种子)', 1, 0.590000, 'kWh', '演示', '2026-06-01', 1, 2, 'SEED_V2')
                """
            )
        )
    if not db.session.execute(
        text("SELECT 1 FROM reduction_templates WHERE code='seed_cool_roof' LIMIT 1")
    ).first():
        db.session.execute(
            text(
                """
                INSERT INTO reduction_templates
                (name, code, energy_type_id, default_save_rate, description, sort_order)
                VALUES ('屋顶绿化降温(种子)', 'seed_cool_roof', 1, 12.50, '降低空调负荷', 99)
                """
            )
        )
    db.session.commit()


def seed_system_config():
    _exec(
        """
        INSERT INTO system_config (config_key, config_value, description)
        SELECT 'seed_anomaly_demo', '1', '种子脚本写入的演示开关' FROM DUAL
        WHERE NOT EXISTS (SELECT 1 FROM system_config WHERE config_key='seed_anomaly_demo')
        """
    )


def seed_operation_logs():
    if not inspect(db.engine).has_table("operation_logs"):
        return
    if db.session.execute(
        text("SELECT 1 FROM operation_logs WHERE detail LIKE '%SEED_DEMO_LOG%' LIMIT 1")
    ).first():
        return
    db.session.execute(
        text(
            """
            INSERT INTO operation_logs (user_id, action, module, target_id, detail, ip)
            VALUES (1, 'create', 'analysis', NULL, 'SEED_DEMO_LOG: 触发异常检测演示', '127.0.0.1')
            """
        )
    )
    db.session.commit()


def seed_warning_rule():
    if not inspect(db.engine).has_table("warning_rules"):
        return
    if db.session.execute(
        text("SELECT 1 FROM warning_rules WHERE name='SEED-单日电力突增' LIMIT 1")
    ).first():
        return
    db.session.execute(
        text(
            """
            INSERT INTO warning_rules
            (name, rule_type, scope_type, building_id, energy_type_id, threshold_value, compare_op,
             consecutive_count, level, is_active, sort_order, remark)
            VALUES
            ('SEED-单日电力突增', 'threshold', 'specific', 2, 1, 800.0000, 'gt', 1, 3, 1, 5, '种子规则-用于异常页展示')
            """
        )
    )
    db.session.commit()


def seed_today_demo():
    """写入「当天」高能耗 + 当日预警，便于直接点「执行检测」也能出数。"""
    from datetime import date as date_cls

    today = date_cls.today()
    tag = "SEED_TODAY_SPIKE"
    db.session.execute(text("DELETE FROM energy_records WHERE remark = :t"), {"t": tag})
    db.session.commit()
    db.session.execute(
        text(
            """
            INSERT INTO energy_records
            (building_id, energy_type_id, value, record_date, source_id, created_by, audit_status, remark)
            VALUES (1, 1, 15000, :d, 1, 1, 1, :t)
            """
        ),
        {"d": today, "t": tag},
    )
    db.session.commit()

    cols = _table_cols("alerts")
    if not cols or "message" not in cols:
        return
    db.session.execute(text("DELETE FROM alerts WHERE message LIKE '%【演示-当日预警】%'"))
    payloads = [
        {
            "building_id": 1,
            "alert_type_id": 2,
            "message": "【演示-当日预警】第一教学楼用电突增（种子数据）",
            "threshold": Decimal("12000"),
            "actual_value": Decimal("15000"),
            "alert_date": today,
        },
        {
            "building_id": 2,
            "alert_type_id": 1,
            "message": "【演示-当日预警】第二教学楼用量超标（种子数据）",
            "threshold": Decimal("800"),
            "actual_value": Decimal("1200"),
            "alert_date": today,
        },
    ]
    for payload in payloads:
        keys = []
        vals = {}
        if "title" in cols:
            keys.append("title")
            vals["title"] = payload["message"][:50]
        for k in (
            "building_id",
            "alert_type_id",
            "message",
            "threshold",
            "actual_value",
            "alert_date",
        ):
            if k in cols:
                keys.append(k)
                vals[k] = payload[k]
        if "rule_id" in cols:
            keys.append("rule_id")
            vals["rule_id"] = None
        if "level" in cols:
            keys.append("level")
            vals["level"] = 3
        if "is_handled" in cols:
            keys.append("is_handled")
            vals["is_handled"] = 0
        if "status" in cols:
            keys.append("status")
            vals["status"] = 0
        if "handled_at" in cols:
            keys.append("handled_at")
            vals["handled_at"] = None
        if "handled_by" in cols:
            keys.append("handled_by")
            vals["handled_by"] = None
        if "handle_remark" in cols:
            keys.append("handle_remark")
            vals["handle_remark"] = None
        if "created_at" in cols:
            keys.append("created_at")
            vals["created_at"] = datetime.utcnow()
        ksql = ", ".join(f"`{k}`" for k in keys)
        psql = ", ".join(f":{k}" for k in keys)
        db.session.execute(text(f"INSERT INTO alerts ({ksql}) VALUES ({psql})"), vals)
    db.session.commit()


def seed_alerts():
    cols = _table_cols("alerts")
    if not cols:
        return
    db.session.execute(text("DELETE FROM alerts WHERE message LIKE '%【种子演示】%'"))
    base = {
        "building_id": 1,
        "alert_type_id": 2,
        "message": "【种子演示】异常预警：用量偏离历史区间",
        "threshold": Decimal("500"),
        "actual_value": Decimal("920"),
        "alert_date": DEMO_DATE,
    }
    row2 = {
        "building_id": 7,
        "alert_type_id": 1,
        "message": "【种子演示】超标预警：食堂燃气接近上限",
        "threshold": Decimal("800"),
        "actual_value": Decimal("950"),
        "alert_date": DEMO_DATE,
    }
    for payload in (base, row2):
        keys = []
        vals = {}
        if "title" in cols:
            keys.append("title")
            vals["title"] = payload["message"][:50]
        for k in (
            "building_id",
            "alert_type_id",
            "message",
            "threshold",
            "actual_value",
            "alert_date",
        ):
            if k in cols:
                keys.append(k)
                vals[k] = payload[k]
        if "rule_id" in cols:
            keys.append("rule_id")
            vals["rule_id"] = None
        if "level" in cols:
            keys.append("level")
            vals["level"] = 3
        if "is_handled" in cols:
            keys.append("is_handled")
            vals["is_handled"] = 0
        if "status" in cols:
            keys.append("status")
            vals["status"] = 0
        if "handled_at" in cols:
            keys.append("handled_at")
            vals["handled_at"] = None
        if "handled_by" in cols:
            keys.append("handled_by")
            vals["handled_by"] = None
        if "handle_remark" in cols:
            keys.append("handle_remark")
            vals["handle_remark"] = None
        if "created_at" in cols:
            keys.append("created_at")
            vals["created_at"] = datetime.utcnow()
        ksql = ", ".join(f"`{k}`" for k in keys)
        psql = ", ".join(f":{k}" for k in keys)
        db.session.execute(text(f"INSERT INTO alerts ({ksql}) VALUES ({psql})"), vals)
    db.session.commit()


def main():
    app = create_app(os.getenv("FLASK_ENV", "development"))
    with app.app_context():
        seed_dict_rows_fixed()
        seed_department_user_area()
        seed_import_batch()
        seed_energy_carbon()
        seed_carbon_factor_template()
        seed_system_config()
        seed_operation_logs()
        seed_warning_rule()
        seed_alerts()
        seed_today_demo()
        print("seed_anomaly_full: 完成（含异常相关能耗/预警/各表补数）")


if __name__ == "__main__":
    main()
