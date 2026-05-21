# BRAINDANCE. — UI Component Reference & Expansion Guide

> **Status:** All components detailed below have been successfully implemented, styled, and integrated into `index.html` following the brutalist monospaced design system.

> Frontend implementation patterns for new features.  
> All components follow the existing brutalist monospaced design system.

---

## Design System Tokens (Quick Reference)

These are the existing patterns extracted from `index.html`. All new UI must use these exact values:

```css
/* Colors */
--bg-primary:     #fdfcfc (light) / #0f0e0e (dark)
--bg-card:        #fdfcfc (light) / #151414 (dark)
--text-primary:   #201d1d (light) / #e5e5e5 (dark)  
--text-secondary: #646262 (light) / #a0a0a0 (dark)
--text-muted:     #9a9898 (light) / #6c6c6c (dark)
--border:         rgba(15,0,0,0.12) (light) / rgba(255,255,255,0.08) (dark)

/* Typography */
Font: JetBrains Mono, monospace
Section Title:  text-xs font-bold tracking-wider
Card Label:     text-[10px] font-bold
Card Value:     text-2xl font-bold  
Micro Text:     text-[10px] / text-[9px]

/* Buttons */
Standard:       border + bg-card + hover:bg-hover + px-2.5 py-1.5 rounded-[4px]
Active/Toggle:  bg-[#201d1d] dark:bg-[#e5e5e5] text-inverted
Danger:         border-red-300 bg-red-50 text-red-700 (and dark equivalents)

/* Section Pattern */
1. Section title with [+] [-] [~] [x] prefix
2. 1px divider line
3. Content card(s) with border + rounded-[4px]
```

---

## Page: `[4. CONTROLS]` — Remote Input Hub (Implemented)

A full new navigation tab for remote mouse, keyboard, and advanced controls.

### Navigation Update

```html
<!-- Add to bottom-nav -->
<button id="tab-controls-btn" class="nav-pill nav-inactive">
  [4. CONTROLS]
</button>
```

### Page Structure

```html
<div id="page-controls" class="hidden">
  <h1 class="text-2xl font-bold tracking-tight text-[#201d1d] dark:text-[#fdfcfc]">
    REMOTE INPUT:
  </h1>
  <p class="text-xs text-[#646262] dark:text-[#a0a0a0] mt-1">
    Use your phone as a touchpad, keyboard, and command terminal.
  </p>

  <!-- TOUCHPAD AREA -->
  <section class="mt-8">
    <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
      [+] TOUCHPAD CONTROLLER
    </div>
    <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

    <div id="touchpad-area"
      class="border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] h-[250px] flex items-center justify-center cursor-crosshair select-none touch-none"
      style="touch-action: none;">
      <span class="text-[10px] text-[#9a9898] dark:text-[#6c6c6c]">DRAG TO MOVE CURSOR</span>
    </div>

    <div class="grid grid-cols-2 gap-2 mt-2">
      <button id="mouse-left-click"
        class="text-[10px] font-bold border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] px-2.5 py-3 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] text-[#201d1d] dark:text-[#e5e5e5] hover:bg-[#f1eeee] dark:hover:bg-[#201e1e] active:bg-[#e9e6e6] dark:active:bg-[#2a2727] transition text-center select-none cursor-pointer">
        [LEFT_CLICK]
      </button>
      <button id="mouse-right-click"
        class="text-[10px] font-bold border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] px-2.5 py-3 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] text-[#201d1d] dark:text-[#e5e5e5] hover:bg-[#f1eeee] dark:hover:bg-[#201e1e] active:bg-[#e9e6e6] dark:active:bg-[#2a2727] transition text-center select-none cursor-pointer">
        [RIGHT_CLICK]
      </button>
    </div>
  </section>

  <!-- KEYBOARD INPUT -->
  <section class="mt-6">
    <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
      [+] KEYBOARD INPUT
    </div>
    <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

    <input type="text" id="keyboard-input" placeholder="[TYPE HERE → SENDS TO PC...]"
      class="w-full text-[10px] font-mono border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] px-2.5 py-2 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] text-[#201d1d] dark:text-[#e5e5e5] focus:outline-none focus:border-[#201d1d] dark:focus:border-[#e5e5e5]" />

    <!-- Special keys -->
    <div class="grid grid-cols-4 gap-1.5 mt-2">
      <button class="kbd-btn">[ESC]</button>
      <button class="kbd-btn">[TAB]</button>
      <button class="kbd-btn">[ENTER]</button>
      <button class="kbd-btn">[DEL]</button>
      <button class="kbd-btn">[CTRL+C]</button>
      <button class="kbd-btn">[CTRL+V]</button>
      <button class="kbd-btn">[CTRL+Z]</button>
      <button class="kbd-btn">[ALT+TAB]</button>
    </div>
  </section>

  <!-- REMOTE TERMINAL -->
  <section class="mt-6">
    <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
      [x] REMOTE TERMINAL
    </div>
    <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

    <div class="border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] rounded-[4px] bg-[#0f0e0e] p-3">
      <div id="terminal-output"
        class="text-[10px] font-mono text-[#39ff14] h-[200px] overflow-y-auto leading-relaxed mb-2">
        <div class="text-[#646262]">BRAINDANCE REMOTE SHELL v1.0</div>
        <div class="text-[#646262]">Type a command and press Enter.</div>
        <div class="text-[#646262]">---</div>
      </div>
      <div class="flex gap-2">
        <span class="text-[10px] font-mono text-[#39ff14] py-1">&gt;</span>
        <input type="text" id="terminal-input"
          class="flex-1 text-[10px] font-mono bg-transparent border-b border-[rgba(57,255,20,0.3)] text-[#39ff14] focus:outline-none focus:border-[#39ff14] py-1"
          placeholder="enter command..." />
      </div>
    </div>
  </section>
</div>
```

