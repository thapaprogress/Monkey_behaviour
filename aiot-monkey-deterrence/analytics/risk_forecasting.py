"""
Phase 3: Prediction & Early Warning System
Multi-horizon risk forecasting with confidence intervals
"""
import numpy as np
from collections import deque
from typing import Tuple, List, Dict
from scipy import stats

class RiskForecaster:
    """Multi-horizon risk prediction"""
    
    def __init__(self, window_size=100):
        self.risk_history = deque(maxlen=window_size)
        self.behavior_history = deque(maxlen=window_size)
        self.transition_counts = {}
        
    def update(self, current_behavior: str, current_risk: float):
        """Update history"""
        if self.behavior_history:
            prev_behavior = self.behavior_history[-1]
            key = (prev_behavior, current_behavior)
            self.transition_counts[key] = self.transition_counts.get(key, 0) + 1
            
        self.behavior_history.append(current_behavior)
        self.risk_history.append(current_risk)
        
    def forecast_risk(self, horizon_seconds: int, fps=30) -> Tuple[float, float, float]:
        """
        Forecast risk at specified horizon
        
        Returns:
            (predicted_risk, lower_bound, upper_bound)
        """
        if len(self.risk_history) < 10:
            return 0.0, 0.0, 0.0
            
        horizon_frames = horizon_seconds * fps
        
        # Simple exponential smoothing for baseline
        alpha = 0.3
        forecast = list(self.risk_history)[-1]
        
        for _ in range(min(horizon_frames, 300)):  # Cap at 10 seconds
            if len(forecast) == 0:
                break
            forecast = alpha * forecast + (1 - alpha) * np.mean(list(self.risk_history)[-10:])
            
        # Calculate confidence interval using historical variance
        historical_std = np.std(list(self.risk_history))
        confidence_95 = 1.96 * historical_std
        
        lower_bound = max(0.0, forecast - confidence_95)
        upper_bound = min(1.0, forecast + confidence_95)
        
        return forecast, lower_bound, upper_bound
        
    def get_multi_horizon_forecast(self) -> Dict[int, Tuple[float, float, float]]:
        """Get forecasts for multiple time horizons"""
        horizons = [10, 20, 30]  # seconds
        forecasts = {}
        
        for horizon in horizons:
            forecasts[horizon] = self.forecast_risk(horizon)
            
        return forecasts
        
    def predict_next_behavior(self) -> Dict[str, float]:
        """Predict next likely behavior using transition probabilities"""
        if not self.behavior_history or not self.transition_counts:
            return {}
            
        current_behavior = self.behavior_history[-1]
        predictions = {}
        total_transitions = 0
        
        for (from_b, to_b), count in self.transition_counts.items():
            if from_b == current_behavior:
                predictions[to_b] = count
                total_transitions += count
                
        if total_transitions > 0:
            for behavior in predictions:
                predictions[behavior] /= total_transitions
                
        return predictions
        
    def calculate_trend(self, window=30) -> str:
        """Calculate risk trend (increasing/decreasing/stable)"""
        if len(self.risk_history) < window:
            return "insufficient_data"
            
        recent_risks = list(self.risk_history)[-window:]
        
        # Linear regression
        x = np.arange(len(recent_risks))
        slope, _, _, _, _ = stats.linregress(x, recent_risks)
        
        if slope > 0.01:
            return "increasing"
        elif slope < -0.01:
            return "decreasing"
        else:
            return "stable"

class AlertEscalationSystem:
    """Escalating alert system based on risk persistence"""
    
    def __init__(self):
        self.alert_levels = {
            'low': {'threshold': 0.5, 'duration': 30},      # 30 frames
            'medium': {'threshold': 0.7, 'duration': 20},   # 20 frames
            'high': {'threshold': 0.85, 'duration': 10},    # 10 frames
            'critical': {'threshold': 0.95, 'duration': 5}  # 5 frames
        }
        self.current_level = 'none'
        self.level_start_frame = 0
        self.frame_count = 0
        
    def update(self, risk_score: float) -> Tuple[str, bool]:
        """
        Update alert system
        
        Returns:
            (alert_level, should_trigger)
        """
        self.frame_count += 1
        triggered = False
        new_level = 'none'
        
        # Determine current threshold
        for level in ['critical', 'high', 'medium', 'low']:
            if risk_score >= self.alert_levels[level]['threshold']:
                new_level = level
                break
                
        # Check if level changed
        if new_level != self.current_level:
            self.current_level = new_level
            self.level_start_frame = self.frame_count
            
        # Check if duration threshold met
        if new_level != 'none':
            duration = self.frame_count - self.level_start_frame
            required_duration = self.alert_levels[new_level]['duration']
            
            if duration >= required_duration:
                triggered = True
                
        return self.current_level, triggered

class AnomalyDetector:
    """Detect anomalous behavior patterns"""
    
    def __init__(self, contamination=0.1):
        self.contamination = contamination
        self.baseline_risk = deque(maxlen=1000)
        
    def update_baseline(self, risk_score: float):
        """Update baseline risk distribution"""
        self.baseline_risk.append(risk_score)
        
    def is_anomaly(self, risk_score: float) -> Tuple[bool, float]:
        """
        Detect if current risk is anomalous
        
        Returns:
            (is_anomaly, anomaly_score)
        """
        if len(self.baseline_risk) < 50:
            return False, 0.0
            
        # Use z-score method
        mean = np.mean(self.baseline_risk)
        std = np.std(self.baseline_risk)
        
        if std < 0.01:  # Avoid division by zero
            return False, 0.0
            
        z_score = abs((risk_score - mean) / std)
        
        # Anomaly if z-score > 3 (99.7% confidence)
        is_anomaly = z_score > 3.0
        anomaly_score = min(z_score / 3.0, 1.0)  # Normalize to [0, 1]
        
        return is_anomaly, anomaly_score
