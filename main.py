import cv2
import time
import numpy as np
import collections
import config
from src.detection import MonkeyDetector, PoseEstimator
from src.behavior_net import BehaviorClassifier
from src.analysis import HSMMEngine, RiskForecaster
from src.alerts import SlackNotifier

def main():
    print("Starting Monkey Deterrence System...")
    
    # 1. Initialize Components
    detector = MonkeyDetector()
    pose_estimator = PoseEstimator()
    classifier = BehaviorClassifier()
    hsmm_engine = HSMMEngine()
    forecaster = RiskForecaster(hsmm_engine)
    notifier = SlackNotifier()
    
    # Buffer for sequence classification (paper uses 16 frames window)
    SEQUENCE_LENGTH = 16
    frame_buffer = collections.deque(maxlen=SEQUENCE_LENGTH)
    
    # Parse args
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", help="Path to video file (optional)")
    args = parser.parse_args()

    # Open Input
    cap = None
    if args.video:
        print(f"Opening video file: {args.video}")
        cap = cv2.VideoCapture(args.video)
    else:
        # Open Camera with Auto-Discovery
        for index in range(5):
            print(f"Trying camera index {index}...")
            temp_cap = cv2.VideoCapture(index)
            if temp_cap.isOpened():
                print(f"Camera found at index {index}")
                cap = temp_cap
                break
            temp_cap.release()
    
    if cap is None or not cap.isOpened():
        print("Error: Could not open source (Camera or Video).")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    print("System Running. Press 'q' to exit.")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break
            
        start_time = time.time()
        
        # 2. Detection
        detections = detector.detect(frame)
        
        monkey_detected = False
        current_behavior = "Unknown"
        risk_score = 0.0
        
        for det in detections:
            monkey_detected = True
            x1, y1, x2, y2, conf, cls = det
            
            # Draw Bounding Box
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            
            # 3. Crop ROI for Analysis
            roi = detector.crop_roi(frame, det, padding=10)
            
            if roi.size > 0:
                # Add to buffer
                frame_buffer.append(roi)
                
                # Run Classification if buffer full
                if len(frame_buffer) == SEQUENCE_LENGTH:
                    # 4. Behavior Classification
                    # Pass the sequence (list of images)
                    probs = classifier.classify_sequence(list(frame_buffer))
                    
                    # 5. Pose Estimation (on current frame ROI)
                    # Used for feature modulation in HSMM/Risk
                    pose_keypoints = pose_estimator.estimate(roi)
                    
                    # 6. Temporal Analysis (HSMM Smoothing)
                    smoothed_state = hsmm_engine.update(probs, pose_features=pose_keypoints)
                    current_behavior = smoothed_state
                    
                    # 7. Risk Forecasting
                    risk_score, agg_prob = forecaster.forecast(smoothed_state, pose_features=pose_keypoints)
                    
                    # Display Info
                    label = f"{smoothed_state} ({risk_score:.2f})"
                    color = config.BEHAVIOR_COLORS.get(smoothed_state, (255, 255, 255))
                    cv2.putText(frame, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                    
                    # 8. Alerting
                    if risk_score > config.RISK_THRESHOLD or smoothed_state == "Aggression":
                        alert_msg = f"Monkey Alert! Behavior: {smoothed_state}, Risk: {risk_score:.2f}"
                        notifier.send_alert(alert_msg, frame)
                        
                        # Visual Indicator
                        cv2.putText(frame, "ALERT SENT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # Performance Stats
        fps = 1.0 / (time.time() - start_time)
        cv2.putText(frame, f"FPS: {fps:.1f}", (config.FRAME_WIDTH - 100, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Display
        cv2.imshow('Monkey Deterrence System', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
