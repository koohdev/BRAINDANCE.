import os
import time
import socket
from flask import Blueprint, jsonify
import psutil

from backend.utils.system import get_windows_gpu_status

telemetry_bp = Blueprint('telemetry', __name__)

# Initialize tracking caches
psutil.cpu_percent(interval=None)
last_net_io = psutil.net_io_counters()
last_time = time.time()

# Server self-consumption trackers
_self_proc = psutil.Process(os.getpid())
_self_proc.cpu_percent(interval=None)
_CPU_CORE_COUNT = psutil.cpu_count(logical=True) or 1
_srv_cpu_history = []

@telemetry_bp.route('/api/stats', methods=['GET'])
def get_stats():
    global last_net_io, last_time

    # Fixed CPU interval parsing logic (Calculates true variation windows)
    cpu_percent = psutil.cpu_percent(interval=0.1) 
    cpu_freq = psutil.cpu_freq()
    cpu_speed = round(cpu_freq.current / 1000, 1) if cpu_freq else 0

    # System Memory
    virtual_mem = psutil.virtual_memory()
    ram_total = round(virtual_mem.total / (1024**3), 1)
    ram_used = round(virtual_mem.used / (1024**3), 1)
    ram_free = round(virtual_mem.available / (1024**3), 1)

    # Core GPUs
    gpus_data = get_windows_gpu_status()

    # Storage Systems Parsing (Drives C: & D:)
    drives = {}
    for letter in ['C', 'D']:
        try:
            u = psutil.disk_usage(f'{letter}:\\')
            drives[letter] = {
                'free': round(u.free / (1024**3), 1),
                'total': round(u.total / (1024**3), 1),
                'percent': u.percent
            }
        except Exception:
            drives[letter] = {'free': 0, 'total': 0, 'percent': 0}

    # Live Wi-Fi Calculation Speeds Loop
    now = time.time()
    current_net_io = psutil.net_io_counters()
    time_delta = now - last_time
    
    if time_delta <= 0:
        time_delta = 1.0

    # Convert raw data logs to standard speeds (Kilobits per second)
    sent_bps = (current_net_io.bytes_sent - last_net_io.bytes_sent) * 8
    recv_bps = (current_net_io.bytes_recv - last_net_io.bytes_recv) * 8
    
    sent_kbps = round((sent_bps / 1024) / time_delta, 1)
    recv_kbps = round((recv_bps / 1024) / time_delta, 1)

    # Save data frames for the next loop execution
    last_net_io = current_net_io
    last_time = now

    # Heavy Processes Execution Lists
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
        try:
            if proc.info['name'] not in ['Idle', 'System', 'Registry']:
                processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'cpu': proc.info['cpu_percent'],
                    'ram': round(proc.info['memory_info'].rss / (1024**2), 1)
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
            
    top_processes = sorted(processes, key=lambda x: x['ram'], reverse=True)[:20]

    boot = psutil.boot_time()
    uptime_sec = time.time() - boot
    hours = int(uptime_sec // 3600)
    mins = int((uptime_sec % 3600) // 60)
    uptime_str = f"{hours}h {mins}m"

    return jsonify({
        'computer_name': socket.gethostname().upper(),
        'uptime': uptime_str,
        'cpu': {'percent': cpu_percent, 'speed': f"{cpu_speed}GHz"},
        'ram': {'total': ram_total, 'used': ram_used, 'free': ram_free},
        'gpus': gpus_data,
        'storage': drives,
        'network': {
            'up_speed': f"{sent_kbps} kbps",
            'down_speed': f"{recv_kbps} kbps"
        },
        'processes': top_processes,
        'battery': (lambda b: {
            'percent': b.percent,
            'plugged': b.power_plugged,
            'time_left': "Fully Charged" if b.secsleft == -2 else (
                "Unknown" if b.secsleft == -1 else f"{b.secsleft // 3600}h {(b.secsleft % 3600) // 60}m"
            )
        } if b is not None else None)(psutil.sensors_battery())
    })

@telemetry_bp.route('/api/server/consumption', methods=['GET'])
def server_consumption():
    global _srv_cpu_history
    try:
        # Raw reading: psutil reports per-core %, normalise to 0-100 range (single machine scale)
        raw_cpu = _self_proc.cpu_percent(interval=None) / _CPU_CORE_COUNT

        # Keep a rolling window of the last 6 samples and return the average
        _srv_cpu_history.append(raw_cpu)
        if len(_srv_cpu_history) > 6:
            _srv_cpu_history.pop(0)
        cpu = round(sum(_srv_cpu_history) / len(_srv_cpu_history), 1)

        mem_info = _self_proc.memory_info()
        ram_mb = round(mem_info.rss / (1024 * 1024), 1)
        threads = _self_proc.num_threads()
        return jsonify({
            'status': 'success',
            'pid': _self_proc.pid,
            'cpu_percent': cpu,
            'ram_mb': ram_mb,
            'threads': threads
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@telemetry_bp.route('/api/system/info', methods=['GET'])
def get_system_info():
    import platform
    import winreg
    import subprocess
    import json
    
    def get_cpu_model():
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Hardware\Description\System\CentralProcessor\0")
            val, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            winreg.CloseKey(key)
            return val.strip()
        except Exception:
            return platform.processor()
            
    try:
        virtual_mem = psutil.virtual_memory()
        total_ram_gb = round(virtual_mem.total / (1024**3), 2)
        
        # Query physical disks
        ssd_list = []
        hdd_list = []
        try:
            cmd = 'powershell -Command "Get-PhysicalDisk | Select-Object FriendlyName, Size, MediaType | ConvertTo-Json"'
            res = subprocess.run(cmd, capture_output=True, text=True, shell=True, timeout=5)
            if res.returncode == 0 and res.stdout.strip():
                disks = json.loads(res.stdout.strip())
                if isinstance(disks, dict):
                    disks = [disks]
                for d in disks:
                    name = d.get('FriendlyName', '').strip()
                    size_bytes = d.get('Size', 0)
                    size_gb = round(size_bytes / (1024**3)) if size_bytes else 0
                    mtype = d.get('MediaType', '').strip().upper()
                    
                    disk_str = f"{name} ({size_gb} GB)"
                    if mtype == 'SSD':
                        ssd_list.append(disk_str)
                    elif mtype == 'HDD':
                        hdd_list.append(disk_str)
        except Exception:
            pass

        info = {
            'status': 'success',
            'computer_name': socket.gethostname().upper(),
            'os': f"{platform.system()} {platform.release()}",
            'os_version': platform.version(),
            'cpu_model': get_cpu_model(),
            'architecture': platform.machine(),
            'logical_cores': psutil.cpu_count(logical=True) or 1,
            'physical_cores': psutil.cpu_count(logical=False) or 1,
            'total_ram_gb': total_ram_gb,
            'ssds': ", ".join(ssd_list) if ssd_list else "N/A",
            'hdds': ", ".join(hdd_list) if hdd_list else "N/A"
        }
        return jsonify(info), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

