import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import threading
import time
import tkinter as tk
from tkinter import ttk
import urllib.parse
import urllib.request
from PIL import ImageGrab
from detector import selection_box, Monitor

VERSION = "0.2.00"
DATA = Path(os.getenv("APPDATA", str(Path.home()))) / "RobloxDeathAlert"


def capture():
    """Capture only the visible foreground Roblox client area, in real pixels."""
    u = ctypes.windll.user32
    hwnd = u.GetForegroundWindow()
    if not hwnd or u.IsIconic(hwnd):
        raise ValueError("Waiting for Roblox to be focused")
    title = ctypes.create_unicode_buffer(512)
    u.GetWindowTextW(hwnd, title, len(title))
    # Confirm the process name as well as window class/title to exclude browsers.
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = k.OpenProcess(0x1000, False, pid.value)
    if not handle:
        raise ValueError("Waiting for Roblox")
    try:
        exe = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(exe))
        if not k.QueryFullProcessImageNameW(handle, 0, exe, ctypes.byref(size)):
            raise ValueError("Waiting for Roblox")
        name = Path(exe.value).name.lower()
        if name not in ("robloxplayerbeta.exe", "robloxplayer.exe", "windows10universal.exe") or "roblox" not in title.value.lower():
            raise ValueError("Waiting for Roblox to be focused")
    finally:
        k.CloseHandle(handle)
    rect = wintypes.RECT()
    origin = wintypes.POINT(0, 0)
    if not u.GetClientRect(hwnd, ctypes.byref(rect)) or not u.ClientToScreen(hwnd, ctypes.byref(origin)):
        raise ValueError("Roblox window unavailable")
    w, h = rect.right, rect.bottom
    if w < 160 or h < 120:
        raise ValueError("Roblox window is too small")
    vx, vy = u.GetSystemMetrics(76), u.GetSystemMetrics(77)
    vw, vh = u.GetSystemMetrics(78), u.GetSystemMetrics(79)
    if origin.x < vx or origin.y < vy or origin.x+w > vx+vw or origin.y+h > vy+vh:
        raise ValueError("Keep the full Roblox window on screen")
    frame = ImageGrab.grab(bbox=(origin.x, origin.y, origin.x+w, origin.y+h), all_screens=True)
    if u.GetForegroundWindow() != hwnd:
        raise ValueError("Roblox lost focus")
    if frame.size != (w, h) or frame.convert("RGB").getextrema() == ((0,0),(0,0),(0,0)):
        raise ValueError("Roblox capture unavailable")
    return frame


def validate(url, user):
    parsed = urllib.parse.urlparse(url)
    parts = parsed.path.strip("/").split("/")
    if (parsed.scheme != "https" or parsed.netloc not in ("discord.com", "discordapp.com")
            or len(parts) != 4 or parts[:2] != ["api", "webhooks"] or not parts[2].isdigit() or not parts[3]):
        raise ValueError("Enter a valid Discord webhook URL")
    if not user.isascii() or not user.isdigit():
        raise ValueError("Enter your numeric Discord user ID")


def send(url, user, msg):
    validate(url, user)
    payload = json.dumps({"content": f"<@{user}> {msg}", "allowed_mentions": {"parse": [], "users": [user]}}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "RobloxDeathAlert/"+VERSION}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError("Discord rejected the alert")


