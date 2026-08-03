from flask import Flask
from flask_session import Session
from app.config import config
from app.extensions import db, migrate, cors


def create_app(config_name=None):
    if config_name is None:
        config_name = 'development'
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    Session(app)
    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app, supports_credentials=True, origins=['http://localhost:5173', 'http://127.0.0.1:5173'])
    register_blueprints(app)
    with app.app_context():
        try:
            from app.utils.schema_patch import ensure_alerts_extended_columns

            ensure_alerts_extended_columns()
        except Exception:
            pass
    return app


def register_blueprints(app):
    from app.api.auth import auth_bp
    from app.api.dict_api import dict_bp
    from app.api.campus import campus_bp
    from app.api.energy import energy_bp
    from app.api.carbon import carbon_bp
    from app.api.analysis import analysis_bp
    from app.api.warning_rules import warning_rules_bp
    from app.api.reports import reports_bp
    from app.api.upload import upload_bp
    from app.api.query import query_bp
    from app.api.users import users_bp
    from app.api.factors import factors_bp
    from app.api.import_batches import import_batches_bp
    from app.api.audit import audit_bp
    from app.api.system_config import config_bp
    from app.api.dict_manage import dict_manage_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(dict_bp, url_prefix='/api/dict')
    app.register_blueprint(campus_bp, url_prefix='/api/campus')
    app.register_blueprint(energy_bp, url_prefix='/api/energy')
    app.register_blueprint(carbon_bp, url_prefix='/api/carbon')
    app.register_blueprint(analysis_bp, url_prefix='/api/analysis')
    app.register_blueprint(warning_rules_bp, url_prefix='/api/analysis/warning-rules')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(upload_bp, url_prefix='/api/upload')
    app.register_blueprint(query_bp, url_prefix='/api/query')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(factors_bp, url_prefix='/api/factors')
    app.register_blueprint(import_batches_bp, url_prefix='/api/import-batches')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    app.register_blueprint(config_bp, url_prefix='/api/system/config')
    app.register_blueprint(dict_manage_bp, url_prefix='/api/system/dicts')
