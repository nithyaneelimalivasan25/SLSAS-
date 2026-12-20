"""Rider check page, called from app.py"""
import os
import streamlit as st
import rider_ai as ra

def show():

    st.title("SLSAS: rider check")
    st.write("A rider takes one photo of the lorry's cargo and gets **SAFE, WARNING or CRITICAL**.")
    st.error("**Never photograph while riding or driving.** Stop somewhere safe, or let a pillion passenger take it. "
             "Stay well back from the lorry.")
    ok = st.checkbox("I am stopped or I am a passenger, and I am not holding the phone while riding")

    try:
        key = st.secrets.get("ANTHROPIC_API_KEY", "") or os.environ.get("ANTHROPIC_API_KEY", "")
    except Exception:
        key = os.environ.get("ANTHROPIC_API_KEY", "")

    if ok:
        photo = st.camera_input("Photo of the cargo") or st.file_uploader("...or upload a photo", type=["jpg", "jpeg", "png"])
        st.subheader("What can you see? (tick everything that applies)")
        flags = {k: st.checkbox(t, key=k) for k, t, _ in ra.CHECKLIST}
        if photo:
            data = photo.getvalue()
            st.image(data, caption="Your photo", width=420)
            ai = None
            if key:
                with st.spinner("Analysing the photo..."):
                    try:
                        ai = ra.ask(data, key)
                    except Exception as e:
                        st.warning(f"AI photo analysis failed ({type(e).__name__}). Using your checklist only.")
            else:
                st.info("AI photo analysis is off (no API key set), so the result uses your checklist only.")
            final = ra.combine(ai["status"] if ai else None, ra.checklist_status(flags))
            col = {"SAFE": "green", "WARNING": "orange", "CRITICAL": "red"}[final]
            st.markdown(f"## Result: :{col}[{final}]")
            if ai:
                if ai["status"] == "UNCLEAR":
                    st.warning("The AI could not judge this photo (no clear loaded lorry, or too dark/blurry). "
                               "Retake it from a safe distance.")
                else:
                    st.write(f"**AI photo check:** {ai['status']} (confidence {float(ai['confidence']):.2f})")
                for r in ai["reasons"]:
                    st.write("- " + str(r))
            advice = {"SAFE": "No hazard seen in this photo. This is not a guarantee, so still keep a safe distance.",
                      "WARNING": "Possible loose or poorly secured load. Keep well back and do not ride alongside or overtake closely.",
                      "CRITICAL": "Serious risk of load falling. Slow down, stay far behind, do not overtake, and warn others when it is safe. "
                                  "Report it to the police or highway helpline."}[final]
            (st.success if final == "SAFE" else st.warning if final == "WARNING" else st.error)(advice)
            st.caption("Decision aid for a prototype. It looks at one photo only, so it can miss hazards and can be wrong.")
    else:
        st.info("Tick the box above to open the camera.")
