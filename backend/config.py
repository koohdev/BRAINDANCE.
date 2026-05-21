import os
import json

CONFIG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'braindance_config.json'))

class Config:
    def __init__(self):
        self.auth_token = ""
        self.allowed_ips = []
        self.firewall_enabled = False
        self.remote_shell_enabled = True
        self.load()

    def load(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, 'r') as f:
                    data = json.load(f)
                    self.auth_token = data.get("auth_token", "")
                    self.allowed_ips = data.get("allowed_ips", [])
                    self.firewall_enabled = data.get("firewall_enabled", False)
                    self.remote_shell_enabled = data.get("remote_shell_enabled", True)
            except Exception as e:
                print(f"Error loading configuration: {e}")

    def save(self):
        try:
            with open(CONFIG_PATH, 'w') as f:
                json.dump(self.to_dict(), f, indent=2)
        except Exception as e:
            print(f"Error saving configuration: {e}")

    def to_dict(self):
        return {
            "auth_token": self.auth_token,
            "allowed_ips": self.allowed_ips,
            "firewall_enabled": self.firewall_enabled,
            "remote_shell_enabled": self.remote_shell_enabled
        }

config = Config()
