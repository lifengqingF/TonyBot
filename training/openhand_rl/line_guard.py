"""Shadow comparator only. Input is delayed bridge ADC packets."""
from collections import deque
from math import isfinite,sqrt


class Monitor:
    def __init__(self,conservative):
        self.conservative = conservative
        self.history = deque(maxlen=4)
        self.trip = None

    def update(self,now,packet):
        if self.trip is not None:
            return False
        if packet is None:
            self.trip = now
            return False
        t,due,code = packet
        if (due!=now or t!=now-2 or not isfinite(code) or int(code)!=code
                or not -50<code<3000 or self.history and t!=self.history[-1][0]+1):
            self.trip = now
            return False
        line = code/(50*sqrt(2))
        self.history.append((t,line))
        if len(self.history)<4:
            return False
        decline = max(0.,(self.history[0][1]-line)/3)
        floor = .15+(.80+4*decline if self.conservative else 0.)
        if line<=floor:
            self.trip = now
            return False
        return True