---

## New Section Components (Implemented)

### Screenshot Viewer Modal

```html
<!-- Overlay modal for screenshot preview -->
<div id="screenshot-modal" class="fixed inset-0 z-[100] bg-black/80 backdrop-blur-sm hidden flex items-center justify-center p-4">
  <div class="max-w-lg w-full">
    <div class="flex justify-between items-center mb-2">
      <span class="text-[10px] font-bold text-[#a0a0a0]">[LIVE SCREENSHOT]</span>
      <button onclick="closeScreenshot()"
        class="text-[10px] font-bold text-[#e5e5e5] border border-[rgba(255,255,255,0.15)] px-2 py-0.5 rounded hover:bg-[rgba(255,255,255,0.1)] transition cursor-pointer">
        [CLOSE]
      </button>
    </div>
    <img id="screenshot-img" src="" alt="Screenshot"
      class="w-full rounded-[4px] border border-[rgba(255,255,255,0.1)]" />
    <div class="flex gap-2 mt-2">
      <button onclick="refreshScreenshot()"
        class="flex-1 text-[10px] font-bold border border-[rgba(255,255,255,0.15)] px-2 py-1.5 rounded-[4px] text-[#e5e5e5] hover:bg-[rgba(255,255,255,0.1)] transition text-center cursor-pointer">
        [REFRESH]
      </button>
      <a id="screenshot-download" href="" download="screenshot.png"
        class="flex-1 text-[10px] font-bold border border-[rgba(255,255,255,0.15)] px-2 py-1.5 rounded-[4px] text-[#e5e5e5] hover:bg-[rgba(255,255,255,0.1)] transition text-center cursor-pointer">
        [DOWNLOAD]
      </a>
    </div>
  </div>
</div>
```

---

### App Launcher Grid

```html
<section class="mt-6">
  <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
    [+] APP LAUNCHER
  </div>
  <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

  <div class="grid grid-cols-3 gap-2">
    <button onclick="launchApp('steam')"
      class="text-[10px] font-bold border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] px-2 py-3 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] text-[#201d1d] dark:text-[#e5e5e5] hover:bg-[#f1eeee] dark:hover:bg-[#201e1e] active:bg-[#e9e6e6] dark:active:bg-[#2a2727] transition text-center select-none cursor-pointer">
      STEAM
    </button>
    <button onclick="launchApp('discord')" class="...">DISCORD</button>
    <button onclick="launchApp('chrome')" class="...">CHROME</button>
    <button onclick="launchApp('spotify')" class="...">SPOTIFY</button>
    <button onclick="launchApp('task_manager')" class="...">TASK MGR</button>
    <button onclick="launchApp('explorer')" class="...">EXPLORER</button>
  </div>

  <!-- Custom launch -->
  <div class="flex gap-2 mt-3">
    <input type="text" id="custom-app-path" placeholder="[CUSTOM EXE PATH...]"
      class="flex-1 text-[10px] font-mono border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] px-2.5 py-1.5 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] text-[#201d1d] dark:text-[#e5e5e5] focus:outline-none focus:border-[#201d1d] dark:focus:border-[#e5e5e5]" />
    <button onclick="launchCustomApp()"
      class="text-[10px] font-bold border border-[#201d1d] dark:border-[#e5e5e5] px-3 py-1.5 rounded-[4px] bg-[#201d1d] dark:bg-[#e5e5e5] text-[#fdfcfc] dark:text-[#0f0e0e] hover:opacity-90 transition cursor-pointer">
      [RUN]
    </button>
  </div>
</section>
```

---

### Volume Slider Component

```html
<!-- Replace or augment existing media controls section -->
<div class="mt-3 border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] p-3 rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414]">
  <div class="flex justify-between items-center mb-2">
    <span class="text-[10px] font-bold text-[#646262] dark:text-[#a0a0a0]">[~] MASTER_VOLUME</span>
    <span id="volume-level" class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc]">---%</span>
  </div>
  <input type="range" id="volume-slider" min="0" max="100" step="1" value="50"
    oninput="updateVolumeLabel(this.value)"
    onchange="setVolume(this.value)"
    class="w-full h-1 bg-[rgba(15,0,0,0.08)] dark:bg-[rgba(255,255,255,0.08)] rounded-lg appearance-none cursor-pointer accent-[#201d1d] dark:accent-[#e5e5e5]" />
</div>
```

