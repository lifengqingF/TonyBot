"""Layer boundary: semantic packet -> hand alignment and permissions -> motor currents."""
from .semantic_views import LABELS,VIEWS,triangulate,validate
from .reduced18_spacing import Spacing
from .reduced18_sight import Spot


def spots(view):
    return tuple(Spot(f.label,view.capture_ms,*f.center_px)
                 for f in view.features if f.status=="visible")


class SemanticInput:
    def __init__(self,mode,radius,calibrations):
        super().__init__(mode,radius)
        if tuple(c.view for c in calibrations)!=VIEWS or any((c.width,c.height)!=(320,160) for c in calibrations):
            raise ValueError("wrong semantic camera installation")
        self.calibrations = tuple(calibrations)

    def observe_packet(self,packet):
        if self.visual.fault:
            return {}
        fault = validate(packet,self.visual.stamp)
        if fault:
            self.visual.fault = fault
            return {}
        xyz = triangulate(packet,self.calibrations)
        front = spots(packet.views[0])
        ms = packet.receipt_ms
        if len(front)==5:
            before = set(self.ready)
            super().observe(ms,front)
            # Multi-view support is a veto only. Retain native front gates.
            for cue in self.task:
                if cue.midi not in before and cue.name not in xyz:
                    self.ready.discard(cue.midi)
        elif len(front)==4 and {s.name for s in front}==set(LABELS[:-1]) and "thumb" in xyz:
            # One whole alternate view may maintain continuity, never readiness.
            for view in packet.views[1:]:
                alternate = spots(view)
                if len(alternate)==5:
                    self.visual.accept(ms,alternate)
                    return xyz
            self.visual.fault = "identity"
        else:
            self.visual.fault = "identity"
        return xyz


from .reduced18_eight import Eight


class SemanticPolicy(SemanticInput,Spacing):
    pass


class SemanticEight(SemanticInput,Eight):
    pass
