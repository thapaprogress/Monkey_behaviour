"""
Phase 2: Multi-threading & Async Processing
Parallel detection and tracking with worker threads
"""
import threading
import queue
import time
from typing import Optional, Callable
import numpy as np

class FrameBuffer:
    """Thread-safe circular buffer for video frames"""
    
    def __init__(self, maxsize=30):
        self.buffer = queue.Queue(maxsize=maxsize)
        self.latest_frame = None
        self._lock = threading.Lock()
        
    def put(self, frame):
        """Add frame to buffer, drop oldest if full"""
        try:
            self.buffer.put_nowait(frame)
            with self._lock:
                self.latest_frame = frame
        except queue.Full:
            # Drop oldest frame
            try:
                self.buffer.get_nowait()
                self.buffer.put_nowait(frame)
            except queue.Empty:
                pass
                
    def get(self, timeout=0.1):
        """Get frame from buffer"""
        try:
            return self.buffer.get(timeout=timeout)
        except queue.Empty:
            return None
            
    def get_latest(self):
        """Get most recent frame without removing from buffer"""
        with self._lock:
            return self.latest_frame

class AsyncDetectionWorker:
    """Asynchronous detection worker thread"""
    
    def __init__(self, detector, input_buffer: FrameBuffer):
        self.detector = detector
        self.input_buffer = input_buffer
        self.output_queue = queue.Queue(maxsize=10)
        self.running = False
        self.thread = None
        
    def start(self):
        """Start worker thread"""
        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        
    def stop(self):
        """Stop worker thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
            
    def _worker_loop(self):
        """Main worker loop"""
        while self.running:
            frame = self.input_buffer.get(timeout=0.1)
            if frame is None:
                continue
                
            try:
                detections = self.detector.detect(frame)
                self.output_queue.put({
                    'frame': frame,
                    'detections': detections,
                    'timestamp': time.time()
                })
            except Exception as e:
                print(f"Detection error: {e}")
                
    def get_result(self, timeout=0.1):
        """Get detection result"""
        try:
            return self.output_queue.get(timeout=timeout)
        except queue.Empty:
            return None

class AsyncTrackingWorker:
    """Asynchronous tracking worker thread"""
    
    def __init__(self, tracker):
        self.tracker = tracker
        self.input_queue = queue.Queue(maxsize=10)
        self.output_queue = queue.Queue(maxsize=10)
        self.running = False
        self.thread = None
        
    def start(self):
        """Start worker thread"""
        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        
    def stop(self):
        """Stop worker thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
            
    def put_detections(self, detections):
        """Add detections for tracking"""
        try:
            self.input_queue.put_nowait(detections)
        except queue.Full:
            pass  # Drop if queue full
            
    def _worker_loop(self):
        """Main worker loop"""
        while self.running:
            try:
                detections = self.input_queue.get(timeout=0.1)
                rects = [d[:4] for d in detections]
                tracked = self.tracker.update(rects)
                self.output_queue.put(tracked)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Tracking error: {e}")
                
    def get_result(self, timeout=0.1):
        """Get tracking result"""
        try:
            return self.output_queue.get(timeout=timeout)
        except queue.Empty:
            return None

class ThreadedPipeline:
    """Complete threaded processing pipeline"""
    
    def __init__(self, detector, tracker):
        self.frame_buffer = FrameBuffer(maxsize=30)
        self.detection_worker = AsyncDetectionWorker(detector, self.frame_buffer)
        self.tracking_worker = AsyncTrackingWorker(tracker)
        
    def start(self):
        """Start all workers"""
        self.detection_worker.start()
        self.tracking_worker.start()
        
    def stop(self):
        """Stop all workers"""
        self.detection_worker.stop()
        self.tracking_worker.stop()
        
    def process_frame(self, frame):
        """Add frame to pipeline"""
        self.frame_buffer.put(frame)
        
    def get_results(self):
        """Get processed results if available"""
        detection_result = self.detection_worker.get_result(timeout=0.001)
        if detection_result:
            self.tracking_worker.put_detections(detection_result['detections'])
            
        tracked_objects = self.tracking_worker.get_result(timeout=0.001)
        
        return {
            'detection_result': detection_result,
            'tracked_objects': tracked_objects
        }
