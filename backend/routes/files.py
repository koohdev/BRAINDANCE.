import os
import time
import subprocess
from flask import Blueprint, jsonify, request, send_file

files_bp = Blueprint('files', __name__)

DOWNLOADS_DIR = os.path.join(os.path.expanduser('~'), 'Downloads')
DROPPED_DIR = os.path.join(DOWNLOADS_DIR, 'LOCAL WI-FI DROPPED')
recent_uploads = []

MEDIA_EXT = {
    'photos':   {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.heic', '.heif', '.tiff', '.tif', '.avif'},
    'videos':   {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.ts', '.3gp', '.mpg', '.mpeg'},
    'archives': {'.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.tar.gz', '.tar.bz2', '.iso', '.cab'},
}

MEDIA_SCAN_DIRS = [
    os.path.join(os.path.expanduser('~'), 'Pictures'),
    os.path.join(os.path.expanduser('~'), 'Videos'),
    os.path.join(os.path.expanduser('~'), 'Downloads'),
    os.path.join(os.path.expanduser('~'), 'Desktop'),
    os.path.join(os.path.expanduser('~'), 'Documents'),
]

def format_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{round(size_bytes / 1024, 1)} KB"
    else:
        return f"{round(size_bytes / (1024 * 1024), 1)} MB"

@files_bp.route('/api/airdrop/reveal', methods=['POST'])
def reveal_file():
    data = request.get_json()
    path = data.get('path')
    if not path or not os.path.exists(path):
        return jsonify({'status': 'error', 'message': 'File not found'}), 400
    try:
        # Launch explorer and highlight the file
        subprocess.Popen(f'explorer.exe /select,"{path}"')
        return jsonify({'status': 'success', 'message': 'Revealed in Windows Explorer.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@files_bp.route('/api/files/list', methods=['GET'])
def list_files():
    path = request.args.get('path', '')
    if not path:
        path = os.path.expanduser('~')
    path = os.path.abspath(path)
    if not os.path.exists(path) or not os.path.isdir(path):
        return jsonify({'status': 'error', 'message': 'Directory not found'}), 400
    try:
        items = []
        for entry in os.scandir(path):
            try:
                if entry.name.startswith('.'):
                    continue
                is_dir = entry.is_dir()
                stat = entry.stat()
                items.append({
                    'name': entry.name,
                    'is_dir': is_dir,
                    'size': format_size(stat.st_size) if not is_dir else '',
                    'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(stat.st_mtime)),
                    'path': entry.path
                })
            except Exception:
                continue
        items = sorted(items, key=lambda x: (not x['is_dir'], x['name'].lower()))
        parent = os.path.dirname(path) if path != os.path.dirname(path) else ''
        return jsonify({
            'current_path': path,
            'parent_path': parent,
            'items': items,
            'status': 'success'
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@files_bp.route('/api/files/download', methods=['GET'])
def download_file():
    path = request.args.get('path', '')
    if not path or not os.path.exists(path) or os.path.isdir(path):
        return jsonify({'status': 'error', 'message': 'File not found'}), 400
    try:
        return send_file(path, as_attachment=True)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@files_bp.route('/api/files/media', methods=['GET'])
def list_media_files():
    media_type = request.args.get('type', 'photos')  # 'photos' | 'videos' | 'archives'
    allowed_exts = MEDIA_EXT.get(media_type, MEDIA_EXT['photos'])
    results = []
    for scan_dir in MEDIA_SCAN_DIRS:
        if not os.path.isdir(scan_dir):
            continue
        try:
            for root, dirs, files in os.walk(scan_dir):
                # Skip hidden / system dirs
                dirs[:] = [d for d in dirs if not d.startswith('.') and d.upper() not in ('APPDATA', 'TEMP', 'TMP')]
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in allowed_exts:
                        fpath = os.path.join(root, fname)
                        try:
                            stat = os.stat(fpath)
                            results.append({
                                'name': fname,
                                'path': fpath,
                                'size': format_size(stat.st_size),
                                'mtime': time.strftime('%Y-%m-%d %H:%M', time.localtime(stat.st_mtime)),
                                'mtime_ts': stat.st_mtime,
                            })
                        except Exception:
                            continue
        except Exception:
            continue
    # Sort newest first, cap at 100
    results.sort(key=lambda x: x['mtime_ts'], reverse=True)
    for r in results:
        del r['mtime_ts']  # not needed on the client
    return jsonify({'status': 'success', 'type': media_type, 'count': len(results[:100]), 'files': results[:100]}), 200

@files_bp.route('/api/airdrop/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file part in request'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No selected file'}), 400
        
    if file:
        filename = os.path.basename(file.filename)
        if not filename:
            filename = "uploaded_file"
            
        # Ensure LOCAL WI-FI DROPPED folder exists
        if not os.path.exists(DROPPED_DIR):
            os.makedirs(DROPPED_DIR)
            
        dest_path = os.path.join(DROPPED_DIR, filename)
        base, ext = os.path.splitext(filename)
        counter = 1
        while os.path.exists(dest_path):
            dest_path = os.path.join(DROPPED_DIR, f"{base}_{counter}{ext}")
            counter += 1
            
        file.save(dest_path)
        size_bytes = os.path.getsize(dest_path)
        size_str = format_size(size_bytes)
        
        upload_record = {
            'name': os.path.basename(dest_path),
            'size': size_str,
            'time': time.strftime('%H:%M:%S'),
            'path': dest_path
        }
        recent_uploads.insert(0, upload_record)
        if len(recent_uploads) > 10:
            recent_uploads.pop()
            
        return jsonify({
            'status': 'success',
            'file': upload_record,
            'message': f"Saved as {upload_record['name']} in LOCAL WI-FI DROPPED"
        }), 200

@files_bp.route('/api/airdrop/recent', methods=['GET'])
def get_recent_uploads():
    return jsonify(recent_uploads), 200
