import streamlit as st
import cv2
import numpy as np
import os
import yaml
import time
import collections
import pandas as pd
try:
    import plotly.express as px
except ImportError:
    st.error("❌ Fatal Error: 'plotly' not found. Please connect to the internet and restart the launcher.")
    st.stop()
import ncnn
import socket

# --- 🚀 Raspberry Pi 5 Optimization ---
# Configure NCNN to use all 4 cores of the Cortex-A76
ncnn.set_cpu_powersave(2) 
ncnn.set_omp_num_threads(4)

# --- 🛰️ Network Discovery Helper ---
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        # Fallback to hostname -I via shell if available, otherwise localhost
        try:
             import subprocess
             result = subprocess.check_output(['hostname', '-I']).decode('utf-8').strip().split(' ')[0]
             return result if result else "localhost"
        except:
             return "localhost"

# --- Local Module Imports ---
from modules.ncnn_detector import NCNNMonkeyDetector
from modules.ncnn_pose_estimator import NCNNPoseEstimator
from modules.ncnn_cnn_lstm_infer import NCNNCnnLstmInference
from modules.tracker import CentroidTracker
from modules.monkey_engine import MonkeyEngine
from modules.emission_fusion import fuse_emissions
from modules.markov_chain import MarkovChain
from modules.slack_notifier import SlackNotifier
from modules.data_logger import DataLogger

