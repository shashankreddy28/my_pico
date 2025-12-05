# http_server.py
import socket
import ure as re
import time
import machine
from wifi_manager import start_ap
from ubinascii import unhexlify

CRLF = "\r\n"

def url_decode(s):
    # very small url decode: + -> space, %xx hex -> char
    s = s.replace("+", " ")
    def repl(m):
        return chr(int(m.group(1), 16))
    return re.sub(r"%([0-9A-Fa-f]{2})", repl, s)

class SimpleHTTPServer:
    def __init__(self, config_manager, get_led, set_led, config_mode=True, host='0.0.0.0', port=80):
        self.config_manager = config_manager
        self.get_led = get_led
        self.set_led = set_led
        self.config_mode = config_mode
        self.host = host
        self.port = port
        self.ap = None
        if self.config_mode:
            # start AP with defaults
            self.ap = start_ap()

    def start(self):
        addr = socket.getaddrinfo(self.host, self.port)[0][-1]
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(addr)
        s.listen(1)
        print("Listening on", addr)
        while True:
            try:
                cl, addr = s.accept()
                cl.settimeout(1)
                print("Client from", addr)
                self.handle_client(cl)
            except Exception as e:
                print("Accept/serve error:", e)

    def handle_client(self, cl):
        try:
            req = b""
            # Read until headers end
            # while CRLF.encode() * 2 not in req:
            #     chunk = cl.recv(512)
            #     if not chunk:
            #         break
            #     req += chunk
            #     if len(req) > 4096:
            #         break
            for _ in range(20):  # read at most 20 chunks
                try:
                    chunk = cl.recv(256)
                    if not chunk:
                        break
                    req += chunk
                    # headers complete
                    if b"\r\n\r\n" in req:
                        break
                except:
                    break

            header_part = req.decode('utf-8', 'ignore')
            # parse request line
            first_line = header_part.split(CRLF)[0]
            if first_line.strip() == "":
                self.send_response(cl, 400, "Bad Request", "")
                cl.close()
                return
            parts = first_line.split()
            if len(parts) < 2:
                self.send_response(cl, 400, "Bad Request", "")
                cl.close()
                return
            method = parts[0]
            path = parts[1]
            headers = {}
            for line in header_part.split(CRLF)[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip().lower()] = v.strip()
            body = b""
            if method == "POST":
                content_length = int(headers.get("content-length", "0"))
                # we may have read some of the body already
                split_idx = header_part.find(CRLF + CRLF)
                if split_idx != -1:
                    already = req[split_idx+4:]
                    body = already
                to_read = content_length - len(body)
                while to_read > 0:
                    chunk = cl.recv(512)
                    if not chunk:
                        break
                    body += chunk
                    to_read -= len(chunk)
                body = body.decode('utf-8', 'ignore')
            # Routing
            if method == "GET":
                self.handle_get(cl, path)
            elif method == "POST":
                self.handle_post(cl, path, body)
            else:
                self.send_response(cl, 405, "Method Not Allowed", "")
        except Exception as e:
            print("Request handling error:", e)
            try:
                self.send_response(cl, 500, "Internal Server Error", "Server error")
            except:
                pass
        finally:
            try:
                cl.close()
            except:
                pass

    def handle_get(self, cl, path):
        if path in ("/favicon.ico", "/apple-touch-icon.png", "/apple-touch-icon-precomposed.png"):
            self.send_response(cl, 404, "Not Found", "")
            return

        # config mode: redirect all GETs except /config.html and /save-config to config page
        if self.config_mode and path != "/config.html":
            self.send_redirect(cl, "/config.html")
            return

        if path == "/" or path == "/index.html":
            content = self.load_file("index.html")
            if content is None:
                self.send_response(cl, 404, "Not Found", "index.html missing")
            else:
                # Replace simple placeholder for LED state
                led_state = "ON" if self.get_led() else "OFF"
                content = content.replace("{{LED_STATE}}", led_state)
                self.send_response(cl, 200, "OK", content, content_type="text/html")
        elif path == "/config.html":
            content = self.load_file("config.html")
            if content is None:
                self.send_response(cl, 404, "Not Found", "config.html missing")
            else:
                self.send_response(cl, 200, "OK", content, content_type="text/html")
        # elif path == "/toggle":
        elif path.startswith("/toggle"):
            # toggle led and then redirect to index
            new_state = not self.get_led()
            self.set_led(new_state)
            # persist LED state if config exists
            cfg = self.config_manager.load() or {}
            cfg['led_state'] = 1 if new_state else 0
            self.config_manager.save(cfg)
            self.send_redirect(cl, "/")

        else:
            self.send_response(cl, 404, "Not Found", "File not found")

    def handle_post(self, cl, path, body):
        # only endpoint expected for POST is /save-config
        if path == "/save-config":
            # body expected like: ssid=MY%20SSID&password=secret
            params = {}
            for part in body.split("&"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    params[k] = url_decode(v)
            ssid = params.get("ssid", "").strip()
            password = params.get("password", "").strip()
            if not ssid or not password:
                self.send_response(cl, 400, "Bad Request", "SSID and password required")
                return
            # save config
            cfg = {'ssid': ssid, 'password': password, 'led_state': 1 if self.get_led() else 0}
            if self.config_manager.save(cfg):
                # reply with small page informing user and reboot after delay
                body = ("<html><body>"
                        "<h3>Configuration saved. Rebooting...</h3>"
                        "<p>SSID: {}</p>"
                        "</body></html>").format(ssid)
                self.send_response(cl, 200, "OK", body, content_type="text/html")
                # wait a little then reboot
                time.sleep(2)
                try:
                    machine.reset()
                except Exception as e:
                    print("Failed to reset:", e)
            else:
                self.send_response(cl, 500, "Internal Server Error", "Failed to save config")
        else:
            self.send_response(cl, 405, "Method Not Allowed", "")

    def send_response(self, client, status_code, reason, payload, content_type="text/plain"):
        if isinstance(payload, str):
            payload = payload.encode()
        headers = [
            "HTTP/1.1 {} {}".format(status_code, reason),
            "Content-Length: {}".format(len(payload)),
            "Content-Type: {}".format(content_type),
            "", ""
        ]
        try:
            client.send("\r\n".join(headers).encode())
            if payload:
                client.send(payload)
        except Exception as e:
            print("send_response error:", e)

    def send_redirect(self, client, location):
        headers = [
            "HTTP/1.1 302 Moved",
            "Location: {}".format(location),
            "Content-Length: 0",
            "", ""
        ]
        try:
            client.send("\r\n".join(headers).encode())
        except Exception as e:
            print("send_redirect error:", e)

    def load_file(self, path):
        try:
            with open(path, "r") as f:
                return f.read()
        except:
            return None
