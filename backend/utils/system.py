import subprocess
import json
import re
import ctypes
import logging

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
#  AMD ADL (AMD Display Library) – GPU telemetry via ctypes
# ─────────────────────────────────────────────────────────────
# The atiadlxx.dll ships with every AMD driver installation.
# We use the ADL2_New_QueryPMLogData_Get function which exposes
# real-time temperature, utilization, clocks, fan, power, etc.
# ─────────────────────────────────────────────────────────────

# PMLog sensor indices (from AMD ADL SDK adl_defines.h)
_PMLOG_TEMPERATURE_EDGE    = 8
_PMLOG_TEMPERATURE_HOTSPOT = 27
_PMLOG_FAN_RPM             = 14
_PMLOG_INFO_ACTIVITY_GFX   = 19
_PMLOG_ASIC_POWER          = 23


class _ADLAdapterInfo(ctypes.Structure):
    _fields_ = [
        ("iSize", ctypes.c_int),
        ("iAdapterIndex", ctypes.c_int),
        ("strUDID", ctypes.c_char * 256),
        ("iBusNumber", ctypes.c_int),
        ("iDeviceNumber", ctypes.c_int),
        ("iFunctionNumber", ctypes.c_int),
        ("iVendorID", ctypes.c_int),
        ("strAdapterName", ctypes.c_char * 256),
        ("strDisplayName", ctypes.c_char * 256),
        ("iPresent", ctypes.c_int),
        ("iExist", ctypes.c_int),
        ("strDriverPath", ctypes.c_char * 256),
        ("strDriverPathExt", ctypes.c_char * 256),
        ("strPNPString", ctypes.c_char * 256),
        ("iOSDisplayIndex", ctypes.c_int),
    ]


class _ADLSingleSensorData(ctypes.Structure):
    _fields_ = [
        ("supported", ctypes.c_int),
        ("value", ctypes.c_int),
    ]


class _ADLPMLogDataOutput(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.c_int),
        ("sensors", _ADLSingleSensorData * 256),
    ]


_ADL_MALLOC_CB = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_int)


@_ADL_MALLOC_CB
def _adl_malloc(size):
    return ctypes.cast(ctypes.create_string_buffer(size), ctypes.c_void_p).value


# Module-level ADL state (initialised lazily once)
_adl = None             # CDLL handle
_adl_adapters = None    # list of (adapter_index, adapter_name, bus_number)
_adl_available = None   # tri-state: None = not tried, True/False


def _adl_init():
    """Lazily initialise the AMD ADL library and enumerate unique adapters."""
    global _adl, _adl_adapters, _adl_available

    if _adl_available is not None:
        return _adl_available

    try:
        _adl = ctypes.CDLL("atiadlxx.dll")
        ret = _adl.ADL_Main_Control_Create(_adl_malloc, 1)
        if ret != 0:
            raise RuntimeError(f"ADL_Main_Control_Create returned {ret}")

        num = ctypes.c_int(0)
        _adl.ADL_Adapter_NumberOfAdapters_Get(ctypes.byref(num))

        arr = (_ADLAdapterInfo * num.value)()
        for i in range(num.value):
            arr[i].iSize = ctypes.sizeof(_ADLAdapterInfo)
        _adl.ADL_Adapter_AdapterInfo_Get(
            ctypes.cast(arr, ctypes.c_void_p), ctypes.sizeof(arr)
        )

        # De-duplicate by PCI bus (multiple adapter entries share the same GPU)
        seen_buses = set()
        _adl_adapters = []
        for i in range(num.value):
            key = (arr[i].iBusNumber, arr[i].iDeviceNumber)
            if key not in seen_buses:
                seen_buses.add(key)
                _adl_adapters.append((
                    arr[i].iAdapterIndex,
                    arr[i].strAdapterName.decode('utf-8', errors='replace').strip(),
                    arr[i].iBusNumber,
                ))

        # Sort by bus number so discrete GPU (lower PCIe bus) comes first,
        # matching Win32_VideoController enumeration order.
        _adl_adapters.sort(key=lambda x: x[2])

        _adl_available = True
        logger.info("ADL initialised — %d unique GPU adapter(s) found", len(_adl_adapters))
        return True

    except Exception as exc:
        logger.debug("ADL not available: %s", exc)
        _adl = None
        _adl_adapters = None
        _adl_available = False
        return False


