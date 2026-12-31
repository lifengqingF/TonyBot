"""Structured six-view semantic observations; geometry-ground-truth pilot, not perception."""
from __future__ import annotations
import numpy as np
from .model import CAMERAS,CAMERA_SPEC,RADIUS
SCHEMA="openhand.scene.v1"
FEATURES_PER_VIEW=49
POSITION_SCALE_M=.15
SIZE_SCALE_M=.10

def project(p,name):
    _,right,up=CAMERA_SPEC[name]
    r,u=np.array(right),np.array(up)
    d=-np.cross(r,u)
    return np.array([np.dot(p,r),np.dot(p,u),np.dot(p,d)],dtype=np.float64)

def build_features(palm,object_center,object_axis,radius,half_height,finger_points,views=CAMERAS):
    palm=np.asarray(palm);points=np.asarray(finger_points)
    if points.shape!=(4,3,3):raise ValueError("expected four fingers x three 3D points")
    blocks=[]
    for name in views:
        obj=np.zeros(13)
        if object_center is not None:
            c=project(np.asarray(object_center)-palm,name);a=project(object_axis,name)
            e=half_height*np.abs(a[:2])+radius*np.sqrt(np.maximum(0,1-a[:2]**2))
            box=np.r_[c[:2]-e,c[:2]+e]
            obj=np.r_[1,c/POSITION_SCALE_M,a,box/POSITION_SCALE_M,np.array([radius,half_height])/SIZE_SCALE_M]
        f=[project(q-palm,name)/POSITION_SCALE_M for finger in points for q in finger]
        feat=np.clip(np.r_[obj,np.asarray(f).reshape(-1)],-1,1)
        if feat.shape!=(FEATURES_PER_VIEW,) or not np.isfinite(feat).all():raise ValueError("invalid scene semantics")
        blocks.append(feat)
    return np.concatenate(blocks).astype(np.float32)

def plant_features(plant,views=CAMERAS):
    d=plant.data;m=plant.model
    palm=d.xpos[plant.palm]
    obj=None if plant.object is None else d.xpos[plant.object]
    axis=None if obj is None else d.xmat[plant.object].reshape(3,3)[:,2]
    pts=np.asarray([[d.xpos[m.body(f"prox{i}").id],d.xpos[m.body(f"dist{i}").id],d.site_xpos[m.site(f"tip{i}").id]] for i in range(4)])
    return build_features(palm,obj,axis,plant.p.radius,RADIUS,pts,views)
