from flask import Flask, jsonify, request
from flask_cors import CORS
from backend.config import config
from backend.routes.telemetry import telemetry_bp
from backend.routes.macros import macros_bp
from backend.routes.files import files_bp
from backend.routes.network import network_bp

def create_app():
    app = Flask(__name__)
    CORS(app)

    # Firewall Middleware (IP Whitelist check)
    @app.before_request
    def check_firewall():
        if config.firewall_enabled:
            client_ip = request.remote_addr
            # Allow loopback connections by default to prevent self lockout
            if client_ip not in config.allowed_ips and client_ip not in ('127.0.0.1', '::1', 'localhost'):
                return jsonify({
                    'status': 'forbidden',
                    'message': f'Access denied: IP {client_ip} is not in the whitelist.'
                }), 403

    # Register blueprints
    app.register_blueprint(telemetry_bp)
    app.register_blueprint(macros_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(network_bp)

    return app
