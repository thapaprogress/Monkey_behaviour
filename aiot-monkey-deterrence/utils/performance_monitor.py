import time
import psutil
import threading
from collections import deque
from typing import Dict, Optional
import numpy as np

class PerformanceMonitor:
    """Real-time performance metrics tracking"""
    
    def __init__(self, window_size=30):
        self.window_size = window_size
        self.fps_history = deque(maxlen=window_size)
        self.latency_history = deque(maxlen=window_size)
        self.memory_history = deque(maxlen=window_size)
        
        self.frame_start_time = None
        self.frame_count = 0
        self.process = psutil.Process()
        
        self._lock = threading.Lock()
        
    def start_frame(self):
        """Mark start of frame processing"""
        self.frame_start_time = time.time()
        
    def end_frame(self):
        """Mark end of frame processing and record metrics"""
        if self.frame_start_time is None:
            return
            
        latency = (time.time() - self.frame_start_time) * 1000  # ms
        
        with self._lock:
            self.latency_history.append(latency)
            self.frame_count += 1
            
            # Calculate FPS
            if len(self.latency_history) > 0:
                avg_latency = np.mean(self.latency_history) / 1000  # seconds
                fps = 1.0 / avg_latency if avg_latency > 0 else 0
                self.fps_history.append(fps)
            
            # Record memory usage
            memory_mb = self.process.memory_info().rss / (1024 * 1024)
            self.memory_history.append(memory_mb)
        
        self.frame_start_time = None
        
    def get_metrics(self) -> Dict:
        """Get current performance metrics"""
        with self._lock:
            return {
                'fps': {
                    'current': self.fps_history[-1] if self.fps_history else 0,
                    'avg': np.mean(self.fps_history) if self.fps_history else 0,
                    'min': np.min(self.fps_history) if self.fps_history else 0,
                    'max': np.max(self.fps_history) if self.fps_history else 0
                },
                'latency_ms': {
                    'current': self.latency_history[-1] if self.latency_history else 0,
                    'avg': np.mean(self.latency_history) if self.latency_history else 0,
                    'min': np.min(self.latency_history) if self.latency_history else 0,
                    'max': np.max(self.latency_history) if self.latency_history else 0
                },
                'memory_mb': {
                    'current': self.memory_history[-1] if self.memory_history else 0,
                    'avg': np.mean(self.memory_history) if self.memory_history else 0,
                    'peak': np.max(self.memory_history) if self.memory_history else 0
                },
                'frame_count': self.frame_count
            }
    
    def reset(self):
        """Reset all metrics"""
        with self._lock:
            self.fps_history.clear()
            self.latency_history.clear()
            self.memory_history.clear()
            self.frame_count = 0
