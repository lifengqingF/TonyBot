from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
from importlib.metadata import version

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()

def json_write(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def provenance():
    root=Path(__file__).resolve().parents[2]
    def run(*cmd):
        try:return subprocess.check_output(cmd,cwd=root,text=True,stderr=subprocess.DEVNULL).strip()
        except (OSError,subprocess.CalledProcessError):return None
    versions={}
    for pkg in ("mujoco","gymnasium","stable-baselines3","torch","numpy","tensorboard"):
        try:versions[pkg]=version(pkg)
        except Exception:versions[pkg]=None
    return {"git_commit":run("git","rev-parse","HEAD"),"git_dirty":bool(run("git","status","--porcelain")),
            "model_sha256":sha256(Path(__file__).with_name("model_t.xml")),"python":platform.python_version(),
            "libraries":versions,"platform":platform.platform(),"mujoco_gl":os.environ.get("MUJOCO_GL","default")}
