# Remote Desktop Application

A complete Python-based remote desktop solution that provides secure screen sharing and remote control capabilities through a web browser. Access your desktop from any device with a web browser.

## Features

### 🖥️ Core Functionality
- **Real-time Screen Capture**: Stream live desktop view to connected clients
- **Remote Mouse Control**: Full mouse support including movement, clicks, double-clicks, and scrolling
- **Remote Keyboard Control**: Complete keyboard support including special keys (F1-F12, arrows, modifiers)
- **Cursor Synchronization**: Live cursor position tracking from the host machine
- **Multi-client Support**: Multiple clients can connect simultaneously

### 🌐 Client Features
- **Web-based Client**: No installation required on client devices
- **Mobile Support**: Responsive design for tablets and smartphones
- **Virtual Keyboard**: On-screen keyboard for devices without physical keyboards
- **Fullscreen Mode**: Immersive fullscreen viewing experience
- **Cursor Visibility Toggle**: Show/hide the host cursor on client display
- **Special Key Combinations**: Ctrl+Alt+Del, Alt+Tab, and more
- **Touch Support**: Full touch event handling for mobile devices
- **Double-tap Detection**: Double-tap for double-click on touch devices

### ⚙️ Host Features
- **Desktop GUI Control Panel**: Intuitive Tkinter interface for host management
- **Configurable Settings**:
  - Screen quality adjustment (1-100%)
  - Frame rate control (1-30 FPS)
  - Cursor visibility toggle
  - Custom ports for web and WebSocket servers
- **Connection Monitoring**: Real-time connection status and logs
- **One-click Server Launch**: Easy start/stop controls
- **Direct Client Access**: Built-in button to open web client in browser

## System Requirements

### Host Machine (Remote Desktop Server)
- **OS**: Windows 7 or later (optimized for Windows 10/11)
- **Python**: 3.7 or higher
- **RAM**: Minimum 2GB
- **Network**: Local network connectivity (LAN) or internet access with proper port forwarding

### Client Machine (Remote Desktop Viewer)
- **OS**: Any OS with a modern web browser
- **Browser**: Chrome, Firefox, Safari, Edge (any browser with WebSocket support)
- **Network**: Access to host machine's IP address and ports

## Installation

