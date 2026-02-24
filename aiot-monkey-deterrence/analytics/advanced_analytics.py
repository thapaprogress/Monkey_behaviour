"""
Phase 3: Enhanced Analytics Dashboard
Advanced analytics with trend analysis and heatmaps
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import json

class BehaviorAnalytics:
    """Advanced behavior trend analysis"""
    
    def __init__(self):
        self.behavior_log = []
        self.risk_log = []
        
    def log_behavior(self, timestamp, monkey_id, behavior, risk_score, location=None):
        """Log behavior event"""
        self.behavior_log.append({
            'timestamp': timestamp,
            'monkey_id': monkey_id,
            'behavior': behavior,
            'risk_score': risk_score,
            'location': location or (0, 0)
        })
        
    def get_hourly_patterns(self, hours=24) -> pd.DataFrame:
        """Analyze hourly behavior patterns"""
        if not self.behavior_log:
            return pd.DataFrame()
            
        df = pd.DataFrame(self.behavior_log)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df['hour'] = df['timestamp'].dt.hour
        
        # Count behaviors by hour
        hourly = df.groupby(['hour', 'behavior']).size().unstack(fill_value=0)
        return hourly
        
    def get_daily_summary(self, days=7) -> pd.DataFrame:
        """Get daily behavior summary"""
        if not self.behavior_log:
            return pd.DataFrame()
            
        df = pd.DataFrame(self.behavior_log)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df['date'] = df['timestamp'].dt.date
        
        summary = df.groupby(['date', 'behavior']).agg({
            'monkey_id': 'count',
            'risk_score': ['mean', 'max']
        }).reset_index()
        
        return summary
        
    def get_heatmap_data(self, resolution=(10, 10)) -> np.ndarray:
        """Generate activity heatmap"""
        if not self.behavior_log:
            return np.zeros(resolution)
            
        heatmap = np.zeros(resolution)
        
        for log in self.behavior_log:
            x, y = log['location']
            # Normalize to grid
            grid_x = int((x % resolution[0]))
            grid_y = int((y % resolution[1]))
            heatmap[grid_y, grid_x] += 1
            
        return heatmap
        
    def export_csv(self, filepath: str):
        """Export logs to CSV"""
        df = pd.DataFrame(self.behavior_log)
        df.to_csv(filepath, index=False)
        
    def export_json(self, filepath: str):
        """Export logs to JSON"""
        with open(filepath, 'w') as f:
            json.dump(self.behavior_log, f, indent=2)
            
    def get_risk_trends(self, window_minutes=60) -> List[float]:
        """Calculate risk trends over time"""
        if not self.behavior_log:
            return []
            
        df = pd.DataFrame(self.behavior_log)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df = df.set_index('timestamp')
        
        # Resample to window intervals
        risk_trend = df['risk_score'].resample(f'{window_minutes}T').mean()
        return risk_trend.tolist()
        
    def get_behavior_distribution(self) -> Dict[str, int]:
        """Get behavior distribution counts"""
        if not self.behavior_log:
            return {}
            
        df = pd.DataFrame(self.behavior_log)
        return df['behavior'].value_counts().to_dict()
        
    def get_peak_activity_times(self, top_n=5) -> List[Tuple[int, int]]:
        """Get top N peak activity hours"""
        hourly = self.get_hourly_patterns()
        if hourly.empty:
            return []
            
        totals = hourly.sum(axis=1).sort_values(ascending=False)
        return [(hour, int(count)) for hour, count in totals.head(top_n).items()]

class VideoReplayManager:
    """Manage video replay with behavior overlay"""
    
    def __init__(self, output_dir='evidence/replays'):
        self.output_dir = output_dir
        self.frame_buffer = []
        self.behavior_overlay = []
        
    def add_frame(self, frame, detections, behaviors):
        """Add frame with metadata"""
        self.frame_buffer.append({
            'frame': frame,
            'detections': detections,
            'behaviors': behaviors,
            'timestamp': datetime.now()
        })
        
        # Keep last 300 frames (10 seconds at 30fps)
        if len(self.frame_buffer) > 300:
            self.frame_buffer.pop(0)
            
    def save_replay(self, filename: str, duration_seconds=10):
        """Save replay with overlays"""
        import cv2
        
        if not self.frame_buffer:
            return
            
        # Get last N frames
        fps = 30
        frame_count = min(len(self.frame_buffer), fps * duration_seconds)
        frames_to_save = self.frame_buffer[-frame_count:]
        
        if not frames_to_save:
            return
            
        # Setup video writer
        height, width = frames_to_save[0]['frame'].shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(
            f"{self.output_dir}/{filename}",
            fourcc, fps, (width, height)
        )
        
        # Write frames with overlays
        for frame_data in frames_to_save:
            frame = frame_data['frame'].copy()
            behaviors = frame_data['behaviors']
            
            # Add behavior text overlay
            y_offset = 30
            for monkey_id, behavior in behaviors.items():
                text = f"ID{monkey_id}: {behavior}"
                cv2.putText(frame, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                y_offset += 25
                
            out.write(frame)
            
        out.release()
