import tkinter as tk
from tkinter import messagebox
import os,json,time,threading,urllib.request,urllib.parse
from pathlib import Path
import pyautogui as pg
import pygetwindow as gw
from PIL import Image,ImageChops,ImageStat
root=tk.Tk()
root.title("Roblox Death Alert 0.1.00")
root.geometry("560x460")
p=Path(os.getenv("APPDATA",str(Path.home())))/"RobloxDeathAlert"
p.mkdir(parents=True,exist_ok=True)
try: cfg=json.loads((p/"settings.json").read_text())
except Exception: cfg={}
web=tk.StringVar(value=cfg.get("webhook",""))
uid=tk.StringVar(value=cfg.get("user",""))
status=tk.StringVar(value="Idle")
stop=threading.Event()
worker=None
def capture():
    w=gw.getActiveWindow()
    if not w or "roblox" not in w.title.lower(): raise ValueError("Keep Roblox visible and focused")
    return pg.screenshot(region=(w.left,w.top,w.width,w.height)).resize((320,180)).convert("RGB")
def send(url,user,msg):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.hostname not in ("discord.com","discordapp.com") or not u.path.startswith("/api/webhooks/"): raise ValueError("Invalid Discord webhook")
    if not user.isdigit(): raise ValueError("Enter your numeric Discord user ID")
    data=json.dumps({"content":f"<@{user}> {msg}","allowed_mentions":{"parse":[],"users":[user]}}).encode()
    req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json","User-Agent":"RobloxDeathAlert/0.1"},method="POST")
    with urllib.request.urlopen(req,timeout=10) as r: pass
def save():
    (p/"settings.json").write_text(json.dumps({"webhook":web.get(),"user":uid.get()}))
def test():
    try: save();send(web.get(),uid.get(),"Test notification");status.set("Test sent")
    except Exception as e: status.set(type(e).__name__+": test failed")
def calibrate():
    status.set("Switch to Roblox now; capturing in 5 seconds")
    def take():
        try: capture().save(p/"death.png");status.set("Death reference saved")
        except Exception as e: status.set(str(e))
    root.after(5000,take)
def start():
    global worker
    if worker and worker.is_alive(): return
    if not (p/"death.png").exists(): status.set("Capture a death reference first");return
    save();url,user=web.get(),uid.get();stop.clear()
    def run():
        ref=Image.open(p/"death.png").convert("RGB")
        hits=misses=0;latched=False
        while not stop.is_set():
            try:
                frame=capture()
                diff=sum(ImageStat.Stat(ImageChops.difference(frame,ref)).mean)/3
                if diff<18:
                    hits+=1;misses=0
                    if hits>=2 and not latched:
                        send(url,user,"Possible death in Roblox / Super Power Training Simulator!")
                        latched=True
                        root.after(0,status.set,"Death alert sent")
                else:
                    hits=0;misses+=1
                    if misses>=5: latched=False
                if not latched: root.after(0,status.set,f"Monitoring | difference {diff:.1f}")
            except Exception as e:
                hits=0;root.after(0,status.set,"Waiting for Roblox or webhook error")
            stop.wait(.25)
    worker=threading.Thread(target=run,daemon=True);worker.start()
root.configure(bg="#171923")
def label(t): tk.Label(root,text=t,bg="#171923",fg="white").pack(pady=5)
label("ROBLOX DEATH ALERT  |  0.1.00")
label("Discord webhook URL")
tk.Entry(root,textvariable=web,show="*",width=60).pack()
label("Discord user ID")
tk.Entry(root,textvariable=uid,width=60).pack()
for t,f in [("Send test notification",test),("Capture death reference (5s delay)",calibrate),("Start monitoring",start),("Stop monitoring",lambda:(stop.set(),status.set("Stopped")))]:
    tk.Button(root,text=t,command=f,bg="#30384a",fg="white",width=40).pack(pady=5)
tk.Label(root,textvariable=status,bg="#171923",fg="#9ee6b0",wraplength=500).pack(pady=12)
label("Experimental visual matching; keep Roblox focused and visible.")
root.protocol("WM_DELETE_WINDOW",lambda:(stop.set(),root.destroy()))
root.mainloop()
