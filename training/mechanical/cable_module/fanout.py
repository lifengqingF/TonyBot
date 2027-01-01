"""Static centerline study beyond the bank. All dimensions in mm."""
from math import hypot, atan
import json


def paths(length=250.,pitch=5.):
    # Coordinates relative to the middle tier and mean outlet height.
    # y=0 is an unobstructed plane beyond all stationary hardware.
    for tier in (-1,0,1):
        for col in range(6):
            for side in (-1,1):
                x,z = (col-2.5)*54+side*5,tier*64-side*4
                u,v = (2*col-5+side*.5)*pitch,tier*pitch
                delta = hypot(u-x,v-z)
                # Hermite y=length*t, transverse interpolation t²(3−2t).
                slope = 1.5*delta/length
                arc = sum(hypot(length,6*t*(1-t)*delta)/1000
                          for t in ((i+.5)/1000 for i in range(1000)))
                yield dict(start_xz=[x,z],end_xz=[u,v],arc=arc,
                           bend_rad=2*atan(slope),min_radius=length**2/(6*delta),
                           max_slope=slope)


def screen():
    lines = list(paths())
    # At equal y distinct columns differ in x by >=5. Within a column
    # separate tiers differ in z by >=5. With axial skew d, the transverse
    # lower bound is max(0,5-slope*d). Minimize hypotenuse over d.
    slope = max(r["max_slope"] for r in lines)
    return dict(lines=lines,diameter=3,grid_pitch=5,length=250,
                min_surface_gap_bound=5/hypot(1,slope)-3,
                min_radius=min(r["min_radius"] for r in lines),
                total_length=sum(r["arc"] for r in lines))


if __name__=="__main__":
    print(json.dumps(screen(),indent=2))
