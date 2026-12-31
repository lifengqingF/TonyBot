import torch
import numpy as np
from openhand_rl.env import OpenHandEnv
from openhand_rl.features import SharedCameraEncoder

def test_shared_encoder_backward():
    e=OpenHandEnv(mode="vision_force")
    try:
        ex=SharedCameraEncoder(e.observation_space)
        batch={k:torch.as_tensor(np.stack([s.sample(),s.sample()]),dtype=torch.float32) for k,s in e.observation_space.spaces.items()}
        batch["images"]/=255
        out=ex(batch);assert out.shape==(2,128)
        out.square().mean().backward()
        assert ex.camera[0].weight.grad is not None
    finally:e.close()
