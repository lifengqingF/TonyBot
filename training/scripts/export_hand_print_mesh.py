"""Export neutral printable geometric references from the actual MuJoCo hand.

Units millimetres. Static assembly adds explicit joint connector spheres for
one-piece printing (joints are intentionally fused); separate primitive solids
are original simulator shapes, not engineered actuator-ready mechanical parts.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
import mujoco
import numpy as np
import trimesh
from openhand_rl.piano_p4 import MovingPiano
from openhand_rl.common import provenance

def primitive(model,data,g,origin):
    size=model.geom_size[g]*1000.
    typ=int(model.geom_type[g])
    if typ==mujoco.mjtGeom.mjGEOM_BOX:
        m=trimesh.creation.box(extents=2*size)
    elif typ==mujoco.mjtGeom.mjGEOM_CAPSULE:
        m=trimesh.creation.capsule(height=2*size[1],radius=size[0],count=[32,32])
    elif typ==mujoco.mjtGeom.mjGEOM_SPHERE:
        m=trimesh.creation.icosphere(subdivisions=3,radius=size[0])
    elif typ==mujoco.mjtGeom.mjGEOM_ELLIPSOID:
        m=trimesh.creation.icosphere(subdivisions=3,radius=1.);m.apply_scale(size)
    else:raise ValueError(f'Unsupported geometry {typ}')
    t=np.eye(4);t[:3,:3]=data.geom_xmat[g].reshape(3,3)
    t[:3,3]=(data.geom_xpos[g]-origin)*1000.;m.apply_transform(t)
    return m

def info(m):
    return dict(watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),
        components=len(m.split(only_watertight=False)),volume_mm3=float(m.volume),
        extents_mm=m.extents.tolist(),triangles=len(m.faces))

def save(m,path,one_piece=True,bed=True):
    m=m.copy()
    if bed:m.apply_translation([-m.bounds[0,0],-m.bounds[0,1],-m.bounds[0,2]])
    check=info(m)
    assert check['watertight'] and check['winding_consistent'] and check['volume_mm3']>0
    if one_piece:assert check['components']==1,check
    m.export(path)
    reloaded=trimesh.load_mesh(path,process=True)
    assert reloaded.is_watertight and reloaded.is_winding_consistent
    assert len(reloaded.split(only_watertight=False))==check['components']
    return check

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=True);parts=out/'components';parts.mkdir(exist_ok=True)
    p=MovingPiano(opposed_thumb=True)
    p.data.qpos[p.pq]=0.
    for d in p.digits:p.data.qpos[p.fq[d]]=0.
    # Spread the opposed thumb outward for a flat, readable static print.
    p.data.qpos[p.fq[0][0]]=.42
    mujoco.mj_forward(p.model,p.data)
    origin=p.data.xpos[p.palm_body].copy()
    ids=[int(p.model.geom('palm_shell').id),*sorted(p.owner)]
    meshes={p.model.geom(g).name:primitive(p.model,p.data,g,origin) for g in ids}
    manifest={'scope':'Simulation-derived static geometric mock-up only; no moving joints, actuator mounts, clearances, or load validation.',
        'units':'mm','source':provenance(),'pose':'neutral ordinary digits, thumb opposition +0.42 rad; palm base; not a recorded working pose','parts':{},'assemblies':{}}
    for name,m in meshes.items():manifest['parts'][name]=save(m,parts/(name+'.stl'))
    # Export exact assembled surfaces in their shared coordinate frame (may contain gaps).
    raw=trimesh.util.concatenate(list(meshes.values()))
    manifest['assemblies']['raw_geometry_reference']=save(raw,out/'OpenHand_Exact_Geometry_Reference.stl',one_piece=False,bed=False)
    # Static assembly requires the gaps in the purely simulated articulations
    # to be connected. Added material is limited to joint-centred spheres.
    connector_meshes=[];connectors=[]
    for d in p.digits:
        for j,b in enumerate(p.links[d]):
            radius=([6.5,5.5,5.] if d==0 else [6.5,5.5,4.5])[j]
            center=(p.data.xpos[b]-origin)*1000
            m=trimesh.creation.icosphere(subdivisions=3,radius=radius);m.apply_translation(center)
            connector_meshes.append(m);connectors.append({'digit':d,'joint':j,'center_mm':center.tolist(),'radius_mm':radius})
        # The modeled pad is distal to the truncated visual capsule; fuse a
        # small real solid bridge, only for the non-functional reference.
        center=(p.data.site_xpos[p.tip[d]]-origin)*1000
        b=p.links[d][-1];root=(p.data.xpos[b]-origin)*1000
        bridge=trimesh.creation.icosphere(subdivisions=2,radius=4.0)
        bridge.apply_translation(center-(center-root)/np.linalg.norm(center-root)*3.5)
        connector_meshes.append(bridge)
    solid=trimesh.boolean.union([*meshes.values(),*connector_meshes],engine='manifold',check_volume=True)
    manifest['assemblies']['static_connected']=save(solid,out/'OpenHand_5_Digit_Static_Print.stl')
    manifest['print_only_connectors']=connectors
    (out/'mesh_validation.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(manifest['assemblies'],flush=True)
if __name__=='__main__':main()
