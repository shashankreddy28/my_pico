# main.py
# Orchestrates startup: load config, try connect, start HTTP server.
import gc
import time
import machine
from wifi_manager import ConfigManager, connect_sta, start_ap, is_connected
from http_server import SimpleHTTPServer

gc.collect()

LED_PIN = machine.Pin("LED", machine.Pin.OUT)

def set_led(state: bool):
    LED_PIN.value(1 if state else 0)

def get_led():
    return bool(LED_PIN.value())

def main():
    cfg = ConfigManager()
    config = cfg.load()  # may return None

    config_mode = True
    if config and 'ssid' in config and 'password' in config:
        # try to connect as client
        print("Attempting to connect to stored SSID...")
        if connect_sta(config['ssid'], config['password'], timeout=15):
            print("Connected in STA mode.")
            config_mode = False
        else:
            print("Failed to connect to network; entering config (AP) mode.")
            config_mode = True
    else:
        print("No config found; entering config (AP) mode.")
        config_mode = True

    # restore LED state if available
    if config and 'led_state' in config:
        set_led(bool(config['led_state']))
    else:
        set_led(False)

    server = SimpleHTTPServer(config_manager=cfg, get_led=get_led, set_led=set_led, config_mode=config_mode)
    server.start()  # blocking - serves forever

if __name__ == "__main__":
    main()
