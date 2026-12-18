import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import threading
import time
import tkinter as tk
from tkinter import ttk
import sys
import queue
import webbrowser
from services import VERSION, validate, send, check_update
from PIL import ImageGrab
from detector import selection_box, Monitor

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
    root.title("Roblox Death Alert")
    root.geometry("555x530")
    root.minsize(510, 520)
    root.configure(bg="#10141e")
    bg, card, border = "#10141e", "#1a2331", "#2c394b"
    ink, muted, accent = "#f3f6fc", "#a4b2c7", "#6a9dff"
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Field.TEntry", fieldbackground="#111a28", foreground=ink,
                    insertcolor=ink, bordercolor=border, lightcolor=border,
                    darkcolor=border, padding=10, font=("Segoe UI", 11))
    style.configure("Field.TSpinbox", fieldbackground="#111a28", foreground=ink,
                    insertcolor=ink, bordercolor=border, lightcolor=border,
                    darkcolor=border, arrowsize=14, padding=8)
    for name,color,fg,hover in [("Primary","#5d8ff3","#0e1728","#80a8ff"),
                                 ("Secondary","#2a394f",ink,"#384b64")]:
        style.configure(name+".TButton", background=color, foreground=fg,
                        bordercolor=color, lightcolor=color, darkcolor=color,
                        padding=(12,9), font=("Segoe UI", 10, "bold"), anchor="center")
        style.map(name+".TButton", background=[("disabled","#202b39"),("active",hover)],
                  foreground=[("disabled","#738197")])
    def label(parent, text="", *, size=10, color=ink, bold=False, background=bg, **kw):
        return tk.Label(parent,text=text,bg=background,fg=color,font=("Segoe UI",size,"bold" if bold else "normal"),anchor="w",**kw)
    shell=tk.Frame(root,bg=bg,padx=22,pady=18)
    shell.pack(fill="both",expand=True)
    header=tk.Frame(shell,bg=bg); header.pack(fill="x")
    emblem=tk.Canvas(header,width=43,height=43,bg=bg,highlightthickness=0)
    emblem.pack(side="left",padx=(0,12))
    emblem.create_rectangle(2,2,41,41,fill="#283e67",outline="",width=0)
    emblem.create_polygon(13,11,30,11,33,16,30,28,21,34,12,28,9,16,fill="#86adff",outline="")
    emblem.create_line(16,21,20,25,27,17,fill="#172b50",width=3,capstyle="round",joinstyle="round")
    headings=tk.Frame(header,bg=bg);headings.pack(side="left",fill="x",expand=True)
    label(headings,"Roblox Death Alert",size=21,bold=True).pack(anchor="w")
    label(headings,"Hotbar monitor  •  Discord notifications",color=muted,size=10).pack(anchor="w")
    label(header,"v"+VERSION,color=muted,size=10).pack(side="right",anchor="n",pady=4)
    panel=tk.Frame(shell,bg=card,padx=17,pady=15,highlightbackground=border,highlightthickness=1)
    panel.pack(fill="x",pady=(18,12))
    label(panel,"Discord webhook",size=12,bold=True,background=card).pack(anchor="w")
    label(panel,"Alerts mention @everyone in the webhook channel.",size=10,color=muted,background=card).pack(anchor="w",pady=(3,9))
    web=tk.StringVar(value=cfg.get("webhook",""))
    entryrow=tk.Frame(panel,bg=card);entryrow.pack(fill="x")
    webentry=ttk.Entry(entryrow,textvariable=web,show="•",style="Field.TEntry")
    webentry.pack(side="left",fill="x",expand=True)
    def toggle_show():
        show = bool(webentry.cget("show"))
        webentry.configure(show="" if show else "•")
        show_btn.configure(text="Hide" if show else "Show")
    show_btn=ttk.Button(entryrow,text="Show",command=toggle_show,style="Secondary.TButton",width=6)
    show_btn.pack(side="left",padx=(8,0))
    delayrow=tk.Frame(panel,bg=card);delayrow.pack(fill="x",pady=(14,0))
    labels=tk.Frame(delayrow,bg=card);labels.pack(side="left",fill="x",expand=True)
    label(labels,"Alert delay",bold=True,background=card).pack(anchor="w")
    label(labels,"Seconds without a selected item",color=muted,size=9,background=card).pack(anchor="w")
    delay=tk.StringVar(value=str(cfg.get("delay",3)))
    ttk.Spinbox(delayrow,from_=1,to=60,textvariable=delay,width=5,style="Field.TSpinbox").pack(side="right")
    monitorcard=tk.Frame(shell,bg=card,padx=17,pady=13,highlightbackground=border,highlightthickness=1)
    monitorcard.pack(fill="x")
    line=tk.Frame(monitorcard,bg=card);line.pack(fill="x")
    label(line,"Monitoring status",bold=True,background=card,size=12).pack(side="left")
    state=tk.StringVar(value="IDLE")
    pill=label(line,textvariable=state,color="#a4b2c7",background=card,bold=True,size=9)
    pill.pack(side="right")
    status=tk.StringVar(value="Start monitoring, then select an item in Roblox.")
    label(monitorcard,textvariable=status,color=muted,background=card,wraplength=460,justify="left").pack(anchor="w",pady=(6,0))
    test_status=tk.StringVar(value="")
    stop = threading.Event()
    messages = queue.Queue()
    update_messages = queue.Queue()
    worker = None
    def inputs():
        url = web.get().strip()
        validate(url)
        seconds = float(delay.get())
        if not 1 <= seconds <= 60:
            raise ValueError("Choose a delay between 1 and 60 seconds")
        (DATA/"settings.json").write_text(json.dumps({"webhook":url,"delay":seconds}))
        return url, seconds
    def test():
        try: url,_ = inputs()
        except (ValueError,OSError) as exc: test_status.set(str(exc)); return
        test_btn.configure(state="disabled")
        test_status.set("Sending @everyone test…")
        def run():
            try: send(url,"Test notification from Roblox Death Alert."); update_messages.put(("test","Test notification sent."))
            except Exception: update_messages.put(("test","Test failed — check webhook and connection."))
        threading.Thread(target=run,daemon=True).start()
    def start():
        nonlocal worker
        if worker and worker.is_alive(): return
        try: url,seconds=inputs()
        except (ValueError,OSError) as exc: status.set(str(exc)); return
        stop.clear()
        start_btn.configure(state="disabled")
        stop_btn.configure(state="normal")
        state.set("WAITING")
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
                            send(url,"⚠️ No hotbar item selected — you may have died in Roblox!")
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
        stop_btn.configure(state="disabled")
    buttons=tk.Frame(shell,bg=bg);buttons.pack(fill="x",pady=(12,4))
    start_btn=ttk.Button(buttons,text="Start monitoring",command=start,style="Primary.TButton")
    start_btn.pack(side="left",expand=True,fill="x")
    stop_btn=ttk.Button(buttons,text="Stop",command=halt,style="Secondary.TButton",state="disabled")
    stop_btn.pack(side="left",padx=8)
    test_btn=ttk.Button(buttons,text="Test Discord",command=test,style="Secondary.TButton")
    test_btn.pack(side="left")
    label(shell,textvariable=test_status,color=muted,size=9).pack(anchor="w")
    footer=tk.Frame(shell,bg=bg);footer.pack(side="bottom",fill="x")
    update_text=tk.StringVar(value="Checking for updates…")
    label(footer,textvariable=update_text,color=muted,size=9).pack(side="left",fill="x",expand=True)
    update_url=None
    def open_update():
        if update_url:
            webbrowser.open(update_url)
    def launch_update_check():
        check_btn.configure(state="disabled")
        update_text.set("Checking for updates…")
        def run():
            try: update_messages.put(("update",check_update()))
            except Exception: update_messages.put(("update_error",None))
        threading.Thread(target=run,daemon=True).start()
    check_btn=ttk.Button(footer,text="Check",command=launch_update_check,style="Secondary.TButton")
    check_btn.pack(side="right")
    download_btn=ttk.Button(footer,text="Download update",command=open_update,style="Primary.TButton")
    def poll():
        nonlocal update_url
        while not messages.empty():
            msg=messages.get_nowait()
            if msg is None:
                start_btn.configure(state="normal");stop_btn.configure(state="disabled")
                state.set("IDLE");pill.configure(fg=muted);status.set("Stopped.")
            else:
                status.set(msg)
                if "Paused" in msg or "Waiting" in msg or "Detecting" in msg:
                    state.set("WAITING");pill.configure(fg="#f4c679")
                elif "sent" in msg.lower():
                    state.set("ALERT SENT");pill.configure(fg="#f4c679")
                elif "failed" in msg.lower():
                    state.set("RETRYING");pill.configure(fg="#ff9191")
                elif "No item" in msg:
                    state.set("CONFIRMING");pill.configure(fg="#f4c679")
                else:
                    state.set("ACTIVE");pill.configure(fg="#82deb0")
        while not update_messages.empty():
            kind,value=update_messages.get_nowait()
            if kind=="test":
                test_status.set(value);test_btn.configure(state="normal")
            else:
                check_btn.configure(state="normal")
                if kind=="update_error":
                    update_text.set("Update check unavailable")
                elif value:
                    version,update_url=value
                    update_text.set(f"Version {version} available")
                    if not download_btn.winfo_ismapped(): download_btn.pack(side="right",padx=(0,6))
                else:
                    update_url=None;download_btn.pack_forget();update_text.set("You're up to date")
        root.after(100,poll)
    if "--smoke-test" in sys.argv:
        root.update_idletasks()
        if shell.winfo_reqheight() > root.winfo_height():
            raise RuntimeError("Window contents exceed its height")
        root.after(200,root.destroy)
    else:
        root.after(100,launch_update_check)
    root.protocol("WM_DELETE_WINDOW",lambda:(stop.set(),root.destroy()))
    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
