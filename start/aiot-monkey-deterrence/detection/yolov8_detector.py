import cv2
import numpy as np
from ultralytics import YOLO

class MonkeyDetector:
    def __init__(self, model_path, conf_thres=0.5):
        self.model = YOLO(model_path)
        self.conf_thres = conf_thres

    def detect(self, frame):
        """
        Detect monkeys in the frame.
        Returns:
            boxes (list): List of [x1, y1, x2, y2, conf, cls]
        """
        results = self.model(frame, verbose=False, conf=self.conf_thres)
        detections = []
        
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # bounding box
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = box.conf[0].item()
                cls = int(box.cls[0].item())
                
                # Assuming class 0 is monkey, or just return all detections
                detections.append([x1, y1, x2, y2, conf, cls])
        
        return detections
