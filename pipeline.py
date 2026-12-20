import numpy as np
import camera_sim as cam
from risk_engine import RiskEngine
from sensor_sim import reading

def run(scn, steps=12, seed=1, cfg=None):
    """Runs one scenario end to end. Returns list of per-cycle records (with camera frame)."""
    rng = np.random.default_rng(seed)
    eng, rows = RiskEngine(cfg), []
    for i in range(steps):
        s = reading(scn, i, rng)
        frame = cam.render(s["shift"], direction=1, rng=rng)
        shift, conf, ann = cam.analyse(frame)
        r = dict(fl=s["fl"], fr=s["fr"], rl=s["rl"], rr=s["rr"], tilt=s["tilt"], vib=s["vib"],
                 cam_shift=shift, cam_conf=conf, comm_ok=s["comm_ok"])
        rows.append({**r, **eng.step(r), "step": i, "frame": ann})
    return rows
