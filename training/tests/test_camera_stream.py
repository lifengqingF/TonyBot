import json,urllib.request
from openhand_rl.camera_stream import CameraMonitor
def test_loopback_http_camera_default_off_and_toggle():
    m=CameraMonitor(port=0)
    try:
        def status():return json.load(urllib.request.urlopen(m.url+"status"))
        assert status()["enabled"] is False and status()["frames"]==0
        page=urllib.request.urlopen(m.url).read().decode()
        assert "Turn camera on" in page and "/stream" in page
        def config(data):
            req=urllib.request.Request(m.url+"config",data=json.dumps(data).encode(),
                headers={"Content-Type":"application/json"},method="POST")
            return json.load(urllib.request.urlopen(req))
        assert config({"enabled":True,"view":"top"})["enabled"]
        assert status()["view"]=="top"
        assert not config({"enabled":False})["enabled"]
        assert status()["frames"]==0
    finally:m.close()
