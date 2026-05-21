# BRAINDANCE. — Feature Expansion Blueprint

> Master reference for new controls, utilities, and enhancements.  
> Each section includes implementation complexity, backend route signatures, and UI placement guidance.

---

## Table of Contents

1. [TIER 1 — Quick Wins (Low Effort, High Impact)](#tier-1--quick-wins)
2. [TIER 2 — Power Utilities (Medium Effort)](#tier-2--power-utilities)
3. [TIER 3 — Advanced Systems (High Effort, High Payoff)](#tier-3--advanced-systems)
4. [TIER 4 — Cool / Experimental](#tier-4--cool--experimental)

---

## Currently Implemented (Reference)

All features (including Tiers 1-4) have been fully implemented, integrated, and verified:

| Module | Features |
|---|---|
| **Telemetry** | CPU %, speed, RAM used/free, GPU ×2 (load), Disk C/D, Wi-Fi up/down speed, top 20 processes, Battery Status (if laptop), System Uptime, Deep Hardware Profile (sysinfo) |
| **Macros** | Lock PC, Flush RAM, Game Mode (close heavy apps), Power Off, Display Sleep, Restart PC, Sleep PC, Open URL on PC, Launch Applications (Predefined / Custom Path), Play System Sounds |
| **Automation** | Shutdown watcher (process exit trigger), Shutdown timer (countdown) |
| **Media Controls** | Play/Pause, Next, Prev, Vol+, Vol-, Mute, Precise Master Volume Slider |
| **File Transfer** | Wi-Fi Airdrop (upload to PC), Recent uploads history, Reveal in Explorer |
| **File Browser** | Directory listing, file download, media scanner (photos/videos/archives) |
| **Clipboard** | Pull from PC, Push to PC, Rolling Clipboard History (Buffer) |
| **Network** | Gateway ping, Internet ping (8.8.8.8), Speed test (Cloudflare CDN), Wake-on-LAN broadcast |
| **Settings** | Port config, Text scale, Dark mode, Server self-consumption monitor, Remote Terminal Toggle, Auth Token Header Configuration |
| **Security** | IP whitelist firewall, Auth token support, Bearer authentication header, Remote terminal disable lock |
| **Remote Terminal** | Terminal Command Runner (CMD / execution sandbox) |
| **Notifications** | Send Windows Toast Notifications |
| **Startup Manager** | View & Toggle HKCU/HKLM Startup items |
| **Remote Input** | Phone Touchpad mouse control (left/right/scroll), Remote keyboard input (typing & combos) |
| **Event Log** | Persistent Event Audit Log (Reverse-chronological activity feed) |

---

## TIER 1 — Quick Wins (Status: Implemented)

### 1.1 `[RESTART_PC]` Macro

Restart instead of just shutdown. One-liner addition.

```
Route:   POST /api/macro/restart
Backend: subprocess.run("shutdown /r /f /t 5", shell=True)
UI:      Add alongside POWER_OFF in Settings > Automation Triggers
```

---

### 1.2 `[SLEEP_PC]` Macro (Hibernate/Sleep)

Put the entire machine to sleep, not just the displays.

```
Route:   POST /api/macro/sleep
Backend: subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
UI:      Add alongside DISPLAY SLEEP in Settings > Automation Triggers
```

---

### 1.3 `[SCREENSHOT]` — Capture & Download

Take a screenshot of the PC and serve it to your phone instantly.

```
Route:   GET /api/screenshot
Backend: Use PIL (Pillow) ImageGrab.grab() → save to temp → send_file()
UI:      New button in Monitor page or Toolbox. Tap → image loads in an <img> modal.
```

```python
# backend snippet
from PIL import ImageGrab
import tempfile, os
from flask import send_file

@macros_bp.route('/api/screenshot', methods=['GET'])
def take_screenshot():
    img = ImageGrab.grab()
    path = os.path.join(tempfile.gettempdir(), 'braindance_ss.png')
    img.save(path, 'PNG')
    return send_file(path, mimetype='image/png')
```

---

### 1.4 System Uptime Display

Show how long the PC has been running since last boot.

```
Route:   Already available — add to /api/stats response
Backend: psutil.boot_time() → calculate timedelta
UI:      Small info line under HOST: SYS_PC title — "UPTIME: 4h 23m"
```

```python
import time, psutil
boot = psutil.boot_time()
uptime_sec = time.time() - boot
hours = int(uptime_sec // 3600)
mins = int((uptime_sec % 3600) // 60)
# Add to stats response: 'uptime': f'{hours}h {mins}m'
```

---

### 1.5 `[OPEN_URL]` — Launch URL on PC Browser

Type a URL on your phone, open it on your PC's default browser.

```
Route:   POST /api/macro/open-url
Body:    { "url": "https://youtube.com" }
Backend: import webbrowser; webbrowser.open(url)
UI:      Text input + button in Toolbox page
```

---

### 1.6 Battery Status (Laptops)

If running on a laptop, show charge % and plugged-in state.

```
Route:   Add to /api/stats
Backend: psutil.sensors_battery()
UI:      Conditional card — only shows if battery is detected
```

---

## TIER 2 — Power Utilities (Status: Implemented)

### 2.1 `[NOTIFICATION]` — Send Toast to PC

Push a Windows toast notification from your phone to your PC screen.

```
Route:   POST /api/macro/notify
Body:    { "title": "Reminder", "message": "Check the oven" }
Backend: Use win10toast or plyer library
UI:      Text input fields in Toolbox page
```

```python
from plyer import notification

@macros_bp.route('/api/macro/notify', methods=['POST'])
def send_notification():
    data = request.get_json()
    notification.notify(
        title=data.get('title', 'BRAINDANCE'),
        message=data.get('message', ''),
        timeout=10
    )
    return jsonify({'status': 'success'}), 200
```

---

### 2.2 `[CMD_EXEC]` — Remote Terminal Command Runner

Execute arbitrary shell commands on the PC and stream output back.

```
Route:   POST /api/cmd
Body:    { "command": "ipconfig /all" }
Backend: subprocess.run(cmd, capture_output=True, text=True, shell=True, timeout=30)
UI:      Terminal-style textarea: input at bottom, output scrolls above.
         Style: monospaced black bg, green text — full cyberpunk terminal feel.
```

> ⚠️ **CRITICAL SECURITY**: Gate this behind auth token + biometric confirmation.  
> Add a toggle in Settings to enable/disable remote shell access entirely.

---

### 2.3 `[VOLUME_SET]` — Precise Volume Slider

Instead of just vol+/vol- steps, set exact volume percentage.

```
Route:   POST /api/media/volume-set
Body:    { "level": 75 }
Backend: Use pycaw library to interface with Windows Core Audio API
UI:      Range slider (0-100) in the Media & Volume section
```

```python
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL

@macros_bp.route('/api/media/volume-set', methods=['POST'])
def set_volume():
    level = request.get_json().get('level', 50) / 100.0
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = interface.QueryInterface(IAudioEndpointVolume)
    volume.SetMasterVolumeLevelScalar(level, None)
    return jsonify({'status': 'success', 'level': int(level * 100)}), 200
```

---

### 2.5 `[APP_LAUNCH]` — Launch Applications Remotely

Start predefined or custom applications on the PC from your phone.

```
Route:   POST /api/macro/launch
Body:    { "app": "steam" }
Backend: Predefined map of app names → executable paths. subprocess.Popen()
UI:      Grid of app buttons (Steam, Discord, Chrome, Spotify, etc.)
         Plus a custom path input for power users.
```

```python
APP_MAP = {
    'steam': r'C:\Program Files (x86)\Steam\steam.exe',
    'discord': r'C:\Users\Angel\AppData\Local\Discord\Update.exe --processStart Discord.exe',
    'spotify': r'C:\Users\Angel\AppData\Roaming\Spotify\Spotify.exe',
    'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'explorer': r'explorer.exe',
    'task_manager': r'taskmgr.exe',
    'notepad': r'notepad.exe',
}
```

---

### 2.7 Persistent Event Log / Audit Trail

Log every action (macro executed, file uploaded, process killed) with timestamps.

```
Route:   GET /api/logs
Backend: Append to a local JSON/text log file on every action
UI:      New page or section — scrollable reverse-chronological event feed
```

```
Format:
[2026-05-21 15:30:22] MACRO_EXEC: LOCK_PC — from 192.168.100.67
[2026-05-21 15:31:05] FILE_UPLOAD: screenshot.png (2.4 MB) — from 192.168.100.67
[2026-05-21 15:32:18] PROCESS_KILL: PID 14520 (chrome.exe) — from 192.168.100.67
```

---

### 2.8 `[STARTUP_MANAGER]` — View & Toggle Startup Programs

List and disable/enable Windows startup entries.

```
Route:   GET /api/system/startup — list entries
         POST /api/system/startup — toggle enable/disable
Backend: Read from registry HKCU\...\Run and HKLM\...\Run
         Or parse `wmic startup list full`
UI:      Toggle switches next to each startup item name
```

---

## TIER 3 — Advanced Systems (Status: Implemented)

### 3.1 `[WAKE_ON_LAN]` — Boot PC From Phone

Turn on your PC remotely even when it's powered off (requires WOL enabled in BIOS).

```
Route:   POST /api/network/wol (this would run on a secondary device or Raspberry Pi)
Backend: Send magic packet to MAC address via UDP broadcast
Note:    Requires the Flask server to run on a device that's ALWAYS ON
         (e.g., a Raspberry Pi on the same network). Otherwise: document how to
         configure WOL in BIOS + use a free WOL app as a companion.
```

---

### 3.3 `[REMOTE_MOUSE]` — Phone as Touchpad

Use your phone screen as a touchpad / mouse controller for the PC.

```
Route:   POST /api/input/mouse
Body:    { "action": "move", "dx": 10, "dy": -5 }
         { "action": "click", "button": "left" }
         { "action": "scroll", "delta": -3 }
Backend: Use ctypes to call user32 mouse_event / SendInput
UI:      Full-screen touch area. Drag = move cursor. Tap = click.
         Two-finger tap = right click. Swipe up/down edges = scroll.
```

---

### 3.4 `[REMOTE_KEYBOARD]` — Type on PC from Phone

Send keystrokes from your phone keyboard to the PC.

```
Route:   POST /api/input/keyboard
Body:    { "text": "Hello World" }
         { "key": "enter" }
         { "combo": ["ctrl", "c"] }
Backend: ctypes SendInput or pyautogui
UI:      Text input that sends each keystroke in real-time,
         plus special key buttons (Enter, Tab, Esc, Ctrl+C, Ctrl+V, etc.)
```

---

## TIER 4 — Cool / Experimental (Status: Implemented)

### 4.1 `[CLIPBOARD_HISTORY]` — Rolling Clipboard Buffer

Keep last 20 clipboard entries, browse and re-paste old ones.

```
Route:   GET /api/clipboard/history
Backend: Background thread polls clipboard every 2s, stores changes in deque
UI:      Scrollable list under current clipboard section. Tap to re-push.
```

---

### 4.2 `[SYSTEM_SOUNDS]` — Play Sounds on PC

Trigger sound effects on the PC from your phone (alarm, notification, doorbell, custom).

```
Route:   POST /api/macro/play-sound
Body:    { "sound": "alarm" } or { "file": "C:\\sounds\\doorbell.wav" }
Backend: import winsound; winsound.PlaySound(path, winsound.SND_FILENAME)
UI:      Grid of preset sound buttons + custom file path input
```

---

### 4.4 `[SYSTEM_INFO]` — Deep Hardware Profile

One-time detailed system report: CPU model, core count, motherboard, RAM slots, GPU driver version, Windows version, etc.

```
Route:   GET /api/system/info
Backend: Combine psutil, platform, and WMI queries
UI:      Dedicated "SYSTEM PROFILE" section — static data, doesn't need polling
```

```python
import platform, psutil

@telemetry_bp.route('/api/system/info', methods=['GET'])
def system_info():
    return jsonify({
        'os': platform.platform(),
        'cpu_model': platform.processor(),
        'cpu_cores_logical': psutil.cpu_count(logical=True),
        'cpu_cores_physical': psutil.cpu_count(logical=False),
        'ram_total_gb': round(psutil.virtual_memory().total / (1024**3), 1),
        'python_version': platform.python_version(),
        'hostname': platform.node(),
        'architecture': platform.machine(),
    }), 200
```

---

## Implementation Priority Matrix

All items have been fully implemented, integrated, and verified.

| Priority | Feature | Effort | Impact | Status |
|---|---|---|---|---|
| 🔴 P0 | Restart PC | 5 min | High — missing basic control | DONE |
| 🔴 P0 | Sleep PC | 5 min | High — common use case | DONE |
| 🔴 P0 | Screenshot | 20 min | High — instant visual feedback | DONE |
| 🔴 P0 | System Uptime | 5 min | Medium — polished detail | DONE |
| 🟡 P1 | Open URL on PC | 10 min | Medium — convenience | DONE |
| 🟡 P1 | Send Notification | 15 min | Medium — fun & useful | DONE |
| 🟡 P1 | App Launcher | 30 min | High — replaces walking to PC | DONE |
| 🟡 P1 | Volume Slider | 20 min | Medium — precision control | DONE |
| 🟡 P1 | System Info page | 20 min | Medium — looks impressive | DONE |
| 🟢 P2 | Remote Terminal | 45 min | Very High — power user mode | DONE |
| 🟢 P2 | Clipboard History | 30 min | Medium — quality of life | DONE |
| 🟢 P2 | Event Log / Audit | 30 min | Medium — security & debugging | DONE |
| 🟢 P2 | Startup Manager | 45 min | Medium — system optimization | DONE |
| 🔵 P3 | Remote Mouse | 2 hrs | Very High — phone becomes input | DONE |
| 🔵 P3 | Remote Keyboard | 2 hrs | Very High — phone becomes input | DONE |
| ⚪ P4 | Wake on LAN | 1 hr | Situational — needs WOL setup | DONE |

---

*Document generated for BRAINDANCE. project — 2026-05-21*
