"""
SoloCast HDMI - Single App & Tab Presenter for Windows
Project or send ONLY a single selected application or browser tab to your HDMI display.
Uses Windows DWM GPU hardware acceleration (0% CPU, 60+ FPS, Zero-lag).
"""

import sys
import os
import ctypes
from ctypes import wintypes
import tkinter as tk
from tkinter import ttk, messagebox
import psutil

# Enable Per-Monitor High-DPI Awareness on Windows
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# ----------------- Win32 API Definitions -----------------
user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
kernel32 = ctypes.windll.kernel32

# DWM Structures & Constants
class DWM_THUMBNAIL_PROPERTIES(ctypes.Structure):
    _fields_ = [
        ('dwFlags', wintypes.DWORD),
        ('rcDestination', wintypes.RECT),
        ('rcSource', wintypes.RECT),
        ('opacity', ctypes.c_byte),
        ('fVisible', wintypes.BOOL),
        ('fSourceClientAreaOnly', wintypes.BOOL)
    ]

class SIZE(ctypes.Structure):
    _fields_ = [('cx', ctypes.c_long), ('cy', ctypes.c_long)]

class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [
        ('cbSize', wintypes.DWORD),
        ('rcMonitor', wintypes.RECT),
        ('rcWork', wintypes.RECT),
        ('dwFlags', wintypes.DWORD),
        ('szDevice', wintypes.WCHAR * 32)
    ]

DWM_TNP_RECTDESTINATION = 0x00000001
DWM_TNP_RECTSOURCE = 0x00000002
DWM_TNP_OPACITY = 0x00000004
DWM_TNP_VISIBLE = 0x00000008
DWM_TNP_SOURCECLIENTAREAONLY = 0x00000010

SW_HIDE = 0
SW_SHOWNORMAL = 1
SW_SHOWMINIMIZED = 2
SW_MAXIMIZE = 3
SW_SHOWNOACTIVATE = 4
SW_RESTORE = 9

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_SHOWWINDOW = 0x0040

GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_VISIBLE = 0x10000000
WS_MINIMIZE = 0x20000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000

# ----------------- Helper Functions -----------------
def get_monitors():
    """Enumerate all connected displays with resolution and primary status."""
    monitors = []
    
    def callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(hMonitor, ctypes.byref(info)):
            is_primary = bool(info.dwFlags & 1)
            r = info.rcMonitor
            w = r.right - r.left
            h = r.bottom - r.top
            name = info.szDevice
            monitors.append({
                'handle': hMonitor,
                'device': name,
                'is_primary': is_primary,
                'left': r.left,
                'top': r.top,
                'right': r.right,
                'bottom': r.bottom,
                'width': w,
                'height': h,
                'label': f"{'Primary Monitor' if is_primary else 'HDMI / External Monitor'} ({w}x{h}) - {name}"
            })
        return 1

    MONITORENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(callback), 0)
    return monitors


