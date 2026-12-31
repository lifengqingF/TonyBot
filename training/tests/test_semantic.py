import json
import subprocess
from pathlib import Path
import numpy as np
import torch
from openhand_rl.semantic import build_features,FEATURES_PER_VIEW
from openhand_rl.env import OpenHandEnv
from openhand_rl.features import SharedCameraEncoder

def test_python_browser_semantic_parity():
    root=Path(__file__).resolve().parents[2]
    x=json.loads(subprocess.check_output(["node","test-semantic.mjs","--fixture"],cwd=root,text=True))
    fixture=x["fixture"];obj=fixture["object"]
    p=build_features(fixture["palm"],obj["center"],obj["axis"],obj["radius_m"],obj["half_height_m"],[f["points"] for f in fixture["fingers"]])
    j=np.concatenate([v["features"] for v in x["scene"]["views"]])
    assert p.shape==(6*FEATURES_PER_VIEW,)
    np.testing.assert_allclose(p,j,atol=1e-6,rtol=1e-7)

def test_semantic_learner_no_renderer_or_oracle_labels():
    e=OpenHandEnv(mode="semantic_force",randomize=False)
    try:
        o,_=e.reset(seed=1)
        assert e.renderer is None and e.plant.model.ncam==0
        assert set(o)=={"semantics","proprio","force_history"}
        assert o["semantics"].shape==(588,) and o["semantics"].nbytes==2352
        assert np.array_equal(o["semantics"][:294],o["semantics"][294:])
        for _ in range(10):o,*_=e.step(np.ones(1,dtype=np.float32))
        assert e.observation_space.contains(o)
        net=SharedCameraEncoder(e.observation_space)
        assert not net.has_images and not hasattr(net,"camera")
        output=net({k:torch.tensor(v[None],dtype=torch.float32) for k,v in o.items()})
        assert output.shape==(1,128)
        output.square().mean().backward()
        assert net.vector_net[0].weight.grad is not None
    finally:e.close()
