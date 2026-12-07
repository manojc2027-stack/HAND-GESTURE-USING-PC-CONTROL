"""One-Euro filter: landmark jitter / hand tremor remove pannum, vega-a move pannumbodhu lag irukkaadhu."""
import math

import config as C


def _alpha(dt, cutoff):
    tau = 1.0 / (2 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class OneEuro:
    def __init__(self, min_cutoff, beta, d_cutoff=1.0):
        self.mc, self.beta, self.dc = min_cutoff, beta, d_cutoff
        self.t = self.x = self.dx = None

    def __call__(self, t, x):
        if self.t is None:
            self.t, self.x, self.dx = t, x, 0.0
            return x
        dt = max(t - self.t, 1e-3)
        dx = (x - self.x) / dt
        ad = _alpha(dt, self.dc)
        self.dx = ad * dx + (1 - ad) * self.dx
        a = _alpha(dt, self.mc + self.beta * abs(self.dx))
        self.x = a * x + (1 - a) * self.x
        self.t = t
        return self.x


class HandSmoother:
    """Ovvoru hand slot-ukkum thaniya filter."""

    def __init__(self):
        self.slots = {}
        self.count = 0

    def reset(self):
        self.slots.clear()

    def __call__(self, t, hands):
        if not C.SMOOTH_LANDMARKS:
            return hands
        if len(hands) != self.count:            # hand count maarina slot-kal mix aagaama reset
            self.slots.clear()
            self.count = len(hands)
        out = []
        for i, h in enumerate(hands):
            f = self.slots.get(i)
            if f is None:
                f = [(OneEuro(C.ONEEURO_MIN_CUTOFF, C.ONEEURO_BETA), OneEuro(C.ONEEURO_MIN_CUTOFF, C.ONEEURO_BETA))
                     for _ in range(21)]
                self.slots[i] = f
            pts = [(fx(t, x), fy(t, y)) for (fx, fy), (x, y) in zip(f, h["pts"])]
            out.append({"pts": pts, "label": h.get("label", "Hand")})
        return out
