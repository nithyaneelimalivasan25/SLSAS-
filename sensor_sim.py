"""Simulated ESP32 sensor stream (mirrors the JSON the Wokwi circuit would print)."""
import numpy as np

def reading(scn, i, rng):
    n = lambda s: rng.normal(0, s)
    fl = fr = rl = rr = 25.0
    tilt, vib, shift, comm = 1.0, 0.2, 0.0, True
    if scn == "Unequal load distribution":
        fl, fr, rl, rr = 20, 20, 30, 30
    elif scn == "Sudden cargo movement":
        fl, fr, rl, rr = 27, 23, 27, 23
        vib = 2.5 if i >= 3 else 0.2
    elif scn == "Camera detects major displacement":
        shift = 14.0 if i >= 3 else 0.0
    elif scn == "Abnormal tilt + cargo movement":
        tilt = 8.0 if i >= 3 else 1.0
        shift = 7.0 if i >= 3 else 0.0
        if i >= 3:
            fl, fr, rl, rr = 30, 20, 30, 20
    elif scn == "Sensor disconnected":
        rl = None if i >= 3 else 25.0
    elif scn == "Communication failure":
        comm = i < 3
    elif scn == "False alarm: road bump":
        vib = 2.8 if i == 4 else 0.3          # single-cycle spike
        shift = 1.5 if i == 6 else 0.0        # camera jitter
    j = lambda v: None if v is None else v + n(0.3)
    return dict(i=i, fl=j(fl), fr=j(fr), rl=j(rl), rr=j(rr), tilt=tilt + n(0.2),
                vib=max(0, vib + n(0.1)), shift=shift, comm_ok=comm)

SCENARIOS = {
    "Properly secured cargo": "SAFE",
    "Unequal load distribution": "WARNING",
    "Sudden cargo movement": "WARNING",
    "Camera detects major displacement": "CRITICAL",
    "Abnormal tilt + cargo movement": "CRITICAL",
    "Sensor disconnected": "SYSTEM FAULT",
    "Communication failure": "COMMUNICATION FAULT",
    "False alarm: road bump": "SAFE",
}
