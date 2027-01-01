"""TonyBot 18-channel drive cassette. mm. CadQuery 2.8.0."""
from pathlib import Path
import json
import cadquery as cq

OUT = Path(__file__).resolve().parent
Z = (0,0,1)
Y = (0,1,0)


def cyl(r,h,origin,d=Z):
    return cq.Solid.makeCylinder(r,h,origin,d)


def box(x,y,z,w,h,d):
    return cq.Solid.makeBox(w,h,d,(x,y,z))


def reel(radius=5.):
    cutter = radius+.06
    body = cyl(6.8,19,(0,0,5))
    for z,angle in [(11,-90),(19,90)]:
        waste = cyl(7,4.4,(0,0,z-2.2)).cut(cyl(cutter,5,(0,0,z-2.5)))
        body = body.cut(waste)
        path = cq.Wire.makeHelix(1.2,3,cutter)
        tool = cq.Workplane("XZ").center(cutter,0).circle(.46).sweep(path,isFrenet=True).val()
        tool = tool.rotate((0,0,0),Z,angle).translate((0,0,z-1.5))
        body = body.cut(tool)
    # D stub (prototype interface), M3 set screw on flat at center land.
    shaft = cyl(2.03,22,(0,0,4)).intersect(box(-4,-4,4,5.65,8,22))
    body = body.cut(shaft).cut(cyl(1.25,6,(1,0,15),(1,0,0)))
    for z,direction in ((5,1),(24,-1)):
        axis = (0,0,direction)
        body = body.cut(cyl(.60,5.1,(0,-radius,z),axis))
        body = body.cut(cyl(1.15,1.9,(0,-radius,z),axis))
    return body


def deck():
    base = box(-25,-22,0,50,98,4).cut(cyl(5,6,(0,0,-1)))
    for sign in (-1,1):
        for y in (-15,68):
            base = base.cut(cyl(1.7,6,(sign*21,y,-1)))
        for y in (48,60):
            base = base.cut(cyl(1.7,6,(sign*14,y,-1)))
        for t in (-1,1):
            base = base.cut(cyl(1.7,6,(sign*8,t*8,-1)))
    return base


def bridge():
    b = box(-18,44,4,36,20,22)
    for x in (-14,14):
        for y in (48,60):
            b = b.cut(cyl(1.25,13,(x,y,3)))
    for x,z in [(5,11),(-5,19)]:
        b = b.cut(cyl(3,22,(x,43,z),Y))
    return b


def adjuster(x,z):
    # Thread major diameter envelope only. Bore has a guiding entry flare.
    a = cyl(2.99,30,(x,40,z),Y).fuse(cyl(4.5,4,(x,70,z),Y))
    a = a.cut(cyl(.65,36,(x,39,z),Y))
    a = a.cut(cyl(1.6,8,(x,67,z),Y))
    a = a.cut(cq.Solid.makeCone(1.7,.65,2,(x,40,z),Y))
    return a


def lock(x,z):
    nut = cq.Workplane("XZ",origin=(x,67,z)).polygon(6,10.39).extrude(3).val()
    return nut.cut(cyl(3,5,(x,63,z),Y))


def rack(parts):
    # Six across at 54 mm pitch, three tiers at 64 mm pitch. Reuse STEP instances.
    row = cq.Assembly(name="Tier")
    rail = box(-3.5,-40,-8,7,134,8)
    for y in (-15,68,-34,88):
        rail = rail.cut(cyl(1.25,10,(0,y,-9)))
    cq.exporters.export(rail,str(OUT/"rail.step"))
    assert rail.isValid()
    motor = cyl(16,26,(0,0,-26))
    for sign in (-1,1):
        assert rail.translate((21*sign,0,0)).intersect(motor).Volume()<1e-7
    for i in range(6):
        x = (i-2.5)*54
        for name,part,color in parts:
            row.add(part,name=f"{i+1}_{name}",loc=cq.Location((x,0,0)),color=cq.Color(color))
        for sign in (-1,1):
            row.add(rail,name=f"Rail_{i}_{sign}",loc=cq.Location((x+21*sign,0,0)),
                    color=cq.Color("#425968"))
        row.add(motor,name=f"Envelope_{i}",loc=cq.Location((x,0,0)),color=cq.Color("#53605a"))
    group = cq.Assembly(name="DriveBank")
    for i in range(3):
        group.add(row,name=f"Tier{i+1}",loc=cq.Location((0,0,i*64)))
    group.export(str(OUT/"bank.step"))
    imported = cq.importers.importStep(str(OUT/"bank.step"))
    solids = imported.solids().vals()
    print("Bank solids",len(solids))
    assert len(solids)==180 and all(s.isValid() for s in solids)


def main():
    parts = [("mount",deck(),"#4a6175"),("drum",reel(),"#d08029"),
             ("guide",bridge(),"#7590a3")]
    for i,(x,z) in enumerate(((5,11),(-5,19))):
        parts.extend([(f"adjuster{i}",adjuster(x,z),"#e8c663"),
                      (f"lock{i}",lock(x,z),"#bbbfc4")])
    assembly = cq.Assembly(name="CableModule")
    data = {}
    for i,(name,part,color) in enumerate(parts):
        assert part.isValid() and len(part.Solids())==1, name
        for other,previous,_ in parts[:i]:
            intersection = part.intersect(previous).Volume()
            if intersection>1e-5:
                raise ValueError((name,other,intersection))
        data[name] = part.Volume()
        assembly.add(part,name=name,color=cq.Color(color))
        if name in ("mount","drum","guide","adjuster0","lock0"):
            cq.exporters.export(part,str(OUT/(name+".step")))
    assembly.export(str(OUT/"cassette.step"))
    check = cq.importers.importStep(str(OUT/"cassette.step"))
    assert len(check.solids().vals())==7
    assert all(s.isValid() for s in check.solids().vals())
    (OUT/"volumes.json").write_text(json.dumps(data,indent=2))
    print(data)
    rack(parts)


if __name__=="__main__":
    main()
