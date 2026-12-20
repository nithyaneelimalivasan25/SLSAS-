"""SLSAS risk engine: sensor fusion + thresholds + persistence + camera confidence."""
import math
from collections import deque

CFG = dict(imb_warn=15.0, imb_crit=30.0,     # % imbalance (L/R or F/R)
           tilt_warn=5.0, tilt_crit=10.0,    # degrees
           vib_warn=1.5,                     # g deviation (sudden motion)
           shift_warn=5.0, shift_crit=10.0,  # % cargo displacement (camera)
           min_conf=0.6, persist=3)          # camera confidence, consecutive readings

def imbalance(fl, fr, rl, rr):
    w = fl + fr + rl + rr
    if w <= 0:
        return w, 0.0, 0.0
    lr = abs((fl + rl) - (fr + rr)) / w * 100
    fb = abs((fl + fr) - (rl + rr)) / w * 100
    return w, lr, fb

class RiskEngine:
    def __init__(self, cfg=None):
        self.c = {**CFG, **(cfg or {})}
        self.sensor_hist = deque(maxlen=self.c["persist"])
        self.cam_hist = deque(maxlen=self.c["persist"])
        self.cam2_hist = deque(maxlen=self.c["persist"])

    def reset(self):
        for h in (self.sensor_hist, self.cam_hist, self.cam2_hist):
            h.clear()

    def step(self, r):
        """r: dict with fl,fr,rl,rr,tilt,vib,cam_shift,cam_conf,comm_ok. Returns result dict."""
        c = self.c
        if not r.get("comm_ok", True):
            return dict(status="COMMUNICATION FAULT", reason="Link to ESP32/Pi lost")
        vals = [r.get(k) for k in ("fl", "fr", "rl", "rr", "tilt", "vib")]
        bad = [k for k, v in zip(("FL", "FR", "RL", "RR", "tilt", "vib"), vals)
               if v is None or (isinstance(v, float) and math.isnan(v))]
        if bad:
            return dict(status="SYSTEM FAULT", reason="Sensor failed: " + ", ".join(bad))

        w, lr, fb = imbalance(r["fl"], r["fr"], r["rl"], r["rr"])
        sensor_abn = (max(lr, fb) >= c["imb_warn"] or r["tilt"] >= c["tilt_warn"]
                      or r["vib"] >= c["vib_warn"])
        conf_ok = r["cam_conf"] >= c["min_conf"]
        cam_abn = conf_ok and r["cam_shift"] >= c["shift_warn"]
        cam_major = conf_ok and r["cam_shift"] >= c["shift_crit"]
        self.sensor_hist.append(sensor_abn)
        self.cam_hist.append(cam_abn)
        self.cam2_hist.append(cam_major)
        n = c["persist"]
        full = lambda h: len(h) == n and all(h)   # persistent over several readings
        s_p, c_p, c2_p = full(self.sensor_hist), full(self.cam_hist), full(self.cam2_hist)

        if c2_p:
            status, reason = "CRITICAL", "Camera confirms major cargo displacement"
        elif s_p and c_p:
            status, reason = "CRITICAL", "Sensors abnormal AND camera confirms movement"
        elif s_p or c_p:
            status, reason = "WARNING", ("Sensor thresholds exceeded" if s_p
                                         else "Camera sees small cargo shift")
        else:
            status, reason = "SAFE", "Within limits"
        pending = 0
        for a, b in zip(reversed(self.sensor_hist), reversed(self.cam_hist)):
            if a or b:
                pending += 1
            else:
                break
        return dict(status=status, reason=reason, total=w, imb_lr=lr, imb_fb=fb,
                    pending=0 if status != "SAFE" else pending)
