# Remote Desktop Application
# Complete Python implementation with web-based client

import socket
import threading
import json
import base64
import time
import sys
import os
from io import BytesIO 
import subprocess
import platform

# GUI and screen capture
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext
    import PIL.Image
    import PIL.ImageTk
    from PIL import ImageGrab
except ImportError as e:
    print(f"Missing required packages. Install with: pip install pillow")
    sys.exit(1)

# Mouse and keyboard control
try:
    import pyautogui
    pyautogui.FAILSAFE = False
except ImportError:
    print("Missing pyautogui. Install with: pip install pyautogui")
    sys.exit(1)

# Web server for browser client
try:
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import websocket
    from websocket_server import WebsocketServer
except ImportError:
    print("Missing websocket-server. Install with: pip install websocket-server")
    sys.exit(1)

class RemoteDesktopHost:
    def __init__(self):
        self.running = False
        self.clients = []
        self.websocket_server = None
        self.web_server = None
        self.host_ip = self.get_local_ip()
        self.websocket_port = 9001
        self.web_port = 8080
        self.screen_quality = 50
        self.fps = 10
        self.show_cursor = True  # New option to show/hide cursor
        self.last_cursor_pos = None  # Track cursor position changes
        
    def get_local_ip(self):
        """Get the local IP address"""
        try:
            # Connect to a remote address to determine local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def capture_screen(self):
        """Capture the screen and return as base64 encoded image"""
        try:
            screenshot = ImageGrab.grab()
            original_size = screenshot.size
            
            # Resize for better performance but keep aspect ratio
            max_width, max_height = 1920, 1080
            width_ratio = max_width / original_size[0]
            height_ratio = max_height / original_size[1]
            scale_ratio = min(width_ratio, height_ratio, 1.0)  # Don't upscale
            
            new_width = int(original_size[0] * scale_ratio)
            new_height = int(original_size[1] * scale_ratio)
            
            if scale_ratio < 1.0:
                screenshot = screenshot.resize((new_width, new_height), PIL.Image.Resampling.LANCZOS)
            
            # Convert to JPEG with compression
            buffer = BytesIO()
            screenshot.save(buffer, format='JPEG', quality=self.screen_quality, optimize=True)
            img_data = buffer.getvalue()
            
            # Encode to base64
            img_base64 = base64.b64encode(img_data).decode('utf-8')
            return img_base64, original_size, (new_width, new_height)
        except Exception as e:
            print(f"Screen capture error: {e}")
            return None, None, None
    
    def handle_mouse_event(self, data):
        """Handle mouse events from client"""
        try:
            event_type = data.get('event')
            x = data.get('x', 0)
            y = data.get('y', 0)
            button = data.get('button', 'left')
            
            if event_type == 'move':
                pyautogui.moveTo(x, y)
            elif event_type == 'click':
                pyautogui.click(x, y, button=button)
            elif event_type == 'doubleclick':
                pyautogui.doubleClick(x, y, button=button)
            elif event_type == 'mousedown':
                pyautogui.mouseDown(x, y, button=button)
            elif event_type == 'mouseup':
                pyautogui.mouseUp(x, y, button=button)
            elif event_type == 'drag':
                pyautogui.dragTo(x, y)
            elif event_type == 'scroll':
                scroll_amount = data.get('delta', 0)
                # Convert scroll delta to appropriate amount
                scroll_clicks = int(scroll_amount / 120) if scroll_amount else 0
                if scroll_clicks != 0:
                    pyautogui.scroll(scroll_clicks, x, y)
                
        except Exception as e:
            print(f"Mouse event error: {e}")
    
    def handle_keyboard_event(self, data):
        """Handle keyboard events from client"""
        try:
            event_type = data.get('event')
            key = data.get('key', '')
            code = data.get('code', '')
            ctrl_key = data.get('ctrlKey', False)
            alt_key = data.get('altKey', False)
            shift_key = data.get('shiftKey', False)
            
            if event_type == 'keydown':
                # Handle modifier key combinations
                modifiers = []
                if ctrl_key:
                    modifiers.append('ctrl')
                if alt_key:
                    modifiers.append('alt')
                if shift_key:
                    modifiers.append('shift')
                
                # Handle special keys
                special_keys = {
                    'Enter': 'enter', 'Backspace': 'backspace',
                    'Delete': 'delete', 'Tab': 'tab',
                    'Escape': 'escape', 'Space': 'space',
                    'ArrowUp': 'up', 'ArrowDown': 'down',
                    'ArrowLeft': 'left', 'ArrowRight': 'right',
                    'Home': 'home', 'End': 'end',
                    'PageUp': 'pageup', 'PageDown': 'pagedown',
                    'Insert': 'insert', 'PrintScreen': 'printscreen',
                    'F1': 'f1', 'F2': 'f2', 'F3': 'f3', 'F4': 'f4',
                    'F5': 'f5', 'F6': 'f6', 'F7': 'f7', 'F8': 'f8',
                    'F9': 'f9', 'F10': 'f10', 'F11': 'f11', 'F12': 'f12',
                    'CapsLock': 'capslock', 'NumLock': 'numlock',
                    'ScrollLock': 'scrolllock'
                }
                
                if key in special_keys:
                    if modifiers:
                        pyautogui.hotkey(*modifiers, special_keys[key])
                    else:
                        pyautogui.press(special_keys[key])
                elif len(key) == 1:
                    if modifiers:
                        pyautogui.hotkey(*modifiers, key.lower())
                    else:
                        pyautogui.press(key.lower())
                        
            elif event_type == 'type':
                text = data.get('text', '')
                pyautogui.typewrite(text)
                
        except Exception as e:
            print(f"Keyboard event error: {e}")
    
    def websocket_message_received(self, client, server, message):
        """Handle incoming websocket messages"""
        try:
            data = json.loads(message)
            msg_type = data.get('type')
            
            if msg_type == 'mouse':
                self.handle_mouse_event(data)
            elif msg_type == 'keyboard':
                self.handle_keyboard_event(data)
            elif msg_type == 'request_screen':
                self.send_screen_update(client)
                
        except Exception as e:
            print(f"Message handling error: {e}")
    
    def websocket_new_client(self, client, server):
        """Handle new websocket client connection"""
        print(f"New client connected: {client['address']}")
        self.clients.append(client)
        
        # Send initial screen
        self.send_screen_update(client)
    
    def websocket_client_left(self, client, server):
        """Handle websocket client disconnection"""
        print(f"Client disconnected: {client['address']}")
        if client in self.clients:
            self.clients.remove(client)
    
    def get_cursor_position(self):
        """Get the current cursor position"""
        try:
            x, y = pyautogui.position()
            return {'x': x, 'y': y, 'visible': True}
        except Exception as e:
            print(f"Cursor position error: {e}")
            return {'x': 0, 'y': 0, 'visible': False}
    
    def has_cursor_moved(self, current_pos):
        """Check if cursor has moved since last check"""
        if self.last_cursor_pos is None:
            self.last_cursor_pos = current_pos
            return True
        
        moved = (self.last_cursor_pos['x'] != current_pos['x'] or 
                self.last_cursor_pos['y'] != current_pos['y'])
        
        if moved:
            self.last_cursor_pos = current_pos
        
        return moved
    
    def send_cursor_update(self, client=None):
        """Send only cursor position update to client(s)"""
        if not self.show_cursor:
            return
            
        cursor_data = self.get_cursor_position()
        if cursor_data['visible'] and self.has_cursor_moved(cursor_data):
            message = {
                'type': 'cursor_update',
                'cursor': cursor_data,
                'timestamp': time.time()
            }
            
            if client:
                try:
                    self.websocket_server.send_message(client, json.dumps(message))
                except:
                    pass
            else:
                # Send to all clients
                for client in self.clients[:]:
                    try:
                        self.websocket_server.send_message(client, json.dumps(message))
                    except:
                        if client in self.clients:
                            self.clients.remove(client)
    
    def cursor_tracking_loop(self):
        """Continuously track cursor position at higher frequency"""
        while self.running:
            if self.clients and self.show_cursor:
                self.send_cursor_update()
            time.sleep(1.0 / 30)  # Higher frequency for smooth cursor tracking
    
    def send_screen_update(self, client=None):
        """Send screen update to client(s)"""
        screen_result = self.capture_screen()
        if screen_result[0]:
            screen_data, original_size, scaled_size = screen_result
            cursor_data = self.get_cursor_position() if self.show_cursor else {'x': 0, 'y': 0, 'visible': False}
            
            message = {
                'type': 'screen_update',
                'image': screen_data,
                'cursor': cursor_data,
                'screen_size': {'original': original_size, 'scaled': scaled_size},
                'timestamp': time.time()
            }
            
            if client:
                try:
                    self.websocket_server.send_message(client, json.dumps(message))
                except:
                    pass
            else:
                # Send to all clients
                for client in self.clients[:]:  # Copy list to avoid modification during iteration
                    try:
                        self.websocket_server.send_message(client, json.dumps(message))
                    except:
                        if client in self.clients:
                            self.clients.remove(client)

    def screen_broadcast_loop(self):
        """Continuously broadcast screen updates"""
        while self.running:
            if self.clients:
                self.send_screen_update()
            time.sleep(1.0 / self.fps)  # Control FPS
    
    def start_websocket_server(self):
        """Start the WebSocket server"""
        try:
            self.websocket_server = WebsocketServer(host=self.host_ip, port=self.websocket_port)
            self.websocket_server.set_fn_new_client(self.websocket_new_client)
            self.websocket_server.set_fn_client_left(self.websocket_client_left)
            self.websocket_server.set_fn_message_received(self.websocket_message_received)
            
            print(f"WebSocket server starting on {self.host_ip}:{self.websocket_port}")
            self.websocket_server.run_forever()
        except Exception as e:
            print(f"WebSocket server error: {e}")
    
    def get_web_client_html(self):
        """Generate HTML client for browser access"""
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
    <title>Remote Desktop Client</title>
    <style>
        * {{
            box-sizing: border-box;
        }}
        
        body {{
            margin: 0;
            padding: 0;
            background: #1a1a1a;
            font-family: Arial, sans-serif;
            overflow: hidden;
            user-select: none;
            touch-action: none;
        }}
        
        .container {{
            display: flex;
            flex-direction: column;
            height: 100vh;
            height: 100dvh; /* Dynamic viewport height for mobile */
        }}
        
        .header {{
            background: #2d2d2d;
            color: white;
            padding: 8px 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            z-index: 1001;
            font-size: 14px;
            min-height: 40px;
        }}
        
        .screen-container {{
            flex: 1;
            position: relative;
            overflow: hidden;
            background: #000;
            display: flex;
            justify-content: center;
            align-items: center;
        }}
        
        #screen {{
            max-width: 100%;
            max-height: 100%;
            cursor: none;
            display: block;
            image-rendering: -webkit-optimize-contrast;
            object-fit: contain;
            touch-action: none;
        }}
        
        .cursor {{
            position: absolute;
            width: 20px;
            height: 20px;
            pointer-events: none;
            z-index: 1000;
            transform: translate(-2px, -2px);
            transition: all 0.05s ease-out;
            opacity: 0;
        }}
        
        .cursor-pointer {{
            width: 0;
            height: 0;
            border-left: 8px solid #ffffff;
            border-right: 4px solid transparent;
            border-top: 12px solid #ffffff;
            border-bottom: 4px solid transparent;
            filter: drop-shadow(2px 2px 2px rgba(0,0,0,0.8)) drop-shadow(-1px -1px 1px rgba(0,0,0,0.5));
        }}
        
        .status {{
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(0,0,0,0.7);
            color: white;
            padding: 5px 10px;
            border-radius: 5px;
            font-size: 12px;
            z-index: 1001;
        }}
        
        .controls {{
            background: #2d2d2d;
            padding: 8px;
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
            z-index: 1001;
            min-height: 50px;
            align-items: center;
        }}
        
        button {{
            background: #4CAF50;
            color: white;
            border: none;
            padding: 6px 12px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 11px;
            white-space: nowrap;
            touch-action: manipulation;
        }}
        
        button:hover, button:active {{
            background: #45a049;
        }}
        
        .disconnect {{
            background: #f44336;
        }}
        
        .disconnect:hover, .disconnect:active {{
            background: #da190b;
        }}
        
        .toggle-cursor {{
            background: #2196F3;
        }}
        
        .toggle-cursor:hover, .toggle-cursor:active {{
            background: #1976D2;
        }}
        
        .special-key {{
            background: #FF9800;
        }}
        
        .special-key:hover, .special-key:active {{
            background: #F57C00;
        }}
        
        .connection-info {{
            font-size: 11px;
            color: #ccc;
        }}
        
        /* Virtual Keyboard Styles */
        .virtual-keyboard {{
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            background: #2d2d2d;
            border-top: 1px solid #444;
            padding: 10px;
            z-index: 2000;
            transform: translateY(100%);
            transition: transform 0.3s ease;
            max-height: 60vh;
            overflow-y: auto;
        }}
        
        .virtual-keyboard.show {{
            transform: translateY(0);
        }}
        
        .keyboard-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            padding: 5px 0;
            border-bottom: 1px solid #444;
        }}
        
        .keyboard-title {{
            color: white;
            font-size: 14px;
            font-weight: bold;
        }}
        
        .hide-keyboard-btn {{
            background: #f44336;
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            font-size: 12px;
            cursor: pointer;
            touch-action: manipulation;
        }}
        
        .hide-keyboard-btn:active {{
            background: #da190b;
        }}
        
        .keyboard-row {{
            display: flex;
            justify-content: center;
            margin-bottom: 8px;
            gap: 4px;
        }}
        
        .key {{
            background: #4a4a4a;
            color: white;
            border: none;
            border-radius: 4px;
            padding: 10px;
            font-size: 14px;
            min-width: 40px;
            height: 40px;
            cursor: pointer;
            touch-action: manipulation;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        
        .key:active {{
            background: #666;
        }}
        
        .key.space {{
            flex: 1;
            max-width: 200px;
        }}
        
        .key.backspace {{
            min-width: 60px;
        }}
        
        .key.enter {{
            min-width: 60px;
        }}
        
        .key.shift {{
            min-width: 70px;
        }}
        
        .key.shift.active {{
            background: #4CAF50;
        }}
        
        .text-input-area {{
            background: #3d3d3d;
            color: white;
            border: 1px solid #555;
            border-radius: 4px;
            padding: 10px;
            margin-bottom: 10px;
            min-height: 40px;
            font-size: 14px;
            resize: none;
            width: 100%;
        }}
        
        /* Mobile-specific styles */
        @media (max-width: 768px) {{
            .header {{
                padding: 6px 8px;
                font-size: 12px;
                min-height: 36px;
            }}
            
            .header h3 {{
                font-size: 14px;
                margin: 0;
            }}
            
            .connection-info {{
                font-size: 10px;
            }}
            
            .controls {{
                padding: 6px;
                gap: 4px;
                min-height: 44px;
            }}
            
            button {{
                padding: 8px 10px;
                font-size: 10px;
            }}
            
            .status {{
                font-size: 10px;
                padding: 4px 8px;
                top: 5px;
                right: 5px;
            }}
            
            .cursor {{
                width: 24px;
                height: 24px;
            }}
        }}
        
        @media (max-width: 480px) {{
            .header {{
                flex-direction: column;
                gap: 4px;
                padding: 4px 8px;
            }}
            
            .controls {{
                justify-content: center;
                padding: 4px;
            }}
            
            button {{
                padding: 6px 8px;
                font-size: 9px;
            }}
            
            .key {{
                min-width: 32px;
                height: 36px;
                font-size: 12px;
                padding: 6px;
            }}
        }}
        
        /* Fullscreen styles */
        .container:-webkit-full-screen {{
            background: #000;
        }}
        .container:-moz-full-screen {{
            background: #000;
        }}
        .container:fullscreen {{
            background: #000;
        }}
        
        .container:-webkit-full-screen .header,
        .container:-moz-full-screen .header,
        .container:fullscreen .header {{
            display: none;
        }}
        
        .container:-webkit-full-screen .controls,
        .container:-moz-full-screen .controls,
        .container:fullscreen .controls {{
            position: absolute;
            bottom: 0;
            left: 0;
            right: 0;
            opacity: 0;
            transition: opacity 0.3s ease;
        }}
        
        .container:-webkit-full-screen .controls:hover,
        .container:-moz-full-screen .controls:hover,
        .container:fullscreen .controls:hover {{
            opacity: 1;
        }}
        
        .container:-webkit-full-screen .screen-container,
        .container:-moz-full-screen .screen-container,
        .container:fullscreen .screen-container {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            flex: none;
        }}
        
        .container:-webkit-full-screen #screen,
        .container:-moz-full-screen #screen,
        .container:fullscreen #screen {{
            width: 100vw;
            height: 100vh;
            max-width: 100vw;
            max-height: 100vh;
        }}
    </style>
