import ctypes
import subprocess
import threading
import tempfile
import os
import time
import json
import winreg
import webbrowser
import winsound
from functools import wraps
from flask import Blueprint, jsonify, request, send_file
import psutil
from PIL import ImageGrab
from plyer import notification
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
from backend.config import config

macros_bp = Blueprint('macros', __name__)

# --- AUTOMATION TRIGGER: SHUTDOWN WHEN PROCESS CLOSES ---
_shutdown_watch_thread = None
_shutdown_watch_stop   = threading.Event()

# --- AUDIT LOGGING SYSTEM ---
LOG_FILE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'braindance.log'))
_log_lock = threading.Lock()

def log_action(category, details, ip=None):
    if not ip:
        # Check if there is an active Flask request context
        try:
            ip = request.remote_addr
        except RuntimeError:
            ip = "SYSTEM"
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_line = f"[{timestamp}] {category}: {details} — from {ip}\n"
    with _log_lock:
        try:
            with open(LOG_FILE_PATH, 'a', encoding='utf-8') as f:
                f.write(log_line)
        except Exception as e:
            print(f"Error writing to audit log: {e}")

# --- SECURITY HANDSHAKE DECORATOR ---
def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '').strip()
        if not token or token != config.auth_token:
            return jsonify({'status': 'error', 'message': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

def _watch_process(target, stop_event):
    """Background watcher: polls every 2 s until the target process is gone, then shuts down.
    Special target '__timer__N' sleeps for N minutes then triggers shutdown."""
    import time as _time

    # --- TIMER MODE ---
    if target.startswith('__timer__'):
        try:
            mins = int(target.split('__timer__')[1])
        except ValueError:
            mins = 60
        end_time = _time.time() + mins * 60
        while _time.time() < end_time and not stop_event.is_set():
            _time.sleep(1)
        if not stop_event.is_set():
            log_action("AUTOMATION", f"Timer elapsed, triggering shutdown.")
            subprocess.run("shutdown /s /t 0", shell=True)
        return

    # --- PROCESS-WATCH MODE ---
    def is_running():
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                name_match = proc.info['name'].lower() == target.lower()
                pid_match  = str(proc.info['pid']) == target
                if name_match or pid_match:
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    # Wait until process is found at least once (max 10 s grace)
    deadline = _time.time() + 10
    while _time.time() < deadline and not stop_event.is_set():
        if is_running():
            break
        _time.sleep(1)

    # Now poll until it disappears
    while not stop_event.is_set():
        if not is_running():
            log_action("AUTOMATION", f"Watched process {target} closed, triggering shutdown.")
            subprocess.run("shutdown /s /t 0", shell=True)
            return
        _time.sleep(2)

@macros_bp.route('/api/kill', methods=['POST'])
def kill_process():
    data = request.get_json() or {}
    pid = data.get('pid')
    try:
        proc = psutil.Process(pid)
        proc_name = proc.name()
        proc.terminate()
        log_action("PROCESS_KILL", f"PID {pid} ({proc_name})")
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@macros_bp.route('/api/macro/lock', methods=['POST'])
def lock_pc():
    try:
        subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
        log_action("MACRO_EXEC", "LOCK_PC")
        return jsonify({'status': 'success', 'message': 'Workstation locked.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/empty-memory', methods=['POST'])
def empty_memory():
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        is_admin = False

    if not is_admin:
        # Fallback: Clear working sets of user processes we have permission to modify
        freed_count = 0
        try:
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    h_proc = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, proc.info['pid'])
                    if h_proc:
                        ctypes.windll.psapi.EmptyWorkingSet(h_proc)
                        ctypes.windll.kernel32.CloseHandle(h_proc)
                        freed_count += 1
                except Exception:
                    continue
            log_action("MACRO_EXEC", f"FLUSH_RAM (Fallback: {freed_count} user processes cleared)")
            return jsonify({
                'status': 'fallback',
                'message': f'Cleared working sets for {freed_count} user processes (Non-Admin mode).'
            }), 200
        except Exception as e:
            return jsonify({'status': 'error', 'message': f'Admin required for standby purge. Fallback error: {str(e)}'}), 403

    try:
        # Purge standby list memory via native NtSetSystemInformation API
        ps_cmd = (
            "powershell -Command \"$code = @'\\n"
            "using System;\\n"
            "using System.Runtime.InteropServices;\\n"
            "public class MemoryManager {\\n"
            "    [DllImport(\\\"ntdll.dll\\\")]\\n"
            "    public static extern int NtSetSystemInformation(int SystemInformationClass, IntPtr SystemInformation, int SystemInformationLength);\\n"
            "    public static int Purge() {\\n"
            "        IntPtr p = Marshal.AllocHGlobal(4);\\n"
            "        Marshal.WriteInt32(p, 4);\\n"
            "        int r = NtSetSystemInformation(80, p, 4);\\n"
            "        Marshal.FreeHGlobal(p);\\n"
            "        return r;\\n"
            "    }\\n"
            "}\\n"
            "'@; Add-Type -TypeDefinition $code; [MemoryManager]::Purge()\""
        )
        subprocess.run(ps_cmd, capture_output=True, text=True, shell=True)
        log_action("MACRO_EXEC", "FLUSH_RAM (Standby list flushed)")
        return jsonify({'status': 'success', 'message': 'Standby memory list flushed successfully.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/close-games', methods=['POST'])
def close_games():
    target_names = {
        'steam.exe', 'discord.exe', 'chrome.exe', 'msedge.exe', 'firefox.exe',
        'opera.exe', 'epicgameslauncher.exe', 'galaxyclient.exe', 'battlenet.exe',
        'origin.exe', 'uplay.exe', 'spotify.exe', 'obs64.exe'
    }
    terminated = []
    ram_freed_mb = 0.0
    
    for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
        try:
            name = proc.info['name']
            if name and name.lower() in target_names:
                mem_mb = proc.info['memory_info'].rss / (1024 * 1024)
                proc.terminate()
                terminated.append(name)
                ram_freed_mb += mem_mb
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
            
    ram_freed_gb = round(ram_freed_mb / 1024, 2)
    log_action("MACRO_EXEC", f"GAME_MODE (Closed {len(terminated)} apps, freed {ram_freed_gb} GB RAM)")
    return jsonify({
        'status': 'success',
        'terminated_count': len(terminated),
        'terminated_apps': list(set(terminated)),
        'ram_freed_gb': ram_freed_gb,
        'message': f"Closed {len(terminated)} game/heavy processes. Freed {ram_freed_gb} GB of RAM."
    }), 200

@macros_bp.route('/api/macro/power-off', methods=['POST'])
@require_auth
def power_off():
    try:
        # Schedule forced shutdown in 5 seconds to give time for Flask response to send
        subprocess.run("shutdown /s /f /t 5", shell=True)
        log_action("MACRO_EXEC", "POWER_OFF")
        return jsonify({'status': 'success', 'message': 'System shutdown scheduled in 5 seconds.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/display-sleep', methods=['POST'])
def display_sleep():
    """Sends WM_SYSCOMMAND / SC_MONITORPOWER to put all displays to sleep instantly."""
    try:
        HWND_BROADCAST = 0xFFFF
        WM_SYSCOMMAND  = 0x0112
        SC_MONITORPOWER = 0xF170
        MONITOR_OFF     = 2          # 2 = power off, -1 = on, 1 = low-power
        ctypes.windll.user32.SendMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, MONITOR_OFF)
        log_action("MACRO_EXEC", "DISPLAY_SLEEP")
        return jsonify({'status': 'success', 'message': 'Display sleep signal sent.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/restart', methods=['POST'])
@require_auth
def restart_pc():
    try:
        # Schedule forced restart in 5 seconds to give time for Flask response to send
        subprocess.run("shutdown /r /f /t 5", shell=True)
        log_action("MACRO_EXEC", "RESTART_PC")
        return jsonify({'status': 'success', 'message': 'System restart scheduled in 5 seconds.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/sleep', methods=['POST'])
def sleep_pc():
    try:
        # Put the PC to sleep
        subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
        log_action("MACRO_EXEC", "SLEEP_PC")
        return jsonify({'status': 'success', 'message': 'System sleep command executed.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/screenshot', methods=['GET'])
def take_screenshot():
    try:
        img = ImageGrab.grab()
        path = os.path.join(tempfile.gettempdir(), 'braindance_ss.png')
        img.save(path, 'PNG')
        log_action("SCREENSHOT", "Screenshot captured and downloaded")
        return send_file(path, mimetype='image/png')
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@macros_bp.route('/api/macro/shutdown-watch', methods=['POST'])
def shutdown_watch():
    """Start or stop the background shutdown watcher (process or timer)."""
    global _shutdown_watch_thread, _shutdown_watch_stop
    data   = request.get_json() or {}
    action = data.get('action', 'start')
    target = data.get('target', '').strip()

    if action == 'stop':
        _shutdown_watch_stop.set()
        _shutdown_watch_thread = None
        _shutdown_watch_stop   = threading.Event()
        log_action("AUTOMATION", "Shutdown watcher stopped")
        return jsonify({'status': 'success', 'message': 'Shutdown watcher cancelled.'}), 200

    if not target:
        return jsonify({'status': 'error', 'message': 'No target specified.'}), 400

    # Cancel any previously running watcher
    _shutdown_watch_stop.set()
    _shutdown_watch_stop = threading.Event()

    _shutdown_watch_thread = threading.Thread(
        target=_watch_process,
        args=(target, _shutdown_watch_stop),
        daemon=True
    )
    _shutdown_watch_thread.start()

    if target.startswith('__timer__'):
        mins = target.split('__timer__')[1]
        msg  = f'Timer set — shutdown in {mins} minute(s).'
        log_action("AUTOMATION", f"Shutdown watcher armed: Timer {mins} mins")
    else:
        msg  = f'Watching for "{target}" — will shut down when it closes.'
        log_action("AUTOMATION", f"Shutdown watcher armed: Process {target}")
    return jsonify({'status': 'success', 'message': msg}), 200

@macros_bp.route('/api/media/control', methods=['POST'])
def media_control():
    data = request.get_json() or {}
    action = data.get('action')
    vk_map = {
        'volume-mute': 0xAD,
        'volume-down': 0xAE,
        'volume-up': 0xAF,
        'next': 0xB0,
        'prev': 0xB1,
        'play-pause': 0xB3
    }
    vk = vk_map.get(action)
    if not vk:
        return jsonify({'status': 'error', 'message': 'Invalid media action'}), 400
    try:
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0) # Keyup
        log_action("MEDIA_CONTROL", f"Simulated key: {action}")
        return jsonify({'status': 'success', 'message': f'Media key press simulated: {action}'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P1: OPEN URL ON PC ---
@macros_bp.route('/api/macro/open-url', methods=['POST'])
def open_url():
    data = request.get_json() or {}
    url = data.get('url', '').strip()
    if not url:
        return jsonify({'status': 'error', 'message': 'No URL specified.'}), 400
    try:
        webbrowser.open(url)
        log_action("MACRO_EXEC", f"OPEN_URL — {url}")
        return jsonify({'status': 'success', 'message': f'Opened URL: {url}'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P1: TOAST NOTIFICATIONS ---
@macros_bp.route('/api/macro/notify', methods=['POST'])
def send_notification():
    data = request.get_json() or {}
    title = data.get('title', 'BRAINDANCE.').strip()
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'status': 'error', 'message': 'No notification message provided.'}), 400
    try:
        notification.notify(
            title=title,
            message=message,
            app_name='BRAINDANCE',
            timeout=10
        )
        log_action("MACRO_EXEC", f"SEND_NOTIFICATION — Title: {title}, Msg: {message}")
        return jsonify({'status': 'success', 'message': 'Notification sent to PC.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P2: REMOTE TERMINAL RUNNER ---
@macros_bp.route('/api/cmd', methods=['POST'])
@require_auth
def run_command_exec():
    if not config.remote_shell_enabled:
        return jsonify({'status': 'error', 'message': 'Remote shell access is disabled in settings.'}), 403
    data = request.get_json() or {}
    cmd = data.get('command', '').strip()
    if not cmd:
        return jsonify({'status': 'error', 'message': 'No command specified.'}), 400
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, shell=True, timeout=30)
        log_action("CMD_EXEC", f"Command: {cmd}")
        return jsonify({
            'status': 'success',
            'stdout': res.stdout,
            'stderr': res.stderr,
            'exit_code': res.returncode
        }), 200
    except subprocess.TimeoutExpired:
        log_action("CMD_EXEC", f"Command timed out (30s): {cmd}")
        return jsonify({'status': 'error', 'message': 'Command execution timed out after 30s.'}), 408
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P2: SYSTEM VOLUME SLIDER ---
@macros_bp.route('/api/media/volume-set', methods=['POST'])
def set_volume():
    data = request.get_json() or {}
    try:
        level = float(data.get('level', 50)) / 100.0
        level = max(0.0, min(1.0, level))
        
        CoInitialize()
        try:
            speakers = AudioUtilities.GetSpeakers()
            volume = speakers.EndpointVolume
            volume.SetMasterVolumeLevelScalar(level, None)
        finally:
            CoUninitialize()
        
        log_action("MEDIA_CONTROL", f"VOLUME_SET — {int(level * 100)}%")
        return jsonify({'status': 'success', 'level': int(level * 100)}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P2: APP LAUNCHER ---
APP_MAP = {
    'steam': r'C:\Program Files (x86)\Steam\steam.exe',
    'discord': r'C:\Users\Angel\AppData\Local\Discord\Update.exe --processStart Discord.exe',
    'spotify': r'C:\Users\Angel\AppData\Roaming\Spotify\Spotify.exe',
    'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'explorer': r'explorer.exe',
    'task_manager': r'taskmgr.exe',
    'notepad': r'notepad.exe',
}

@macros_bp.route('/api/macro/launch', methods=['POST'])
def launch_app():
    data = request.get_json() or {}
    app_key = data.get('app', '').strip()
    custom_path = data.get('path', '').strip()
    
    exec_path = ""
    if custom_path:
        exec_path = custom_path
    elif app_key in APP_MAP:
        exec_path = APP_MAP[app_key]
    else:
        return jsonify({'status': 'error', 'message': f'Unknown application key: {app_key}'}), 400
        
    try:
        subprocess.Popen(exec_path, shell=True)
        log_action("MACRO_EXEC", f"LAUNCH_APP — Key: {app_key}, Path: {exec_path}")
        return jsonify({'status': 'success', 'message': f'Launched application: {app_key or exec_path}'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P2: AUDIT LOGS ENDPOINT ---
@macros_bp.route('/api/logs', methods=['GET'])
def get_logs():
    limit = request.args.get('limit', default=50, type=int)
    lines = []
    if os.path.exists(LOG_FILE_PATH):
        with _log_lock:
            try:
                with open(LOG_FILE_PATH, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)}), 500
    
    recent_logs = [line.strip() for line in lines[-limit:]][::-1]
    return jsonify({'status': 'success', 'logs': recent_logs}), 200

# --- P2: STARTUP MANAGER REGISTRY ---
REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_RUN_DISABLED_KEY = r"Software\Microsoft\Windows\CurrentVersion\RunDisabled"

def _get_registry_entries(key_path):
    entries = []
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
        idx = 0
        while True:
            try:
                name, val, val_type = winreg.EnumValue(key, idx)
                entries.append({'name': name, 'command': val})
                idx += 1
            except OSError:
                break
        winreg.CloseKey(key)
    except Exception:
        pass
    return entries

@macros_bp.route('/api/system/startup', methods=['GET'])
def get_startup():
    enabled = _get_registry_entries(REG_RUN_KEY)
    disabled = _get_registry_entries(REG_RUN_DISABLED_KEY)
    
    results = []
    for item in enabled:
        results.append({'name': item['name'], 'command': item['command'], 'enabled': True})
    for item in disabled:
        results.append({'name': item['name'], 'command': item['command'], 'enabled': False})
        
    return jsonify({'status': 'success', 'startup_items': results}), 200

@macros_bp.route('/api/system/startup', methods=['POST'])
def toggle_startup():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    enable = data.get('enabled', True)
    
    if not name:
        return jsonify({'status': 'error', 'message': 'No startup name specified.'}), 400
        
    try:
        src_path = REG_RUN_DISABLED_KEY if enable else REG_RUN_KEY
        dest_path = REG_RUN_KEY if enable else REG_RUN_DISABLED_KEY
        
        # Read from source key
        src_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, src_path, 0, winreg.KEY_READ | winreg.KEY_WRITE)
        val, val_type = winreg.QueryValueEx(src_key, name)
        
        # Write to destination key
        dest_key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, dest_path, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(dest_key, name, 0, val_type, val)
        winreg.CloseKey(dest_key)
        
        # Delete from source
        winreg.DeleteValue(src_key, name)
        winreg.CloseKey(src_key)
        
        log_action("SYSTEM_CONFIG", f"TOGGLE_STARTUP — Name: {name}, Enabled: {enable}")
        return jsonify({'status': 'success', 'message': f'Startup item {name} set to enabled={enable}'}), 200
    except FileNotFoundError:
        return jsonify({'status': 'error', 'message': f'Startup item "{name}" not found in current state.'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P3: TOUCHPAD MOUSE CONTROLLER ---
@macros_bp.route('/api/input/mouse', methods=['POST'])
@require_auth
def mouse_input():
    data = request.get_json() or {}
    action = data.get('action', '').strip()
    
    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010
    MOUSEEVENTF_WHEEL = 0x0800
    
    try:
        if action == 'move':
            dx = int(data.get('dx', 0))
            dy = int(data.get('dy', 0))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)
        elif action == 'click':
            btn = data.get('button', 'left')
            if btn == 'left':
                ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            elif btn == 'right':
                ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
        elif action == 'scroll':
            delta = int(data.get('delta', 0))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, delta * 120, 0)
        else:
            return jsonify({'status': 'error', 'message': f'Invalid action: {action}'}), 400
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P3: KEYBOARD CONTROLLER ---
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_void_p)
    ]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_void_p)
    ]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort)
    ]

class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [
            ("mi", MOUSEINPUT),
            ("ki", KEYBDINPUT),
            ("hi", HARDWAREINPUT)
        ]
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("union", _INPUT)
    ]

def _type_text(text):
    KEYEVENTF_UNICODE = 0x0004
    KEYEVENTF_KEYUP = 0x0002
    
    for char in text:
        # Key down
        ki_down = KEYBDINPUT(wVk=0, wScan=ord(char), dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=None)
        input_down = INPUT(type=1, union=INPUT._INPUT(ki=ki_down))
        ctypes.windll.user32.SendInput(1, ctypes.byref(input_down), ctypes.sizeof(input_down))
        
        # Key up
        ki_up = KEYBDINPUT(wVk=0, wScan=ord(char), dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)
        input_up = INPUT(type=1, union=INPUT._INPUT(ki=ki_up))
        ctypes.windll.user32.SendInput(1, ctypes.byref(input_up), ctypes.sizeof(input_up))

VK_MAP = {
    'esc': 0x1B,
    'tab': 0x09,
    'enter': 0x0D,
    'del': 0x2E,
    'ctrl': 0x11,
    'alt': 0x12,
    'shift': 0x10,
    'backspace': 0x08,
    'c': 0x43,
    'v': 0x56,
    'z': 0x5A,
    'a': 0x41,
}

@macros_bp.route('/api/input/keyboard', methods=['POST'])
@require_auth
def keyboard_input():
    data = request.get_json() or {}
    text = data.get('text', '')
    key = data.get('key', '')
    combo = data.get('combo', [])
    
    try:
        if text:
            _type_text(text)
        elif key:
            vk = VK_MAP.get(key.lower())
            if vk:
                ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
                ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
            else:
                return jsonify({'status': 'error', 'message': f'Unknown virtual key: {key}'}), 400
        elif combo:
            vks = [VK_MAP.get(k.lower()) for k in combo if VK_MAP.get(k.lower())]
            for vk in vks:
                ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            for vk in reversed(vks):
                ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        else:
            return jsonify({'status': 'error', 'message': 'No keystroke inputs provided.'}), 400
            
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P4: PLAY SOUND SYSTEM ---
@macros_bp.route('/api/macro/play-sound', methods=['POST'])
def play_sound():
    data = request.get_json() or {}
    sound = data.get('sound', '').strip().lower()
    custom_file = data.get('file', '').strip()
    
    system_sounds = {
        'alarm': r'C:\Windows\Media\Alarm01.wav',
        'notification': r'C:\Windows\Media\notify.wav',
        'doorbell': r'C:\Windows\Media\chimes.wav',
        'ringtone': r'C:\Windows\Media\Ring01.wav',
    }
    
    sound_path = ""
    if custom_file:
        sound_path = custom_file
    elif sound in system_sounds:
        sound_path = system_sounds[sound]
    else:
        sound_path = r'C:\Windows\Media\ding.wav'
        
    if not os.path.exists(sound_path):
        return jsonify({'status': 'error', 'message': f'Sound file not found: {sound_path}'}), 404
        
    try:
        winsound.PlaySound(sound_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        log_action("MACRO_EXEC", f"PLAY_SOUND — {sound or custom_file}")
        return jsonify({'status': 'success', 'message': f'Playing sound: {sound or os.path.basename(custom_file)}'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# --- P4: CONFIG UPDATE FOR REMOTE SHELL ---
@macros_bp.route('/api/config', methods=['GET', 'POST'])
def update_config():
    if request.method == 'GET':
        return jsonify({'status': 'success', 'config': config.to_dict()}), 200
        
    data = request.get_json() or {}
    if 'remote_shell_enabled' in data:
        config.remote_shell_enabled = bool(data['remote_shell_enabled'])
    if 'auth_token' in data:
        config.auth_token = data['auth_token'].strip()
    try:
        config.save()
        log_action("SYSTEM_CONFIG", "Configuration updated and saved")
        return jsonify({'status': 'success', 'config': config.to_dict()}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

