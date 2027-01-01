"""Offline neutral CAD fit and passive support for the 42 mm sector."""
import xml.etree.ElementTree as ET
import numpy as np

ARM = ("yaw","pitch","roll","elbow_hinge","turn","wrist","dev")


def fit():
    import mujoco as mj
    from .reduced18_margin_model import bench
    p,_ = bench(20295400,25,.75)
    m,d = p.model,p.data
    joints = [m.joint(j).id for j in ARM]
    q,v = m.jnt_qposadr[joints],m.jnt_dofadr[joints]
    k = m.jnt_stiffness[joints]
    def load(offset):
        d.qpos[q] = offset
        mj.mj_forward(m,d)
        return d.qfrc_gravcomp[v].copy()
    bias = k*m.qpos_spring[q]+load(np.zeros(7))
    eps = 1e-4
    jac = np.column_stack([(load(x)-load(-x))/(2*eps) for x in eps*np.eye(7)])
    return bias,np.diag(k)-(jac+jac.T)/2


def parameters():
    bias,K = fit()
    diagonal = K.diagonal().copy()
    routes = []
    for i,j in zip(*np.where(np.triu(abs(K),1)>1e-5)):
        a = K[i,j]
        radius = .025 if (i,j)==(1,3) else .012
        diagonal[[i,j]] -= abs(a)
        routes.append((ARM[i],ARM[j],radius,np.sign(a)*radius,abs(a)/(2*radius**2)))
    return bias,diagonal,routes


if __name__=="__main__":
    print(parameters())


def passive(xml):
    root = ET.fromstring(xml)
    bias,diagonal,routes = parameters()
    for body in root.iter("body"):
        body.attrib.pop("gravcomp",None)
    for name,b,k in zip(ARM,bias,diagonal):
        joint = root.find(f".//joint[@name='{name}']")
        joint.set("stiffness",str(k))
        joint.set("springref",str(b/k))
    for a,b,r,s,k in routes:
        for direction in (1,-1):
            branch = ET.SubElement(root.find("tendon"),"fixed",
                name=f"passive_{a}_{b}_{direction}",stiffness=str(k),
                springlength=f"-1.5 {-2/k}")
            for joint,coef in ((a,r),(b,s)):
                ET.SubElement(branch,"joint",joint=joint,coef=str(direction*coef))
    return ET.tostring(root,encoding="unicode")
