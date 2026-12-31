"""Multimodal feature extractor for SB3's continuous-action SAC."""
from __future__ import annotations
import torch
from torch import nn
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor

class SharedCameraEncoder(BaseFeaturesExtractor):
    """One shared RGB backbone; camera order and frame history retained at fusion."""
    def __init__(self,observation_space,features_dim=128):
        super().__init__(observation_space,features_dim)
        keys=observation_space.spaces
        self.has_images="images" in keys
        self.vector_keys=[k for k in keys if k!="images"]
        vdim=sum(int(keys[k].shape[0]) for k in self.vector_keys)
        self.vector_net=nn.Sequential(nn.Linear(vdim,64),nn.LayerNorm(64),nn.ReLU(),nn.Linear(64,64),nn.ReLU())
        total=64
        if self.has_images:
            count=keys["images"].shape[0]
            if count%3:raise ValueError("RGB observations must have groups of 3 channels")
            self.count=count//3
            self.camera=nn.Sequential(nn.Conv2d(3,16,5,stride=2,padding=2),nn.ReLU(),
                nn.Conv2d(16,32,3,stride=2,padding=1),nn.ReLU(),
                nn.Conv2d(32,32,3,stride=2,padding=1),nn.ReLU(),
                nn.AdaptiveAvgPool2d((2,2)),nn.Flatten(),nn.Linear(128,32),nn.ReLU())
            total+=self.count*32
        self.fusion=nn.Sequential(nn.Linear(total,128),nn.LayerNorm(128),nn.ReLU(),nn.Linear(128,features_dim),nn.ReLU())
    def forward(self,obs):
        v=self.vector_net(torch.cat([obs[k].flatten(start_dim=1) for k in self.vector_keys],dim=1))
        if self.has_images:
            # SB3 normalize_images=True converts uint8 to float in [0,1] before this function.
            im=obs["images"]
            b,c,h,w=im.shape
            e=self.camera(im.reshape(b*self.count,3,h,w)).reshape(b,-1)
            v=torch.cat([v,e],dim=1)
        return self.fusion(v)
