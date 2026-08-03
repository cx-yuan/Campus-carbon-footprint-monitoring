"""能耗数据导入服务：预校验 + 批次管理"""
import io
import json
from datetime import datetime
from app.extensions import db
from app.models import (
    EnergyRecord, Building, DictEnergyType, DictRecordSource,
    ImportBatch, ImportBatchError,
)


def parse_date(s):
    """解析日期，支持 YYYY-MM-DD、YYYY/MM/DD、Excel 数字日期"""
    if s is None or str(s).strip() == '':
        return None
    s = str(s).strip()
    for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%Y%m%d'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    if isinstance(s, (int, float)):
        try:
            return datetime.fromordinal(datetime(1899, 12, 30).toordinal() + int(float(s))).date()
        except (ValueError, OverflowError):
            pass
    return None


def _normalize_columns(df):
    """统一列名为英文小写"""
    col_map = {
        '楼栋编码': 'building_code', 'building_code': 'building_code',
        '记录日期': 'record_date', 'record_date': 'record_date',
        '能耗类型': 'energy_type_code', '能耗类型编码': 'energy_type_code',
        'energy_type_code': 'energy_type_code',
        '用量': 'value', 'value': 'value',
    }
    new_cols = {}
    for c in df.columns:
        cstr = str(c).strip()
        new_cols[c] = col_map.get(cstr, cstr.lower().replace(' ', '_'))
    return df.rename(columns=new_cols)


