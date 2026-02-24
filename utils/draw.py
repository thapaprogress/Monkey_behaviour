import cv2
import numpy as np
import math

class Visualizer:
    def __init__(self, behavior_colors):
        self.colors = behavior_colors

    def draw_bbox(self, frame, detection, label=None, color=None):
        """Draws bounding box with label."""
        x1, y1, x2, y2, conf, cls = detection
        color = color or (0, 255, 0)
        
        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
        
        if label:
            t_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(frame, (int(x1), int(y1)-t_size[1]-10), (int(x1)+t_size[0], int(y1)), color, -1)
            cv2.putText(frame, label, (int(x1), int(y1)-5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    def draw_skeleton(self, frame, keypoints, bbox=None):
        """Draws pose skeleton."""
        if keypoints is None:
            return
            
        keypoints = np.array(keypoints)
        
        # Handle batch of skeletons (N, 17, 3)
        if len(keypoints.shape) == 3:
            for skeleton in keypoints:
                self.draw_skeleton(frame, skeleton, bbox)
            return
            
        # Standard COCO Keypoint Skeleton (17, 3)
        # 0: nose, 1: left_eye, 2: right_eye, 3: left_ear, 4: right_ear
        # 5: left_shoulder, 6: right_shoulder, 7: left_elbow, 8: right_elbow
        # 9: left_wrist, 10: right_wrist, 11: left_hip, 12: right_hip
        # 13: left_knee, 14: right_knee, 15: left_ankle, 16: right_ankle
        
        connections = [
            (5, 7), (7, 9), (6, 8), (8, 10), # Arms
            (11, 13), (13, 15), (12, 14), (14, 16), # Legs
            (5, 11), (6, 12), (5, 6), (11, 12), # Torso
            (0, 5), (0, 6), (1, 3), (2, 4), # Head (approx)
        ]
        
        for p1_idx, p2_idx in connections:
            if p1_idx < len(keypoints) and p2_idx < len(keypoints):
                pt1 = keypoints[p1_idx]
                pt2 = keypoints[p2_idx]
                
                # Check confidence (data[2]) if available
                if len(pt1) > 2 and pt1[2] < 0.5: continue
                if len(pt2) > 2 and pt2[2] < 0.5: continue
                
                cv2.line(frame, (int(pt1[0]), int(pt1[1])), (int(pt2[0]), int(pt2[1])), (0, 255, 255), 2)

        for kp in keypoints:
            # kp is [x, y, conf]
            if len(kp) > 2 and kp[2] < 0.5: continue
            cv2.circle(frame, (int(kp[0]), int(kp[1])), 4, (0, 0, 255), -1)

    def draw_risk_gauge(self, frame, risk_score, x=50, y=50, radius=40):
        """Draws a speedometer-like risk gauge."""
        # Background arc
        cv2.ellipse(frame, (x, y), (radius, radius), 0, 180, 360, (200, 200, 200), -1)
        
        # Risk arc (color based on score)
        start_angle = 180
        end_angle = 180 + int(risk_score * 180)
        color = (0, 255, 0)
        if risk_score > 0.4: color = (0, 255, 255)
        if risk_score > 0.7: color = (0, 0, 255)
        
        cv2.ellipse(frame, (x, y), (radius, radius), 0, 180, end_angle, color, -1)
        
        # Needle (simplified line)
        angle_rad = math.radians(180 + int(risk_score * 180))
        end_x = int(x + (radius - 5) * math.cos(angle_rad))
        end_y = int(y + (radius - 5) * math.sin(angle_rad))
        cv2.line(frame, (x, y), (end_x, end_y), (0, 0, 0), 2)
        
        # Text
        cv2.putText(frame, "RISK", (x-20, y+20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
