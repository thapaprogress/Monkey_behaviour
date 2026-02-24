import csv
import os
from datetime import datetime

class LocalLogger:
    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        self.file_path = os.path.join(log_dir, f"behavior_log_{datetime.now().strftime('%Y%m%d')}.csv")
        
        # Initialize if new
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "State", "RiskScore", "AlertTriggered"])

    def log(self, state, risk_score, alert_status=False):
        with open(self.file_path, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now().isoformat(), state, f"{risk_score:.4f}", alert_status])
