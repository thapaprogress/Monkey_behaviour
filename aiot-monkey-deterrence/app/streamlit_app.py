import streamlit as st
import cv2
import numpy as np
import sys
import os
import yaml
import time
import collections
import pandas as pd
import tempfile
import plotly.graph_objects as go
import plotly.express as px
import requests
from dotenv import load_dotenv

# Load env vars at module level
load_dotenv()

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# --- Module Imports ---
# --- Module Imports ---
from detection.yolov8_detector import MonkeyDetector
from pose.yolo_pose_estimator import PoseEstimator
from behavior.cnn_lstm_infer import CNNLSTMInference
# NCNN Imports
try:
    from detection.ncnn_detector import NCNNMonkeyDetector
    from pose.ncnn_pose_estimator import NCNNPoseEstimator
    from behavior.ncnn_cnn_lstm_infer import NCNNCnnLstmInference
    NCNN_AVAILABLE = True
except ImportError:
    NCNN_AVAILABLE = False

from pose.pose_features import PoseFeatureExtractor
from fusion.emission_fusion import fuse_emissions
from temporal.markov_chain import MarkovChain
from temporal.hsmm import HSMM
from temporal.online_decoder import OnlineDecoder
from temporal.risk_scoring import RiskScorer
from temporal.tracker import CentroidTracker
from event_logging.local_logger import LocalLogger
from alerts.slack_notifier import SlackNotifier

# --- Monkey Engine for Multi-Tracking ---
class MonkeyEngine:
    def __init__(self, track_id, states, durations, trans_mat, risk_weights):
        self.track_id = track_id
        self.states = states
        self.pfe = PoseFeatureExtractor()
        self.hsmm = HSMM(states, durations, trans_mat)
        self.decoder = OnlineDecoder(self.hsmm)
        self.risk_scorer = RiskScorer(self.hsmm.alpha, trans_mat, risk_weights)
        
        # State buffers
        self.cnn_buffer = []
        self.qt_history = collections.deque(maxlen=100)
        self.state_timeline = []
        self.last_state_record = None
        
        # Latest Analysis Results
        self.curr_state = "Scanning..."
        self.current_disk = 0.0
        self.alpha = np.ones(len(states)) / len(states)
        self.fused_probs = self.alpha.copy()
        self.p_probs = self.alpha.copy() # Visual
        self.q_probs = self.alpha.copy() # Pose
        self.qt = np.zeros(48)
        self.current_risk = 0.0

    def update_timeline(self, state_name, current_time):
        if self.last_state_record and self.last_state_record['state'] == state_name:
            self.last_state_record['end'] = current_time
            self.last_state_record['duration'] = current_time - self.last_state_record['start']
        else:
            new_record = {
                'state': state_name,
                'start': current_time,
                'end': current_time,
                'duration': 0.0
            }
            self.state_timeline.append(new_record)
            self.last_state_record = new_record
            if len(self.state_timeline) > 50:
                self.state_timeline.pop(0)

# --- Page Config ---
st.set_page_config(
    page_title="Sentinel: Research Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Constants & Config ---
STATES = ["Aggression", "Feeding", "Grooming", "Transit", "Vigilance"]
STATE_TO_INT = {name: i for i, name in enumerate(STATES)}

def load_config():
    # Use the robust config loader from utils
    try:
        from utils.config_loader import load_system_config
        return load_system_config()
    except ImportError:
        # Fallback if utils not found (e.g. running from wrong dir)
        config_path = os.path.join(os.path.dirname(__file__), '../config/thresholds.yaml')
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)

# --- Styling ---
st.markdown("""
<style>
    /* Dark Theme Professional Overrides - SWITCHED TO LIGHT */
    .reportview-container { background: #ffffff; }
    .stApp { background-color: #ffffff; }
    
    /* Metrics Cards */
    div[data-testid="stMetricValue"] { font-size: 24px; color: #00CC96; }
    div[data-testid="stMetricLabel"] { font-size: 14px; color: #31333F; }
    
    /* Custom Steps */
    .step-container {
        display: flex;
        justify-content: space-between;
        margin-bottom: 25px;
        padding: 15px;
        background: #f0f2f6;
        border-radius: 12px;
        border: 1px solid #d1d5db;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .step {
        text-align: center;
        color: #555;
        font-weight: 600;
        font-size: 0.85em;
        flex: 1;
    }
    .step.active { color: #008f68; text-shadow: none; font-weight: 700; }
    .arrow { color: #999; align-self: center; padding: 0 10px; }
    
    /* Headers */
    h1 { font-family: 'Helvetica Neue', sans-serif; font-weight: 700; color: #0e1117; }
    h3 { color: #00CC96 !important; border-bottom: 2px solid #f0f2f6; padding-bottom: 10px; }
    
    /* Tables */
    div[data-testid="stTable"] { font-size: 0.9em; }
</style>
""", unsafe_allow_html=True)

# --- Helpers ---
def create_risk_gauge(risk_score):
    color = "#00CC96" if risk_score < 0.5 else "#FFA15A" if risk_score < 0.8 else "#EF553B"
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = risk_score * 100,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Aggression Risk %", 'font': {'size': 18, 'color': "black"}},
        number = {'suffix': "%", 'font': {'color': color, 'size': 40}},
        gauge = {
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#ccc"},
            'bar': {'color': color, 'thickness': 0.8},
            'bgcolor': "#f0f2f6",
            'borderwidth': 0,
            'steps': [
                {'range': [0, 100], 'color': "#e6e6e6"} # Background track
            ],
        }
    ))
    fig.update_layout(height=220, margin=dict(l=20, r=20, t=50, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'color': "black"})
    return fig

