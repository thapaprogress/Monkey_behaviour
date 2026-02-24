import streamlit as st
import os
import cv2
import time
import numpy as np
import collections
import pandas as pd
import tempfile
import plotly.graph_objects as go
import plotly.express as px
import config
from src.detection import MonkeyDetector, PoseEstimator
from src.behavior_net import BehaviorClassifier
from src.analysis import HSMMEngine, RiskForecaster
from src.alerts import SlackNotifier
from utils.draw import Visualizer

# --- Page Config & Styling ---
st.set_page_config(
    page_title="Sentinel: Research Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Professional Look
st.markdown("""
<style>
    .reportview-container { background: #0e1117; }
    .stMetric { background-color: #1f2129; padding: 10px; border-radius: 5px; border: 1px solid #333; }
    h1, h2, h3 { color: #f0f2f6; }
    
    /* Workflow Stepper */
    .step-container {
        display: flex;
        justify-content: space-between;
        margin-bottom: 20px;
        padding: 10px;
        background: #1f2129;
        border-radius: 8px;
    }
    .step {
        text-align: center;
        color: #555;
        font-weight: bold;
        font-size: 0.9em;
    }
    .step.active { color: #00CC96; }
    .arrow { color: #555; }
</style>
""", unsafe_allow_html=True)

# --- Helper: Plotly Gauge ---
def create_risk_gauge(risk_score):
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = risk_score * 100,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Intelligent Risk Score", 'font': {'size': 20}},
        gauge = {
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
            'bar': {'color': "rgba(0,0,0,0)"},  # Invisible bar, use marker/needle if needed or just color steps
            'steps': [
                {'range': [0, 50], 'color': "#00CC96"}, # Green
                {'range': [50, 80], 'color': "#FFA15A"}, # Orange
                {'range': [80, 100], 'color': "#EF553B"} # Red
            ],
            'threshold': {
                'line': {'color': "white", 'width': 4},
                'thickness': 0.75,
                'value': risk_score * 100
            }
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=50, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'color': "white"})
    return fig

# --- Header & Workflow ---
st.title("🛡️ Sentinel: Autonomous Monkey Deterrence Research")

# Visual Workflow Status
st.markdown("""
<div class="step-container">
    <div class="step active">📡 1. Perception<br><span style="font-size:0.8em">YOLOv8 + Pose</span></div>
    <div class="arrow">➔</div>
    <div class="step active">🧠 2. Behavior Net<br><span style="font-size:0.8em">CNN-LSTM</span></div>
    <div class="arrow">➔</div>
    <div class="step active">🧬 3. Intelligent Engine<br><span style="font-size:0.8em">HSMM + Fusion</span></div>
    <div class="arrow">➔</div>
    <div class="step active">🔮 4. Forecasting<br><span style="font-size:0.8em">Markov Chain</span></div>
    <div class="arrow">➔</div>
    <div class="step active">⚡ 5. Response<br><span style="font-size:0.8em">Slack Alert</span></div>
</div>
""", unsafe_allow_html=True)

# --- Sidebar: Control Panel ---
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # 1. Input Source
    st.subheader("1. Input Source")
    input_source = st.selectbox("Select Source", ["Camera", "Video Upload"], key="src_select")
    video_path = None
    if input_source == "Video Upload":
        uploaded_file = st.file_uploader("Upload Video", type=['mp4', 'avi', 'mov'])
        if uploaded_file:
            tfile = tempfile.NamedTemporaryFile(delete=False) 
            tfile.write(uploaded_file.read())
            video_path = tfile.name
            
    st.markdown("---")
    
    # 2. Model Settings
    st.subheader("2. AI Models")
    model_yolo_path = st.text_input("YOLO Model Path", value="models/monkey_yolo.pt")
    model_behavior_path = st.text_input("Behavior Model Path", value="models/cnn_lstm.onnx")
    
    # Image Size (YOLOv8 default is typically 640)
    img_size = st.number_input("Inference Image Size", min_value=320, max_value=1280, value=640, step=32)
    
    # Pose Estimation Toggle
    enable_pose = st.checkbox("Enable Pose Estimator", value=True, help="Extracts keypoints for fusion. Disabling improves FPS.")

    st.markdown("---")
    
    # 3. Thresholds
    st.subheader("3. Thresholds")
    confidence_thresh = st.slider("Detection Confidence", 0.0, 1.0, config.CONFIDENCE_THRESHOLD)
    risk_thresh = st.slider("Risk Alert Threshold", 0.0, 1.0, config.RISK_THRESHOLD)
    enable_slack = st.checkbox("Enable Slack Alerts", value=True)
    
    st.markdown("---")
    start_btn = st.button("▶ Start Engine", type="primary", use_container_width=True)
    stop_btn = st.button("⏹ Stop Engine", use_container_width=True)

# --- Layout Grid ---
# Top: Video (Left) + Speedometer & KPI (Right)
col_top_left, col_top_right = st.columns([2, 1])

