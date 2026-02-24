import csv
import os
import time
import pandas as pd
import cv2

class DataLogger:
    def __init__(self, base_dir="testRun/logs"):
        self.base_dir = base_dir
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)
            
        self.session_id = time.strftime("%Y%m%d-%H%M%S")
        self.session_dir = os.path.join(self.base_dir, self.session_id)
        os.makedirs(self.session_dir)
        
        self.csv_path = os.path.join(self.session_dir, "behavior_logs.csv")
        self.init_csv()

    def init_csv(self):
        headers = ['timestamp', 'track_id', 'state', 'risk', 'future_risk', 'accel', 'jitter']
        with open(self.csv_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()

    def log_record(self, record):
        with open(self.csv_path, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=record.keys())
            writer.writerow(record)

    def save_evidence(self, image, filename):
        path = os.path.join(self.session_dir, filename)
        cv2.imwrite(path, cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
        return path

    def export_summary(self, engines):
        """Export per-monkey state timelines to a summary CSV"""
        summary_path = os.path.join(self.session_dir, "session_summary.csv")
        all_data = []
        for track_id, eng in engines.items():
            for rec in eng.state_timeline:
                entry = rec.copy()
                entry['track_id'] = track_id
                all_data.append(entry)
        
        if all_data:
            pd.DataFrame(all_data).to_csv(summary_path, index=False)
            return summary_path
        return None

    def save_markov_plan(self, trans_mat, states):
        """Save the transition matrix for research reference"""
        path = os.path.join(self.session_dir, "markov_plan.csv")
        pd.DataFrame(trans_mat, index=states, columns=states).to_csv(path)
        return path
