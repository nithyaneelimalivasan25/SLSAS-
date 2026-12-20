"""Real camera page, called from app.py"""
import cv2, numpy as np, streamlit as st
from camera_real import PRESETS, analyse_real, analyse_centered
from risk_engine import RiskEngine

def show():

    st.title("SLSAS: real camera test")
    st.info("The camera checks whether the **marked cargo has moved** from its correct position. "
            "It cannot see weight: that comes from the load cells, so enter them below.")
    color = st.selectbox("Marker colour (a bright sticker or tape stuck on the cargo)", list(PRESETS))
    mode = st.radio("Correct cargo position is...", ["Centre of the photo (only ONE photo needed)",
                                                     "Taken from a reference photo (two photos)"])
    one = mode.startswith("Centre")
    if one:
        st.caption("Set the camera so the cargo sits in the middle when loaded correctly. "
                   "The green line is the correct position. Take just the current photo.")

    with st.expander("Sensor readings (load cells, tilt): optional but needed for a full safety result", expanded=False):
        c = st.columns(4)
        fl = c[0].number_input("Front-left kg", 0.0, 5000.0, 25.0)
        fr = c[1].number_input("Front-right kg", 0.0, 5000.0, 25.0)
        rl = c[2].number_input("Rear-left kg", 0.0, 5000.0, 25.0)
        rr = c[3].number_input("Rear-right kg", 0.0, 5000.0, 25.0)
        c = st.columns(3)
        tilt = c[0].number_input("Tilt (degrees)", 0.0, 45.0, 1.0)
        vib = c[1].number_input("Vibration (g)", 0.0, 5.0, 0.2)
        cap = c[2].number_input("Load capacity (kg)", 1.0, 50000.0, 120.0)

    def to_bgr(f):
        return cv2.imdecode(np.frombuffer(f.getvalue(), np.uint8), cv2.IMREAD_COLOR)

    ref = None
    if not one:
        st.subheader("1. Reference (cargo in correct place)")
        ref = st.camera_input("Reference photo", key="ref") or st.file_uploader("...or upload", key="refu")
    st.subheader("Current photo" if one else "2. Current (after cargo may have moved)")
    cur = st.camera_input("Current photo", key="cur") or st.file_uploader("...or upload", key="curu")

    if cur and (one or ref):
        try:
            if one:
                shift, conf, ann = analyse_centered(to_bgr(cur), color)
            else:
                if ref.getvalue() == cur.getvalue():
                    st.warning("The two photos are identical, so no movement can be detected.")
                shift, conf, ann = analyse_real(to_bgr(ref), to_bgr(cur), color)
        except ValueError as e:
            st.error(str(e)); st.stop()
        total = fl + fr + rl + rr
        res = RiskEngine(dict(persist=1)).step(dict(fl=fl, fr=fr, rl=rl, rr=rr, tilt=tilt, vib=vib,
                                                    cam_shift=shift, cam_conf=conf, comm_ok=True))
        status, reason = res["status"], res["reason"]
        over = total > cap
        if over and status == "SAFE":
            status, reason = "WARNING", f"Overweight: {total:.1f} kg on a {cap:.0f} kg capacity"
        if conf < 0.6 and status == "SAFE":     # never show SAFE when the camera could not see the marker
            status, reason = "UNCLEAR", "Marker not found in the photo. Retake it: bigger or brighter sticker, steady light."
        col = {"SAFE": "green", "WARNING": "orange", "CRITICAL": "red", "UNCLEAR": "gray"}.get(status, "red")
        st.markdown(f"### Result: :{col}[{status}]")
        st.caption(reason)
        c = st.columns(4)
        c[0].metric("Cargo movement (camera)", f"{shift:.1f}%")
        c[1].metric("Marker quality", f"{conf:.2f}")
        c[2].metric("Total load", f"{total:.1f} kg")
        c[3].metric("Imbalance L/R, F/R", f"{res['imb_lr']:.0f}%, {res['imb_fb']:.0f}%")
        if over:
            st.error(f"Overweight by {total-cap:.1f} kg. The camera cannot detect this; the load cells do.")
        st.image(cv2.cvtColor(ann, cv2.COLOR_BGR2RGB), caption="Green = correct position, coloured box = marker now")
