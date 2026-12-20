"""Real camera test page. Run: python -m streamlit run camera_app.py  (works with a phone camera too)"""
import cv2, numpy as np, streamlit as st
from camera_real import PRESETS, analyse_real
from risk_engine import RiskEngine

st.set_page_config(page_title="SLSAS Real Camera", layout="wide")
st.title("SLSAS: real camera test")
st.write("Put a bright coloured marker on the cargo. **Step 1:** photo with cargo in the correct place. "
         "**Step 2:** move the cargo and take another photo.")
color = st.selectbox("Marker colour", list(PRESETS))

def to_bgr(f):
    return cv2.imdecode(np.frombuffer(f.getvalue(), np.uint8), cv2.IMREAD_COLOR)

a, b = st.columns(2)
with a:
    st.subheader("1. Reference")
    ref = st.camera_input("Reference photo", key="ref") or st.file_uploader("...or upload", key="refu")
with b:
    st.subheader("2. Current")
    cur = st.camera_input("Current photo", key="cur") or st.file_uploader("...or upload", key="curu")

if ref and cur:
    try:
        shift, conf, ann = analyse_real(to_bgr(ref), to_bgr(cur), color)
    except ValueError as e:
        st.error(str(e)); st.stop()
    eng = RiskEngine(dict(persist=1))   # single snapshot, balanced loads assumed
    res = eng.step(dict(fl=25, fr=25, rl=25, rr=25, tilt=0, vib=0, cam_shift=shift, cam_conf=conf, comm_ok=True))
    col = {"SAFE": "green", "WARNING": "orange", "CRITICAL": "red"}[res["status"]]
    st.markdown(f"### Camera result: :{col}[{res['status']}]")
    c = st.columns(2)
    c[0].metric("Cargo shift", f"{shift:.1f}%")
    c[1].metric("Confidence", f"{conf:.2f}")
    if conf < 0.6:
        st.warning("Low confidence: marker hidden, blurry or wrong colour. The engine ignores the camera here.")
    st.image(cv2.cvtColor(ann, cv2.COLOR_BGR2RGB), caption="Green = reference position, coloured box = current")