### Prerequisites
Ensure you have Python 3.7+ installed. You can download it from [python.org](https://www.python.org/)

### Step 1: Clone or Download the Repository
```bash
git clone https://github.com/vantya/remote-desktop.git
cd remote-desktop-app
```

### Step 2: Install Required Dependencies
```bash
pip install pillow pyautogui websocket-server
```

**Required Packages:**
- **pillow**: Image processing for screen capture
- **pyautogui**: Mouse and keyboard control
- **websocket-server**: WebSocket server for real-time communication
- **tkinter**: GUI toolkit (usually comes with Python)

### Step 3: Run the Application
```bash
python main.py
```

## Usage

### Starting the Host Server

1. **Launch the Application**
   ```bash
   python main.py
   ```

2. **Configure Settings** (Optional)
   - Adjust screen quality (affects bandwidth usage)
   - Set desired FPS (frames per second)
   - Configure custom ports if needed
   - Toggle host cursor visibility

3. **Start the Host Server**
   - Click the "Start Host" button
   - The server will initialize and display:
     - Host IP address
     - Web client URL (e.g., `http://192.168.1.100:8080`)
     - WebSocket server URL (e.g., `ws://192.168.1.100:9001`)

4. **Access from Client**
   - Use the "Open Client" button to open in your default browser, OR
   - Manually navigate to the displayed URL from any device on the network
   - The web client will load and automatically connect

### Client Controls

**Mouse & Keyboard:**
- Move mouse naturally on the screen
- Click, double-click, and scroll normally
- All keyboard input is transmitted in real-time

**Control Buttons:**
- **Fullscreen**: Enter immersive fullscreen mode (F11 also works)
- **Hide/Show Cursor**: Toggle visibility of the host's cursor pointer
- **Keyboard**: Show/hide the virtual on-screen keyboard
- **Ctrl+Alt+Del**: Send the system interrupt command
- **Alt+Tab**: Switch between open windows
- **Disconnect**: Close the remote session

**Virtual Keyboard Features** (Mobile/Tablet):
- Numbers (0-9)
- Letter keys (QWERTY layout)
- Special keys (Tab, Space, Enter, Backspace)
- Common combinations (Ctrl+C, Ctrl+V, Ctrl+A, Ctrl+Z)
- Escape key
- Text input area for typing directly

**Mobile/Touch Gestures:**
- Single tap for click
- Double-tap for double-click
- Drag for mouse movement
- Two-finger gestures prevented to avoid accidental zoom

## Architecture

### Server Components

#### `RemoteDesktopHost` Class
The core server implementation handling:
- **Screen Capture**: Captures and compresses screen frames
- **WebSocket Management**: Handles client connections and messaging
- **Input Processing**: Processes mouse and keyboard events
- **Cursor Tracking**: Tracks and broadcasts cursor position

**Key Methods:**
- `capture_screen()`: Captures screen and returns base64-encoded JPEG
- `handle_mouse_event()`: Processes mouse events (move, click, scroll, etc.)
- `handle_keyboard_event()`: Processes keyboard input with modifier support
- `websocket_message_received()`: Routes incoming messages to handlers
- `screen_broadcast_loop()`: Continuously streams screen updates
- `cursor_tracking_loop()`: Tracks cursor at 30 FPS for smooth animation

#### `RemoteDesktopGUI` Class
Tkinter-based control panel featuring:
- Connection information display
- Settings configuration
- Start/Stop controls
- Real-time status logging

#### `WebRequestHandler` Class
Handles HTTP requests and serves the web client HTML/JavaScript interface

### Client Components (Browser-based)

**JavaScript Features:**
- WebSocket communication with server
- Real-time screen image rendering
- Mouse event translation with scaling
- Keyboard event capture and transmission
- Touch event handling for mobile
- Cursor position synchronization with scaling

**Scaling Logic:**
The client implements intelligent coordinate scaling:
1. Tracks both original screen size and downscaled size
2. Maps client clicks to original screen coordinates
3. Handles aspect ratio preservation during display
4. Supports multiple screen resolutions seamlessly

## Configuration

### Default Settings
- **Web Server Port**: 8080
- **WebSocket Server Port**: 9001
- **Screen Quality**: 50 (1-100)
- **FPS**: 10 frames per second
- **Show Cursor**: Enabled

### Customizing Settings

**From GUI:**
Before starting the host, adjust values in the settings panel:
- Screen Quality slider (1-100%)
- FPS slider (1-30)
- Cursor visibility checkbox

**From Code:**
Modify defaults in `RemoteDesktopHost.__init__()`:
```python
self.screen_quality = 50    # Adjust JPEG compression
self.fps = 10               # Adjust update frequency
self.websocket_port = 9001  # Change WebSocket port
self.web_port = 8080        # Change HTTP port
```

## Network Considerations

### Local Network (LAN)
For same-network use, the application works automatically:
- Detects local IP address
- Serves on local network address
- No additional configuration needed

### Remote Access (Over Internet)
To access from outside your network:

1. **Port Forwarding**
   - Forward ports 8080 (HTTP) and 9001 (WebSocket) on your router
   - Point to your computer's local IP address

2. **Dynamic DNS** (Optional)
   - Use a dynamic DNS service if your IP changes
   - Map a domain name to your IP

3. **Security Considerations**
   - Use a firewall to restrict access
   - Consider adding authentication layer
   - Use VPN for sensitive operations

4. **Bandwidth Requirements**
   - Typical usage: 1-5 Mbps depending on:
     - Screen quality setting
     - Frame rate
     - Amount of screen movement
   - Adjust quality and FPS for bandwidth-constrained networks

## Performance Optimization

### For Better Performance

1. **Reduce Screen Quality**
   - Lower quality reduces bandwidth and CPU usage
   - Start at 30-40 for remote connections

2. **Lower Frame Rate**
   - 5-10 FPS is suitable for most applications
   - Increase to 15-20 for gaming or video

3. **Screen Resolution**
   - The application automatically scales screens larger than 1920x1080
   - High-resolution displays may require lower FPS

4. **Network Optimization**
   - Use wired connections when possible
   - Minimize other network traffic
   - Consider using 5GHz WiFi for better throughput

## Troubleshooting

### Connection Issues

**"Connection Error" on Client**
- Verify host server is running
- Check firewall isn't blocking ports 8080 and 9001
- Ensure client and host are on same network
- Try using IP address instead of hostname

**WebSocket Connection Failed**
- Confirm WebSocket port (9001) isn't in use
- Check if another service is blocking the port
- Try changing port numbers in settings

### Performance Issues

**Slow/Laggy Remote Desktop**
- Reduce screen quality setting
- Lower FPS value
- Close unnecessary applications on host
- Check network connection speed

**High CPU Usage**
- Decrease FPS setting
- Reduce screen quality
- Check for background processes consuming resources

### Input Issues

**Mouse Clicks Not Registering**
- Verify mouse event coordinates are correct
- Check if window has focus
- Try moving mouse first to establish connection

**Keyboard Keys Not Working**
- Verify keyboard event support for your OS
- Check if special keys are mapped correctly
- Try using virtual keyboard as alternative

### Visual Issues

**Blurry Screen**
- Increase screen quality setting (uses more bandwidth)
- Reduce screen resolution on host if possible

**Cursor Position Off**
- This is usually a scaling issue; refresh the page
- Verify screen dimensions match actual display

## Security Considerations

### Current Limitations
- **No Encryption**: WebSocket connection is unencrypted (ws://)
- **No Authentication**: Any device on the network can connect
- **No Access Control**: No user permission system

### Recommended Improvements for Production
1. Implement HTTPS/WSS encryption
2. Add username/password authentication
3. Implement per-user permission levels
4. Add connection logging and monitoring
5. Implement rate limiting to prevent brute force
6. Use VPN for remote access
7. Add session timeouts
8. Implement IP whitelisting

## Code Structure

```
main.py
├── RemoteDesktopHost
│   ├── Screen Capture & Encoding
│   ├── Mouse Event Handler
│   ├── Keyboard Event Handler
│   ├── WebSocket Server
│   ├── HTTP Server
│   ├── Screen Broadcast Loop
│   └── Cursor Tracking Loop
├── RemoteDesktopGUI
│   ├── Tkinter Interface
│   ├── Settings Panel
│   └── Control Buttons
├── WebRequestHandler
│   ├── HTTP GET Handler
│   └── HTML Client Generation
└── main()
    └── Dependency Checking
```

## Browser Compatibility

| Browser | Support | Notes |
|---------|---------|-------|
| Chrome/Chromium | ✅ Full | Best performance |
| Firefox | ✅ Full | Full support |
| Safari | ✅ Full | Good support |
| Edge | ✅ Full | Full support |
| Opera | ✅ Full | Full support |
| Internet Explorer | ❌ None | Not supported |

## Mobile Support

**iOS (Safari):**
- Full touch support
- Virtual keyboard available
- Fullscreen mode supported

**Android (Chrome/Firefox):**
- Full touch support
- Virtual keyboard recommended
- Excellent performance

**Tablets:**
- Optimal experience with larger screen
- Supports landscape mode
- Both landscape and portrait layouts

## Known Limitations

1. **Windows Only Host**: Screen capture optimized for Windows
2. **Single Monitor**: Only captures primary display
3. **No Audio**: Voice/sound not supported
4. **No File Transfer**: Cannot transfer files directly
5. **No Compression**: Uses JPEG without additional compression
6. **No Recording**: Session recording not built-in
7. **Latency**: Depends on network conditions and settings

## Future Enhancement Ideas

- [ ] Add HTTPS/WSS support for secure connections
- [ ] Implement user authentication system
- [ ] Add session recording capability
- [ ] Support for audio streaming
- [ ] File transfer functionality
- [ ] Multi-monitor support
- [ ] Advanced video codec support (H.264, VP9)
- [ ] Bandwidth-adaptive quality
- [ ] Connection history/logs
- [ ] Clipboard synchronization
- [ ] Printer redirection
- [ ] Serial port redirection

## License

This project is provided as-is for personal and educational use.

## Contributing

Contributions are welcome! Please feel free to submit pull requests with improvements or bug fixes.

## Support

For issues, questions, or suggestions:
1. Check the Troubleshooting section
2. Review existing GitHub issues
3. Create a new issue with detailed information

## Disclaimer

This tool is provided for authorized remote access only. Unauthorized access to computer systems is illegal. Users are responsible for ensuring they have proper authorization before using this tool.

---

**Version**: 1.0  
**Last Updated**: December 2024  
**Tested on**: Windows 10/11 with Python 3.9+