---

### System Info Panel

```html
<section class="mt-6">
  <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
    [x] SYSTEM HARDWARE PROFILE
  </div>
  <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

  <div class="border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] rounded-[4px] bg-[#fdfcfc] dark:bg-[#151414] divide-y divide-[rgba(15,0,0,0.12)] dark:divide-[rgba(255,255,255,0.08)] text-xs">
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">OS:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-os">---</span>
    </div>
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">CPU:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-cpu">---</span>
    </div>
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">CORES:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-cores">---</span>
    </div>
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">RAM:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-ram">---</span>
    </div>
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">ARCH:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-arch">---</span>
    </div>
    <div class="p-3 flex justify-between">
      <span class="font-bold text-[#646262] dark:text-[#a0a0a0]">PYTHON:</span>
      <span class="text-[#201d1d] dark:text-[#e5e5e5]" id="sysinfo-python">---</span>
    </div>
  </div>
</section>
```

---

### Event Log / Audit Feed

```html
<section class="mt-6">
  <div class="text-xs font-bold text-[#201d1d] dark:text-[#fdfcfc] tracking-wider mb-1">
    [x] ACTION LOG
  </div>
  <div class="h-[1px] bg-[rgba(15,0,0,0.12)] dark:bg-[rgba(255,255,255,0.08)] w-full mb-3"></div>

  <div id="event-log"
    class="border border-[rgba(15,0,0,0.12)] dark:border-[rgba(255,255,255,0.08)] rounded-[4px] bg-[#0f0e0e] p-3 max-h-[300px] overflow-y-auto">
    <!-- Each log entry -->
    <div class="text-[10px] font-mono leading-relaxed">
      <span class="text-[#6c6c6c]">[15:30:22]</span>
      <span class="text-[#39ff14]">MACRO_EXEC</span>
      <span class="text-[#a0a0a0]">LOCK_PC — 192.168.100.67</span>
    </div>
  </div>
</section>
```

---

## JavaScript Patterns for New Features (Implemented)

### Generic fetch helper (reuse everywhere)

```javascript
async function apiCall(endpoint, method = 'GET', body = null) {
  const opts = { method };
  if (body) {
    opts.headers = { 'Content-Type': 'application/json' };
    opts.body = JSON.stringify(body);
  }
  try {
    const res = await fetch(`${API_BASE}${endpoint}`, opts);
    const data = await res.json();
    return { ok: res.ok, data };
  } catch (err) {
    return { ok: false, data: { message: 'Connection failed.' } };
  }
}

// Usage:
const { ok, data } = await apiCall('/api/screenshot');
const { ok, data } = await apiCall('/api/macro/launch', 'POST', { app: 'steam' });
```

### Touchpad handler (pointer events)

```javascript
let lastX = 0, lastY = 0, isDragging = false;
const pad = document.getElementById('touchpad-area');

pad.addEventListener('pointerdown', (e) => {
  isDragging = true;
  lastX = e.clientX;
  lastY = e.clientY;
  pad.setPointerCapture(e.pointerId);
});

pad.addEventListener('pointermove', (e) => {
  if (!isDragging) return;
  const dx = e.clientX - lastX;
  const dy = e.clientY - lastY;
  lastX = e.clientX;
  lastY = e.clientY;
  // Throttle: only send if movement is significant
  if (Math.abs(dx) > 1 || Math.abs(dy) > 1) {
    apiCall('/api/input/mouse', 'POST', { action: 'move', dx, dy });
  }
});

pad.addEventListener('pointerup', () => { isDragging = false; });
```

### Terminal input handler

```javascript
document.getElementById('terminal-input').addEventListener('keydown', async (e) => {
  if (e.key !== 'Enter') return;
  const input = e.target;
  const cmd = input.value.trim();
  if (!cmd) return;

  const output = document.getElementById('terminal-output');
  output.innerHTML += `<div class="text-[#e5e5e5]">&gt; ${cmd}</div>`;
  input.value = '';

  const { ok, data } = await apiCall('/api/cmd', 'POST', { command: cmd });
  if (ok) {
    output.innerHTML += `<div class="text-[#39ff14] whitespace-pre-wrap">${data.stdout || ''}</div>`;
    if (data.stderr) {
      output.innerHTML += `<div class="text-[#ff6c60] whitespace-pre-wrap">${data.stderr}</div>`;
    }
  } else {
    output.innerHTML += `<div class="text-[#ff6c60]">ERROR: ${data.message}</div>`;
  }
  output.scrollTop = output.scrollHeight;
});
```

---

## Notification Badge Pattern (Implemented)

Add an unread count badge to the header for action log / notification mirroring:

```html
<!-- In header, next to SETTINGS button -->
<div class="relative">
  <button onclick="switchPage('logs')" class="...">
    [LOG]
  </button>
  <span id="log-badge"
    class="absolute -top-1 -right-1 bg-red-600 text-white text-[7px] font-bold rounded-full w-3.5 h-3.5 flex items-center justify-center hidden">
    3
  </span>
</div>
```

---

*UI component reference for BRAINDANCE. project — 2026-05-21*
