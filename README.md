# 📘 **README --- Raspberry Pi Pico W LED Controller (CS 401 Final Project)**

## **Overview**

This project implements a simple IoT device using the **Raspberry Pi
Pico W**.\
The device:

-   Hosts a **basic HTTP server**
-   Provides a **configuration page** to set Wi-Fi SSID and password
-   Automatically **stores configuration** and **reboots**
-   Connects to Wi-Fi and then exposes a **main control page**
-   Allows you to **toggle the onboard LED** and displays its current
    state

The entire solution uses only **MicroPython**, **sockets**, and **static
HTML** (no JavaScript).\
All HTTP parsing, routing, and responses are manually implemented using
string operations, as required by the assignment.

------------------------------------------------------------------------

# 📁 **Project Structure**

    app.py
    wifi_manager.py
    http_server.py
    index.html
    config.html
    config.json     (auto-created after saving Wi-Fi credentials)

### **app.py**

-   Orchestrates startup
-   Loads Wi-Fi configuration
-   Attempts station-mode (client) Wi-Fi connection
-   If connection fails, switches to Access Point (AP) mode
-   Starts the HTTP server

### **wifi_manager.py**

-   Loads and saves Wi-Fi and LED configuration (`config.json`)
-   Implements STA (client) mode Wi-Fi connection logic
-   Creates AP mode hotspot for configuration

### **http_server.py**

-   Implements a manual HTTP server using sockets
-   Parses GET and POST requests
-   Serves HTML files
-   Redirects when needed
-   Handles `/toggle` and `/save-config`
-   Provides logic for config mode vs normal mode

### **index.html**

-   Main UI for controlling LED
-   Displays current LED state
-   Contains a simple toggle button

### **config.html**

-   Form for entering SSID and password
-   Sends credentials via POST to `/save-config`

### **config.json**

-   Created automatically after Wi-Fi setup
-   Example:

``` json
{
  "ssid": "MyNetwork",
  "password": "mypassword123",
  "led_state": 1
}
```

------------------------------------------------------------------------

# 🔌 **How the System Works (Startup Flow)**

## **1. First Boot --- No `config.json`**

When the Pico W powers on:

1.  `app.py` checks for `config.json`
2.  Because the file doesn't exist, it enters **Configuration Mode**
3.  Configuration Mode starts a Wi-Fi hotspot:

```{=html}
<!-- -->
```
    SSID: MicroPython
    Password: Password1234

4.  The HTTP server runs in AP mode
5.  Any attempt to access `/` or `/index.html` redirects to
    `/config.html`

This prevents controlling the LED before setup is complete (required per
assignment).

------------------------------------------------------------------------

# 📶 **2. Using the Configuration Mode (AP Mode)**

### **Step-by-Step**

1.  On your laptop/phone, connect to:

        Wi-Fi: MicroPython
        Password: Password1234

2.  In your browser, open:

        http://192.168.4.1/

3.  The device automatically redirects to `/config.html`

4.  Enter your home Wi-Fi SSID and password

5.  Click **Save & Reboot**

### **What happens internally:**

-   The POST request `/save-config` stores the data in `config.json`

-   A confirmation page is displayed

-   The Pico waits 2 seconds

-   The device executes:

    ``` python
    machine.reset()
    ```

-   The AP mode hotspot shuts down\

-   The Pico disconnects from your computer (normal)

------------------------------------------------------------------------

# 🔁 **3. After Reboot --- Device Attempts Wi-Fi Connection**

Upon reboot:

1.  `app.py` loads `config.json`
2.  It attempts to connect to the provided Wi-Fi for up to **15
    seconds**
3.  Two possibilities:

------------------------------------------------------------------------

### **A) Connection succeeds**

-   Terminal output shows:

        Connected, IP: 192.168.X.X

-   The Pico runs the HTTP server in **normal mode**

-   Visit the IP shown in the REPL:

        http://<pico-ip>/

-   You now see the **LED Control Page**

------------------------------------------------------------------------

### **B) Connection fails (wrong password, out of range, network unavailable)**

-   After 15 seconds, connection attempt stops
-   STA mode is disabled
-   The Pico automatically re-enters **AP Mode**
-   You must reconnect to the AP again and re-enter credentials

This behavior matches the project requirements.

------------------------------------------------------------------------

# 💡 **4. Main Interface (Normal Mode)**

Once connected to your regular Wi-Fi, open:

    http://<pico-ip>/

You will see:

-   The current LED state (`ON` / `OFF`)
-   A **Toggle** button
-   A link back to the configuration page

Pressing **Toggle** sends a GET request to:

    /toggle

The server: - Toggles the onboard LED - Updates `config.json` with the
new state - Redirects back to `/` to update the UI
