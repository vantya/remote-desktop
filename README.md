**Project Overview**
- **Name**: Remote Desktop Host: lightweight remote screen sharing and control host.
- **Description**: A Python-based remote desktop host that captures the host screen, streams JPEG frames to browser clients over WebSocket, and accepts mouse/keyboard events from the client to control the host. Includes a Tkinter GUI to start/stop the host and configure basic settings.

**Features**
- **Live Screen Streaming**: Streams periodic JPEG screen frames to connected browser clients.
- **Remote Input**: Receives mouse and keyboard events from clients and injects them using `pyautogui`.
- **Browser Client**: Built-in lightweight HTML/JS client served by an HTTP server; connects over WebSocket for real-time updates.
- **GUI Host**: A simple Tkinter GUI (`RemoteDesktopGUI`) for starting/stopping the host, changing ports, quality and FPS.
- **Cursor Tracking**: Optional cursor updates are sent separately for smoother cursor movement.

**Requirements**
- **Python**: 3.8+ (tested on 3.14 in the development environment). Windows is the recommended platform.
- **Python packages**: `pillow`, `pyautogui`, `websocket-server` (the project also imports `websocket`).

**Installation**
- **Install packages**: Run the following in PowerShell (or adapt for your Python executable):

```powershell
python -m pip install pillow pyautogui websocket-server
# Or, if your environment needs the full package name:
# python -m pip install pillow pyautogui websocket-server
```

- **Project files**: Main entrypoint is `main.py` located at the repository root.

**Usage**
- **Start the GUI host**: From the project directory run:

```powershell
python .\main.py
```

- **Web client**: When the host starts, it prints the web client URL (default `http://<host_ip>:8080`). Open that URL in a browser on the same network to connect. The client uses WebSocket to connect to `ws://<host_ip>:9001` by default.

- **Controls**: Use the GUI to change `Web Port`, `WebSocket Port`, `Screen Quality` and `FPS`. Click `Start Host` to begin serving the web client and WebSocket.

**Configuration**
- **Default ports**: Web server port `8080`, WebSocket port `9001`. These are configurable in the GUI before starting the host.
- **Screen quality & FPS**: Lower quality improves throughput; lower FPS reduces CPU/network usage.
- **Cursor visibility**: Toggle whether the client's cursor is shown on the web client.

**Security & Privacy**
- **No authentication**: This project does not implement authentication or encryption. Do not expose the host to untrusted networks.
- **Firewall**: Ensure your Windows firewall permits the chosen ports or use a secure network.
- **Access control**: Run only on trusted networks or add a reverse proxy with TLS and auth if you need remote access.

**Troubleshooting**
- **Missing packages**: If you see "Missing ..." messages, install the packages shown with `pip install`.
- **Port binding errors**: If a port is in use, change the port in the GUI or stop the conflicting process.
- **Screen capture errors**: On some systems, screen capture may require running the process with appropriate permissions.
- **No client updates**: Confirm WebSocket URL printed in console matches the client and that both devices are on the same network.

**Development Notes**
- **Main classes**: `RemoteDesktopHost` (server logic, capture and input handling), `RemoteDesktopGUI` (Tkinter GUI wrapper).
- **Key functions**:
  - `capture_screen()` : Captures and JPEG-encodes the host screen.
  - `screen_broadcast_loop()` : Periodically sends frames to connected clients.
  - `handle_mouse_event()` / `handle_keyboard_event()` : Map client events to `pyautogui` actions.
  - `get_web_client_html()` : Generates the HTML/JS web client served to browsers.

- **Files**:
  - `main.py` : Full application source (GUI + host + embedded web client HTML).

**Suggested next steps**
- **Optional**: Create a `requirements.txt` and/or `pyproject.toml` for reproducible installs.
- **Optional**: Add authentication (token-based or HTTP basic) and TLS for secure remote access.

**Disclaimer**
- **Use at your own risk**: This project provides remote control capabilities. Be careful running it on machines with sensitive data or on networks you do not trust.

**Contact / Contribution**
- If you'd like, I can also:
  - generate a `requirements.txt` for you,
  - add basic command-line flags to run headless (no GUI),
  - or create a simple systemd/Windows service wrapper (platform-specific).

No license specified; add one if you plan to distribute.
