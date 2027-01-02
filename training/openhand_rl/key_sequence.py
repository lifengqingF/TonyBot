"""Read-only D5 event-chain instrumentation at the physical tick."""
class Chain:
    def __init__(self,p):
        self.down = p.params.press_mm
        self.up = p.params.release_mm
        self.history = []
        self.peak = 0.
        self.before = (0.,p.depth_m(74)*1000,p._pressed[74])

    def sample(self,p):
        t0,z0,latched = self.before
        t,z = p.data.time*1000,p.depth_m(74)*1000
        self.peak = max(self.peak,z)
        if not latched and z0<self.down<=z or latched and z<=self.up<z0:
            threshold = self.up if latched else self.down
            self.history.append(dict(edge="release" if latched else "press",
                                     bracket=[t0,t],depth_mm=[z0,z],threshold=threshold,
                                     interpolated=t0+(t-t0)*(threshold-z0)/(z-z0),
                                     pressed_after=bool(p._pressed[74])))
        self.before = (t,z,p._pressed[74])

    def report(self,p):
        return dict(physical=self.history,peak_mm=self.peak,final_latch_clear=not p._pressed[74],
                    audio_output_ms=None,registered=[e for e in p.events if e["midi"]==74])