</head>
<body>
    <div class="container" id="mainContainer">
        <div class="header">
            <h3>Remote Desktop</h3>
            <div class="connection-info">Connected to: {self.host_ip}:{self.websocket_port}</div>
        </div>
        
        <div class="screen-container">
            <img id="screen" alt="Remote Screen" />
            <div class="cursor" id="hostCursor">
                <div class="cursor-pointer" id="cursorIcon"></div>
            </div>
            <div class="status" id="status">Connecting...</div>
        </div>
        
        <div class="controls">
            <button id="fullscreenBtn" onclick="toggleFullscreen()">Fullscreen</button>
            <button class="toggle-cursor" id="cursorBtn" onclick="toggleCursor()">Hide Cursor</button>
            <button onclick="toggleVirtualKeyboard()" id="keyboardBtn">Keyboard</button>
            <button class="special-key" onclick="sendCtrlAltDel()">Ctrl+Alt+Del</button>
            <button class="special-key" onclick="sendAltTab()">Alt+Tab</button>
            <button class="disconnect" onclick="disconnect()">Disconnect</button>
        </div>
    </div>

    <!-- Virtual Keyboard -->
    <div class="virtual-keyboard" id="virtualKeyboard">
        <div class="keyboard-header">
            <div class="keyboard-title">Virtual Keyboard</div>
            <button class="hide-keyboard-btn" onclick="hideVirtualKeyboard()">Hide Keyboard</button>
        </div>
        
        <textarea class="text-input-area" id="textInput" placeholder="Type here or use virtual keyboard below..."></textarea>
        
        <div class="keyboard-row">
            <button class="key" onclick="sendKey('1')">1</button>
            <button class="key" onclick="sendKey('2')">2</button>
            <button class="key" onclick="sendKey('3')">3</button>
            <button class="key" onclick="sendKey('4')">4</button>
            <button class="key" onclick="sendKey('5')">5</button>
            <button class="key" onclick="sendKey('6')">6</button>
            <button class="key" onclick="sendKey('7')">7</button>
            <button class="key" onclick="sendKey('8')">8</button>
            <button class="key" onclick="sendKey('9')">9</button>
            <button class="key" onclick="sendKey('0')">0</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key" onclick="sendKey('q')">q</button>
            <button class="key" onclick="sendKey('w')">w</button>
            <button class="key" onclick="sendKey('e')">e</button>
            <button class="key" onclick="sendKey('r')">r</button>
            <button class="key" onclick="sendKey('t')">t</button>
            <button class="key" onclick="sendKey('y')">y</button>
            <button class="key" onclick="sendKey('u')">u</button>
            <button class="key" onclick="sendKey('i')">i</button>
            <button class="key" onclick="sendKey('o')">o</button>
            <button class="key" onclick="sendKey('p')">p</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key" onclick="sendKey('a')">a</button>
            <button class="key" onclick="sendKey('s')">s</button>
            <button class="key" onclick="sendKey('d')">d</button>
            <button class="key" onclick="sendKey('f')">f</button>
            <button class="key" onclick="sendKey('g')">g</button>
            <button class="key" onclick="sendKey('h')">h</button>
            <button class="key" onclick="sendKey('j')">j</button>
            <button class="key" onclick="sendKey('k')">k</button>
            <button class="key" onclick="sendKey('l')">l</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key shift" id="shiftKey" onclick="toggleShift()">Shift</button>
            <button class="key" onclick="sendKey('z')">z</button>
            <button class="key" onclick="sendKey('x')">x</button>
            <button class="key" onclick="sendKey('c')">c</button>
            <button class="key" onclick="sendKey('v')">v</button>
            <button class="key" onclick="sendKey('b')">b</button>
            <button class="key" onclick="sendKey('n')">n</button>
            <button class="key" onclick="sendKey('m')">m</button>
            <button class="key backspace" onclick="sendKey('Backspace')">⌫</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key" onclick="sendKey('Tab')">Tab</button>
            <button class="key space" onclick="sendKey(' ')">Space</button>
            <button class="key enter" onclick="sendKey('Enter')">↵</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key" onclick="sendSpecialCombo('ctrl', 'c')">Ctrl+C</button>
            <button class="key" onclick="sendSpecialCombo('ctrl', 'v')">Ctrl+V</button>
            <button class="key" onclick="sendSpecialCombo('ctrl', 'a')">Ctrl+A</button>
            <button class="key" onclick="sendSpecialCombo('ctrl', 'z')">Ctrl+Z</button>
            <button class="key" onclick="sendKey('Escape')">Esc</button>
        </div>
        
        <div class="keyboard-row">
            <button class="key" onclick="hideVirtualKeyboard()" style="background: #f44336; flex: 1;">Close Keyboard</button>
        </div>
    </div>

    <script>
        let ws;
        let isConnected = false;
        let screenImg = document.getElementById('screen');
        let statusDiv = document.getElementById('status');
        let hostCursor = document.getElementById('hostCursor');
        let mainContainer = document.getElementById('mainContainer');
        let fullscreenBtn = document.getElementById('fullscreenBtn');
        let cursorBtn = document.getElementById('cursorBtn');
        let keyboardBtn = document.getElementById('keyboardBtn');
        let virtualKeyboard = document.getElementById('virtualKeyboard');
        let textInput = document.getElementById('textInput');
        let shiftKey = document.getElementById('shiftKey');
        let showHostCursor = true;
        let isMouseDown = false;
        let lastClickTime = 0;
        let isFullscreen = false;
        let screenData = null;
        let keyboardVisible = false;
        let shiftActive = false;
        let smoothCursor = true;
        let isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
        
        // Touch handling variables
        let lastTouchTime = 0;
        let touchStartTime = 0;
        let touchMoved = false;
        
        // Connect to WebSocket server
        function connect() {{
            ws = new WebSocket('ws://{self.host_ip}:{self.websocket_port}');
            
            ws.onopen = function() {{
                isConnected = true;
                statusDiv.textContent = 'Connected';
                statusDiv.style.background = 'rgba(76, 175, 80, 0.8)';
                
                // Request initial screen
                ws.send(JSON.stringify({{type: 'request_screen'}}));
            }};
            
            ws.onmessage = function(event) {{
                let data = JSON.parse(event.data);
                
                if (data.type === 'screen_update') {{
                    screenImg.src = 'data:image/jpeg;base64,' + data.image;
                    screenData = data.screen_size;
                    
                    if (data.cursor && showHostCursor) {{
                        updateCursorPosition(data.cursor);
                    }}
                }} else if (data.type === 'cursor_update') {{
                    if (data.cursor && showHostCursor) {{
                        updateCursorPosition(data.cursor);
                    }}
                }}
            }};
            
            ws.onclose = function() {{
                isConnected = false;
                statusDiv.textContent = 'Disconnected';
                statusDiv.style.background = 'rgba(244, 67, 54, 0.8)';
                hostCursor.style.opacity = '0';
                
                setTimeout(connect, 3000);
            }};
            
            ws.onerror = function(error) {{
                console.error('WebSocket error:', error);
                statusDiv.textContent = 'Connection Error';
                statusDiv.style.background = 'rgba(244, 67, 54, 0.8)';
                hostCursor.style.opacity = '0';
            }};
        }}
        
        // Update cursor position with proper scaling and smooth animation
        function updateCursorPosition(cursorData) {{
            if (!cursorData.visible || !showHostCursor || !screenData) {{
                hostCursor.style.opacity = '0';
                return;
            }}
            
            let rect = screenImg.getBoundingClientRect();
            if (screenData.original && screenData.scaled) {{
                // Calculate scaling factors
                let originalWidth = screenData.original[0];
                let originalHeight = screenData.original[1];
                let scaledWidth = screenData.scaled[0];
                let scaledHeight = screenData.scaled[1];
                
                // Scale cursor position from original to scaled image
                let scaledCursorX = (cursorData.x / originalWidth) * scaledWidth;
                let scaledCursorY = (cursorData.y / originalHeight) * scaledHeight;
                
                // Scale from scaled image to displayed image
                let displayScaleX = rect.width / scaledWidth;
                let displayScaleY = rect.height / scaledHeight;
                
                let x = scaledCursorX * displayScaleX + rect.left;
                let y = scaledCursorY * displayScaleY + rect.top;
                
                // Apply smooth transition if enabled
                if (smoothCursor) {{
                    hostCursor.style.transition = 'all 0.05s ease-out';
                }} else {{
                    hostCursor.style.transition = 'none';
                }}
                
                hostCursor.style.left = x + 'px';
                hostCursor.style.top = y + 'px';
                hostCursor.style.opacity = '0.9';
            }}
        }}
        
        // Get scaled coordinates with proper aspect ratio handling
        function getScaledCoordinates(e) {{
            let rect = screenImg.getBoundingClientRect();
            if (!screenData || !screenData.original || !screenData.scaled) {{
                return {{x: 0, y: 0}};
            }}
            
            let originalWidth = screenData.original[0];
            let originalHeight = screenData.original[1];
            let scaledWidth = screenData.scaled[0];
            let scaledHeight = screenData.scaled[1];
            
            // Get click position relative to the displayed image
            let clickX = e.clientX - rect.left;
            let clickY = e.clientY - rect.top;
            
            // Scale from displayed image to scaled image
            let displayScaleX = scaledWidth / rect.width;
            let displayScaleY = scaledHeight / rect.height;
            
            let scaledClickX = clickX * displayScaleX;
            let scaledClickY = clickY * displayScaleY;
            
            // Scale from scaled image to original screen
            let originalClickX = (scaledClickX / scaledWidth) * originalWidth;
            let originalClickY = (scaledClickY / scaledHeight) * originalHeight;
            
            // Clamp coordinates to screen bounds
            let x = Math.max(0, Math.min(Math.round(originalClickX), originalWidth - 1));
            let y = Math.max(0, Math.min(Math.round(originalClickY), originalHeight - 1));
            
            return {{x: x, y: y}};
        }}
        
        // Mouse event handling
        screenImg.addEventListener('mousemove', function(e) {{
            if (!isConnected) return;
            
            let coords = getScaledCoordinates(e);
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'move',
                x: coords.x,
                y: coords.y
            }}));
        }});
        
        screenImg.addEventListener('mousedown', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            isMouseDown = true;
            let coords = getScaledCoordinates(e);
            let button = e.button === 0 ? 'left' : e.button === 2 ? 'right' : 'middle';
            
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'mousedown',
                x: coords.x,
                y: coords.y,
                button: button
            }}));
        }});
        
        screenImg.addEventListener('mouseup', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            let coords = getScaledCoordinates(e);
            let button = e.button === 0 ? 'left' : e.button === 2 ? 'right' : 'middle';
            
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'mouseup',
                x: coords.x,
                y: coords.y,
                button: button
            }}));
            
            // Handle double-click detection
            let currentTime = new Date().getTime();
            if (currentTime - lastClickTime < 500 && button === 'left') {{
                ws.send(JSON.stringify({{
                    type: 'mouse',
                    event: 'doubleclick',
                    x: coords.x,
                    y: coords.y,
                    button: button
                }}));
            }}
            lastClickTime = currentTime;
            isMouseDown = false;
        }});
        
        // Handle scroll events
        screenImg.addEventListener('wheel', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            let coords = getScaledCoordinates(e);
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'scroll',
                x: coords.x,
                y: coords.y,
                delta: e.deltaY
            }}));
        }});
        
        // Keyboard event handling
        document.addEventListener('keydown', function(e) {{
            if (!isConnected) return;
            
            // Handle F11 for fullscreen toggle
            if (e.key === 'F11') {{
                e.preventDefault();
                toggleFullscreen();
                return;
            }}
            
            // Handle Escape - priority order: keyboard > fullscreen > send to host
            if (e.key === 'Escape') {{
                if (keyboardVisible) {{
                    e.preventDefault();
                    hideVirtualKeyboard();
                    return;
                }} else if (isFullscreen) {{
                    e.preventDefault();
                    exitFullscreen();
                    return;
                }}
            }}
            
            // Don't capture keyboard input when typing in text area
            if (document.activeElement === textInput) {{
                return;
            }}
            
            e.preventDefault();
            
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: e.key,
                code: e.code,
                ctrlKey: e.ctrlKey,
                altKey: e.altKey,
                shiftKey: e.shiftKey
            }}));
        }});
        
        // Virtual keyboard functions
        function toggleVirtualKeyboard() {{
            keyboardVisible = !keyboardVisible;
            if (keyboardVisible) {{
                showVirtualKeyboard();
            }} else {{
                hideVirtualKeyboard();
            }}
        }}
        
        function showVirtualKeyboard() {{
            virtualKeyboard.classList.add('show');
            keyboardBtn.textContent = 'Hide Keyboard';
            keyboardVisible = true;
        }}
        
        function hideVirtualKeyboard() {{
            virtualKeyboard.classList.remove('show');
            keyboardBtn.textContent = 'Keyboard';
            keyboardVisible = false;
        }}
        
        function sendKey(key) {{
            if (!isConnected) return;
            
            let finalKey = key;
            if (shiftActive && key.length === 1 && key >= 'a' && key <= 'z') {{
                finalKey = key.toUpperCase();
                toggleShift(); // Auto-disable shift after use
            }}
            
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: finalKey,
                shiftKey: shiftActive
            }}));
        }}
        
        function toggleShift() {{
            shiftActive = !shiftActive;
            shiftKey.classList.toggle('active', shiftActive);
        }}
        
        function sendSpecialCombo(modifier, key) {{
            if (!isConnected) return;
            
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: key,
                ctrlKey: modifier === 'ctrl',
                altKey: modifier === 'alt',
                shiftKey: modifier === 'shift'
            }}));
        }}
        
        // Text input handling
        textInput.addEventListener('input', function(e) {{
            if (!isConnected) return;
            
            let text = e.target.value;
            if (text) {{
                // Send the text to the remote desktop
                for (let char of text) {{
                    ws.send(JSON.stringify({{
                        type: 'keyboard',
                        event: 'keydown',
                        key: char
                    }}));
                }}
                // Clear the input
                e.target.value = '';
            }}
        }});
        
        // Auto-resize text input area
        textInput.addEventListener('input', function() {{
            this.style.height = 'auto';
            this.style.height = Math.min(this.scrollHeight, 120) + 'px';
        }});
        
        // Special key functions
        function sendCtrlAltDel() {{
            if (!isConnected) return;
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: 'Delete',
                ctrlKey: true,
                altKey: true
            }}));
        }}
        
        function sendAltTab() {{
            if (!isConnected) return;
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: 'Tab',
                altKey: true
            }}));
        }}
        
        function sendWinKey() {{
            if (!isConnected) return;
            ws.send(JSON.stringify({{
                type: 'keyboard',
                event: 'keydown',
                key: 'Meta'
            }}));
        }}
        
        function toggleFullscreen() {{
            if (!document.fullscreenElement && !document.webkitFullscreenElement && 
                !document.mozFullScreenElement && !document.msFullscreenElement) {{
                requestFullscreen();
            }} else {{
                exitFullscreen();
            }}
        }}
        
        function requestFullscreen() {{
            let element = mainContainer;
            if (element.requestFullscreen) {{
                element.requestFullscreen();
            }} else if (element.webkitRequestFullscreen) {{
                element.webkitRequestFullscreen();
            }} else if (element.mozRequestFullScreen) {{
                element.mozRequestFullScreen();
            }} else if (element.msRequestFullscreen) {{
                element.msRequestFullscreen();
            }}
        }}
        
        function exitFullscreen() {{
            if (document.exitFullscreen) {{
                document.exitFullscreen();
            }} else if (document.webkitExitFullscreen) {{
                document.webkitExitFullscreen();
            }} else if (document.mozCancelFullScreen) {{
                document.mozCancelFullScreen();
            }} else if (document.msExitFullscreen) {{
                document.msExitFullscreen();
            }}
        }}
        
        function toggleCursor() {{
            showHostCursor = !showHostCursor;
            if (!showHostCursor) {{
                hostCursor.style.opacity = '0';
            }} else {{
                hostCursor.style.opacity = '0.9';
            }}
            
            cursorBtn.textContent = showHostCursor ? 'Hide Cursor' : 'Show Cursor';
        }}
        
        function disconnect() {{
            if (ws) {{
                ws.close();
            }}
        }}
        
        // Handle fullscreen change events
        function handleFullscreenChange() {{
            isFullscreen = !!(document.fullscreenElement || document.webkitFullscreenElement || 
                            document.mozFullScreenElement || document.msFullscreenElement);
            
            fullscreenBtn.textContent = isFullscreen ? 'Exit Fullscreen' : 'Fullscreen';
        }}
        
        // Add fullscreen event listeners
        document.addEventListener('fullscreenchange', handleFullscreenChange);
        document.addEventListener('webkitfullscreenchange', handleFullscreenChange);
        document.addEventListener('mozfullscreenchange', handleFullscreenChange);
        document.addEventListener('MSFullscreenChange', handleFullscreenChange);
        
        // Touch event handling for mobile
        screenImg.addEventListener('touchstart', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            touchStartTime = Date.now();
            touchMoved = false;
            
            let touch = e.touches[0];
            let coords = getScaledCoordinatesFromTouch(touch);
            
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'mousedown',
                x: coords.x,
                y: coords.y,
                button: 'left'
            }}));
        }});
        
        screenImg.addEventListener('touchmove', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            touchMoved = true;
            let touch = e.touches[0];
            let coords = getScaledCoordinatesFromTouch(touch);
            
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'move',
                x: coords.x,
                y: coords.y
            }}));
        }});
        
        screenImg.addEventListener('touchend', function(e) {{
            if (!isConnected) return;
            e.preventDefault();
            
            let touchDuration = Date.now() - touchStartTime;
            let currentTime = Date.now();
            
            // Get coordinates from the last known position
            let coords = {{x: 0, y: 0}};
            if (e.changedTouches && e.changedTouches[0]) {{
                coords = getScaledCoordinatesFromTouch(e.changedTouches[0]);
            }}
            
            ws.send(JSON.stringify({{
                type: 'mouse',
                event: 'mouseup',
                x: coords.x,
                y: coords.y,
                button: 'left'
            }}));
            
            // Handle double-tap (double-click)
            if (!touchMoved && touchDuration < 200) {{
                if (currentTime - lastTouchTime < 500) {{
                    ws.send(JSON.stringify({{
                        type: 'mouse',
                        event: 'doubleclick',
                        x: coords.x,
                        y: coords.y,
                        button: 'left'
                    }}));
                }}
                lastTouchTime = currentTime;
            }}
        }});
        
        function getScaledCoordinatesFromTouch(touch) {{
            let rect = screenImg.getBoundingClientRect();
            if (!screenData || !screenData.original || !screenData.scaled) {{
                return {{x: 0, y: 0}};
            }}
            
            let originalWidth = screenData.original[0];
            let originalHeight = screenData.original[1];
            let scaledWidth = screenData.scaled[0];
            let scaledHeight = screenData.scaled[1];
            
            let touchX = touch.clientX - rect.left;
            let touchY = touch.clientY - rect.top;
            
            let displayScaleX = scaledWidth / rect.width;
            let displayScaleY = scaledHeight / rect.height;
            
            let scaledTouchX = touchX * displayScaleX;
            let scaledTouchY = touchY * displayScaleY;
            
            let originalTouchX = (scaledTouchX / scaledWidth) * originalWidth;
            let originalTouchY = (scaledTouchY / scaledHeight) * originalHeight;
            
            let x = Math.max(0, Math.min(Math.round(originalTouchX), originalWidth - 1));
            let y = Math.max(0, Math.min(Math.round(originalTouchY), originalHeight - 1));
            
            return {{x: x, y: y}};
        }}
        
        // Mobile-specific initialization
        if (isMobile) {{
            // Show keyboard button by default on mobile
            keyboardBtn.style.display = 'inline-block';
            
            // Adjust cursor button text for mobile
            cursorBtn.textContent = 'Cursor';
            
            // Prevent zoom on double-tap
            document.addEventListener('touchstart', function(e) {{
                if (e.touches.length > 1) {{
                    e.preventDefault();
                }}
            }});
            
            let lastTouchEnd = 0;
            document.addEventListener('touchend', function(e) {{
                let now = (new Date()).getTime();
                if (now - lastTouchEnd <= 300) {{
                    e.preventDefault();
                }}
                lastTouchEnd = now;
            }}, false);
        }}
        
        // Prevent default touch behaviors
        document.addEventListener('touchmove', function(e) {{
            e.preventDefault();
        }}, {{ passive: false }});
        
        // Prevent context menu
        document.addEventListener('contextmenu', function(e) {{
            e.preventDefault();
        }});
        
        // Start connection
        connect();
        
        // Set initial button text
        cursorBtn.textContent = showHostCursor ? 'Hide Cursor' : 'Show Cursor';
    </script>