def _read_pmlog(adapter_index):
    """
    Read PMLog sensor data for a single adapter.
    Returns dict with keys: temp, hotspot, load, fan_rpm, power (or None).
    """
    if not _adl:
        return {}
    try:
        pmlog = _ADLPMLogDataOutput()
        pmlog.size = ctypes.sizeof(_ADLPMLogDataOutput)
        ret = _adl.ADL2_New_QueryPMLogData_Get(
            ctypes.c_void_p(None), adapter_index, ctypes.byref(pmlog)
        )
        if ret != 0:
            return {}

        def _val(sid):
            s = pmlog.sensors[sid]
            return s.value if s.supported else None

        return {
            'temp':     _val(_PMLOG_TEMPERATURE_EDGE),
            'hotspot':  _val(_PMLOG_TEMPERATURE_HOTSPOT),
            'load':     _val(_PMLOG_INFO_ACTIVITY_GFX),
            'fan_rpm':  _val(_PMLOG_FAN_RPM),
            'power':    _val(_PMLOG_ASIC_POWER),
        }
    except Exception:
        return {}


def _get_gpu_status_adl():
    """
    Build GPU status list from AMD ADL PMLog (fast, real temp + utilization).
    Returns list of dicts, or None if ADL isn't available.
    """
    if not _adl_init():
        return None

    gpus = []
    for adapter_idx, adapter_name, bus_num in _adl_adapters:
        sensors = _read_pmlog(adapter_idx)
        gpus.append({
            'id':   len(gpus),
            'name': adapter_name.upper(),
            'load': float(sensors.get('load') or 0),
            'temp': sensors.get('temp'),
        })

    return gpus if gpus else None


# ─────────────────────────────────────────────────────────────
#  Fallback: Windows performance-counter approach (non-AMD)
# ─────────────────────────────────────────────────────────────

def _get_gpu_utilization_by_luid():
    """
    Reads real GPU utilisation % per adapter from Windows perf counters.
    Groups engine counters by LUID (not phys_N).
    Returns a dict: {luid_suffix (str): max_utilisation_pct (float)}
    """
    ps_script = (
        "try {"
        "  $e = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -EA Stop;"
        "  $grouped = @{};"
        "  foreach ($item in $e) {"
        "    $m = [regex]::Match($item.Name, 'luid_0x[0-9a-fA-F]+_0x([0-9a-fA-F]+)_phys_');"
        "    if ($m.Success) {"
        "      $key = $m.Groups[1].Value;"
        "      if (-not $grouped.ContainsKey($key)) { $grouped[$key] = 0 };"
        "      if ($item.UtilizationPercentage -gt $grouped[$key]) {"
        "        $grouped[$key] = $item.UtilizationPercentage"
        "      }"
        "    }"
        "  };"
        "  $grouped.GetEnumerator() | ForEach-Object {"
        "    [PSCustomObject]@{ luid=$_.Key; pct=[math]::Round($_.Value,1) }"
        "  } | ConvertTo-Json"
        "} catch { Write-Output '[]' }"
    )
    try:
        result = subprocess.run(
            ['powershell', '-NonInteractive', '-NoProfile', '-Command', ps_script],
            capture_output=True, text=True, timeout=8
        )
        out = result.stdout.strip()
        if not out or out == '[]':
            return {}
        data = json.loads(out)
        if isinstance(data, dict):
            data = [data]
        return {item['luid']: float(item['pct']) for item in data if 'luid' in item and 'pct' in item}
    except Exception:
        return {}


