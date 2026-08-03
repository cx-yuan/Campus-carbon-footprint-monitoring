#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成完整测试数据，图片字段使用可显示的网络 URL"""
import os
import sys
from datetime import date, timedelta
from decimal import Decimal

# 添加项目根目录
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 网络图片 URL（placehold.co 稳定可访问）
IMG = {
    'area_teach': 'https://placehold.co/400x300/a8d8ea/303133?text=Teaching',
    'area_dorm': 'https://placehold.co/400x300/7fb3d3/ffffff?text=Dormitory',
    'area_canteen': 'https://placehold.co/400x300/5a9bc4/ffffff?text=Canteen',
    'area_transport': 'https://placehold.co/400x300/3d7a9e/ffffff?text=Transport',
    'building_teach': 'https://placehold.co/400x300/87ceeb/303133?text=Building',
    'building_dorm': 'https://placehold.co/400x300/7fb3d3/ffffff?text=Dorm',
    'building_other': 'https://placehold.co/400x300/5a9bc4/ffffff?text=Campus',
    'floor_plan': 'https://placehold.co/600x400/7fb3d3/ffffff?text=FloorPlan',
    'led_cover': 'https://placehold.co/500x350/87ceeb/303133?text=LED',
    'led_before': 'https://placehold.co/400x300/909399/ffffff?text=Before',
    'led_after': 'https://placehold.co/400x300/5a9bc4/ffffff?text=After',
    'ac_cover': 'https://placehold.co/500x350/7fb3d3/ffffff?text=AC',
    'pv_cover': 'https://placehold.co/500x350/5a9bc4/ffffff?text=PV',
}


