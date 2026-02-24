import os
import shutil
import urllib.request

# Define paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
ROOT_DIR = os.path.dirname(BASE_DIR) # The original root

MONKEY_MODEL = "monkey.pt"
CNN_LSTM_MODEL = "cnn-lstm.onnx"
POSE_MODEL = "yolov8n-pose.pt"

def check_and_setup():
    print(f"Checking models in {MODELS_DIR}...")
    
    if not os.path.exists(MODELS_DIR):
        os.makedirs(MODELS_DIR)
        print(f"Created {MODELS_DIR}")

    # Check Monkey Model
    if not os.path.exists(os.path.join(MODELS_DIR, MONKEY_MODEL)):
        print(f"MISSING: {MONKEY_MODEL}")
        # It should have been moved already, but if not, warn
        print("Please ensure monkey.pt is placed in models/")
    else:
        print(f"FOUND: {MONKEY_MODEL}")

    # Check CNN-LSTM Model
    if not os.path.exists(os.path.join(MODELS_DIR, CNN_LSTM_MODEL)):
        print(f"MISSING: {CNN_LSTM_MODEL}")
        print("Please ensure cnn-lstm.onnx is placed in models/")
    else:
        print(f"FOUND: {CNN_LSTM_MODEL}")

    # Check/Download Pose Model
    pose_path = os.path.join(MODELS_DIR, POSE_MODEL)
    if not os.path.exists(pose_path):
        print(f"MISSING: {POSE_MODEL}")
        # Check if it exists in the old root
        old_pose_path = os.path.join(ROOT_DIR, POSE_MODEL)
        if os.path.exists(old_pose_path):
            print(f"Found {POSE_MODEL} in root, moving...")
            shutil.move(old_pose_path, pose_path)
            print("Moved.")
        else:
            print(f"Downloading {POSE_MODEL}...")
            url = "https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n-pose.pt"
            try:
                urllib.request.urlretrieve(url, pose_path)
                print("Downloaded.")
            except Exception as e:
                print(f"Failed to download: {e}")
    else:
        print(f"FOUND: {POSE_MODEL}")

if __name__ == "__main__":
    check_and_setup()
