"""文件上传 API"""
import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from app.utils.decorators import login_required

upload_bp = Blueprint('upload', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _ensure_upload_dir():
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    if upload_folder and not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    return upload_folder


@upload_bp.route('/image', methods=['POST'])
@login_required
def upload_image():
    """上传图片，返回存储路径/URL"""
    if 'file' not in request.files and 'image' not in request.files:
        return jsonify({'code': 400, 'msg': '未选择文件'}), 400
    file = request.files.get('file') or request.files.get('image')
    if not file or file.filename == '':
        return jsonify({'code': 400, 'msg': '未选择文件'}), 400
    if not allowed_file(file.filename):
        return jsonify({'code': 400, 'msg': '仅支持 png/jpg/jpeg/gif/webp/bmp 格式'}), 400

    upload_folder = _ensure_upload_dir()
    if not upload_folder:
        return jsonify({'code': 500, 'msg': '上传目录未配置'}), 500

    ext = file.filename.rsplit('.', 1)[1].lower()
    safe_name = f"{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join(upload_folder, safe_name)
    try:
        file.save(filepath)
    except OSError as e:
        return jsonify({'code': 500, 'msg': f'保存失败: {str(e)}'}), 500

    # 返回相对路径，供业务表存储；同时返回可访问的 URL
    rel_path = safe_name
    url = f"/api/upload/file/{rel_path}"
    return jsonify({'code': 0, 'data': {'path': rel_path, 'url': url}})


@upload_bp.route('/file/<path:filename>', methods=['GET'])
def get_uploaded_file(filename):
    """获取已上传的图片文件"""
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    if not upload_folder:
        return jsonify({'code': 404, 'msg': '未配置'}), 404
    # 防止路径穿越，只允许单层文件名
    safe = os.path.basename(filename)
    if safe != filename or '..' in filename:
        return jsonify({'code': 400, 'msg': '非法路径'}), 400
    if not os.path.exists(os.path.join(upload_folder, safe)):
        return jsonify({'code': 404, 'msg': '文件不存在'}), 404
    return send_from_directory(upload_folder, safe)