# Middle: Research Data Deck (Tabs)
st.markdown("### 🔬 Research Data Deck")
tab_jitter, tab_fusion, tab_markov, tab_evidence = st.tabs([
    "📉 Jitter Solving (HSMM)", 
    "🧬 Emission Fusion", 
    "🔮 Markov Prediction", 
    "📸 Evidence Log"
])

# Use placeholders to update dynamically
with col_top_left:
    st_frame = st.empty()

with col_top_right:
    st_gauge = st.empty()
    col_kpi1, col_kpi2 = st.columns(2)
    with col_kpi1: st_metric_count = st.empty()
    with col_kpi2: st_metric_behavior = st.empty()
    st.markdown("**System Status**")
    st_status = st.empty()

# Tab Content Placeholders
with tab_jitter:
    col_j1, col_j2 = st.columns([1, 2])
    with col_j1: st_hsmm_table = st.empty()
    with col_j2: st_jitter_chart = st.empty()

with tab_fusion:
    st_fusion_chart = st.empty()
    st_fusion_raw = st.empty()

with tab_markov:
    col_m1, col_m2 = st.columns([1, 1])
    with col_m1: 
        st.markdown("**Transition Matrix (P)**")
        st_matrix_chart = st.empty()
    with col_m2:
        st.markdown("**Predictive Path (t+1 ... t+5)**")
        st_pred_path = st.empty()

with tab_evidence:
    st_evidence_gallery = st.empty()