def _get_luid_vram_map():
    """Map LUID suffix -> dedicated VRAM bytes from GPUAdapterMemory counter."""
    ps_script = (
        "try {"
        "  Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory -EA Stop |"
        "  ForEach-Object {"
        "    $m = [regex]::Match($_.Name, 'luid_0x[0-9a-fA-F]+_0x([0-9a-fA-F]+)_phys_');"
        "    if ($m.Success) {"
        "      [PSCustomObject]@{ luid=$m.Groups[1].Value; vram=$_.DedicatedUsage }"
        "    }"
        "  } | ConvertTo-Json"
        "} catch { Write-Output '[]' }"
    )
    try:
        result = subprocess.run(
            ['powershell', '-NonInteractive', '-NoProfile', '-Command', ps_script],
            capture_output=True, text=True, timeout=8
        )
        out = result.stdout.strip()
        if not out or out == '[]':
            return {}
        data = json.loads(out)
        if isinstance(data, dict):
            data = [data]
        vram_map = {}
        for item in data:
            if 'luid' in item and 'vram' in item:
                luid = item['luid']
                vram = int(item['vram'])
                if luid not in vram_map or vram > vram_map[luid]:
                    vram_map[luid] = vram
        return vram_map
    except Exception:
        return {}


def _get_gpu_status_fallback():
    """Fallback GPU status via Win32_VideoController + perf counters (no temp)."""
    gpus = []
    util_by_luid = _get_gpu_utilization_by_luid()
    vram_by_luid = _get_luid_vram_map()

    try:
        cmd = 'powershell -NonInteractive -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM | ConvertTo-Json"'
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True, timeout=8)
        if result.stdout.strip():
            data = json.loads(result.stdout)
            if isinstance(data, dict):
                data = [data]

            available_luids = sorted(vram_by_luid.keys(), key=lambda k: vram_by_luid[k], reverse=True)

            for idx, item in enumerate(data):
                name = item.get('Name', f'GPU_{idx}').upper()
                real_load = None
                if available_luids:
                    matched_luid = available_luids.pop(0)
                    real_load = util_by_luid.get(matched_luid)
                if real_load is None:
                    real_load = 0.0

                gpus.append({
                    'id': idx,
                    'name': name,
                    'load': real_load,
                    'temp': None,
                })
    except Exception:
        pass

    return gpus


# ─────────────────────────────────────────────────────────────
#  Public API
# ─────────────────────────────────────────────────────────────

def get_windows_gpu_status():
    """
    Returns a list of GPU dicts with keys: id, name, load, temp.
    Tries AMD ADL first (fast, includes temperature), then falls back
    to Windows perf counters (slower, no temperature).
    Always returns exactly 2 entries (pads with OFFLINE if needed).
    """
    gpus = _get_gpu_status_adl() or _get_gpu_status_fallback()

    while len(gpus) < 2:
        idx = len(gpus)
        gpus.append({'id': idx, 'name': f'GPU_{idx}_OFFLINE', 'load': 0.0, 'temp': None})
    return gpus[:2]


_cached_gateway = None

def get_gateway_ip():
    global _cached_gateway
    if _cached_gateway:
        return _cached_gateway
        
    try:
        cmd = "powershell -Command \"Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Select-Object -ExpandProperty NextHop -First 1\""
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        gw = result.stdout.strip()
        if gw and re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", gw):
            _cached_gateway = gw
            return gw
    except Exception:
        pass
        
    try:
        result = subprocess.run(['ipconfig'], capture_output=True, text=True)
        match = re.findall(r"Default Gateway.*: ([\d\.]+)", result.stdout)
        if match:
            for gw in match:
                if gw != '0.0.0.0' and gw.strip():
                    _cached_gateway = gw.strip()
                    return _cached_gateway
    except Exception:
        pass
        
    return "192.168.100.1"

def ping_host(host):
    try:
        cmd = f"ping -n 1 -w 800 {host}"
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        match = re.search(r"time[=<](\d+)ms", result.stdout)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return None