def main():
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception: pass
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    for name in ("GetWindowTextW", "GetWindowThreadProcessId", "IsIconic", "GetClientRect", "ClientToScreen"):
        getattr(u, name).argtypes = {
            "GetWindowTextW":[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int],
            "GetWindowThreadProcessId":[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)],
            "IsIconic":[wintypes.HWND],
            "GetClientRect":[wintypes.HWND,ctypes.POINTER(wintypes.RECT)],
            "ClientToScreen":[wintypes.HWND,ctypes.POINTER(wintypes.POINT)],
        }[name]
    DATA.mkdir(parents=True, exist_ok=True)
    try: cfg = json.loads((DATA/"settings.json").read_text())
    except (OSError, ValueError): cfg = {}
    root = tk.Tk()
    root.title("Roblox Death Alert "+VERSION)
    root.geometry("480x390")
    root.minsize(440, 350)
    root.configure(bg="#171923")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#171923")
    style.configure("TLabel", background="#171923", foreground="#eeeeee", font=("Segoe UI", 10))
    style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"))
    style.configure("TButton", font=("Segoe UI", 10), padding=6)
    panel = ttk.Frame(root, padding=20)
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="Roblox Death Alert", style="Title.TLabel").pack(anchor="w")
    ttk.Label(panel, text="Discord webhook URL").pack(anchor="w", pady=(14,4))
    web = tk.StringVar(value=cfg.get("webhook", ""))
    ttk.Entry(panel, textvariable=web, show="•").pack(fill="x")
    ttk.Label(panel, text="Discord user ID").pack(anchor="w", pady=(10,4))
    uid = tk.StringVar(value=cfg.get("user",""))
    ttk.Entry(panel, textvariable=uid).pack(fill="x")
    ttk.Label(panel, text="Alert delay (seconds)").pack(anchor="w", pady=(10,4))
    delay = tk.StringVar(value=str(cfg.get("delay",3)))
    ttk.Spinbox(panel, from_=1, to=60, textvariable=delay, width=8).pack(anchor="w")
    status = tk.StringVar(value="Idle — select an item in Roblox before monitoring.")
    stop = threading.Event()
    messages = __import__("queue").Queue()
    worker = None
    def inputs():
        url, user = web.get().strip(), uid.get().strip()
        validate(url, user)
        seconds = float(delay.get())
        if not 1 <= seconds <= 60:
            raise ValueError("Choose a delay between 1 and 60 seconds")
        (DATA/"settings.json").write_text(json.dumps({"webhook":url,"user":user,"delay":seconds}))
        return url, user, seconds
    def test():
        try: url,user,_ = inputs()
        except (ValueError,OSError) as exc: status.set(str(exc)); return
        def run():
            try: send(url,user,"Test notification from Roblox Death Alert."); messages.put("Test notification sent.")
            except Exception: messages.put("Test failed — check webhook and connection.")
        threading.Thread(target=run,daemon=True).start()
    def start():
        nonlocal worker
        if worker and worker.is_alive(): return
        try: url,user,seconds=inputs()
        except (ValueError,OSError) as exc: status.set(str(exc)); return
        stop.clear()
        start_btn.configure(state="disabled")
        status.set("Monitoring — switch to Roblox and select any item.")
        def run():
            monitor = Monitor(seconds)
            retry_at = 0
            try:
                while not stop.is_set():
                    try:
                        frame = capture()
                        selected = selection_box(frame) is not None
                    except Exception:
                        monitor.observe(None,time.monotonic())
                        messages.put("Paused — keep Roblox focused and fully visible.")
                        stop.wait(.35)
                        continue
                    now=time.monotonic()
                    due=monitor.observe(selected,now)
                    if selected:
                        messages.put("Monitoring • item selected" if monitor.armed else "Detecting selection…")
                        retry_at=0
                    elif monitor.latched: messages.put("Alert sent • waiting for an item to be selected again")
                    elif not monitor.armed: messages.put("Waiting for any hotbar item to be selected")
                    else:
                        messages.put("No item selected • confirming…")
                    if due and now>=retry_at and not stop.is_set():
                        try:
                            send(url,user,"⚠️ No hotbar item selected — you may have died in Roblox!")
                            monitor.delivered()
                            messages.put("Discord alert sent • waiting for reselection")
                        except Exception:
                            retry_at=time.monotonic()+15
                            messages.put("Discord delivery failed • will retry in 15 seconds")
                    stop.wait(.3)
            finally: messages.put(None)
        worker=threading.Thread(target=run,daemon=True)
        worker.start()
    def halt():
        stop.set()
        status.set("Stopping…")
    buttons=ttk.Frame(panel); buttons.pack(fill="x",pady=(14,9))
    start_btn=ttk.Button(buttons,text="Start",command=start);start_btn.pack(side="left",expand=True,fill="x")
    ttk.Button(buttons,text="Stop",command=halt).pack(side="left",expand=True,fill="x",padx=5)
    ttk.Button(buttons,text="Test Discord",command=test).pack(side="left",expand=True,fill="x")
    ttk.Label(panel,textvariable=status,wraplength=430,foreground="#a8eac0").pack(anchor="w",pady=8)
    def poll():
        while not messages.empty():
            msg=messages.get_nowait()
            if msg is None: start_btn.configure(state="normal");status.set("Stopped.")
            else: status.set(msg)
        root.after(100,poll)
    root.protocol("WM_DELETE_WINDOW",lambda:(stop.set(),root.destroy()))
    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