# --- Main Logic ---
def run_app():
    if "running" not in st.session_state:
        st.session_state.running = False
        st.session_state.jitter_history = pd.DataFrame(columns=["Time", "State Code", "Source"])
        st.session_state.alert_evidence_full = [] 

    if start_btn:
        st.session_state.running = True
        st.session_state.jitter_history = pd.DataFrame(columns=["Time", "State Code", "Source"])
        
    if stop_btn:
        st.session_state.running = False

    if not st.session_state.running:
        st_status.info("STANDBY")
        return

    # Initialize Engine (Using paths from sidebar if applicable, or defaults)
    # Note: For production, we'd pass these paths to the classes. 
    # Current classes load from default paths or config. Ideally update config val.
    config.CONFIDENCE_THRESHOLD = confidence_thresh
    config.RISK_THRESHOLD = risk_thresh
    
    # We ideally would re-init detectors if paths change, but for now we keep instance creation here
    try:
        detector = MonkeyDetector() 
        pose_estimator = PoseEstimator() if enable_pose else None
        classifier = BehaviorClassifier()
        hsmm_engine = HSMMEngine() 
        forecaster = RiskForecaster(hsmm_engine)
        notifier = SlackNotifier()
        visualizer = Visualizer(config.BEHAVIOR_COLORS)
    except Exception as e:
        st.error(f"Error loading models: {e}")
        return
    
    # Input
    cap = None
    if input_source == "Camera":
        for i in range(5):
            cap = cv2.VideoCapture(i)
            if cap.isOpened(): break
    elif video_path:
        cap = cv2.VideoCapture(video_path)
    
    if not cap or not cap.isOpened():
        st.error("Input source unavailable.")
        return

    # Vars
    frame_buffer = collections.deque(maxlen=16)
    start_time = time.time()
    evidence_dir = os.path.join(os.getcwd(), "evidence")
    os.makedirs(evidence_dir, exist_ok=True)
    state_to_int = {name: i for i, name in enumerate(config.BEHAVIORS)}
    
    # Initial Matrix Chart (Static) - Unique Key
    matrix_df = pd.DataFrame(hsmm_engine.P, index=config.BEHAVIORS, columns=config.BEHAVIORS)
    fig_matrix = px.imshow(matrix_df, text_auto=".2f", color_continuous_scale="Blues", aspect="auto")
    st_matrix_chart.plotly_chart(fig_matrix, use_container_width=True, key="matrix_initial")

    while st.session_state.running:
        ret, frame = cap.read()
        if not ret:
            st.warning("End of stream.")
            st.session_state.running = False
            break

        # 1. Pipeline Execution
        detections = detector.detect(frame)
        monkey_count = len(detections)
        
        current_risk, current_behavior = 0.0, "None"
        debug_info, future_dist = None, np.zeros(5)

        if monkey_count > 0:
            det = detections[0]
            roi = detector.crop_roi(frame, det, padding=10)
            if roi.size > 0:
                frame_buffer.append(roi)
                
                # Inference
                cnn_probs = classifier.classify_sequence(list(frame_buffer))
                
                pose_kp = None
                if enable_pose and pose_estimator:
                    pose_kp = pose_estimator.estimate(roi)
                
                smoothed_state, debug_info = hsmm_engine.update(cnn_probs, pose_features=pose_kp)
                current_behavior = smoothed_state
                current_risk, future_dist = forecaster.forecast(smoothed_state, pose_features=pose_kp)
                
                # Visuals
                color = config.BEHAVIOR_COLORS.get(smoothed_state, (0, 255, 0))
                visualizer.draw_bbox(frame, det, label=f"{smoothed_state}", color=color)
                if pose_kp is not None:
                    visualizer.draw_skeleton(frame, pose_kp)
                
                # Resize if user changed inference image size (Optional visual check)
                # Note: Detector uses its own internal size, this is just for ROI visual if needed
                
                # Data Updates for Tabs
                t = time.time() - start_time
                unique_key_suffix = f"{int(t*100)}" # Unique ID for Plotly
                
                # Tab 1: Jitter
                if debug_info:
                    # Table
                    hsmm_display = pd.DataFrame([
                        {"Metric": "Raw Perception (CNN)", "Value": debug_info["raw_state"]},
                        {"Metric": "HSMM Smoothed", "Value": smoothed_state},
                        {"Metric": "Time Delay (Duration)", "Value": f"{debug_info['duration']} frames"},
                        {"Metric": "Switch Threshold", "Value": f"> {debug_info.get('min_threshold', 10)} frames"},
                        {"Metric": "Decision Action", "Value": debug_info.get("action", "Holding")}
                    ])
                    st_hsmm_table.dataframe(hsmm_display, hide_index=True, use_container_width=True)
                    
                    # Chart
                    new_rows = pd.DataFrame([
                        {"Time": t, "Code": state_to_int.get(debug_info["raw_state"], 0), "Source": "Raw"},
                        {"Time": t, "Code": state_to_int.get(smoothed_state, 0), "Source": "Stable"}
                    ])
                    st.session_state.jitter_history = pd.concat([st.session_state.jitter_history, new_rows]).tail(100)
                    if not st.session_state.jitter_history.empty:
                        st_jitter_chart.line_chart(st.session_state.jitter_history, x="Time", y="Code", color="Source", height=250)

                # Tab 2: Fusion
                if debug_info:
                    fusion_df = pd.DataFrame({
                        "Behavior": config.BEHAVIORS,
                        "CNN": debug_info["raw_cnn_probs"],
                        "Pose": debug_info["connected_pose_probs"] if enable_pose else [0.0]*5, # Handle disabled pose
                        "Fused": debug_info["fused_probs"]
                    }).melt(id_vars="Behavior", var_name="Source", value_name="Prob")
                    
                    fig_fusion = px.bar(fusion_df, x="Behavior", y="Prob", color="Source", barmode="group", height=300)
                    st_fusion_chart.plotly_chart(fig_fusion, use_container_width=True, key=f"fusion_{unique_key_suffix}")

                # Tab 3: Markov Prediction Chain
                trajectory = forecaster.predict_trajectory(smoothed_state, steps=5)
                
                # Visualizing the Chain
                if trajectory:
                    traj_df = pd.DataFrame(trajectory)
                    
                    # Formatting for display
                    st_pred_path.dataframe(
                        traj_df.style.format({
                            "Probability": "{:.1%}",
                            "Risk Contribution": "{:.2f}"
                        }).background_gradient(subset=["Probability"], cmap="Blues"),
                        use_container_width=True
                    )
                    
                    # String Summary for Alerts
                    path_steps = [f"{row['Predicted Behavior']}" for i, row in traj_df.iterrows()]
                else:
                    path_steps = ["N/A"]
                
                # Alert Logic
                if (current_risk > config.RISK_THRESHOLD or monkey_count >= 2) and enable_slack:
                    alert_msg = f"Behavior: {smoothed_state} | Risk: {current_risk:.2f}"
                    notifier.send_alert(alert_msg, frame, monkey_count=monkey_count, risk_score=current_risk)
                    
                    # Evidence Log
                    now = time.time()
                    if len(st.session_state.alert_evidence_full) == 0 or (now - st.session_state.alert_evidence_full[-1]['time'] > 5.0):
                         fname = f"evidence_{int(now)}.jpg"
                         cv2.imwrite(os.path.join(evidence_dir, fname), frame)
                         path_pred = " -> ".join(path_steps[:3])
                         
                         entry = {
                             "time": now,
                             "img": cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                             "msg": alert_msg,
                             "prediction": path_pred
                         }
                         st.session_state.alert_evidence_full.append(entry)
                         if len(st.session_state.alert_evidence_full) > 10: st.session_state.alert_evidence_full.pop(0)

        # UI Updates
        st_frame.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), use_container_width=True)
        # Update Gauge with key
        st_gauge.plotly_chart(create_risk_gauge(current_risk), use_container_width=True, key=f"gauge_{time.time()}")
        st_metric_count.metric("Monkey Count", monkey_count)
        st_metric_behavior.metric("Behavior", current_behavior)
        st_status.success("RUNNING")

        # Evidence Tab
        if st.session_state.alert_evidence_full:
            with st_evidence_gallery:
                recents = st.session_state.alert_evidence_full[-3:]
                cols = st.columns(3)
                for idx, ev in enumerate(recents):
                    with cols[idx]:
                        st.image(ev['img'], caption=f"{ev['msg']}\nPred: {ev['prediction']}")

    cap.release()

if __name__ == "__main__":
    run_app()
