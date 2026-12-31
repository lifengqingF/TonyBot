"""Optional, on-demand live MJPEG view of actual MuJoCo training steps.

The default is OFF; training observations/actions never consume rendered
pixels. The monitor is a local loopback-only HTTP service. Rendering occurs
on the physics thread and is throttled by wall clock; when disabled the
renderer is closed and no image is generated. With no connected viewer,
rendering is suspended even when the switch remains enabled. No audio/upload.
"""
from __future__ import annotations
import io
import json
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse
import numpy as np

VIEWS={"oblique":(135,-32),"front":(90,-8),"back":(-90,-8),
       "left":(0,-8),"right":(180,-8),"top":(90,-89),"bottom":(90,89)}
HTML=r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OpenHand live training camera</title><style>
body{font:16px system-ui;background:#121a23;color:#e5eff4;max-width:1000px;margin:auto;padding:20px}h1{font-size:26px;margin:0 0 12px}p{color:#b0c4d0;line-height:1.5}section{background:#1d2a36;border:1px solid #395263;padding:14px;border-radius:12px;margin:14px 0}.controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap}button,select{font:inherit;background:#365365;color:white;border:none;border-radius:8px;padding:10px 14px}button{background:#19795d;cursor:pointer}button[aria-pressed=true]{background:#b45339}#view{width:100%;aspect-ratio:16/9;object-fit:contain;background:#0e151d;border-radius:8px;margin:10px 0}#status{font:15px monospace;white-space:pre-wrap}#offtext{color:#b6c9d1}a{color:#7edcbd}
</style></head><body><h1>OpenHand | Live piano-training camera</h1>
<p>Actual MuJoCo render from the current training process, not a prerecorded video. The learning policy uses semantic and force signals only. Camera rendering is optional and starts off.</p>
<section><div class="controls"><button id="toggle" aria-pressed="false">Turn camera on</button><label>Camera <select id="camera"><option value="oblique">Oblique</option><option>front</option><option>back</option><option>left</option><option>right</option><option>top</option><option>bottom</option></select></label><span id="mode">OFF</span></div><img id="view" alt="Live simulator camera" hidden><p id="offtext">Rendering is off. Training continues without camera overhead.</p><pre id="status">Connecting to training...</pre></section>
<script>
const $=id=>document.getElementById(id);let showing=false;
async function setConfig(values){const r=await fetch('/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(values)});if(!r.ok)throw Error(await r.text());display(await r.json())}
function display(s){let on=s.enabled; $('toggle').setAttribute('aria-pressed',String(on));$('toggle').textContent=on?'Turn camera off':'Turn camera on';$('mode').textContent=on?'ON':'OFF';$('camera').value=s.view;
 if(on&&!showing){$('view').src='/stream?'+Date.now();$('view').hidden=false;showing=true}else if(!on&&showing){$('view').removeAttribute('src');$('view').hidden=true;showing=false}
 $('offtext').hidden=on;$('status').textContent='Training: '+s.phase+' · sim '+s.sim_time.toFixed(2)+'s\nFrames rendered: '+s.frames+' · viewers: '+s.viewers+' · renderer: '+(s.renderer_active?'active':'inactive')+(s.error?'\nRender error: '+s.error:'');}
$('toggle').onclick=()=>setConfig({enabled:$('toggle').getAttribute('aria-pressed')!=='true'}).catch(e=>$('status').textContent=e.message);
$('view').onerror=()=>{showing=false};
$('camera').onchange=()=>setConfig({view:$('camera').value}).catch(e=>$('status').textContent=e.message);
async function poll(){try{let r=await fetch('/status',{cache:'no-store'});if(r.ok)display(await r.json())}catch(e){$('status').textContent='Training monitor unavailable.'}}
setInterval(poll,1000);poll();
</script></body></html>"""

class CameraMonitor:
    def __init__(self,port=8765,width=640,height=360,fps=10):
        if not 1<=fps<=30 or not 160<=width<=1920 or not 120<=height<=1080:
            raise ValueError("camera dimensions/fps out of range")
        self.width=width;self.height=height;self.period=1/fps
        self.enabled=threading.Event();self.stopping=threading.Event()
        self.cv=threading.Condition();self.frame=None;self.seq=0;self.frames=0
        self.viewers=0;self.frame_sim_time=None;self.viewer_epoch=0
        self.phase="waiting";self.sim_time=0.;self.view="oblique";self.error=None
        self.renderer=None;self.model=None;self.renderer_active=False
        self.last_render=0.;self.last_status=0.;self.render_seconds=0.
        monitor=self
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*args):pass
            def send_data(self,content,status=200,mime="application/json"):
                self.send_response(status);self.send_header("Content-Type",mime)
                self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(content)))
                self.end_headers();self.wfile.write(content)
            def do_GET(self):
                path=urlparse(self.path).path
                if path=="/":return self.send_data(HTML.encode(),mime="text/html; charset=utf-8")
                if path=="/status":return self.send_data(json.dumps(monitor.status()).encode())
                if path=="/stream":
                    self.send_response(200);self.send_header("Content-Type","multipart/x-mixed-replace; boundary=frame")
                    self.send_header("Cache-Control","no-store");self.send_header("Connection","close")
                    self.end_headers();self.close_connection=True;self.connection.settimeout(2.)
                    with monitor.cv:
                        if not monitor.enabled.is_set():return
                        monitor.viewers+=1
                        # A reconnect after zero viewers must wait for fresh physics.
                        seq=monitor.seq
                        monitor.cv.notify_all()
                    try:
                        while monitor.enabled.is_set() and not monitor.stopping.is_set():
                            with monitor.cv:
                                monitor.cv.wait_for(lambda:(monitor.seq!=seq and monitor.frame is not None) or not monitor.enabled.is_set() or monitor.stopping.is_set(),timeout=1.)
                                if not monitor.enabled.is_set() or monitor.stopping.is_set():break
                                frame=monitor.frame
                                if monitor.seq==seq or frame is None:continue
                                seq=monitor.seq;frame_time=monitor.frame_sim_time
                            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "+str(len(frame)).encode()+b"\r\nX-Sim-Time: "+str(frame_time).encode()+b"\r\n\r\n"+frame+b"\r\n")
                            self.wfile.flush()
                    except (ConnectionError,OSError):pass
                    finally:
                        with monitor.cv:
                            monitor.viewers-=1
                            if not monitor.viewers:
                                monitor.frame=None;monitor.frame_sim_time=None
                                monitor.seq+=1;monitor.viewer_epoch+=1
                            monitor.cv.notify_all()
                    return
                return self.send_data(b'{"error":"not found"}',404)
            def do_POST(self):
                if urlparse(self.path).path!="/config":return self.send_data(b'{"error":"not found"}',404)
                try:
                    length=int(self.headers.get("Content-Length","0"))
                    if not 0<length<=1024:raise ValueError("invalid configuration length")
                    data=json.loads(self.rfile.read(length))
                    if not isinstance(data,dict) or not set(data)<= {"enabled","view"}:raise ValueError("invalid configuration")
                    if "enabled" in data and type(data["enabled"]) is not bool:raise ValueError("invalid enabled")
                    if "view" in data and data["view"] not in VIEWS:raise ValueError("invalid camera view")
                    monitor.configure(**data)
                    return self.send_data(json.dumps(monitor.status()).encode())
                except (ValueError,TypeError,KeyError):return self.send_data(b'{"error":"invalid configuration"}',400)
        self.server=ThreadingHTTPServer(("127.0.0.1",int(port)),Handler);self.server.daemon_threads=True
        self.url=f"http://127.0.0.1:{self.server.server_port}/"
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True,name="camera-http")
        self.thread.start()
    def status(self):
        with self.cv:
            return {"enabled":self.enabled.is_set(),"renderer_active":self.renderer_active,
                "view":self.view,"phase":self.phase,"sim_time":self.sim_time,
                "frames":self.frames,"render_seconds":self.render_seconds,"error":self.error,
                "viewers":self.viewers,"frame_sim_time":self.frame_sim_time}
    def configure(self,enabled=None,view=None):
        with self.cv:
            if view is not None:self.view=view
            if enabled is not None:
                if enabled:self.error=None;self.enabled.set()
                else:self.enabled.clear();self.frame=None;self.frame_sim_time=None;self.seq+=1;self.viewer_epoch+=1
            self.cv.notify_all()
    def _close_renderer(self):
        # Must run in the same thread that opened the GL context.
        if self.renderer is not None:
            self.renderer.close();self.renderer=None;self.model=None
        with self.cv:self.renderer_active=False
    def observe(self,model,data,phase):
        now=time.perf_counter()
        if now-self.last_status>.20:
            with self.cv:self.phase=str(phase);self.sim_time=float(data.time)
            self.last_status=now
        with self.cv:
            demand=self.enabled.is_set() and self.viewers>0
            viewer_epoch=self.viewer_epoch
        if not demand:
            if self.renderer is not None:self._close_renderer()
            return
        if now-self.last_render<self.period:return
        self.last_render=now
        try:
            import mujoco
            from PIL import Image
            if self.renderer is None or self.model is not model:
                self._close_renderer()
                self.renderer=mujoco.Renderer(model,height=self.height,width=self.width);self.model=model
                with self.cv:self.renderer_active=True
            with self.cv:view=self.view
            angle,elev=VIEWS[view]
            cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE
            # Track actual palm in x only; keys and moving hand share the frame.
            body=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,"moving_palm")
            x=float(data.xpos[body][0]) if body>=0 else 0.
            cam.lookat[:]=[x,.035,.065];cam.distance=.39;cam.azimuth=angle;cam.elevation=elev
            self.renderer.update_scene(data,camera=cam)
            pixels=self.renderer.render()
            out=io.BytesIO();Image.fromarray(pixels).save(out,format="JPEG",quality=78)
            with self.cv:
                # OFF may have been requested while rendering.
                if self.enabled.is_set() and self.viewers>0 and self.viewer_epoch==viewer_epoch:
                    self.frame=out.getvalue();self.frames+=1;self.seq+=1;self.render_seconds+=time.perf_counter()-now
                    self.frame_sim_time=float(data.time)
                    self.cv.notify_all()
        except Exception as error:
            self._close_renderer()
            with self.cv:
                self.error=f"{type(error).__name__}: {error}";self.enabled.clear();self.frame=None;self.cv.notify_all()
    def wait_until_enabled(self,seconds):
        return self.enabled.wait(timeout=seconds)
    def close(self):
        self.stopping.set();self.enabled.clear()
        with self.cv:self.cv.notify_all()
        self._close_renderer();self.server.shutdown();self.server.server_close()