def prevalidate_file(file_content, filename, allowed_building_ids=None):
    """
    导入前预校验，不落库。
    返回：{ ok, total, valid_count, invalid_count, valid_rows, errors }
    valid_rows: 通过校验的行 [{row_num, building_id, energy_type_id, value, record_date}, ...]
    errors: [{row_num, error_msg, raw}, ...]
    """
    import pandas as pd
    fn = (filename or '').lower()
    if fn.endswith('.xlsx') or fn.endswith('.xls'):
        df = pd.read_excel(io.BytesIO(file_content), header=0)
    elif fn.endswith('.csv'):
        try:
            df = pd.read_csv(io.BytesIO(file_content), encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(io.BytesIO(file_content), encoding='gbk')
    else:
        return {'ok': False, 'msg': '仅支持 Excel 或 CSV', 'total': 0, 'valid_count': 0, 'invalid_count': 0, 'valid_rows': [], 'errors': []}

    df = _normalize_columns(df)
    required = ['building_code', 'record_date', 'energy_type_code', 'value']
    for r in required:
        if r not in df.columns:
            return {'ok': False, 'msg': f'缺少必要列：{r}', 'total': 0, 'valid_count': 0, 'invalid_count': 0, 'valid_rows': [], 'errors': []}

    if allowed_building_ids is not None and len(allowed_building_ids) == 0:
        return {'ok': False, 'msg': '无权限导入', 'total': 0, 'valid_count': 0, 'invalid_count': 0, 'valid_rows': [], 'errors': []}

    buildings = {str(b.code).strip().upper(): b.id for b in Building.query.all()}
    if allowed_building_ids is not None:
        buildings = {k: v for k, v in buildings.items() if v in allowed_building_ids}
    energy_types = {t.code.lower(): t.id for t in DictEnergyType.query.all()}

    # 用于重复校验：同文件内 (building_id, energy_type_id, record_date)
    seen_keys = set()
    # 库内已存在：(building_id, energy_type_id, record_date)
    existing_keys = {
        (r.building_id, r.energy_type_id, r.record_date)
        for r in EnergyRecord.query.with_entities(
            EnergyRecord.building_id, EnergyRecord.energy_type_id, EnergyRecord.record_date
        ).all()
    }

    valid_rows = []
    errors = []
    for idx, row in df.iterrows():
        row_num = idx + 2
        raw = {str(k): str(v) for k, v in row.items()}

        code = str(row.get('building_code', '')).strip()
        if not code:
            errors.append({'row_num': row_num, 'error_msg': '楼栋编码为空', 'raw': raw})
            continue
        building_id = buildings.get(code.upper())
        if not building_id:
            errors.append({'row_num': row_num, 'error_msg': f'楼栋编码 {code} 不存在', 'raw': raw})
            continue

        date_val = parse_date(row.get('record_date'))
        if not date_val:
            errors.append({'row_num': row_num, 'error_msg': '日期格式错误', 'raw': raw})
            continue

        et_code = str(row.get('energy_type_code', '')).strip().lower()
        energy_type_id = energy_types.get(et_code)
        if not energy_type_id:
            errors.append({'row_num': row_num, 'error_msg': f'能耗类型 {et_code} 不存在', 'raw': raw})
            continue

        try:
            value = float(row.get('value', 0))
            if value < 0:
                errors.append({'row_num': row_num, 'error_msg': '用量不能为负', 'raw': raw})
                continue
        except (ValueError, TypeError):
            errors.append({'row_num': row_num, 'error_msg': '用量格式错误', 'raw': raw})
            continue

        key = (building_id, energy_type_id, date_val)
        if key in seen_keys:
            errors.append({'row_num': row_num, 'error_msg': '本文件中存在重复记录（同楼栋、同类型、同日期）', 'raw': raw})
            continue
        seen_keys.add(key)

        if key in existing_keys:
            errors.append({'row_num': row_num, 'error_msg': '系统中已存在相同记录（同楼栋、同类型、同日期）', 'raw': raw})
            continue

        valid_rows.append({
            'row_num': row_num,
            'building_id': building_id,
            'energy_type_id': energy_type_id,
            'value': value,
            'record_date': date_val,
        })

    total = len(df)
    valid_count = len(valid_rows)
    invalid_count = len(errors)
    return {
        'ok': True,
        'total': total,
        'valid_count': valid_count,
        'invalid_count': invalid_count,
        'valid_rows': valid_rows,
        'errors': errors[:100],
    }


def import_valid_rows(valid_rows, filename, user_id=None, allowed_building_ids=None):
    """
    将预校验通过的 valid_rows 导入数据库，创建批次记录。
    返回：{ ok, batch_id, success, fail, errors }
    """
    if not valid_rows:
        return {'ok': False, 'msg': '无有效数据', 'batch_id': None, 'success': 0, 'fail': 0, 'errors': []}

    source_import = DictRecordSource.query.filter_by(code='import').first()
    source_id = source_import.id if source_import else 1

    batch = ImportBatch(
        filename=filename or 'unknown',
        import_time=datetime.utcnow(),
        user_id=user_id,
        total_count=len(valid_rows),
        success_count=0,
        fail_count=0,
        status=0,
    )
    db.session.add(batch)
    db.session.flush()

    # 再次校验：可能并发导致重复
    success = 0
    errors = []
    for item in valid_rows:
        key = (item['building_id'], item['energy_type_id'], item['record_date'])
        exists = EnergyRecord.query.filter_by(
            building_id=item['building_id'],
            energy_type_id=item['energy_type_id'],
            record_date=item['record_date'],
        ).first()
        if exists:
            err = ImportBatchError(batch_id=batch.id, row_num=item['row_num'], error_msg='记录已存在（并发冲突）', raw_data=json.dumps(item))
            db.session.add(err)
            errors.append({'row_num': item['row_num'], 'error_msg': '记录已存在'})
            continue
        if allowed_building_ids is not None and item['building_id'] not in allowed_building_ids:
            err = ImportBatchError(batch_id=batch.id, row_num=item['row_num'], error_msg='无权限导入该楼栋', raw_data=json.dumps(item))
            db.session.add(err)
            errors.append({'row_num': item['row_num'], 'error_msg': '无权限'})
            continue
        rec = EnergyRecord(
            building_id=item['building_id'],
            energy_type_id=item['energy_type_id'],
            value=item['value'],
            record_date=item['record_date'],
            source_id=source_id,
            audit_status=0,
            import_batch_id=batch.id,
            created_by=user_id,
        )
        db.session.add(rec)
        success += 1

    batch.success_count = success
    batch.fail_count = len(valid_rows) - success
    batch.status = 2 if batch.fail_count == 0 else (1 if success > 0 else 0)
    db.session.commit()
    return {'ok': True, 'batch_id': batch.id, 'success': success, 'fail': batch.fail_count, 'errors': errors[:50]}


def import_from_excel(file_content, user_id=None, allowed_building_ids=None, filename='import.xlsx'):
    """兼容旧接口：直接导入（先预校验再导入有效行）"""
    result = prevalidate_file(file_content, filename, allowed_building_ids)
    if not result.get('ok') or not result.get('valid_rows'):
        err_list = [f"第{e.get('row_num')}行：{e.get('error_msg', str(e))}" for e in result.get('errors', [])]
        return {
            'ok': result.get('ok', False),
            'msg': result.get('msg', f"预校验发现 {result.get('invalid_count', 0)} 条错误"),
            'success': 0,
            'fail': result.get('invalid_count', 0) + result.get('valid_count', 0),
            'errors': err_list,
            'prevalidate': result,
        }
    imp = import_valid_rows(result['valid_rows'], filename, user_id, allowed_building_ids)
    err_list = [f"第{e.get('row_num')}行：{e.get('error_msg', '')}" for e in imp.get('errors', [])]
    return {
        'ok': imp['ok'],
        'msg': f"成功导入 {imp['success']} 条，失败 {imp['fail']} 条",
        'success': imp['success'],
        'fail': imp['fail'],
        'errors': err_list,
        'batch_id': imp.get('batch_id'),
        'prevalidate': result,
    }


def import_from_csv(file_content, user_id=None, allowed_building_ids=None, filename='import.csv'):
    """兼容旧接口"""
    return import_from_excel(file_content, user_id, allowed_building_ids, filename)
