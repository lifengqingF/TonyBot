"""Fixed-frame witness camera. It can confirm identities but never authorize notes."""
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from .reduced18_full import camera
from .reduced18_sight import Tracker,detect,NAMES

ANGLE = 63
# Removable survey plate registered to the keyboard frame, metres.
BOARD = [(x,y,.04) for y in (-.018,.062) for x in (-.06,.025,.11)]


def plate():
    root = ET.Element("mujoco")
    world = ET.SubElement(root,"worldbody")
    for point in BOARD:
        ET.SubElement(world,"geom",type="sphere",size=".004",rgba="1 1 1 1",
                      pos=" ".join(map(str,point)))
    return mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))


def centers(rgb):
    # Connected components of isolated white dots in the survey exposure.
    pixels = set(zip(*np.where(rgb.min(axis=2)>85)))
    points = []
    while pixels:
        cluster = [pixels.pop()]
        for y,x in cluster:
            for q in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if q in pixels:
                    pixels.remove(q)
                    cluster.append(q)
        if len(cluster)>=12:
            y,x = np.mean(cluster,axis=0)
            points.append((float(x-159.5),float(y-79.5)))
    if len(points)!=6:
        raise ValueError("survey needs all six reference points")
    points.sort(key=lambda p:p[1],reverse=True)
    return np.array(sorted(points[:3])+sorted(points[3:]))


from functools import lru_cache


@lru_cache(maxsize=1)
def survey(offset_mm=0.,tilt=0.):
    m = plate()
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    cam = camera(m)
    cam.lookat[0] += offset_mm*.001
    xy = np.array(BOARD)[:,:2]*1000
    report = {}
    with mj.Renderer(m,height=160,width=320) as renderer:
        for angle in (48,ANGLE):
            cam.elevation = -angle-tilt
            renderer.update_scene(d,camera=cam)
            uv = centers(renderer.render())
            A,b = [],[]
            for (x,y),(u,v) in zip(xy,uv):
                A.extend([[x,y,1,0,0,0,-x*u,-y*u],[0,0,0,x,y,1,-x*v,-y*v]])
                b.extend([u,v])
            h,_,rank,_ = np.linalg.lstsq(A,b,rcond=None)
            H = np.r_[h,1.].reshape(3,3)
            p = np.column_stack((xy,np.ones(len(xy))))@H.T
            residual = float(np.linalg.norm(p[:,:2]/p[:,2:]-uv,axis=1).max())
            # Independent surveyed installation check for this fixed view.
            expected = np.array([[-106,45],[0,45],[106,45],[-89,-24],[0,-24],[89,-24]]
                                if angle==48 else
                                [[-102,48],[0,48],[102,48],[-91,-33],[0,-33],[91,-33]])
            if rank!=8 or residual>.5 or abs(uv-expected).max()>1:
                raise ValueError("inconsistent keyboard reference")
            report[str(angle)] = dict(centers_px=uv.tolist(),plane_mm_to_px=H.tolist(),
                                      max_fit_px=residual)
    return report


def witness(renderer,d,cam,opt,stamp,primary,tilt=0.):
    # Lazy evaluation of the second synchronized exposure before physics advances.
    if len(primary)!=4 or {s.name for s in primary}!=set(NAMES[:-1]):
        return None
    original = cam.elevation
    try:
        cam.elevation = -ANGLE-tilt
        renderer.update_scene(d,camera=cam,scene_option=opt)
        return detect(renderer.render(),stamp)
    finally:
        cam.elevation = original


def receive(ctrl,ms,primary,secondary):
    if secondary is None:
        ctrl.observe(ms,primary)
        return False
    # Admit only a complete alternate image with the exact same capture.
    # Never splice coordinates, reuse a previous position, or update strike readiness.
    if (len(primary)!=4 or {s.name for s in primary}!=set(NAMES[:-1])
            or not secondary or ms-secondary[0].capture>45
            or any(s.capture!=secondary[0].capture for s in primary)):
        ctrl.observe(ms,primary)
        return False
    for i,s in enumerate(primary):
        if not np.isfinite([s.u,s.v]).all() or any(
                (s.u-p.u)**2+(s.v-p.v)**2<81 for p in primary[:i]):
            ctrl.observe(ms,primary)
            return False
    check = Tracker()
    check.accept(ms,secondary)
    if check.fault:
        ctrl.observe(ms,primary)
        return False
    ctrl.visual.accept(ms,secondary)
    return not ctrl.visual.fault


if __name__=="__main__":
    import json
    print(json.dumps(survey()))
