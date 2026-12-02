"""Small wrapper around spicelib.RawRead for LTspice .raw files."""
import numpy as np
from spicelib import RawRead


class Raw:
    def __init__(self, path):
        self._r = RawRead(str(path), verbose=False)
        self.signals = list(self._r.get_trace_names())
        self._idx = list(self._r.get_steps())
        self.step_count = len(self._idx)
        st = self._r.steps
        self.steps = [dict(s) for s in st] if st and isinstance(st[0], dict) else [{}] * self.step_count

    def trace(self, name, step=0):
        return np.asarray(self._r.get_trace(name).get_wave(self._idx[step]))

    def axis(self, step=0):
        # LTspice marks compressed time points with a minus sign
        a = np.asarray(self._r.get_trace(self.signals[0]).get_wave(self._idx[step]))
        return np.abs(a.real) if self.signals[0].lower() == "time" else a.real
