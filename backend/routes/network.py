import time
import urllib.request
from flask import Blueprint, jsonify, request
from backend.utils.system import get_gateway_ip, ping_host

network_bp = Blueprint('network', __name__)

@network_bp.route('/api/network/ping', methods=['GET'])
def get_network_ping():
    gateway = get_gateway_ip()
    gateway_ping = ping_host(gateway)
    internet_ping = ping_host("8.8.8.8")
    return jsonify({
        'gateway': gateway,
        'gateway_ping': f"{gateway_ping} ms" if gateway_ping is not None else "TIMEOUT",
        'internet_ping': f"{internet_ping} ms" if internet_ping is not None else "TIMEOUT",
        'status': 'success'
    }), 200

@network_bp.route('/api/network/speedtest', methods=['POST'])
def run_speedtest():
    url = "https://speed.cloudflare.com/__down?bytes=5000000"
    start_time = time.time()
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as response:
            data = response.read()
        duration = time.time() - start_time
        size = len(data)
        
        if duration <= 0:
            duration = 0.1
            
        speed_bps = (size * 8) / duration
        speed_mbps = round(speed_bps / (1024 * 1024), 2)
        
        return jsonify({
            'status': 'success',
            'download_mbps': speed_mbps,
            'duration_sec': round(duration, 2),
            'size_bytes': size,
            'message': f"Download completed. Speed: {speed_mbps} Mbps"
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f"Speed test failed: {str(e)}"
        }), 500

@network_bp.route('/api/network/wol', methods=['POST'])
def send_wol_packet():
    import socket
    data = request.get_json() or {}
    mac = data.get('mac', '').strip()
    ip = data.get('ip', '255.255.255.255').strip()
    port = data.get('port', 9)
    
    if not mac:
        return jsonify({'status': 'error', 'message': 'No MAC address specified.'}), 400
        
    try:
        clean_mac = mac.replace(':', '').replace('-', '').strip()
        if len(clean_mac) != 12:
            return jsonify({'status': 'error', 'message': 'Invalid MAC address format (must be 12 hex characters).'}), 400
            
        mac_bytes = bytes.fromhex(clean_mac)
        magic_packet = b'\xff' * 6 + mac_bytes * 16
        
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(magic_packet, (ip, port))
        sock.close()
        
        # Log action to audit logs if macros logging utility is available
        try:
            from backend.routes.macros import log_action
            log_action("NETWORK", f"WOL broadcast sent to {mac}")
        except Exception:
            pass
            
        return jsonify({'status': 'success', 'message': f'Wake-on-LAN magic packet broadcasted to {mac}.'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

