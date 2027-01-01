"""Separate M1 fit sample. Does not replace the original bank."""
from math import pi,sqrt
from build import reel,cq,OUT


if __name__=="__main__":
    r = sqrt(4.4**2-(1.2/(2*pi))**2)
    part = reel(r)
    assert part.isValid() and len(part.Solids())==1
    path = str(OUT/"M1-44.step")
    cq.exporters.export(part,path)
    check = cq.importers.importStep(path).solids().vals()
    assert len(check)==1 and check[0].isValid()
    print(r,check[0].Volume())
