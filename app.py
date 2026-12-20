import time
import cv2, pandas as pd, streamlit as st
from pipeline import run
from sensor_sim import SCENARIOS
from risk_engine import CFG

st.set_page_config(page_title="SLSAS Dashboard", layout="wide")
page = st.sidebar.radio("Page", ["Simulation", "Real Camera", "Rider Check"])
if page == "Real Camera":
    import camera_page; camera_page.show(); st.stop()
if page == "Rider Check":
    import rider_page; rider_page.show(); st.stop()
COL = {"SAFE": "#2e9e4f", "WARNING": "#e0a800", "CRITICAL": "#d62f2f",
       "SYSTEM FAULT": "#6c3fb5", "COMMUNICATION FAULT": "#6c3fb5"}
# simulated GPS route (edit these lat/lon points for your own route)
ROUTE = [(13.0827, 80.2707), (13.0500, 80.2121), (13.0067, 80.2206),
         (12.9249, 80.1000), (12.8230, 80.0450), (12.6819, 79.9888)]
fu = lambda v, u: "n/a" if v is None or v != v else f"{v:.1f} {u}".replace(" °", "°").replace(" %", "%")

def position(step, n=12):
    t = step / (n - 1) * (len(ROUTE) - 1)
    i = min(int(t), len(ROUTE) - 2)
    f = t - i
    return (ROUTE[i][0] + f * (ROUTE[i + 1][0] - ROUTE[i][0]),
            ROUTE[i][1] + f * (ROUTE[i + 1][1] - ROUTE[i][1]))

def truck_svg(r):
    col, dx, tilt = COL[r["status"]], r["cam_shift"] * 3, r["tilt"]
    ghost = "".join(f'<rect x="{165+i*88}" y="48" width="78" height="42" fill="none" stroke="#2e9e4f" stroke-dasharray="4 3"/>' for i in range(4))
    blocks = "".join(f'<rect x="{165+i*88}" y="48" width="78" height="42" fill="#c0583a" stroke="{col}" stroke-width="3"/>' for i in range(4))
    loads = "   ".join(f"{k.upper()} {fu(r[k], 'kg')}" for k in ("fl", "fr", "rl", "rr"))
    return (f'<svg viewBox="0 0 560 215" width="100%" xmlns="http://www.w3.org/2000/svg">'
            f'<path d="M20 112 L20 72 Q20 56 40 56 L100 56 L135 92 L150 92 L150 112 Z" fill="#dfe6f0" stroke="#3b4a63" stroke-width="3"/>'
            f'<path d="M45 66 L95 66 L120 90 L45 90 Z" fill="#8fb4d9"/>'
            f'<rect x="150" y="90" width="385" height="22" rx="3" fill="#3b4a63"/>{ghost}'
            f'<g transform="rotate({tilt:.1f} 340 90)"><g transform="translate({dx:.1f},0)">{blocks}</g></g>'
            f'<circle cx="70" cy="124" r="22" fill="#222"/><circle cx="195" cy="124" r="22" fill="#222"/>'
            f'<circle cx="430" cy="124" r="22" fill="#222"/><circle cx="490" cy="124" r="22" fill="#222"/>'
            f'<text x="280" y="180" text-anchor="middle" font-size="15" fill="currentColor">{loads}</text>'
            f'<text x="280" y="203" text-anchor="middle" font-size="12" fill="currentColor" opacity="0.6">'
            f'green dashed = correct cargo position</text></svg>')

st.title("SLSAS: Smart Load Safety & Alert System")
with st.sidebar:
    vehicle = st.text_input("Vehicle number", "TN-00-XX-0000")
    driver = st.text_input("Driver", "Driver name")
    capacity = st.number_input("Load capacity (kg)", 50, 1000, 120)
    scn = st.selectbox("Scenario", list(SCENARIOS))
    seed = st.number_input("Random seed", 0, 999, 1)
    st.caption("Thresholds (edit risk_engine.CFG)")
    st.json(CFG)
    go = st.button("Run simulation", type="primary")

if go:
    rows = run(scn, steps=12, seed=int(seed))
    hist, ph = [], st.empty()
    for r in rows:
        if r["status"] != (hist[-1][1] if hist else None):
            hist.append((r["step"] + 1, r["status"], r["reason"]))
        lat, lon = position(r["step"])
        with ph.container():
            st.markdown(
                f"<div style='background:{COL[r['status']]};color:white;padding:12px 16px;border-radius:8px'>"
                f"<span style='font-size:26px'><b>{r['status']}</b></span> "
                f"<span style='font-size:15px'>| {r['reason']} | cycle {r['step']+1}/12</span><br>"
                f"<span style='font-size:15px'>🚚 <b>{vehicle}</b> &nbsp;|&nbsp; Driver: {driver} "
                f"&nbsp;|&nbsp; GPS {lat:.4f}, {lon:.4f}</span></div>", unsafe_allow_html=True)
            a, b = st.columns(2)
            with a:
                st.markdown(truck_svg(r), unsafe_allow_html=True)
                tot = r.get("total")
                if tot is not None:
                    over = tot > capacity
                    st.markdown(f"**Load monitoring:** {tot:.1f} kg of {capacity} kg capacity, "
                                + (f":red[**Overweight by {tot-capacity:.1f} kg**]" if over
                                   else f":green[**OK, {capacity-tot:.1f} kg available**]"))
                c = st.columns(3)
                c[0].metric("Total", fu(tot, "kg"))
                c[1].metric("Tilt", fu(r["tilt"], "°"))
                c[2].metric("Vibration", f"{r['vib']:.2f} g")
                c = st.columns(2)
                c[0].metric("Imbalance L/R", fu(r.get("imb_lr"), "%"))
                c[1].metric("Imbalance F/R", fu(r.get("imb_fb"), "%"))
                if r.get("pending"):
                    st.caption(f"Abnormal reading, confirming ({r['pending']}/{CFG['persist']})")
                st.write("**Alert history**")
                st.table(pd.DataFrame(hist, columns=["cycle", "status", "reason"]))
            with b:
                st.image(cv2.cvtColor(r["frame"], cv2.COLOR_BGR2RGB),
                         caption=f"AI camera: shift {r['cam_shift']:.1f}%, confidence {r['cam_conf']:.2f}"
                                 " (green box = reference)")
                if r["status"] == "CRITICAL":
                    st.error("Simulated: LoRa to nearby receiver + GSM/GPS to control centre")
                elif r["status"] == "WARNING":
                    st.warning("Simulated: driver buzzer + yellow LED")
                pts = [dict(lat=p[0], lon=p[1], color="#1f5fbf", size=40) for p in ROUTE]
                pts.append(dict(lat=lat, lon=lon, color=COL[r["status"]], size=220))
                st.map(pd.DataFrame(pts), latitude="lat", longitude="lon", color="color", size="size", height=280)
                st.caption("Live vehicle position (simulated GPS). Blue = route points, big dot = lorry.")
        time.sleep(0.6)
else:
    st.info("Pick a scenario in the sidebar and press **Run simulation**. "
            "Use the **Page** selector in the sidebar to open **Real Camera** or **Rider Check**.")
