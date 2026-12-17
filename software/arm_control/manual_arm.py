#!/usr/bin/env python3
"""SmartParcel - manual arm control.

Camera view + six joint sliders in the browser, on the Pi, no extra packages.
    python3 manual_arm.py
Then open  http://<pi-ip>:8001
"""

import glob
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import cv2
import serial

HTTP_PORT = int(os.environ.get("UI_PORT", "8001"))
BAUD = 9600
HERE = os.path.dirname(os.path.abspath(__file__))
POSE_FILE = os.path.join(HERE, "poses.json")
HOME = [90, 90, 90, 90, 90, 25]
NAMES = ["Base", "Shoulder", "Elbow", "Wrist", "Wrist roll", "Gripper"]

lock = threading.Lock()
angles = list(HOME)
ser = None
cam = None
cam_lock = threading.Lock()


def find_port():
    for pat in ("/dev/ttyACM*", "/dev/ttyUSB*"):
        found = sorted(glob.glob(pat))
        if found:
            return found[0]
    return None


def connect():
    global ser
    port = os.environ.get("ARM_PORT") or find_port()
    if not port:
        print("[arm] no serial device found")
        return None
    try:
        ser = serial.Serial(port, BAUD, timeout=1)
        time.sleep(2.0)
        ser.reset_input_buffer()
        print("[arm] connected on", port)
        return port
    except Exception as exc:
        print("[arm] connect failed:", exc)
        ser = None
        return None


def send(text):
    with lock:
        if ser is None:
            return False
        try:
            ser.write((text + "\n").encode())
            return True
        except Exception as exc:
            print("[arm] write failed:", exc)
            return False


def clamp(v):
    return max(0, min(180, int(v)))


def apply_all(values):
    global angles
    angles = [clamp(v) for v in values]
    return send(",".join(str(v) for v in angles))


def apply_one(joint, value):
    idx = joint - 1
    if not 0 <= idx < 6:
        return False
    angles[idx] = clamp(value)
    return send("%d %d" % (joint, angles[idx]))


def load_poses():
    try:
        with open(POSE_FILE) as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_pose(name):
    data = load_poses()
    data[name] = list(angles)
    with open(POSE_FILE, "w") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
    return data


def open_camera():
    global cam
    if cam is not None and cam.isOpened():
        return cam
    c = cv2.VideoCapture(0, cv2.CAP_V4L2)
    c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    c.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    c.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cam = c
    return cam


def frames():
    while True:
        with cam_lock:
            c = open_camera()
            ok, frame = c.read() if c is not None else (False, None)
        if not ok or frame is None:
            time.sleep(0.2)
            continue
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if not ok:
            continue
        yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
               + str(len(buf)).encode() + b"\r\n\r\n" + buf.tobytes() + b"\r\n")
        time.sleep(0.03)