# --- Configuration ---
STATES = ["Aggression", "Feeding", "Grooming", "Transit", "Vigilance"]

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'modules/thresholds.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def main():
    st.set_page_config(page_title="Pi-Sentinel Deployment", layout="wide")
    
    # Header
    st.markdown("""
        <div style='text-align: center;'>
            <h1 style='color: #00ffaa;'>🛡️ Sentinel Behavioral AI</h1>
            <p style='font-size: 1.2em; color: #888;'>Raspberry Pi 5 Deployment Mode</p>
        </div>
    """, unsafe_allow_html=True)
    
    cfg = load_config()
    
    # Sidebar: Session Controls
    st.sidebar.markdown("### 💾 Session Control")
    if "logger" not in st.session_state:
        st.session_state.logger = DataLogger()
    logger = st.session_state.logger

    if st.sidebar.button("💾 Export & Save Session", use_container_width=True):
        if "engines" in st.session_state:
            path = logger.export_summary(st.session_state.engines)
            # Log the Markov Plan (Transition Matrix) for research
            logger.save_markov_plan(mc.get_transition_matrix(), STATES)
            st.sidebar.success(f"Session Saved: {path}")

    # Sidebar: Network ID & Connectivity
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🛰️ Network Information")
    local_ip = get_local_ip()
    st.sidebar.info(f"Access Dashboard at:\n**http://{local_ip}:8501**")
    
    # Sidebar: Slack Alerts
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📱 Phone Alerts (Slack)")
    enable_slack = st.sidebar.checkbox("Enable Slack Notifications", value=True)
    slack_token = st.sidebar.text_input("Bot Token (xoxb-...)", value="YOUR_SLACK_BOT_TOKEN_HERE", type="password")
    slack_channel = st.sidebar.text_input("Channel ID", value="C09FSRZHNKD")
    
    st.sidebar.markdown("---")
    conf_thresh = st.sidebar.slider("Detection Confidence", 0.1, 1.0, 0.45)
    risk_thresh = st.sidebar.slider("Action Risk Threshold", 0.1, 1.0, 0.75)
    
    # Initialize Components
    base_path = os.path.join(os.path.dirname(__file__), 'models')
    detector = NCNNMonkeyDetector(os.path.join(base_path, "monkey.ncnn.bin"))
    pose_estimator = NCNNPoseEstimator(os.path.join(base_path, "yolov8n_pose.ncnn.bin"))
    behavior_model = NCNNCnnLstmInference(os.path.join(base_path, "cnn_lstm.ncnn.bin"))
    
    notifier = SlackNotifier(webhook_url=slack_token, channel=slack_channel) if enable_slack else None
    
    mc = MarkovChain(STATES)
    if "tracker" not in st.session_state:
        st.session_state.tracker = CentroidTracker(max_disappeared=30)
    tracker = st.session_state.tracker
    
    if "engines" not in st.session_state:
        st.session_state.engines = collections.OrderedDict()

    # Shared state for alerts
    if "last_multi_alert" not in st.session_state:
        st.session_state.last_multi_alert = 0

    # Layout with Tabs
    tab_live, tab_arch = st.tabs(["🛡️ Live Dashboard", "🧠 System Architecture"])

    # --- Tab 2: System Architecture ---
    with tab_arch:
        st.title("System Architecture & Workflow")
        
        st.subheader("1. System Overview: From Sighting to Alert")
        st.image("assets/overview.png", caption="End-to-End Pipeline", use_column_width=True)
        
        st.divider()
        st.subheader("2. The Synergy Engine: Model Architecture")
        st.image("assets/model_architecture.jpg", caption="CNN-LSTM Hybrid Architecture", use_column_width=True)
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.image("assets/stage_a_cnn.png", caption="Stage A: Spatial Analysis (CNN)", use_column_width=True)
        with col_b:
            st.image("assets/stage_b_lstm.png", caption="Stage B: Temporal Analysis (BiLSTM)", use_column_width=True)
            
        st.divider()
        st.subheader("3. Decision Lifecycle")
        st.image("assets/prediction_lifecycle.jpg", caption="The Lifecycle of an AI Prediction", use_column_width=True)
        
        st.divider()
        st.subheader("4. Architecture Pipeline Diagram")
        st.graphviz_chart("""
            digraph G {
                rankdir=LR;
                node [shape=box, style=filled, fillcolor="#1e1e1e", fontcolor=white, fontname="Arial"];
                edge [color="#00ffaa", penwidth=2];
                bgcolor="transparent";
                
                subgraph cluster_0 {
                    label = "Input Layer";
                    fontcolor = white;
                    color = "#444";
                    style = dashed;
                    Cam [label="🎥 Camera Feed"];
                    Frame [label="🖼️ Frame Extraction"];
                }

                subgraph cluster_1 {
                    label = "Perception (Stage A)";
                    fontcolor = white;
                    color = "#444";
                    style = dashed;
                    YOLO [label="🐒 Monkey Detection\n(YOLOv8-NCNN)"];
                    Pose [label="🦴 Pose Estimation\n(YOLO-Pose)"];
                    Crop [label="✂️ ROI Cropping"];
                }

                subgraph cluster_2 {
                    label = "Behavior Analysis (Stage B)";
                    fontcolor = white;
                    color = "#444";
                    style = dashed;
                    Fusion [label="🧬 Emission Fusion\n(Visual + Kinetics)"];
                    CNNLSTM [label="🧠 CNN-LSTM Model\n(Behavior Classification)"];
                    HSMM [label="⏱️ HSMM Filter\n(Duration Logic)"];
                }
                
                subgraph cluster_3 {
                    label = "Risk & Action";
                    fontcolor = white;
                    color = "#444";
                    style = dashed;
                    Markov [label="🔮 Markov Projection\n(Future Intent)"];
                    Risk [label="⚖️ Risk Scoring"];
                    Alert [label="🚨 Slack Alert\n(Twilio/API)"];
                }

                Cam -> Frame;
                Frame -> YOLO;
                YOLO -> Pose [label="BBox"];
                YOLO -> Crop [label="BBox"];
                Crop -> CNNLSTM;
                Pose -> Fusion [label="Keypoints"];
                CNNLSTM -> Fusion [label="Visual Probs"];
                Fusion -> HSMM [label="Fused Obs"];
                HSMM -> Markov [label="Current State"];
                Markov -> Risk [label="Future State"];
                Risk -> Alert [label="High Risk"];
            }
        """)

    # --- Tab 1: Live Dashboard ---
    with tab_live:
        col_main, col_stats = st.columns([2, 1])
        
        with col_main:
            st_frame = st.empty()
            st_timeline = st.empty()
            st_prediction_bottom = st.empty() # Moved to bottom

        with col_stats:
            st.markdown("### 📊 Active Analysis")
            st_results_table = st.empty() # Static table for all results
        st_track_list = st.sidebar.empty()

    cap = cv2.VideoCapture(0)
    FPS_AVG = collections.deque(maxlen=10)
    
    while True:
        start_time = time.time()
        ret, frame = cap.read()
        if not ret: break
        
        # 1. Pipeline
        detections = detector.detect(frame)
        detections = [d for d in detections if d[4] >= conf_thresh]
        monkey_count = len(detections)
        
        track_rects = [d[:4] for d in detections]
        tracked_objects = tracker.update(track_rects)
        
        # Cleanup
        active_ids = set(tracked_objects.keys())
        for tid in list(st.session_state.engines.keys()):
            if tid not in active_ids: del st.session_state.engines[tid]
            
        annotated = frame.copy()
        current_risk_max = 0.0
        primary_id = None
        
        # Process Tracks
        for track_id, rect in tracked_objects.items():
            if primary_id is None: primary_id = track_id
            x1, y1, x2, y2 = rect
            
            if track_id not in st.session_state.engines:
                st.session_state.engines[track_id] = MonkeyEngine(track_id, STATES, cfg['durations'], mc.get_transition_matrix(), cfg['risk_weights'])
            eng = st.session_state.engines[track_id]
            
            # Inference
            kpts = pose_estimator.estimate(frame, rect)
            eng.qt = eng.pfe.update(kpts)
            eng.q_probs = eng.pfe.compute_probabilities(eng.qt)
            
            roi = frame[int(y1):int(y2), int(x1):int(x2)]
            if roi.size > 0:
                p_probs = behavior_model.infer(roi, buffer=eng.cnn_buffer)
                if p_probs is not None: eng.p_probs = p_probs

            # Fusion
            _, eng.fused_probs = fuse_emissions(eng.p_probs, eng.q_probs)
            s_idx, eng.alpha = eng.decoder.decode(eng.fused_probs)
            eng.curr_state = STATES[s_idx]
            
            # Prediction Logic
            eng.current_risk = eng.risk_scorer.compute_risk(eng.alpha, eng.qt, horizon_n=0)
            eng.future_risk = eng.risk_scorer.compute_risk(eng.alpha, eng.qt, horizon_n=15) # 0.5s projection
            
            current_risk_max = max(current_risk_max, eng.current_risk)
            eng.update_timeline(eng.curr_state, time.time())
            
            # Log Data
            logger.log_record(eng.get_log_record(time.time()))
            
            # Drawing
            color = (0, 0, 255) if eng.current_risk > risk_thresh else (0, 255, 120)
            cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
            cv2.putText(annotated, f"M-{track_id}: {eng.curr_state}", (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # High Risk Alert
            if notifier and eng.current_risk > risk_thresh:
                now = time.time()
                if not hasattr(eng, 'last_alert'): eng.last_alert = 0
                if (now - eng.last_alert) > 15.0:
                    msg = f"❗ *High Risk (ID-{track_id})*\nState: {eng.curr_state}\nConfidence: {eng.current_risk:.2f}"
                    notifier.send_alert(msg, image=annotated)
                    eng.last_alert = now
                    logger.save_evidence(annotated, f"risk_M{track_id}_{int(now)}.jpg")

        # Multi-Monkey Alert (count >= 2)
        if notifier and monkey_count >= 2:
            now = time.time()
            if (now - st.session_state.last_multi_alert) > 20.0:
                # Describe what all monkeys are doing
                summary_list = [f"M-{tid}: {eng.curr_state}" for tid, eng in st.session_state.engines.items() if tid in active_ids]
                summary_str = "\n".join(summary_list)
                msg = f"🚨 *Multi-Monkey Detected! ({monkey_count})*\n*Activities:*\n{summary_str}"
                
                notifier.send_alert(msg, image=annotated)
                st.session_state.last_multi_alert = now
                logger.save_evidence(annotated, f"multi_{int(now)}.jpg")

        # FPS calculation
        FPS_AVG.append(1.0 / (time.time() - start_time))
        avg_fps = sum(FPS_AVG) / len(FPS_AVG)
        cv2.putText(annotated, f"FPS: {avg_fps:.1f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # UI Updates
        st_frame.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))
        
        # 1. Global Results Table (Static but Data Relevant)
        if active_ids:
            res_data = []
            for tid in active_ids:
                e = st.session_state.engines[tid]
                res_data.append({
                    "ID": f"M-{tid}",
                    "State": e.curr_state,
                    "Current Risk": f"{e.current_risk:.2f}",
                    "Future Intent": f"{e.future_risk:.2f}"
                })
            st_results_table.table(pd.DataFrame(res_data))
        else:
            st_results_table.info("Waiting for monkey detection...")

        # 2. Prediction Meter (Bottom Section)
        if primary_id:
            eng = st.session_state.engines[primary_id]
            f_color = "red" if eng.future_risk > risk_thresh else "orange" if eng.future_risk > 0.4 else "#00ffaa"
            st_prediction_bottom.markdown(f"""
                <div style='background: #1e1e1e; padding: 20px; border-radius: 15px; border-left: 10px solid {f_color}; margin-top: 20px;'>
                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                        <div>
                            <h2 style='margin:0; color: white;'>🔮 Future Intent Forecast</h2>
                            <p style='margin:0; color: #888;'>Proactive Behavioral Analysis for ID: <b>M-{primary_id}</b></p>
                        </div>
                        <div style='text-align: right;'>
                            <span style='font-size: 3em; font-weight: bold; color: {f_color};'>{eng.future_risk:.2f}</span><br>
                            <span style='color: #888;'>Projected Escalation (0.5s)</span>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        # 3. HSMM Timeline (Gantt)
        if primary_id and st.session_state.engines[primary_id].state_timeline:
            eng = st.session_state.engines[primary_id]
            df = pd.DataFrame(eng.state_timeline)
            df['start_dt'] = pd.to_datetime(df['start'], unit='s')
            df['end_dt'] = pd.to_datetime(df['end'], unit='s')
            fig = px.timeline(df, x_start="start_dt", x_end="end_dt", y="state", color="state", 
                             template="plotly_dark",
                             title=f"Behavioral History (M-{primary_id})")
            fig.update_layout(height=250, margin=dict(l=0,r=0,t=40,b=0), showlegend=False)
            # Removed 'key' to avoid StreamlitDuplicateElementKey collisions in high-speed loop
            st_timeline.plotly_chart(fig, use_container_width=True)

if __name__ == "__main__":
    main()