def run():
    from app import create_app
    from app.extensions import db
    from app.models import (
        Department, User, CampusArea, Building, AreaBuilding,
        EnergyRecord, CarbonRecord, CarbonFactor, Alert,
        DictRole, DictAreaType, DictEnergyType, DictRecordSource, DictAlertType,
        ReductionTemplate,
    )

    app = create_app(os.getenv('FLASK_ENV', 'development'))
    with app.app_context():
        # 确保基础数据存在
        if Department.query.filter_by(code='DEFAULT').first() is None:
            db.session.add(Department(name='默认院系', code='DEFAULT', sort_order=0))
            db.session.commit()

        # 院系
        depts_data = [
            ('计算机学院', 'CS'),
            ('机械工程学院', 'ME'),
            ('电气工程学院', 'EE'),
            ('建筑学院', 'ARCH'),
            ('后勤管理处', 'LOG'),
        ]
        dept_map = {}
        default_dept = Department.query.filter_by(code='DEFAULT').first()
        for name, code in depts_data:
            d = Department.query.filter_by(code=code).first()
            if not d:
                d = Department(name=name, code=code, parent_id=default_dept.id if default_dept else None, sort_order=len(dept_map) + 1)
                db.session.add(d)
                db.session.flush()
            dept_map[code] = d.id

        # 用户
        admin_role = DictRole.query.filter_by(code='admin').first()
        dept_role = DictRole.query.filter_by(code='department').first()
        user_role = DictRole.query.filter_by(code='user').first()
        if User.query.filter_by(username='dept_admin').first() is None and dept_role and dept_map.get('CS'):
            db.session.add(User(username='dept_admin', password='123456', real_name='院系管理员', role_id=dept_role.id, department_id=dept_map['CS'], email='dept@campus.edu'))
        if User.query.filter_by(username='viewer').first() is None and user_role:
            db.session.add(User(username='viewer', password='123456', real_name='查看用户', role_id=user_role.id, department_id=None, email='viewer@campus.edu'))

        # 区域（含封面图）
        area_types = {at.code: at.id for at in DictAreaType.query.all()}
        areas_data = [
            ('东区教学区', 'EAST_TEACH', 'teaching', IMG['area_teach'], '东区教学楼群'),
            ('西区宿舍区', 'WEST_DORM', 'dormitory', IMG['area_dorm'], '西区学生宿舍'),
            ('第一食堂', 'CANTEEN1', 'canteen', IMG['area_canteen'], '主食堂'),
            ('校园交通', 'TRANSPORT', 'transport', IMG['area_transport'], '校车、充电桩等'),
        ]
        area_map = {}
        for name, code, at_code, cover, desc in areas_data:
            a = CampusArea.query.filter_by(code=code).first()
            if not a:
                a = CampusArea(name=name, code=code, area_type_id=area_types.get(at_code, 1), cover_image=cover, description=desc, sort_order=len(area_map) + 1)
                db.session.add(a)
                db.session.flush()
            area_map[code] = a.id

        # 楼栋（含封面图、平面图）
        buildings_data = [
            ('第一教学楼', 'B001', 'CS', 6, 8500, IMG['building_teach'], IMG['floor_plan']),
            ('第二教学楼', 'B002', 'CS', 5, 7200, IMG['building_teach'], IMG['floor_plan']),
            ('实验楼A', 'B003', 'CS', 4, 5200, IMG['building_other'], None),
            ('男生宿舍1号楼', 'B101', 'ME', 8, 12000, IMG['building_dorm'], None),
            ('男生宿舍2号楼', 'B102', 'ME', 8, 11500, IMG['building_dorm'], None),
            ('女生宿舍1号楼', 'B201', 'EE', 8, 11800, IMG['building_dorm'], None),
            ('第一食堂主楼', 'B301', 'LOG', 3, 4500, IMG['building_other'], None),
            ('行政楼', 'B401', 'ARCH', 5, 6800, IMG['building_other'], None),
            ('图书馆', 'B501', 'CS', 6, 9500, IMG['building_teach'], IMG['floor_plan']),
        ]
        building_map = {}
        for name, code, dept_code, floors, area, cover, floor_plan in buildings_data:
            b = Building.query.filter_by(code=code).first()
            if not b:
                dept_id = dept_map.get(dept_code, default_dept.id if default_dept else 1)
                b = Building(name=name, code=code, department_id=dept_id, floor_count=floors, area_sqm=Decimal(str(area)), cover_image=cover, floor_plan=floor_plan, sort_order=len(building_map) + 1)
                db.session.add(b)
                db.session.flush()
            building_map[code] = b.id

        # 区域-楼栋关联
        area_building_links = [
            ('EAST_TEACH', ['B001', 'B002', 'B003', 'B501']),
            ('WEST_DORM', ['B101', 'B102', 'B201']),
            ('CANTEEN1', ['B301']),
            ('TRANSPORT', ['B401']),
        ]
        for area_code, b_codes in area_building_links:
            aid = area_map.get(area_code)
            if not aid:
                continue
            for bc in b_codes:
                bid = building_map.get(bc)
                if bid and not AreaBuilding.query.filter_by(area_id=aid, building_id=bid).first():
                    db.session.add(AreaBuilding(area_id=aid, building_id=bid))

        # 能耗记录（近3个月，含电、水、气）
        source_manual = DictRecordSource.query.filter_by(code='manual').first()
        source_import = DictRecordSource.query.filter_by(code='import').first()
        energy_types = {et.code: et.id for et in DictEnergyType.query.all()}
        today = date.today()
        if EnergyRecord.query.count() < 50:  # 避免重复大量插入
            import random
            for i in range(90):  # 90天
                d = today - timedelta(days=i)
                for code, bid in building_map.items():
                    if random.random() > 0.6:  # 约40%概率有记录
                        continue
                    for et_code, et_id in energy_types.items():
                        if random.random() > 0.5:
                            continue
                        base = {'electricity': 800, 'water': 50, 'gas': 20}[et_code]
                        val = base * (0.7 + random.random() * 0.6)
                        er = EnergyRecord(building_id=bid, energy_type_id=et_id, value=Decimal(str(round(val, 2))), record_date=d, source_id=(source_manual.id if source_manual else 1), created_by=1)
                        db.session.add(er)

        db.session.commit()

        # 碳足迹重算
        from app.services.carbon_calculator import recalc_batch
        CarbonRecord.query.delete()
        recalc_batch(EnergyRecord.query.all())
        db.session.commit()

        # 减排方案模板图片
        elec_type = DictEnergyType.query.filter_by(code='electricity').first()
        if elec_type:
            for tpl in ReductionTemplate.query.filter_by(energy_type_id=elec_type.id).all():
                if tpl.code == 'led' and not tpl.cover_image:
                    tpl.cover_image = IMG['led_cover']
                    tpl.before_image = IMG['led_before']
                    tpl.after_image = IMG['led_after']
                elif tpl.code == 'ac' and not tpl.cover_image:
                    tpl.cover_image = IMG['ac_cover']
                elif tpl.code == 'pv' and not tpl.cover_image:
                    tpl.cover_image = IMG['pv_cover']

        # 预警记录
        alert_overload = DictAlertType.query.filter_by(code='overload').first()
        alert_anomaly = DictAlertType.query.filter_by(code='anomaly').first()
        if Alert.query.count() < 5 and alert_overload and building_map:
            for code in ['B001', 'B101']:
                bid = building_map.get(code)
                if bid and not Alert.query.filter_by(building_id=bid, alert_date=today).first():
                    db.session.add(Alert(building_id=bid, alert_type_id=alert_overload.id, message=f'{code} 本月用电量超标', threshold=5000, actual_value=5800, alert_date=today, is_handled=0))

        db.session.commit()
        print('测试数据生成完成')
        print(f'  - 院系: {Department.query.count()}')
        print(f'  - 用户: {User.query.count()}')
        print(f'  - 区域: {CampusArea.query.count()}')
        print(f'  - 楼栋: {Building.query.count()}')
        print(f'  - 能耗记录: {EnergyRecord.query.count()}')
        print(f'  - 碳排放记录: {CarbonRecord.query.count()}')
        print(f'  - 预警: {Alert.query.count()}')


if __name__ == '__main__':
    run()
