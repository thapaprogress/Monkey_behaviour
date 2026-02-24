import os

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
YOLO_MODEL_PATH = os.path.join(MODELS_DIR, "monkey_yolo.pt")
CNN_LSTM_MODEL_PATH = os.path.join(MODELS_DIR, "cnn_lstm.onnx")
YOLO_POSE_MODEL_PATH = "yolov8n-pose.pt" # Will be downloaded automatically by Ultralytics if not found

# Detection Settings
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.5

# Behavior Classes (must match model output)
BEHAVIORS = ["Aggression", "Feeding", "Grooming", "Transit", "Vigilance"]
BEHAVIOR_COLORS = {
    "Aggression": (0, 0, 255), # Red
    "Feeding": (0, 255, 0),    # Green
    "Grooming": (255, 192, 203), # Pink
    "Transit": (255, 255, 0),  # Cyan
    "Vigilance": (0, 165, 255) # Orange
}

# Alert Settings
SLACK_TOKEN = "YOUR_SLACK_BOT_TOKEN_HERE"
SLACK_CHANNEL = "C09FSRZHNKD"
ALERT_COOLDOWN = 10 # Seconds between alerts
RISK_THRESHOLD = 0.7 # Threshold for risk score to trigger alert

# Camera
CAMERA_ID = 0 # Default webcam
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
FPS = 30
