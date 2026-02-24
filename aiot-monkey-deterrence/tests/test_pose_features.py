import pytest
import numpy as np
from pose.pose_features import PoseFeatureExtractor

class TestPoseFeatureExtractor:
    """Test suite for pose feature extraction"""
    
    def test_initialization(self):
        """Test feature extractor initialization"""
        pfe = PoseFeatureExtractor(window_size=30)
        assert pfe.window_size == 30
        assert len(pfe.history) == 0
        assert pfe.prev_qt.shape == (48,)
    
    def test_feature_dimensions(self, sample_keypoints):
        """Test that features have correct dimensions"""
        pfe = PoseFeatureExtractor()
        features = pfe.update(sample_keypoints)
        
        assert features.shape == (48,), f"Expected 48 features, got {features.shape}"
    
    def test_none_keypoints(self):
        """Test handling of None keypoints"""
        pfe = PoseFeatureExtractor()
        features = pfe.update(None)
        
        assert features.shape == (48,)
        assert np.all(features == 0)
    
    def test_probability_output(self, sample_keypoints):
        """Test probability computation"""
        pfe = PoseFeatureExtractor()
        qt = pfe.update(sample_keypoints)
        probs = pfe.compute_probabilities(qt)
        
        assert probs.shape == (5,), "Should output 5 behavior probabilities"
        assert np.isclose(np.sum(probs), 1.0, atol=0.01), "Probabilities should sum to 1"
        assert np.all(probs >= 0) and np.all(probs <= 1), "Probabilities should be in [0, 1]"
    
    def test_history_management(self, sample_keypoints):
        """Test history buffer management"""
        pfe = PoseFeatureExtractor(window_size=5)
        
        for i in range(10):
            pfe.update(sample_keypoints)
        
        assert len(pfe.history) == 5, "History should be limited to window_size"
    
    def test_temporal_features(self, sample_keypoints):
        """Test temporal feature computation"""
        pfe = PoseFeatureExtractor()
        
        # First frame should have zero temporal features
        qt1 = pfe.update(sample_keypoints)
        
        # Second frame should compute temporal features
        qt2 = pfe.update(sample_keypoints + 10)  # Move keypoints
        
        # Temporal features (indices 1, 3, 4, 5, 7, 8, 12, 13) should be non-zero
        temporal_indices = [1, 3, 4, 5, 7, 8, 12, 13]
        assert any(qt2[i] > 0 for i in temporal_indices), "Temporal features should be computed"