def apply_privacy_mask(image, rects):
    """
    Blurs background, keeping detection rects clear.
    rects: list of [x1, y1, x2, y2]
    """
    try:
        h, w = image.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        
        for r in rects:
            x1, y1, x2, y2 = map(int, r[:4])
            # Add padding
            pad = 20
            x1 = max(0, x1 - pad)
            y1 = max(0, y1 - pad)
            x2 = min(w, x2 + pad)
            y2 = min(h, y2 + pad)
            cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
            
        blurred = cv2.GaussianBlur(image, (99, 99), 30)
        mask_3c = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        
        # Combine
        return np.where(mask_3c > 0, image, blurred)
    except Exception as e:
        print(f"Privacy Mask Error: {e}")
        return image

def create_markov_chain_viz(curr_state, trans_matrix):
    """
    Visualizes the transition probabilities from the current state to all others.
    """
    curr_idx = STATE_TO_INT.get(curr_state, 0)
    probs = trans_matrix[curr_idx]
    
    # Sort for better visual
    sorted_indices = np.argsort(probs)[::-1]
    sorted_probs = probs[sorted_indices]
    sorted_labels = np.array([STATES[i] for i in sorted_indices])
    
    # Filter out very low probs
    mask = sorted_probs > 0.01
    
    fig = px.bar(
        x=sorted_probs[mask], 
        y=sorted_labels[mask], 
        orientation='h',
        labels={'x': 'Transition Probability', 'y': 'Next Likely State'},
        title=f"Predicted Next Actions from '{curr_state}'",
        text_auto='.1%',
        color=sorted_probs[mask],
        color_continuous_scale="Viridis"
    )
    fig.update_layout(
        yaxis={'categoryorder':'total ascending'}, 
        plot_bgcolor='rgba(0,0,0,0)', 
        paper_bgcolor='rgba(0,0,0,0)',
        font_color="black",
        height=250,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

def main():
    st.title("🛡️ Sentinel: Autonomous Monkey Deterrence")

    # --- System Overview Gallery ---
    assets_dir = os.path.join(os.path.dirname(__file__), 'assets')
    with st.expander("📖 System Overview & Architecture", expanded=False):
        st.write("### 🖼️ System Workflow Gallery")
        
        # Row 1
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.image(os.path.join(assets_dir, "a.png"), caption="System Concept", use_container_width=True)
        with c2: st.image(os.path.join(assets_dir, "b.png"), caption="Hardware Setup", use_container_width=True)
        with c3: st.image(os.path.join(assets_dir, "c.png"), caption="Data Pipeline", use_container_width=True)
        with c4: st.image(os.path.join(assets_dir, "d.png"), caption="AI Model", use_container_width=True)
        
        # Row 2
        c5, c6, c7, c8 = st.columns(4)
        with c5: st.image(os.path.join(assets_dir, "e.png"), caption="Training Process", use_container_width=True)
        with c6: st.image(os.path.join(assets_dir, "f.png"), caption="Inference Engine", use_container_width=True)
        with c7: st.image(os.path.join(assets_dir, "g.png"), caption="Risk Analysis", use_container_width=True)
        with c8: st.image(os.path.join(assets_dir, "h.png"), caption="Alert System", use_container_width=True)
    
    st.markdown("""
    <div class="step-container">
        <div class="step active">📡 1. Perception<br><span style="font-size:0.8em">YOLOv8 + Pose</span></div>
        <div class="arrow">➔</div>
        <div class="step active">🧠 2. Behavior Net<br><span style="font-size:0.8em">CNN-LSTM</span></div>
        <div class="arrow">➔</div>
        <div class="step active">🧬 3. Intelligent Engine<br><span style="font-size:0.8em">HSMM + Fusion</span></div>
        <div class="arrow">➔</div>
        <div class="step active">🔮 4. Forecasting<br><span style="font-size:0.8em">Markov Chain</span></div>
    </div>
    """, unsafe_allow_html=True)

    # --- Sidebar ---
    with st.sidebar:
        st.header("🔧 System Config")
        
        # Source Selection (not in expander - always visible)
        st.subheader("📹 Source")
        input_source = st.selectbox("Device", ["Webcam", "Video Upload"], label_visibility="collapsed")
        video_path = None
        if input_source == "Video Upload":
            uploaded_file = st.file_uploader("Select File", type=['mp4', 'avi'])
            if uploaded_file:
                tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') 
                tfile.write(uploaded_file.read())
                video_path = tfile.name
        
        st.markdown("---")
        
        # AI Models Section (Expandable)
        # AI Models Section (Expandable)
        with st.expander("🤖 AI Models", expanded=True):
            system_mode = st.selectbox("System Mode", ["Standard (Pt/ONNX)", "NCNN (Fast)"], 
                                      help="Select inference engine backend")
            use_ncnn = "NCNN" in system_mode
            
            show_transition_matrix = st.checkbox("Show Transition Matrix", value=True)
            
            if use_ncnn:
                st.info("Using high-performance NCNN backend")
                detection_model = "monkey.ncnn.bin"
                behavior_model = "cnn_lstm.ncnn.bin"
                pose_model = "yolov8n_pose.ncnn.bin"
            else:
                st.info("Using standard PyTorch/ONNX backend")
                detection_model = "monkey.pt"
                behavior_model = "cnn-lstm.onnx"
                pose_model = "yolov8n-pose.pt"

        
        # Inference Settings (Expandable)
        with st.expander("⚙️ Inference Settings", expanded=True):
            cfg = load_config()
            
            # Confidence Threshold
            conf_thresh = st.slider("Conf Thres", 0.0, 1.0, cfg.get('min_detection_conf', 0.5), 0.01, 
                                   help="Minimum confidence for detections")
            
            # Risk Threshold
            risk_thresh = st.slider("Risk Thres", 0.0, 1.0, cfg.get('alert_threshold', 0.75), 0.01,
                                   help="Alert threshold for risk score")
            
            # Inference Size with +/- buttons
            st.markdown("**Inference Size**")
            col1, col2, col3 = st.columns([3, 1, 1])
            
            # Initialize inference size in session state
            if 'inference_size' not in st.session_state:
                st.session_state.inference_size = 640
            
            inference_sizes = [320, 416, 640, 1280]
            
            with col1:
                inference_size = st.selectbox(
                    "Size", 
                    inference_sizes,
                    index=inference_sizes.index(st.session_state.inference_size),
                    label_visibility="collapsed"
                )
                st.session_state.inference_size = inference_size
            
            with col2:
                if st.button("➖", use_container_width=True):
                    current_idx = inference_sizes.index(st.session_state.inference_size)
                    if current_idx > 0:
                        st.session_state.inference_size = inference_sizes[current_idx - 1]
                        st.rerun()
            
            with col3:
                if st.button("➕", use_container_width=True):
                    current_idx = inference_sizes.index(st.session_state.inference_size)
                    if current_idx < len(inference_sizes) - 1:
                        st.session_state.inference_size = inference_sizes[current_idx + 1]
                        st.rerun()
        
        # Pose Estimation (Expandable)
        with st.expander("🦴 Pose Estimation", expanded=True):
            enable_pose = st.checkbox("Enable Pose Estimation", value=True)
            show_skeleton = st.checkbox("Show Skeleton Overlay", value=False)
            pose_conf_thresh = st.slider("Pose Confidence", 0.0, 1.0, cfg.get('min_pose_conf', 0.5), 0.01,
                                        help="Minimum confidence for pose keypoints")
        
        # Slack Notifications (Expandable)
        with st.expander("📢 Slack Notifications", expanded=False):
            enable_slack = st.checkbox("Enable Slack", value=False)
            # Load defaults from env
            env_token = os.getenv("SLACK_BOT_TOKEN", "")
            env_channel = os.getenv("SLACK_CHANNEL_ID", "")
            
            slack_token = st.text_input("Bot Token (xoxb-...)", 
                                       value=env_token, 
                                       type="password",
                                       help="Loaded from .env if available")
            slack_channel = st.text_input("Channel ID", value=env_channel)
        
        # Tracker & Track Selection
        st.markdown("---")
        st.subheader("🎯 Tracking")
        if "engines" in st.session_state and st.session_state.engines:
            options = list(st.session_state.engines.keys())
            st_sel = st.selectbox("Focus ID", options, 
                                                            index=0 if st.session_state.get('selected_track') not in options else options.index(st.session_state.selected_track))
            st.session_state.selected_track = st_sel
        else:
            st.info("No active tracks")
            st.session_state.selected_track = None
        
        # Control Buttons
        st.markdown("---")
        col_btn1, col_btn2 = st.columns(2)
        start_btn = col_btn1.button("▶ START", type="primary", use_container_width=True)
        stop_btn = col_btn2.button("⏹ STOP", use_container_width=True)
        
        # Transition Matrix Display (if enabled)
        if show_transition_matrix:
            st.markdown("---")
            st.markdown("**🔄 Transition Matrix**")
            st_transition_matrix_sidebar = st.empty()
        
        pass


    # --- Layout ---
    col1, col2 = st.columns([0.65, 0.35], gap="large") # More balanced split

    with col1:
        st.markdown("### 🎥 Live Analysis")
        st_frame = st.image([], width=800) # Placeholder
        
        st.markdown("---")
        st.markdown("### 🔗 Behaviour Chain & Risk")
        st_behavior_chain = st.empty()
        
        st.markdown("### 📊 Multi-Factor Risk Dynamics")
        st_multifactor_risk = st.empty()
        
        st.markdown("---")
        st.markdown("### 🌊 Data Streams")
        st_data_stream = st.empty()

    with col2:
        st.markdown("### 📊 Real-Time Metrics")
        st_gauge = st.empty()
        
        col_m1, col_m2 = st.columns(2)
        st_metric_behavior = col_m1.empty()
        st_metric_risk = col_m2.empty()
        
        st.markdown("#### 🔬 Research Data")
        tab_details, tab_markov, tab_evidence, tab_logic = st.tabs(["📝 Details", "🔮 Prediction", "📸 Evidence", "🧠 Logic & Novelty"])

    # Placeholders inside tabs to be updated in loop
    with tab_details:
        st_hsmm_table = st.empty()
        st_fusion_chart = st.empty()

    with tab_logic:
        st.markdown("### System Architecture (Novelty)")
        st.markdown("Based on **Behavioral Report**: The pipeline integrates generic detection with specific behavioral forecasting.")
        st.graphviz_chart("""
            digraph G {
                rankdir=LR;
                node [shape=box, style=filled, fillcolor="#f0f2f6", fontname="Helvetica"];
                
                Input [label="Input Frame", fillcolor="#e6f3ff"];
                YOLO [label="YOLOv8\n(Detection)", fillcolor="#ffe6cc"];
                Pose [label="Pose Estimator\n(DeeperCut Inspired)", fillcolor="#ffe6cc"];
                CNNLSTM [label="CNN-LSTM\n(Behavior Class)", fillcolor="#ffe6cc"];
                Fusion [label="Fusion Engine\n(Emissions)", fillcolor="#d5e8d4"];
                HSMM [label="HSMM + Markov\n(Forecasting)", fillcolor="#d5e8d4", penwidth=2, color="#009900"];
                Action [label="Alert/Deterrence", fillcolor="#f8cecc"];
                
                Input -> YOLO;
                YOLO -> Pose [label="BBox"];
                YOLO -> CNNLSTM [label="ROI"];
                Pose -> Fusion [label="Keypoints"];
                CNNLSTM -> Fusion [label="Probs"];
                Fusion -> HSMM [label="Smoothed"];
                HSMM -> Action [label="Risk > Thresh"];
            }
        """)
        st.info("**Core Novelty**: The integration of HSMM (Green) allows us to predict behavior steps ahead, not just react to the current frame.")
    
    with tab_markov:
        st_markov_table = st.empty()
        st_markov_viz = st.empty()
        st_pred_text = st.empty()
        st.markdown("---")
        st.markdown("**HSMM State Timeline**")
        st_hsmm_timeline = st.empty()
    
    with tab_evidence:
        st_evidence_gallery = st.empty()

    # --- Engine Logic ---
    if "running" not in st.session_state:
        st.session_state.running = False
        st.session_state.evidence = []
        st.session_state.hsmm_history = []  # Track HSMM discrete states with duration
        st.session_state.last_state_record = None # Helper for duration tracking
        st.session_state.behavior_chain_history = []  # Track behavior chains for visualization
        st.session_state.keypoint_history = collections.deque(maxlen=100)  # Track raw keypoint data streams

    if start_btn:
        st.session_state.running = True
        st.session_state.evidence = [] # Reset on new run
        st.session_state.hsmm_history = []  # Reset timeline
        st.session_state.last_state_record = None
        st.session_state.behavior_chain_history = []  # Reset behavior chain
    
    if stop_btn:
        st.session_state.running = False

    if not st.session_state.running:
        st_frame.info("System Standby. Click START in sidebar.")
        return

    # Load Models
    # Load Models
    base_path = os.path.join(os.path.dirname(__file__), '../models')
    
    # 1. Detection Model
    try:
        if use_ncnn:
            st.toast(f"Loading NCNN Detector ({detection_model})...", icon="🚀")
            target_size = st.session_state.get('inference_size', 640)
            detector = NCNNMonkeyDetector(os.path.join(base_path, detection_model), target_size=target_size)
        else:
            st.toast(f"Loading Standard Detector ({detection_model})...", icon="🐢")
            detector = MonkeyDetector(os.path.join(base_path, detection_model))
    except Exception as e:
        st.error(f"Failed to load Detection Model: {e}")
        return

    # 2. Pose Model (Optional Fallback)
    pose_estimator = None
    if enable_pose:
        try:
            if use_ncnn:
                pose_estimator = NCNNPoseEstimator(os.path.join(base_path, pose_model), target_size=target_size)
            else:
                pose_estimator = PoseEstimator(os.path.join(base_path, pose_model))
        except Exception as e:
            st.warning(f"Pose Model failed to load (Proceeding without pose): {e}")
            enable_pose = False

    # 3. Behavior Model
    try:
        if use_ncnn:
            behavior_model_obj = NCNNCnnLstmInference(os.path.join(base_path, behavior_model))
        else:
            behavior_model_obj = CNNLSTMInference(os.path.join(base_path, behavior_model))
    except Exception as e:
        st.error(f"Failed to load Behavior Model: {e}")
        return

    # Init
    if "last_mode" not in st.session_state:
        st.session_state.last_mode = use_ncnn
    
    if st.session_state.last_mode != use_ncnn:
        st.session_state.engines = {}
        st.session_state.tracker = CentroidTracker(max_disappeared=30)
        st.session_state.last_mode = use_ncnn
        st.sidebar.info("Model Backend Switched: Resetting Analytics Engine")

    mc = MarkovChain(STATES)
    if "tracker" not in st.session_state:
        st.session_state.tracker = CentroidTracker(max_disappeared=30)
    else:
        # Migration check: if tracker contains old data (numpy arrays instead of dicts), reset it
        if st.session_state.tracker.objects and not isinstance(next(iter(st.session_state.tracker.objects.values())), dict):
            st.session_state.tracker = CentroidTracker(max_disappeared=30)
            
    tracker = st.session_state.tracker
    
    if "engines" not in st.session_state:
        st.session_state.engines = {}
        
    notifier = SlackNotifier(webhook_url=slack_token, channel=slack_channel)

    cap = cv2.VideoCapture(0) if input_source == "Webcam" else cv2.VideoCapture(video_path)
    if not cap.isOpened():
        st.error("Cannot open video source.")
        return

    while st.session_state.running:
        ret, frame = cap.read()
        if not ret:
            st.warning("Video Ended.")
            st.session_state.running = False
            break

        # -- PIPELINE --
        detections = detector.detect(frame)
        detections = [d for d in detections if d[4] >= conf_thresh]
        
        # Tracking
        track_rects = [d[:4] for d in detections]
        tracked_objects = tracker.update(track_rects)
        
        # Cleanup stale engines
        active_ids = set(tracked_objects.keys())
        for tid in list(st.session_state.engines.keys()):
            if tid not in active_ids:
                del st.session_state.engines[tid]
        
        annotated = frame.copy()
        current_time = time.time()
        
        # Analysis results for the "Selected" or "Primary" monkey
        primary_eng = None
        
        # Process Tracked Monkeys
        for track_id, rect in tracked_objects.items():
            x1, y1, x2, y2 = rect
            
            # Engine Update
            if track_id not in st.session_state.engines:
                st.session_state.engines[track_id] = MonkeyEngine(track_id, STATES, cfg['durations'], mc.get_transition_matrix(), cfg['risk_weights'])
            eng = st.session_state.engines[track_id]
            
            # 1. Pose
            if pose_estimator:
                kpts = pose_estimator.estimate(frame, [x1, y1, x2, y2])
                eng.qt = eng.pfe.update(kpts)
                eng.q_probs = eng.pfe.compute_probabilities(eng.qt)
                if kpts is not None:
                    # Draw Skeleton with ID
                    cv2.putText(annotated, f"ID:{track_id}", (int(x1), int(y1)-35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    for k in kpts:
                        if k[2] > pose_conf_thresh:
                            cv2.circle(annotated, (int(k[0]), int(k[1])), 4, (0, 255, 0), -1)
                    if show_skeleton:
                        skel = [(0,1),(0,2),(1,3),(2,4),(5,6),(5,7),(7,9),(6,8),(8,10),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16)]
                        for p1, p2 in skel:
                            if kpts[p1,2]>pose_conf_thresh and kpts[p2,2]>pose_conf_thresh:
                                cv2.line(annotated, (int(kpts[p1,0]), int(kpts[p1,1])), (int(kpts[p2,0]), int(kpts[p2,1])), (0,255,255), 2)
            else:
                eng.q_probs = np.ones(5)/5.0

            # 2. Behavior (CNN-LSTM)
            roi = frame[int(y1):int(y2), int(x1):int(x2)]
            if roi.size > 0:
                p_probs = behavior_model_obj.infer(roi, buffer=eng.cnn_buffer)
                if p_probs is not None: eng.p_probs = p_probs

            # 3. Decision (HSMM Fusion)
            yt, eng.fused_probs = fuse_emissions(eng.p_probs, eng.q_probs)
            s_idx, eng.alpha = eng.decoder.decode(eng.fused_probs)
            eng.curr_state = STATES[s_idx]
            eng.current_risk = eng.risk_scorer.compute_risk(eng.alpha, eng.qt)
            
            eng.update_timeline(eng.curr_state, current_time)
            eng.qt_history.append(eng.qt)

            # Draw Annotation
            color = (0, 255, 120) if eng.current_risk < 0.5 else (0, 165, 255) if eng.current_risk < 0.8 else (0, 0, 255)
            cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
            cv2.putText(annotated, f"M-{track_id}: {eng.curr_state}", (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        # UI Mapping for Focused results
        monkey_count = len(tracked_objects)
        
        # Focus on selected ID or first available
        sel_id = st.session_state.get('selected_track')
        if sel_id in st.session_state.engines:
            primary_eng = st.session_state.engines[sel_id]
        elif st.session_state.engines:
            primary_eng = list(st.session_state.engines.values())[0]
            st.session_state.selected_track = primary_eng.track_id
        
        if primary_eng:
            curr_state = primary_eng.curr_state
            current_risk = primary_eng.current_risk
            qt = primary_eng.qt
            q_probs_disp = primary_eng.q_probs
            p_probs_disp = primary_eng.p_probs
            alpha = primary_eng.alpha
            
            # Update Global Histories for Viz (if needed)
            velocity = np.linalg.norm(qt[:6]) * 10 if qt is not None else 0.0
            pose_conf_str = f"H:{np.argmax(q_probs_disp)}:{np.max(q_probs_disp):.2f}"
            
            # Chain logic
            recent_recs = primary_eng.state_timeline[-3:] if len(primary_eng.state_timeline) >= 1 else []
            chain_str = " ➞ ".join([r['state'] for r in recent_recs]) if recent_recs else curr_state
            
            chain_data = {
                'id': primary_eng.track_id,
                'chain': chain_str,
                'velocity': velocity,
                'pose': pose_conf_str,
                'risk': current_risk,
                'cnn_conf': np.max(p_probs_disp),
                'pose_conf': np.max(q_probs_disp),
                'state': curr_state
            }
            if not st.session_state.behavior_chain_history or st.session_state.behavior_chain_history[-1]['chain'] != chain_str:
                st.session_state.behavior_chain_history.append(chain_data)
                if len(st.session_state.behavior_chain_history) > 10: st.session_state.behavior_chain_history.pop(0)
            else:
                st.session_state.behavior_chain_history[-1] = chain_data
                
        else:
            curr_state = "Scanning..."
            current_risk = 0.0
            qt = np.zeros(14)
            q_probs_disp = p_probs_disp = alpha = np.ones(5)/5.0

        # --- Alert Logic: Multi-Monkey Detection ---
        # Trigger alert when 2 or more monkeys detected
        if monkey_count >= 2:
            cv2.putText(annotated, f"ALERT: {monkey_count} MONKEYS DETECTED!", (50, 50), 
                       cv2.FONT_HERSHEY_DUPLEX, 1, (0, 0, 255), 3)
            
            # Capture Evidence
            now = time.time()
            last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
            
            if (now - last_time) > 5.0:  # 5-second cooldown
                # Privacy Masking
                safe_frame = apply_privacy_mask(annotated, list(tracked_objects.values()))
                ev_img = cv2.cvtColor(safe_frame, cv2.COLOR_BGR2RGB)
                st.session_state.evidence.append({
                    'time': now, 
                    'img': ev_img, 
                    'risk': current_risk,
                    'count': monkey_count
                })
                # Trim to keep last 10
                if len(st.session_state.evidence) > 10: 
                    st.session_state.evidence.pop(0)

                # Slack Alert with Image
                if enable_slack:
                    msg = f"🚨 MULTI-MONKEY ALERT!\n\nMonkeys Detected: {monkey_count}\nBehavior: {curr_state}\nRisk Score: {current_risk:.2f}"
                    notifier.send_alert(msg, image=annotated)
        
        # Also capture high-risk single monkey events
        elif monkey_count == 1 and current_risk > risk_thresh:
            cv2.putText(annotated, f"HIGH RISK: {current_risk:.2f}", (50, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
            
            now = time.time()
            last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
            
            if (now - last_time) > 5.0:
                # Privacy Masking
                safe_frame = apply_privacy_mask(annotated, list(tracked_objects.values()))
                ev_img = cv2.cvtColor(safe_frame, cv2.COLOR_BGR2RGB)
                st.session_state.evidence.append({
                    'time': now, 
                    'img': ev_img, 
                    'risk': current_risk,
                    'count': 1
                })
                if len(st.session_state.evidence) > 10: 
                    st.session_state.evidence.pop(0)

        # --- UI Updates ---
        st_frame.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), width='stretch')
        st_gauge.plotly_chart(create_risk_gauge(current_risk), width='stretch', key=f"g_{time.time()}")
        
        st_metric_behavior.metric("Detected State", curr_state)
        st_metric_risk.metric("Risk Score", f"{current_risk:.2f}")
        
        # Update Transition Matrix in Sidebar (if enabled)
        if show_transition_matrix:
            trans_matrix = mc.get_transition_matrix()
            trans_df = pd.DataFrame(trans_matrix, index=STATES, columns=STATES)
            # Create compact styled dataframe
            styled_trans = trans_df.style.format("{:.2f}").background_gradient(cmap="YlOrRd", axis=None)
            st_transition_matrix_sidebar.dataframe(styled_trans, height=200)

        # Tab: Details
        # Show Top Pose Signal if available
        pose_signal = "N/A"
        if q_probs_disp is not None:
             pose_signal = STATES[np.argmax(q_probs_disp)]
        
        # Details Table
        details_df = pd.DataFrame([
            {"Metric": "Visual Signal (CNN)", "Value": STATES[np.argmax(p_probs_disp)] if p_probs_disp is not None else "Waiting..."},
            {"Metric": "Pose Signal (YOLO)", "Value": pose_signal},
            {"Metric": "Fused Decision (HSMM)", "Value": curr_state},
            {"Metric": "Dominant Probability", "Value": f"{curr_state} ({np.max(alpha):.1%})"}
        ])
        st_hsmm_table.dataframe(details_df, hide_index=True, width='stretch')
        
        # Tab 2: Fusion & Confidence Separation
        # Requested: "add cnn and pose and fused model confidence visula chart sperately"
        c1, c2, c3 = st_fusion_chart.columns(3)
        
        # 1. Pure CNN
        df_c = pd.DataFrame({"State": STATES, "Prob": p_probs_disp if p_probs_disp is not None else [0]*5})
        fig_c = px.bar(df_c, x="State", y="Prob", title="CNN (Visual Only)", color_discrete_sequence=['#FF4B4B'])
        fig_c.update_layout(height=250, margin=dict(l=0,r=0,t=40,b=0))
        c1.plotly_chart(fig_c, use_container_width=True, key=f"cnn_{time.time()}")
        
        # 2. Pure Pose
        df_p = pd.DataFrame({"State": STATES, "Prob": q_probs_disp if q_probs_disp is not None else [0]*5})
        fig_p = px.bar(df_p, x="State", y="Prob", title="Pose (Heuristic)", color_discrete_sequence=['#FAA61A'])
        fig_p.update_layout(height=250, margin=dict(l=0,r=0,t=40,b=0))
        c2.plotly_chart(fig_p, use_container_width=True, key=f"pose_{time.time()}")
        
        # 3. Fused
        df_f = pd.DataFrame({"State": STATES, "Prob": alpha})
        fig_f = px.bar(df_f, x="State", y="Prob", title="Fused (HSMM State)", color_discrete_sequence=['#00CC96'])
        fig_f.update_layout(height=250, margin=dict(l=0,r=0,t=40,b=0))
        c3.plotly_chart(fig_f, use_container_width=True, key=f"fused_{time.time()}")
        
        # --- Behaviour Chain & Risk Table ---
        if st.session_state.behavior_chain_history:
            # Get the most recent chain data
            chain_df = pd.DataFrame(st.session_state.behavior_chain_history)
            
            # Format the display table
            display_df = pd.DataFrame({
                'ID': chain_df['id'],
                'Chain': chain_df['chain'],
                'Velocity': chain_df['velocity'].apply(lambda x: f"{x:.1f}"),
                'Pose': chain_df['pose'],
                'Risk': chain_df['risk'].apply(lambda x: f"{x:.6f}")
            })
            
            # Style the table with background gradient for risk
            def highlight_risk(row):
                risk_val = float(row['Risk'])
                if risk_val > 0.7:
                    return ['background-color: #fff3cd'] * len(row)
                elif risk_val > 0.4:
                    return ['background-color: #fff9e6'] * len(row)
                else:
                    return [''] * len(row)
            
            styled_df = display_df.style.apply(highlight_risk, axis=1)
            st_behavior_chain.dataframe(styled_df, hide_index=True, use_container_width=True)
        elif primary_eng and primary_eng.state_timeline:
            # Fallback to current engine timeline if global history is empty
            tl_df = pd.DataFrame(primary_eng.state_timeline).tail(10)
            st_behavior_chain.dataframe(tl_df, hide_index=True, use_container_width=True)
        else:
            st_behavior_chain.info("Waiting for behavior data...")
        
        # --- Multi-Factor Risk Dynamics Chart ---
        if primary_eng:
            # Create stacked bar chart showing CNN, Pose, and Risk
            fig_multifactor = go.Figure()
            monkey_id_label = f"M-{primary_eng.track_id}"
            
            fig_multifactor.add_trace(go.Bar(
                name='CNN',
                x=[monkey_id_label],
                y=[np.max(primary_eng.p_probs)],
                text=[f"CNN: {primary_eng.curr_state}"],
                textposition='inside',
                marker_color='#636EFA',
                hovertemplate='CNN Confidence: %{y:.2f}<extra></extra>'
            ))
            
            fig_multifactor.add_trace(go.Bar(
                name='Pose',
                x=[monkey_id_label],
                y=[np.max(primary_eng.q_probs)],
                text=[f"Pose: {primary_eng.curr_state}"],
                textposition='inside',
                marker_color='#EF553B',
                hovertemplate='Pose Confidence: %{y:.2f}<extra></extra>'
            ))
            
            fig_multifactor.add_trace(go.Bar(
                name='Risk',
                x=[monkey_id_label],
                y=[primary_eng.current_risk],
                text=[f"Risk: {primary_eng.current_risk:.2f}"],
                textposition='inside',
                marker_color='#FFA15A',
                hovertemplate='Risk Score: %{y:.2f}<extra></extra>'
            ))
            
            fig_multifactor.update_layout(
                title={
                    'text': 'Predictive Multi-Factor: CNN Confidence vs Pose Confidence vs Risk',
                    'font': {'size': 14}
                },
                xaxis_title='Monkey ID',
                yaxis_title='Scale [0-1.0]',
                barmode='group',
                height=350,
                margin=dict(l=40, r=40, t=60, b=40),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='black',
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1,
                    title_text=""
                ),
                yaxis=dict(range=[0, 1.0])
            )
            
            st_multifactor_risk.plotly_chart(fig_multifactor, use_container_width=True, key=f"multifactor_{time.time()}")
        else:
            st_multifactor_risk.info("Waiting for multi-factor data...")

        # --- Data Streams Visualization ---
        if primary_eng and primary_eng.qt_history:
            stream_data = np.array(primary_eng.qt_history)
            feature_names = [
                "Head Angle", "Head Vel", "Torso Ang", "Torso Vel", 
                "L-Wrist Spd", "R-Wrist Spd", "W2M Dist", "Hip Vel", 
                "Step Freq", "Limb Ext", "Compactness", "Upright", 
                "Accel", "Jitter"
            ]
            
            # Select key features for visualization to avoid clutter
            # Group into Kinetics (movement) and Morphology (posture)
            kinetic_indices = [1, 3, 7, 8, 12, 13] # Velocities, Step Freq, Accel, Jitter
            morph_indices = [0, 2, 6, 9, 11]       # Angles, W2M Dist, Limb Ext, Upright
            
            # Create a container for the streams if not already inside one
            with st_data_stream.container():
                c_data1, c_data2 = st.columns(2)
                
                # 1. Kinetic Data Stream (Scrolling Line Chart)
                df_kinetic = pd.DataFrame(stream_data[:, kinetic_indices], columns=[feature_names[i] for i in kinetic_indices])
                fig_kinetic = px.line(df_kinetic, title="⚡ Live Kinetics (Movement/Speed)")
                fig_kinetic.update_layout(
                    height=280, 
                    margin=dict(l=0,r=0,t=40,b=0),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='#f0f2f6',
                    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    yaxis=dict(showgrid=True, gridcolor='white')
                )
                c_data1.plotly_chart(fig_kinetic, use_container_width=True, key=f"stream_k_{time.time()}")
                
                # 2. Morphology Data Stream (Scrolling Line Chart)
                df_morph = pd.DataFrame(stream_data[:, morph_indices], columns=[feature_names[i] for i in morph_indices])
                # Normalize angles for better visualization if needed, but for now just raw
                fig_morph = px.line(df_morph, title="📐 Live Morphology (Posture/Angles)")
                fig_morph.update_layout(
                    height=280, 
                    margin=dict(l=0,r=0,t=40,b=0),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='#f0f2f6',
                    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    yaxis=dict(showgrid=True, gridcolor='white')
                )
                c_data2.plotly_chart(fig_morph, use_container_width=True, key=f"stream_m_{time.time()}")
        else:
            st_data_stream.info("Waiting for real-time keypoint stream...")



        # Tab 3: Prediction
        # Markov Transition Table
        trans_matrix = mc.get_transition_matrix()
        markov_df = pd.DataFrame(trans_matrix, index=STATES, columns=STATES)
        markov_df = markov_df.style.format("{:.2%}").background_gradient(cmap="Blues", axis=None)
        st_markov_table.dataframe(markov_df, width='stretch')
        
        # Visualize the transition row for current state
        st_markov_viz.plotly_chart(create_markov_chain_viz(curr_state, mc.get_transition_matrix()), width='stretch', key=f"m_{time.time()}")
        
        # Get probable next path
        next_probs = np.dot(alpha, mc.get_transition_matrix())
        next_s = STATES[np.argmax(next_probs)]
        st_pred_text.markdown(f"**Final Prediction:** If '{curr_state}' continues, the system predicts the next state will be **'{next_s}'** with {np.max(next_probs):.1%} probability.")
        
        # HSMM Timeline Visualization (Gantt Chart)
        # Use primary engine timeline instead of global history
        if primary_eng and primary_eng.state_timeline:
            timeline_df = pd.DataFrame(primary_eng.state_timeline)
            
            timeline_df['Start Time'] = pd.to_datetime(timeline_df['start'], unit='s')
            timeline_df['End Time'] = pd.to_datetime(timeline_df['end'], unit='s')
            timeline_df['Label'] = timeline_df.apply(lambda x: f"{x['state']} ({x['duration']:.1f}s)", axis=1)

            fig_timeline = px.timeline(
                timeline_df, 
                x_start="Start Time", 
                x_end="End Time", 
                y="state",
                color="state", 
                hover_data=["duration"],
                text="Label", 
                title=f"Behavioral Duration: Monkey {primary_eng.track_id}"
            )
            
            fig_timeline.update_yaxes(categoryorder="array", categoryarray=STATES)
            fig_timeline.update_layout(
                height=300, 
                margin=dict(l=0,r=0,t=40,b=0),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color="black"
            )
            st_hsmm_timeline.plotly_chart(fig_timeline, width='stretch', key=f"hsmm_{time.time()}")

        # --- ALERTS & EVIDENCE ---
        # Trigger: Risk threshold OR 2+ monkeys
        is_alert = (current_risk > risk_thresh) or (monkey_count >= 2)
        
        if is_alert:
             reason = "Risk Escalation" if current_risk > risk_thresh else "Multi-Monkey Intrusion"
             alert_color = (0, 0, 255) if current_risk > risk_thresh else (255, 0, 0)
             cv2.putText(annotated, f"ALERT: {reason}", (50, 80), cv2.FONT_HERSHEY_DUPLEX, 0.8, alert_color, 2)
             
             now = time.time()
             last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
             
             # 5-second cooldown for preventing spam
             if (now - last_time) > 5.0:
                  ev_img = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                  st.session_state.evidence.append({'time': now, 'img': ev_img, 'risk': current_risk})
                  # Trim
                  if len(st.session_state.evidence) > 10: st.session_state.evidence.pop(0)

                  # Slack Trigger
                  if enable_slack:
                      msg = f"⚠️ *{reason}* detected!\nCount: {monkey_count}\nBehavior: {curr_state}\nRisk: {current_risk:.2f}"
                      notifier.send_alert(msg, image=annotated)

        # --- UI Updates ---
        st_frame.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), width='stretch')
        st_gauge.plotly_chart(create_risk_gauge(current_risk), width='stretch', key=f"g_{time.time()}")
        
        st_metric_behavior.metric("Detected State", curr_state)
        st_metric_risk.metric("Risk Score", f"{current_risk:.2f}")

        # Tab: Evidence Gallery
        if st.session_state.evidence:
            with st_evidence_gallery:
                st.markdown(f"**Total Evidence: {len(st.session_state.evidence)}**")
                recents = st.session_state.evidence[::-1][:6]
                cols = st.columns(3)
                for i, ev in enumerate(recents):
                    col_idx = i % 3
                    with cols[col_idx]:
                        st.image(ev['img'], caption=f"Risk: {ev['risk']:.2f}", width='stretch')
    
    cap.release()


if __name__ == "__main__":
    main()
