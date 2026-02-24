import cv2
import numpy as np
from ultralytics import YOLO
import sys
import os

# Add parent directory to path to access config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class MonkeyDetector:
    def __init__(self, model_path=None):
        self.model_path = model_path or config.YOLO_MODEL_PATH
        print(f"Loading Monkey Detection Model from: {self.model_path}")
        try:
            self.model = YOLO(self.model_path)
            # Warmup
            # self.model.predict(np.zeros((640, 640, 3), dtype=np.uint8), verbose=False) 
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            if model_path: print("Please ensure the model file exists.")
            self.model = None

    def detect(self, frame):
        """
        Detects monkeys in the frame.
        Returns:
            list of detections: each detection is [x1, y1, x2, y2, confidence, class_id]
        """
        if self.model is None:
            return []

        results = self.model.predict(frame, conf=config.CONFIDENCE_THRESHOLD, iou=config.IOU_THRESHOLD, verbose=False)
        detections = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Assuming class 0 is monkey, or we accept all classes if specific monkey model used
                # Adjust class filtering as needed based on the user's custom model
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                conf = box.conf[0].cpu().numpy()
                cls = int(box.cls[0].cpu().numpy())
                
                detections.append([x1, y1, x2, y2, conf, cls])
        
        return detections

    def crop_roi(self, frame, detection, padding=0):
        """Crops the Region Of Interest (ROI) from the frame."""
        x1, y1, x2, y2, _, _ = detection
        h, w, _ = frame.shape
        
        x1 = max(0, int(x1) - padding)
        y1 = max(0, int(y1) - padding)
        x2 = min(w, int(x2) + padding)
        y2 = min(h, int(y2) + padding)
        
        return frame[y1:y2, x1:x2]

class PoseEstimator:
    def __init__(self, model_path=None):
        self.model_path = model_path or config.YOLO_POSE_MODEL_PATH
        print(f"Loading Pose Estimation Model from: {self.model_path}")
        try:
            self.model = YOLO(self.model_path) 
        except Exception as e:
            print(f"Error loading Pose model: {e}")
            self.model = None

    def estimate(self, frame):
        """
        Estimates pose keypoints.
        Returns:
            keypoints: (N, 17, 3) array [x, y, conf] usually for standard COCO keypoints
        """
        if self.model is None:
            return None
            
        results = self.model.predict(frame, verbose=False)
        if results and results[0].keypoints is not None:
             # keypoints.data is (N, 17, 3) - x, y, conf
             return results[0].keypoints.data.cpu().numpy()
        return None
