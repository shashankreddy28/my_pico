# wifi_manager.py
import network
import time
import json
import os

CONFIG_PATH = "config.json"

def load_config_from_file():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.loads(f.read())
    except Exception as e:
        # file not present or invalid
        return None

def save_config_to_file(cfg: dict):
    try:
        with open(CONFIG_PATH, "w") as f:
            f.write(json.dumps(cfg))
        return True
    except Exception as e:
        print("Failed to save config:", e)
        return False

class ConfigManager:
    def load(self):
        return load_config_from_file()

    def save(self, config: dict):
        return save_config_to_file(config)

# Connect to SSID/password in station mode. Timeout in seconds.
def connect_sta(ssid, password, timeout=15):
    sta = network.WLAN(network.STA_IF)
    if not sta.active():
        sta.active(True)
    sta.connect(ssid, password)
    for _ in range(timeout):
        if sta.isconnected():
            print("Connected, IP:", sta.ifconfig()[0])
            return True
        time.sleep(1)
    try:
        sta.disconnect()
    except:
        pass
    sta.active(False)
    return False

# Create an AP hotspot for configuration with default credentials
def start_ap(essid="MicroPython", password="Password1234"):
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=essid, password=password)
    # wait briefly for AP to come up
    for _ in range(3):
        if ap.active():
            break
        time.sleep(0.5)
    print("AP started:", essid)
    return ap

def is_connected():
    sta = network.WLAN(network.STA_IF)
    return sta.isconnected()