</body>
</html>
        """
        return html_content
    
    class WebRequestHandler(BaseHTTPRequestHandler):
        def __init__(self, request, client_address, server, host_instance=None):
            self.host_instance = host_instance
            super().__init__(request, client_address, server)
        
        def do_GET(self):
            try:
                if self.path == '/' or self.path == '/client':
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    html_content = self.host_instance.get_web_client_html()
                    self.wfile.write(html_content.encode('utf-8'))
                else:
                    self.send_response(404)
                    self.end_headers()
            except ConnectionResetError:
                pass  # Client disconnected, ignore
            except Exception as e:
                print(f"Web request error: {e}")
        
        def log_message(self, format, *args):
            pass  # Suppress default logging
    
    def start_web_server(self):
        """Start the web server for browser client"""
        try:
            def handler(request, client_address, server):
                return self.WebRequestHandler(request, client_address, server, host_instance=self)
            
            self.web_server = HTTPServer((self.host_ip, self.web_port), handler)
            print(f"Web server starting on http://{self.host_ip}:{self.web_port}")
            self.web_server.serve_forever()
        except Exception as e:
            print(f"Web server error: {e}")
    
    def start_host(self):
        """Start the remote desktop host"""
        self.running = True
        print(f"Starting Remote Desktop Host on {self.host_ip}")
        print(f"Web Client URL: http://{self.host_ip}:{self.web_port}")
        print(f"WebSocket URL: ws://{self.host_ip}:{self.websocket_port}")
        
        # Start servers in separate threads
        websocket_thread = threading.Thread(target=self.start_websocket_server)
        websocket_thread.daemon = True
        websocket_thread.start()
        
        web_thread = threading.Thread(target=self.start_web_server)
        web_thread.daemon = True
        web_thread.start()
        
        # Start screen broadcasting
        screen_thread = threading.Thread(target=self.screen_broadcast_loop)
        screen_thread.daemon = True
        screen_thread.start()
        
        # Start cursor tracking
        cursor_thread = threading.Thread(target=self.cursor_tracking_loop)
        cursor_thread.daemon = True
        cursor_thread.start()
        
        return True
    
    def stop_host(self):
        """Stop the remote desktop host"""
        self.running = False
        if self.websocket_server:
            self.websocket_server.shutdown()
        if self.web_server:
            self.web_server.shutdown()

class RemoteDesktopGUI:
    def __init__(self):
        self.host = RemoteDesktopHost()
        self.setup_gui()
    
    def setup_gui(self):
        """Setup the GUI interface"""
        self.root = tk.Tk()
        self.root.title("Remote Desktop Host")
        self.root.geometry("600x550")
        self.root.resizable(True, True)
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="Remote Desktop Host", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Connection Info Frame
        info_frame = ttk.LabelFrame(main_frame, text="Connection Information", padding="10")
        info_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(info_frame, text="Host IP Address:").grid(row=0, column=0, sticky=tk.W)
        self.ip_var = tk.StringVar(value=self.host.host_ip)
        ttk.Entry(info_frame, textvariable=self.ip_var, state='readonly', width=20).grid(row=0, column=1, padx=(10, 0))
        
        ttk.Label(info_frame, text="Web Port:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.web_port_var = tk.StringVar(value=str(self.host.web_port))
        ttk.Entry(info_frame, textvariable=self.web_port_var, width=20).grid(row=1, column=1, padx=(10, 0), pady=(5, 0))
        
        ttk.Label(info_frame, text="WebSocket Port:").grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.ws_port_var = tk.StringVar(value=str(self.host.websocket_port))
        ttk.Entry(info_frame, textvariable=self.ws_port_var, width=20).grid(row=2, column=1, padx=(10, 0), pady=(5, 0))
        
        # Client URL
        ttk.Label(info_frame, text="Client URL:").grid(row=3, column=0, sticky=tk.W, pady=(10, 0))
        self.url_var = tk.StringVar(value=f"http://{self.host.host_ip}:{self.host.web_port}")
        url_entry = ttk.Entry(info_frame, textvariable=self.url_var, state='readonly', width=40)
        url_entry.grid(row=3, column=1, padx=(10, 0), pady=(10, 0))
        
        # Settings Frame
        settings_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        settings_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(settings_frame, text="Screen Quality (1-100):").grid(row=0, column=0, sticky=tk.W)
        self.quality_var = tk.StringVar(value=str(self.host.screen_quality))
        quality_scale = ttk.Scale(settings_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                                 variable=self.quality_var, length=200)
        quality_scale.grid(row=0, column=1, padx=(10, 0))
        
        ttk.Label(settings_frame, text="FPS:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.fps_var = tk.StringVar(value=str(self.host.fps))
        fps_scale = ttk.Scale(settings_frame, from_=1, to=30, orient=tk.HORIZONTAL, 
                             variable=self.fps_var, length=200)
        fps_scale.grid(row=1, column=1, padx=(10, 0), pady=(5, 0))
        
        # Cursor visibility option
        self.cursor_var = tk.BooleanVar(value=self.host.show_cursor)
        cursor_check = ttk.Checkbutton(settings_frame, text="Show Host Cursor on Client", 
                                     variable=self.cursor_var)
        cursor_check.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        # Control Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(10, 0))
        
        self.start_button = ttk.Button(button_frame, text="Start Host", command=self.start_host)
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_button = ttk.Button(button_frame, text="Stop Host", command=self.stop_host, state='disabled')
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.open_client_button = ttk.Button(button_frame, text="Open Client", command=self.open_client, state='disabled')
        self.open_client_button.pack(side=tk.LEFT)
        
        # Status and Log
        status_frame = ttk.LabelFrame(main_frame, text="Status & Logs", padding="10")
        status_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        self.log_text = scrolledtext.ScrolledText(status_frame, height=10, width=70)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        self.log("Remote Desktop Host initialized")
        self.log(f"Host IP: {self.host.host_ip}")
    
    def log(self, message):
        """Add message to log"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
    
    def start_host(self):
        """Start the remote desktop host"""
        try:
            # Update settings
            self.host.web_port = int(self.web_port_var.get())
            self.host.websocket_port = int(self.ws_port_var.get())
            self.host.screen_quality = int(float(self.quality_var.get()))
            self.host.fps = int(float(self.fps_var.get()))
            self.host.show_cursor = self.cursor_var.get()
            
            # Update URL
            self.url_var.set(f"http://{self.host.host_ip}:{self.host.web_port}")
            
            if self.host.start_host():
                self.log("Host started successfully!")
                self.log(f"Web client available at: {self.url_var.get()}")
                self.start_button.config(state='disabled')
                self.stop_button.config(state='normal')
                self.open_client_button.config(state='normal')
            else:
                self.log("Failed to start host")
                
        except ValueError:
            messagebox.showerror("Error", "Please enter valid port numbers")
        except Exception as e:
            self.log(f"Error starting host: {e}")
            messagebox.showerror("Error", f"Failed to start host: {e}")
    
    def stop_host(self):
        """Stop the remote desktop host"""
        try:
            self.host.stop_host()
            self.log("Host stopped")
            self.start_button.config(state='normal')
            self.stop_button.config(state='disabled')
            self.open_client_button.config(state='disabled')
        except Exception as e:
            self.log(f"Error stopping host: {e}")
    
    def open_client(self):
        """Open the web client in default browser"""
        import webbrowser
        url = self.url_var.get()
        webbrowser.open(url)
        self.log(f"Opened client in browser: {url}")
    
    def run(self):
        """Run the GUI application"""
        try:
            self.root.mainloop()
        finally:
            if self.host.running:
                self.host.stop_host()

def main():
    """Main function"""
    print("Remote Desktop Application")
    print("=" * 50)
    
    # Check if running on Windows
    if platform.system() != "Windows":
        print("Warning: This application is optimized for Windows")
    
    # Check required packages - use correct import names
    package_checks = [
        ('PIL', 'pillow'),
        ('pyautogui', 'pyautogui'),
        ('websocket_server', 'websocket-server')
    ]
    
    missing_packages = []
    for import_name, install_name in package_checks:
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(install_name)
    
    if missing_packages:
        print(f"Missing required packages: {', '.join(missing_packages)}")
        print("Install with: pip install " + " ".join(missing_packages))
        return
    
    # Start the application
    try:
        app = RemoteDesktopGUI()
        app.run()
    except KeyboardInterrupt:
        print("\nApplication terminated by user")
    except Exception as e:
        print(f"Application error: {e}")

if __name__ == "__main__":
    main()