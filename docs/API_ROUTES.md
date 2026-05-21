# BRAINDANCE. — Backend API Route Reference

> Complete API surface map for all current + proposed endpoints.  
> Use this as a development reference when implementing new features.

---

## Existing Routes

### Telemetry (`telemetry_bp`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/stats` | Full system telemetry: CPU, RAM, GPU ×2, Disks, Network, Top 20 Processes, and battery status |
| `GET` | `/api/server/consumption` | BRAINDANCE server process self-monitoring (CPU, RAM, PID, threads) |
| `GET` | `/api/system/info` | Deep hardware profile (CPU model, cores, OS, Python version, architecture) |

### Macros (`macros_bp`)

| Method | Endpoint | Body | Description |
|---|---|---|---|
| `POST` | `/api/kill` | `{ "pid": 1234 }` | Terminate a process by PID |
| `POST` | `/api/macro/lock` | — | Lock Windows workstation |
| `POST` | `/api/macro/empty-memory` | — | Flush RAM (standby list purge if admin, working set clear if not) |
| `POST` | `/api/macro/close-games` | — | Kill Steam, Discord, Chrome, etc. and report freed RAM |
| `POST` | `/api/macro/power-off` | — | Forced system shutdown in 5 seconds |
| `POST` | `/api/macro/display-sleep` | — | Power off all displays via WM_SYSCOMMAND |
| `POST` | `/api/macro/restart` | — | Restart PC (`shutdown /r /f /t 5`) |
| `POST` | `/api/macro/sleep` | — | Sleep/hibernate PC (`rundll32.exe powrprof.dll,SetSuspendState 0,1,0`) |
| `GET` | `/api/screenshot` | — | Capture screen and return PNG |
| `POST` | `/api/macro/shutdown-watch` | `{ "action": "start/stop", "target": "process_name" }` | Background watcher: shutdown on process exit or timer |
| `POST` | `/api/media/control` | `{ "action": "play-pause/next/prev/volume-up/volume-down/volume-mute" }` | Simulate media key presses |
| `POST` | `/api/macro/open-url` | `{ "url": "https://..." }` | Open URL in default PC browser |
| `POST` | `/api/macro/notify` | `{ "title": "...", "message": "..." }` | Push Windows toast notification |
| `POST` | `/api/cmd` | `{ "command": "ipconfig /all" }` | Execute shell command, return stdout (Gated by remote shell config setting + auth token) |
| `POST` | `/api/media/volume-set` | `{ "level": 75 }` | Set exact system volume (0-100) using pycaw |
| `POST` | `/api/macro/launch` | `{ "app": "steam" }` or custom path | Launch predefined application or custom exe path |
| `GET` | `/api/logs` | `?limit=50` | Fetch action audit log |
| `GET` | `/api/system/startup` | — | List startup registry entries from HKCU/HKLM Run |
| `POST` | `/api/system/startup` | `{ "name": "...", "enabled": false }` | Toggle startup entry |
| `POST` | `/api/input/mouse` | `{ "action": "move", "dx": 10, "dy": -5 }` / `{ "action": "click", "button": "left" }` | Remote mouse touchpad control (pointer movement, clicks, scrolling) |
| `POST` | `/api/input/keyboard` | `{ "text": "hello" }` or `{ "combo": ["ctrl","c"] }` | Remote keyboard input (keystrokes and combinations) |
| `POST` | `/api/macro/play-sound` | `{ "sound": "alarm" }` or `{ "file": "path" }` | Play sound on PC speakers |
| `GET`, `POST` | `/api/config` | `{ "remote_shell_enabled": true }` | Read/update server runtime settings (e.g. Remote Terminal toggle) |

### Files (`files_bp`)

| Method | Endpoint | Params/Body | Description |
|---|---|---|---|
| `GET` | `/api/files/list` | `?path=C:\Users` | List directory contents |
| `GET` | `/api/files/download` | `?path=C:\file.txt` | Download a file from the PC |
| `GET` | `/api/files/media` | `?type=photos\|videos\|archives` | Scan common folders for media files |
| `POST` | `/api/airdrop/upload` | `multipart/form-data` | Upload file to PC (saved in ~/Downloads/LOCAL WI-FI DROPPED) |
| `GET` | `/api/airdrop/recent` | — | List recently uploaded files |
| `POST` | `/api/airdrop/reveal` | `{ "path": "..." }` | Open Windows Explorer highlighting the file |

### Clipboard (`clipboard_bp`)

| Method | Endpoint | Body | Description |
|---|---|---|---|
| `GET` | `/api/clipboard` | — | Read current clipboard text |
| `POST` | `/api/clipboard` | `{ "text": "..." }` | Write text to clipboard |
| `GET` | `/api/clipboard/history` | — | Fetch last 20 clipboard history buffer entries |

### Network (`network_bp`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/network/ping` | Gateway + internet (8.8.8.8) ping latency |
| `POST` | `/api/network/speedtest` | Download speed test via Cloudflare CDN (5MB payload) |
| `POST` | `/api/network/wol` | Wake on LAN broadcast magic packet to host MAC address |

---

## Proposed New Routes

The following are proposed enhancements not currently implemented:

### Tier 3 — Advanced

| Method | Endpoint | Body | Description | Effort |
|---|---|---|---|---|
| `GET` | `/api/system/lock-status` | — | Check if workstation is locked | 15 min |

---

## Dependencies Required for New Features

| Feature | Package | Install Command |
|---|---|---|
| Screenshot | Pillow | `pip install Pillow` |
| Toast Notification | plyer | `pip install plyer` |
| Volume Control | pycaw + comtypes | `pip install pycaw comtypes` |

> Note: `psutil`, `flask`, `flask-cors` are already installed.  
> `ctypes`, `subprocess`, `webbrowser`, `winsound` are stdlib — no install needed.

---

## Middleware & Security Considerations

All new routes automatically inherit the existing firewall middleware (`@app.before_request` IP whitelist check). For dangerous operations, add additional safeguards:

```python
# Decorator for high-risk endpoints
from functools import wraps

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token != config.auth_token:
            return jsonify({'status': 'error', 'message': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

# Usage:
@macros_bp.route('/api/cmd', methods=['POST'])
@require_auth
def execute_command():
    ...
```

### Endpoints That MUST Require Auth Token:

- `/api/cmd` (remote shell)
- `/api/macro/power-off`
- `/api/macro/restart`
- `/api/input/mouse`
- `/api/input/keyboard`

---

*Route reference for BRAINDANCE. project — 2026-05-21*
