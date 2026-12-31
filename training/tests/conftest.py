import os
import sys
# Native headless rendering. On macOS use GLFW; on Linux prefer EGL.
if sys.platform.startswith("linux"):
    os.environ.setdefault("MUJOCO_GL","egl")