def get_process_name(hwnd):
    """Retrieve process name from HWND."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value:
        try:
            return psutil.Process(pid.value).name()
        except Exception:
            return "Application"
    return "Application"


def get_app_category_icon(proc_name, title):
    """Return an intuitive category emoji based on process or title."""
    proc = proc_name.lower()
    t = title.lower()
    
    if any(m in proc for m in ['powerpnt', 'presentation', 'keynote', 'canva']) or 'slides' in t or 'presentation' in t:
        return "📊", "Presentation"
    if any(b in proc for b in ['chrome', 'edge', 'msedge', 'firefox', 'brave', 'opera', 'vivaldi', 'safari', 'arc']):
        return "🌐", "Browser"
    if any(o in proc for o in ['excel', 'word', 'winword', 'notepad', 'onenote', 'winproj', 'visio', 'acrobat', 'foxit', 'pdf']) or '.pdf' in t:
        return "📄", "Document / Office"
    if any(v in proc for v in ['vlc', 'mpc', 'wmplayer', 'spotify', 'netflix', 'youtube', 'obs']) or 'youtube' in t:
        return "🎬", "Media / Video"
    if any(c in proc for c in ['code', 'pycharm', 'devenv', 'cursor', 'sublime', 'terminal', 'cmd', 'powershell', 'bash']):
        return "💻", "Developer"
    if any(s in proc for s in ['teams', 'slack', 'discord', 'zoom', 'telegram', 'whatsapp', 'skype']):
        return "💬", "Communication"
    return "🪟", "App"


def get_shareable_windows(exclude_hwnds=None):
    """Retrieve list of valid user interactive windows."""
    if exclude_hwnds is None:
        exclude_hwnds = set()
    
    windows = []
    
    # Filter list of system background components that shouldn't be shared
    system_ignore_procs = {
        'explorer.exe': ['Program Manager', '', 'Windows Shell Experience Host'],
        'shellexperiencehost.exe': None,
        'startmenuexperiencehost.exe': None,
        'searchhost.exe': None,
        'searchapp.exe': None,
        'textinputhost.exe': None,
        'lockapp.exe': None,
        'systemsettings.exe': None,
        'applicationframehost.exe': ['']
    }

    def enum_proc(hwnd, lParam):
        if hwnd in exclude_hwnds:
            return 1
        
        # Check if window is visible
        if not user32.IsWindowVisible(hwnd):
            return 1
        
        # Check window text length
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return 1
            
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buff, length + 1)
        title = buff.value.strip()
        if not title:
            return 1
            
        # Check style
        ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if (ex_style & WS_EX_TOOLWINDOW) and not (ex_style & WS_EX_APPWINDOW):
            return 1
            
        # Check rect size
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 120 or h < 80:
            return 1
            
        proc_name = get_process_name(hwnd)
        proc_lower = proc_name.lower()
        
        if proc_lower in system_ignore_procs:
            filter_titles = system_ignore_procs[proc_lower]
            if filter_titles is None or title in filter_titles:
                return 1

        is_minimized = bool(user32.IsIconic(hwnd))
        icon, category = get_app_category_icon(proc_name, title)
        
        windows.append({
            'hwnd': hwnd,
            'title': title,
            'proc_name': proc_name,
            'category': category,
            'icon': icon,
            'rect': (rect.left, rect.top, w, h),
            'is_minimized': is_minimized,
            'display_text': f"{icon} [{category}] {title} ({proc_name})"
        })
        return 1

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_proc), 0)
    
    # Sort: Presentations and Browsers first, then alphabetically
    def sort_key(item):
        cat_prio = {'Presentation': 0, 'Browser': 1, 'Document / Office': 2, 'Media / Video': 3, 'Developer': 4, 'Communication': 5, 'App': 6}
        return (cat_prio.get(item['category'], 9), item['title'].lower())
        
    windows.sort(key=sort_key)
    return windows


# ----------------- HDMI Projector Window -----------------
class ProjectorWindow:
    """Fullscreen borderless presenter window placed on the HDMI display."""
    def __init__(self, parent_app, target_monitor, source_hwnd, client_area_only=True, aspect_mode="fit"):
        self.parent_app = parent_app
        self.target_monitor = target_monitor
        self.source_hwnd = source_hwnd
        self.client_area_only = client_area_only
        self.aspect_mode = aspect_mode
        self.thumb_id = None
        self.is_paused = False
        self.is_blackout = False
        self.last_src_size = (0, 0)
        
        # Create Toplevel window
        self.win = tk.Toplevel(parent_app.root)
        self.win.title("SoloCast HDMI Presenter")
        self.win.configure(bg="#000000")
        
        # Position on target monitor
        self.mon_x = target_monitor['left']
        self.mon_y = target_monitor['top']
        self.mon_w = target_monitor['width']
        self.mon_h = target_monitor['height']
        
        # Borderless fullscreen setup
        self.win.geometry(f"{self.mon_w}x{self.mon_h}+{self.mon_x}+{self.mon_y}")
        self.win.overrideredirect(True)
        
        # Keep on top of HDMI display
        self.win.lift()
        self.win.attributes("-topmost", True)
        
        # Bind keys and events
        self.win.bind("<Escape>", lambda e: self.close())
        self.win.bind("<F11>", lambda e: self.toggle_borderless())
        self.win.bind("<b>", lambda e: self.toggle_blackout())
        self.win.bind("<B>", lambda e: self.toggle_blackout())
        self.win.bind("<p>", lambda e: self.toggle_pause())
        self.win.bind("<P>", lambda e: self.toggle_pause())
        self.win.bind("<space>", lambda e: self.toggle_pause())
        self.win.bind("<Configure>", self.on_resize)
        
        # Floating HUD Controls (auto-hides after mouse leaves or after 3 seconds)
        self.setup_hud()
        
        # Register DWM Thumbnail
        self.win.update()
        self.register_thumbnail()
        
        # Heartbeat loop to track source window changes
        self.heartbeat_id = self.win.after(400, self.heartbeat)

    def setup_hud(self):
        """Discreet floating control bar at top of HDMI display."""
        self.hud = tk.Frame(self.win, bg="#181820", padx=16, pady=8, highlightthickness=1, highlightbackground="#383848")
        self.hud.place(relx=0.5, y=10, anchor="n")
        
        lbl_info = tk.Label(self.hud, text="📽️ HDMI SoloCast Active", font=("Segoe UI", 10, "bold"), fg="#4cc9f0", bg="#181820")
        lbl_info.pack(side="left", padx=(0, 15))
        
        self.btn_pause = tk.Button(self.hud, text="⏸️ Freeze", font=("Segoe UI", 9), fg="#ffffff", bg="#2a2a38", activebackground="#3e3e50", activeforeground="#ffffff", relief="flat", padx=8, pady=2, command=self.toggle_pause)
        self.btn_pause.pack(side="left", padx=4)
        
        self.btn_blackout = tk.Button(self.hud, text="⬛ Blackout", font=("Segoe UI", 9), fg="#ffffff", bg="#2a2a38", activebackground="#3e3e50", activeforeground="#ffffff", relief="flat", padx=8, pady=2, command=self.toggle_blackout)
        self.btn_blackout.pack(side="left", padx=4)
        
        btn_exit = tk.Button(self.hud, text="❌ Stop (Esc)", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#e63946", activebackground="#f15b68", activeforeground="#ffffff", relief="flat", padx=8, pady=2, command=self.close)
        btn_exit.pack(side="left", padx=(8, 0))
        
        self.win.bind("<Enter>", lambda e: self.show_hud())
        self.win.bind("<Motion>", lambda e: self.show_hud())
        self.win.bind("<Leave>", lambda e: self.schedule_hide_hud())
        self.hud_hide_timer = self.win.after(3000, self.hide_hud)

    def show_hud(self):
        if hasattr(self, 'hud') and self.hud.winfo_exists():
            self.hud.place(relx=0.5, y=10, anchor="n")
            if hasattr(self, 'hud_hide_timer') and self.hud_hide_timer:
                self.win.after_cancel(self.hud_hide_timer)
            self.hud_hide_timer = self.win.after(3000, self.hide_hud)

    def hide_hud(self):
        if hasattr(self, 'hud') and self.hud.winfo_exists():
            self.hud.place_forget()

    def schedule_hide_hud(self):
        if hasattr(self, 'hud_hide_timer') and self.hud_hide_timer:
            self.win.after_cancel(self.hud_hide_timer)
        self.hud_hide_timer = self.win.after(1500, self.hide_hud)

    def register_thumbnail(self):
        """Attach native DWM thumbnail to this window."""
        try:
            dest_hwnd = int(self.win.wm_frame(), 16)
        except Exception:
            dest_hwnd = self.win.winfo_id()
            
        self.dest_hwnd = dest_hwnd
        self.thumb_id = ctypes.c_void_p()
        
        # Check if source window is minimized; if so, restore it
        if user32.IsIconic(self.source_hwnd):
            user32.ShowWindow(self.source_hwnd, SW_SHOWNOACTIVATE)
            
        hr = dwmapi.DwmRegisterThumbnail(dest_hwnd, self.source_hwnd, ctypes.byref(self.thumb_id))
        if hr != 0:
            messagebox.showerror("DWM Error", f"Failed to register DWM thumbnail (Error code: {hex(hr)}). Make sure Desktop Composition is enabled.")
            self.close()
            return
            
        self.update_thumbnail_layout()

    def update_thumbnail_layout(self):
        """Calculate and apply source aspect ratio and destination positioning."""
        if not self.thumb_id or self.is_blackout:
            return
            
        src_size = SIZE()
        dwmapi.DwmQueryThumbnailSourceSize(self.thumb_id, ctypes.byref(src_size))
        src_w, src_h = src_size.cx, src_size.cy
        
        if src_w <= 0 or src_h <= 0:
            return
            
        self.last_src_size = (src_w, src_h)
        
        cur_w = self.win.winfo_width() or self.mon_w
        cur_h = self.win.winfo_height() or self.mon_h
        
        if self.aspect_mode == "stretch":
            render_x, render_y = 0, 0
            render_w, render_h = cur_w, cur_h
        else: # "fit" with clean black letterbox / pillarbox
            scale = min(cur_w / src_w, cur_h / src_h)
            render_w = int(src_w * scale)
            render_h = int(src_h * scale)
            render_x = (cur_w - render_w) // 2
            render_y = (cur_h - render_h) // 2
            
        props = DWM_THUMBNAIL_PROPERTIES()
        props.dwFlags = DWM_TNP_RECTDESTINATION | DWM_TNP_VISIBLE | DWM_TNP_OPACITY | DWM_TNP_SOURCECLIENTAREAONLY
        props.rcDestination = wintypes.RECT(render_x, render_y, render_x + render_w, render_y + render_h)
        props.opacity = 255
        props.fVisible = not self.is_blackout
        props.fSourceClientAreaOnly = self.client_area_only
        
        dwmapi.DwmUpdateThumbnailProperties(self.thumb_id, ctypes.byref(props))

    def on_resize(self, event):
        if event.widget == self.win:
            self.update_thumbnail_layout()

    def toggle_pause(self):
        """Freeze or unfreeze the stream on HDMI display."""
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.btn_pause.configure(text="▶️ Resume", bg="#3a86ff")
            self.parent_app.update_status("⏸️ Stream Frozen on HDMI", is_paused=True)
        else:
            self.btn_pause.configure(text="⏸️ Freeze", bg="#2a2a38")
            self.update_thumbnail_layout()
            self.parent_app.update_status("🟢 Projecting Live to HDMI", is_projecting=True)

    def toggle_blackout(self):
        """Blackout the screen for instant presenter privacy."""
        self.is_blackout = not self.is_blackout
        if self.is_blackout:
            self.btn_blackout.configure(text="💡 Unblank", bg="#e63946")
            props = DWM_THUMBNAIL_PROPERTIES()
            props.dwFlags = DWM_TNP_VISIBLE
            props.fVisible = False
            dwmapi.DwmUpdateThumbnailProperties(self.thumb_id, ctypes.byref(props))
            self.parent_app.update_status("⬛ Screen Blacked Out", is_paused=True)
        else:
            self.btn_blackout.configure(text="⬛ Blackout", bg="#2a2a38")
            self.update_thumbnail_layout()
            self.parent_app.update_status("🟢 Projecting Live to HDMI", is_projecting=True)

    def toggle_borderless(self):
        """Toggle between borderless and normal window for testing."""
        is_override = self.win.overrideredirect()
        self.win.overrideredirect(not is_override)

    def heartbeat(self):
        """Periodic check to ensure source window is alive and detect size shifts."""
        if not self.win.winfo_exists():
            return
            
        if not user32.IsWindow(self.source_hwnd):
            messagebox.showinfo("Projected Window Closed", "The application window being projected was closed.")
            self.close()
            return
            
        if not self.is_paused and not self.is_blackout and self.thumb_id:
            src_size = SIZE()
            dwmapi.DwmQueryThumbnailSourceSize(self.thumb_id, ctypes.byref(src_size))
            if (src_size.cx, src_size.cy) != self.last_src_size:
                self.update_thumbnail_layout()
                
        self.heartbeat_id = self.win.after(400, self.heartbeat)

    def close(self):
        """Cleanly unregister DWM thumbnail and destroy window."""
        if self.thumb_id:
            try:
                dwmapi.DwmUnregisterThumbnail(self.thumb_id)
            except Exception:
                pass
            self.thumb_id = None
            
        if self.win.winfo_exists():
            self.win.destroy()
            
        self.parent_app.on_projector_closed()


# ----------------- Main Controller Application -----------------
class SoloCastApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SoloCast HDMI — Single App & Tab Presenter")
        self.root.geometry("860x680")
        self.root.minsize(780, 580)
        self.root.configure(bg="#12131a")
        
        self.active_projector = None
        self.all_windows = []
        self.filtered_windows = []
        self.moved_window_record = None # Track window if moved to HDMI
        
        self.setup_styles()
        self.build_ui()
        
        # Initial scan
        self.refresh_monitors()
        self.refresh_windows()
        
        # Periodic auto-refresh windows every 4 seconds
        self.auto_refresh_loop()

    def setup_styles(self):
        """Configure modern dark theme aesthetics."""
        style = ttk.Style()
        style.theme_use("clam")
        
        # Custom colors
        self.c_bg = "#12131a"
        self.c_card = "#1c1e2b"
        self.c_card_border = "#2b2e42"
        self.c_primary = "#4361ee"
        self.c_primary_hover = "#3b52d4"
        self.c_accent = "#4cc9f0"
        self.c_success = "#10b981"
        self.c_danger = "#ef4444"
        self.c_text = "#edf2f4"
        self.c_muted = "#8d99ae"
        
        style.configure("TCombobox", fieldbackground="#242636", background="#2b2e42", foreground="#ffffff", darkcolor="#2b2e42", lightcolor="#2b2e42", bordercolor="#2b2e42", arrowcolor="#4cc9f0")
        style.map("TCombobox", fieldbackground=[('readonly', '#242636')], selectbackground=[('readonly', '#4361ee')])

    def build_ui(self):
        """Construct the UI layout."""
        # Main container with padding
        main_frame = tk.Frame(self.root, bg=self.c_bg, padx=22, pady=18)
        main_frame.pack(fill="both", expand=True)
        
        # 1. Top Header Banner
        header = tk.Frame(main_frame, bg=self.c_bg)
        header.pack(fill="x", pady=(0, 14))
        
        title_box = tk.Frame(header, bg=self.c_bg)
        title_box.pack(side="left")
        
        lbl_title = tk.Label(title_box, text="⚡ SoloCast HDMI", font=("Segoe UI", 18, "bold"), fg="#ffffff", bg=self.c_bg)
        lbl_title.pack(anchor="w")
        
        lbl_sub = tk.Label(title_box, text="Present ONLY a single selected app or browser tab to your external HDMI display", font=("Segoe UI", 9), fg=self.c_muted, bg=self.c_bg)
        lbl_sub.pack(anchor="w")
        
        # Status Pill
        self.status_pill = tk.Label(header, text="Ready", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#2a2e45", padx=12, pady=5, relief="flat")
        self.status_pill.pack(side="right", anchor="center")

        # 2. Monitor Selection Card
        mon_card = tk.LabelFrame(main_frame, text=" 🖥️ 1. Connected HDMI / Target Display ", font=("Segoe UI", 10, "bold"), fg=self.c_accent, bg=self.c_card, padx=14, pady=12, relief="solid", bd=1, highlightbackground=self.c_card_border)
        mon_card.pack(fill="x", pady=(0, 12))
        
        mon_row = tk.Frame(mon_card, bg=self.c_card)
        mon_row.pack(fill="x")
        
        self.mon_var = tk.StringVar()
        self.mon_combo = ttk.Combobox(mon_row, textvariable=self.mon_var, state="readonly", font=("Segoe UI", 10))
        self.mon_combo.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        btn_refresh_mon = tk.Button(mon_row, text="🔄 Refresh Displays", font=("Segoe UI", 9), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=10, pady=4, command=self.refresh_monitors)
        btn_refresh_mon.pack(side="left", padx=(0, 10))

        self.test_mode_var = tk.BooleanVar(value=False)
        chk_test = tk.Checkbutton(mon_row, text="Windowed Test Mode", variable=self.test_mode_var, font=("Segoe UI", 9), fg=self.c_text, bg=self.c_card, selectcolor="#242636", activebackground=self.c_card, activeforeground=self.c_text)
        chk_test.pack(side="left")
        
        self.lbl_mon_tip = tk.Label(mon_card, text="", font=("Segoe UI", 8), fg="#f4a261", bg=self.c_card, anchor="w")
        self.lbl_mon_tip.pack(fill="x", pady=(6, 0))

        # 3. Application & Tab Selection Card
        app_card = tk.LabelFrame(main_frame, text=" 🪟 2. Select App or Browser Tab to Share ", font=("Segoe UI", 10, "bold"), fg=self.c_accent, bg=self.c_card, padx=14, pady=12, relief="solid", bd=1)
        app_card.pack(fill="both", expand=True, pady=(0, 12))
        
        # Search & Tab tips row
        filter_row = tk.Frame(app_card, bg=self.c_card)
        filter_row.pack(fill="x", pady=(0, 8))
        
        lbl_search = tk.Label(filter_row, text="🔍 Filter:", font=("Segoe UI", 9), fg=self.c_text, bg=self.c_card)
        lbl_search.pack(side="left", padx=(0, 6))
        
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_windows())
        entry_search = tk.Entry(filter_row, textvariable=self.search_var, font=("Segoe UI", 9), bg="#242636", fg="#ffffff", insertbackground="#ffffff", relief="flat", highlightthickness=1, highlightbackground=self.c_card_border)
        entry_search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        btn_tab_tip = tk.Button(filter_row, text="💡 How to Share 1 Tab", font=("Segoe UI", 9), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=8, pady=3, command=self.show_tab_guide)
        btn_tab_tip.pack(side="left", padx=(0, 8))

        btn_refresh_win = tk.Button(filter_row, text="🔄 Refresh Apps", font=("Segoe UI", 9), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=10, pady=3, command=self.refresh_windows)
        btn_refresh_win.pack(side="left")
        
        # Windows Listbox with custom scrollbar
        list_frame = tk.Frame(app_card, bg=self.c_card)
        list_frame.pack(fill="both", expand=True)
        
        scroll = tk.Scrollbar(list_frame, orient="vertical")
        self.win_listbox = tk.Listbox(list_frame, font=("Segoe UI", 10), bg="#151722", fg="#edf2f4", selectbackground=self.c_primary, selectforeground="#ffffff", activestyle="none", highlightthickness=1, highlightbackground=self.c_card_border, yscrollcommand=scroll.set, relief="flat", selectmode="single")
        scroll.config(command=self.win_listbox.yview)
        
        self.win_listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.win_listbox.bind("<Double-Button-1>", lambda e: self.start_projection())

        # Options Row
        opts_row = tk.Frame(app_card, bg=self.c_card)
        opts_row.pack(fill="x", pady=(8, 0))
        
        self.client_area_var = tk.BooleanVar(value=True)
        chk_client = tk.Checkbutton(opts_row, text="Clean View (Hide browser tabs/address bar & titlebar)", variable=self.client_area_var, font=("Segoe UI", 9), fg=self.c_text, bg=self.c_card, selectcolor="#242636", activebackground=self.c_card, activeforeground=self.c_text)
        chk_client.pack(side="left", padx=(0, 15))
        
        self.aspect_var = tk.StringVar(value="fit")
        chk_fit = tk.Checkbutton(opts_row, text="Keep Aspect Ratio (No distortion)", variable=self.aspect_var, onvalue="fit", offvalue="stretch", font=("Segoe UI", 9), fg=self.c_text, bg=self.c_card, selectcolor="#242636", activebackground=self.c_card, activeforeground=self.c_text)
        chk_fit.pack(side="left")

        # 4. Action & Projection Control Bar
        action_card = tk.Frame(main_frame, bg=self.c_bg)
        action_card.pack(fill="x")
        
        # Left: Main Projector Controls
        left_ctrl = tk.Frame(action_card, bg=self.c_bg)
        left_ctrl.pack(side="left")
        
        self.btn_project = tk.Button(left_ctrl, text="🎬 Project to HDMI (Live Mirror)", font=("Segoe UI", 11, "bold"), fg="#ffffff", bg=self.c_primary, activebackground=self.c_primary_hover, activeforeground="#ffffff", relief="flat", padx=18, pady=8, cursor="hand2", command=self.start_projection)
        self.btn_project.pack(side="left", padx=(0, 10))
        
        self.btn_stop = tk.Button(left_ctrl, text="⏹️ Stop Projection", font=("Segoe UI", 10, "bold"), fg="#ffffff", bg=self.c_danger, activebackground="#d93838", activeforeground="#ffffff", relief="flat", padx=14, pady=8, state="disabled", cursor="hand2", command=self.stop_projection)
        self.btn_stop.pack(side="left", padx=(0, 10))
        
        self.btn_freeze = tk.Button(left_ctrl, text="⏸️ Freeze Frame", font=("Segoe UI", 10), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=12, pady=8, state="disabled", cursor="hand2", command=self.toggle_freeze)
        self.btn_freeze.pack(side="left")

        # Right: Secondary Direct Window Mover (alternative mode)
        right_ctrl = tk.Frame(action_card, bg=self.c_bg)
        right_ctrl.pack(side="right")
        
        self.btn_send_win = tk.Button(right_ctrl, text="🚀 Send App to HDMI", font=("Segoe UI", 9), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=10, pady=8, cursor="hand2", command=self.send_window_to_hdmi)
        self.btn_send_win.pack(side="left", padx=(0, 6))

        self.btn_recall_win = tk.Button(right_ctrl, text="↩️ Recall App", font=("Segoe UI", 9), fg="#ffffff", bg="#2b2e42", activebackground="#3a3e59", activeforeground="#ffffff", relief="flat", padx=10, pady=8, cursor="hand2", command=self.recall_window)
        self.btn_recall_win.pack(side="left")

    def show_tab_guide(self):
        """Explain how to isolate a single tab in any browser."""
        guide = (
            "💡 How to share ONLY ONE browser tab:\n\n"
            "1. In your browser (Chrome, Edge, Firefox, Brave):\n"
            "   Click and hold the tab you want to share, then drag it down\n"
            "   (or right-click the tab and choose 'Move tab to new window').\n\n"
            "2. It now has its own isolated window!\n\n"
            "3. Click '🔄 Refresh Apps' in SoloCast and select that tab.\n\n"
            "4. Click '🎬 Project to HDMI'.\n"
            "   SoloCast will present ONLY that tab to the HDMI screen,\n"
            "   while keeping all your other tabs and windows private!"
        )
        messagebox.showinfo("Sharing a Single Tab", guide)

    def refresh_monitors(self):
        """Detect monitors and select the HDMI / secondary display."""
        self.monitors = get_monitors()
        options = []
        target_idx = 0
        
        for idx, m in enumerate(self.monitors):
            options.append(m['label'])
            if not m['is_primary']:
                target_idx = idx # Pre-select external / HDMI display
                
        self.mon_combo['values'] = options
        if options:
            self.mon_combo.current(target_idx)
            
        if len(self.monitors) == 1:
            self.lbl_mon_tip.config(
                text="⚠️ Only 1 display detected. When you plug in HDMI, press Win + P and choose 'Extend'. You can also check 'Windowed Test Mode' to test right now!",
                fg="#f4a261"
            )
        else:
            self.lbl_mon_tip.config(
                text=f"✅ {len(self.monitors)} Displays detected! HDMI/External display is automatically targeted.",
                fg=self.c_success
            )

    def refresh_windows(self):
        """Scan open application windows."""
        # Own window frames to exclude
        exclude = set()
        try:
            exclude.add(int(self.root.wm_frame(), 16))
        except Exception:
            exclude.add(self.root.winfo_id())
            
        if self.active_projector and hasattr(self.active_projector, 'dest_hwnd'):
            exclude.add(self.active_projector.dest_hwnd)
            
        self.all_windows = get_shareable_windows(exclude_hwnds=exclude)
        self.filter_windows()

    def filter_windows(self):
        """Filter the windows list by user search query."""
        query = self.search_var.get().strip().lower()
        selected_hwnd = self.get_selected_hwnd()
        
        self.filtered_windows = []
        self.win_listbox.delete(0, tk.END)
        
        new_select_idx = None
        for idx, item in enumerate(self.all_windows):
            if not query or query in item['title'].lower() or query in item['proc_name'].lower() or query in item['category'].lower():
                self.filtered_windows.append(item)
                display_str = f" {item['icon']}  {item['title']}  —  [{item['proc_name']}]"
                self.win_listbox.insert(tk.END, display_str)
                if item['hwnd'] == selected_hwnd:
                    new_select_idx = len(self.filtered_windows) - 1
                    
        if new_select_idx is not None:
            self.win_listbox.selection_set(new_select_idx)
            self.win_listbox.see(new_select_idx)
        elif self.filtered_windows:
            self.win_listbox.selection_set(0)

    def get_selected_hwnd(self):
        """Get the HWND of the currently highlighted list item."""
        sel = self.win_listbox.curselection()
        if sel and sel[0] < len(self.filtered_windows):
            return self.filtered_windows[sel[0]]['hwnd']
        return None

    def get_selected_window_data(self):
        """Get complete dictionary data of selected window."""
        sel = self.win_listbox.curselection()
        if sel and sel[0] < len(self.filtered_windows):
            return self.filtered_windows[sel[0]]
        return None

    def get_target_monitor(self):
        """Get currently selected target monitor or test monitor rect."""
        if not self.monitors:
            return None
            
        cur_idx = self.mon_combo.current()
        if cur_idx < 0 or cur_idx >= len(self.monitors):
            cur_idx = 0
            
        target = dict(self.monitors[cur_idx])
        
        # Test mode: simulate an HDMI display on the current screen
        if self.test_mode_var.get():
            target['left'] = 80
            target['top'] = 80
            target['width'] = 960
            target['height'] = 540
            
        return target

    def start_projection(self):
        """Launch live GPU DWM projection to the target monitor."""
        target_win = self.get_selected_window_data()
        if not target_win:
            messagebox.showwarning("Select App", "Please select an app or browser tab from the list first.")
            return
            
        target_monitor = self.get_target_monitor()
        if not target_monitor:
            messagebox.showerror("No Display", "No display found. Please refresh displays.")
            return

        # Close existing projector if open
        if self.active_projector:
            self.active_projector.close()
            
        try:
            self.active_projector = ProjectorWindow(
                parent_app=self,
                target_monitor=target_monitor,
                source_hwnd=target_win['hwnd'],
                client_area_only=self.client_area_var.get(),
                aspect_mode=self.aspect_var.get()
            )
            
            # If in test mode, leave border for easy dragging
            if self.test_mode_var.get():
                self.active_projector.win.overrideredirect(False)
                
            self.btn_stop.config(state="normal")
            self.btn_freeze.config(state="normal")
            self.update_status(f"🟢 Projecting: {target_win['title'][:28]}...", is_projecting=True)
        except Exception as e:
            messagebox.showerror("Projection Failed", f"Could not start projection:\n{e}")

    def stop_projection(self):
        """Stop active projection."""
        if self.active_projector:
            self.active_projector.close()
            
    def toggle_freeze(self):
        """Freeze/Unfreeze frame from controller button."""
        if self.active_projector:
            self.active_projector.toggle_pause()

    def on_projector_closed(self):
        """Callback when projector window exits."""
        self.active_projector = None
        self.btn_stop.config(state="disabled")
        self.btn_freeze.config(state="disabled")
        self.update_status("Ready")

    def update_status(self, text, is_projecting=False, is_paused=False):
        """Update status pill UI."""
        bg = "#2a2e45"
        if is_projecting:
            bg = self.c_success
        elif is_paused:
            bg = "#e07a5f"
            
        self.status_pill.config(text=text, bg=bg)

    def send_window_to_hdmi(self):
        """Mode 2: Move the actual window to HDMI display and maximize it."""
        win_data = self.get_selected_window_data()
        if not win_data:
            messagebox.showwarning("Select App", "Please select an app first.")
            return
            
        hwnd = win_data['hwnd']
        target_monitor = self.get_target_monitor()
        if not target_monitor:
            return
            
        # Store previous position for recall
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        self.moved_window_record = {
            'hwnd': hwnd,
            'prev_rect': (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
        }
        
        # Restore then move to target monitor and maximize
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetWindowPos(
            hwnd, 0,
            target_monitor['left'] + 50,
            target_monitor['top'] + 50,
            target_monitor['width'] - 100,
            target_monitor['height'] - 100,
            SWP_SHOWWINDOW
        )
        user32.ShowWindow(hwnd, SW_MAXIMIZE)
        self.update_status(f"🚀 Moved {win_data['proc_name']} to HDMI", is_projecting=True)

    def recall_window(self):
        """Recall moved window back to primary display."""
        if not self.moved_window_record:
            messagebox.showinfo("No Moved Window", "No window has been moved to HDMI yet.")
            return
            
        hwnd = self.moved_window_record['hwnd']
        if user32.IsWindow(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
            prev = self.moved_window_record['prev_rect']
            user32.SetWindowPos(hwnd, 0, prev[0], prev[1], prev[2], prev[3], SWP_SHOWWINDOW)
            self.update_status("↩️ Recalled Window to Primary Display")
            self.moved_window_record = None
        else:
            messagebox.showinfo("Window Closed", "The previously moved window no longer exists.")
            self.moved_window_record = None

    def auto_refresh_loop(self):
        """Silent refresh every 4 seconds to catch newly opened windows."""
        # Only refresh if user is not actively typing in search
        if not self.search_var.get().strip():
            self.refresh_windows()
        self.root.after(4000, self.auto_refresh_loop)


# ----------------- Application Entry Point -----------------
def main():
    root = tk.Tk()
    app = SoloCastApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
