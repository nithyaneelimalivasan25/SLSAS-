# SLSAS Phase 1: software simulation
pip install opencv-python-headless streamlit numpy pandas
python test_scenarios.py     # runs the 8 test scenarios (7 from the design doc + road-bump false alarm)
streamlit run app.py         # live dashboard

Files: sensor_sim.py (ESP32/HX711/MPU6050 stand-in), camera_sim.py (OpenCV cargo tracking),
risk_engine.py (imbalance formulas, thresholds, persistence, fault handling), pipeline.py, app.py.
Thresholds in risk_engine.CFG are placeholders; real values need calibration.