PAGE = """<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SmartParcel arm</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.4 system-ui,sans-serif;background:#0f1115;color:#e8ecf3}
.wrap{display:flex;gap:16px;padding:16px;flex-wrap:wrap}
.left{flex:1 1 520px;min-width:320px}
.right{flex:1 1 320px;min-width:300px}
img{width:100%;border-radius:12px;background:#000;display:block}
h1{font-size:18px;margin:0 0 12px;font-weight:600}
.card{background:#171b22;border:1px solid #242b36;border-radius:12px;padding:14px;margin-bottom:12px}
.row{margin-bottom:12px}
.row label{display:flex;justify-content:space-between;font-size:13px;color:#9fb0c6;margin-bottom:4px}
.row b{color:#e8ecf3;font-variant-numeric:tabular-nums}
input[type=range]{width:100%;accent-color:#4f8cff}
button{background:#242b36;color:#e8ecf3;border:1px solid #313a48;border-radius:9px;padding:9px 12px;font-size:14px;cursor:pointer;margin:0 6px 6px 0}
button:hover{background:#2d3644}
button.p{background:#1d4ed8;border-color:#1d4ed8}
input[type=text]{background:#0f1115;border:1px solid #313a48;color:#e8ecf3;border-radius:9px;padding:9px;width:100%;margin-bottom:6px}
.small{font-size:12px;color:#7d8ea6}
</style></head><body>
<div class="wrap">
<div class="left">
  <h1>SmartParcel arm control</h1>
  <img src="/stream" alt="camera">
  <p class="small">Live camera. Move a slider and the arm follows.</p>
</div>
<div class="right">
  <div class="card">
    <div id="sliders"></div>
    <button class="p" onclick="home()">Home</button>
    <button onclick="preset(6,20)">Open gripper</button>
    <button onclick="preset(6,75)">Close gripper</button>
  </div>
  <div class="card">
    <div id="poses"></div>
    <input type="text" id="name" placeholder="pose name, e.g. CAIRO">
    <button class="p" onclick="savePose()">Save pose</button>
  </div>
</div>
</div>
<script>
const NAMES = __NAMES__;
const START = __START__;
function build(){
  const box = document.getElementById('sliders');
  box.innerHTML = NAMES.map((n,i)=>(
    '<div class="row"><label>'+n+' <b id="v'+(i+1)+'">'+START[i]+'</b></label>'+
    '<input type="range" min="0" max="180" value="'+START[i]+'" id="s'+(i+1)+
    '" oninput="move('+(i+1)+',this.value)"></div>')).join('');
}
function move(j,v){
  document.getElementById('v'+j).textContent = v;
  fetch('/cmd?j='+j+'&a='+v);
}
function preset(j,v){
  const s=document.getElementById('s'+j); s.value=v; move(j,v);
}
function home(){ fetch('/home').then(refresh); }
function savePose(){
  const n = document.getElementById('name').value.trim();
  if(!n) return;
  fetch('/save?name='+encodeURIComponent(n)).then(refresh);
}
function refresh(){
  fetch('/state').then(r=>r.json()).then(st=>{
    st.angles.forEach((a,i)=>{
      document.getElementById('s'+(i+1)).value=a;
      document.getElementById('v'+(i+1)).textContent=a;
    });
    const box=document.getElementById('poses');
    box.innerHTML = Object.keys(st.poses).length
      ? Object.keys(st.poses).map(n=>'<button onclick="goPose(\\''+n+'\\')">'+n+'</button>').join('')
      : '<span class="small">No saved poses yet.</span>';
  });
}
function goPose(n){ fetch('/go?name='+encodeURIComponent(n)).then(refresh); }
build(); refresh(); setInterval(refresh, 4000);
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _html(self, body):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        qs = parse_qs(url.query)
        path = url.path

        if path == "/":
            page = (PAGE
                    .replace("__NAMES__", json.dumps(NAMES))
                    .replace("__START__", json.dumps(angles)))
            return self._html(page)

        if path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type",
                             "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                for part in frames():
                    self.wfile.write(part)
            except Exception:
                pass
            return

        if path == "/cmd":
            j = int(qs.get("j", ["0"])[0] or 0)
            a = int(qs.get("a", ["0"])[0] or 0)
            return self._json({"ok": apply_one(j, a), "angles": angles})

        if path == "/home":
            return self._json({"ok": apply_all(HOME), "angles": angles})

        if path == "/save":
            name = (qs.get("name", [""])[0] or "").strip()
            if not name:
                return self._json({"ok": False, "error": "no name"})
            save_pose(name)
            return self._json({"ok": True, "poses": load_poses()})

        if path == "/go":
            name = (qs.get("name", [""])[0] or "").strip()
            pose = load_poses().get(name)
            if not pose:
                return self._json({"ok": False, "error": "unknown pose"})
            return self._json({"ok": apply_all(pose), "angles": angles})

        if path == "/state":
            return self._json({"angles": angles, "poses": load_poses()})

        self.send_response(404)
        self.end_headers()


def main():
    connect()
    print("[web] http://0.0.0.0:%d" % HTTP_PORT)
    ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
