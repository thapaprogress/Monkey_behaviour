import pytest
import numpy as np
import cv2
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

@pytest.fixture
def sample_frame():
    """Generate a sample video frame for testing"""
    return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

@pytest.fixture
def sample_keypoints():
    """Generate sample pose keypoints"""
    # 17 keypoints x 3 (x, y, confidence)
    kpts = np.random.rand(17, 3)
    kpts[:, :2] *= 100  # Scale coordinates
    kpts[:, 2] = np.clip(kpts[:, 2], 0.5, 1.0)  # Confidence
    return kpts

@pytest.fixture
def sample_detection():
    """Sample detection bounding box"""
    return [100, 100, 200, 200, 0.95]  # x1, y1, x2, y2, confidence

@pytest.fixture
def config():
    """Sample configuration"""
    return {
        'min_detection_conf': 0.5,
        'min_pose_conf': 0.5,
        'behavior_threshold': 0.4,
        'alert_threshold': 0.75,
        'durations': {
            'Aggression': 15,
            'Feeding': 150,
            'Grooming': 150,
            'Transit': 60,
            'Vigilance': 30
        },
        'risk_weights': {
            'w_A': 0.7,
            'w_E': 0.3
        }
    }
