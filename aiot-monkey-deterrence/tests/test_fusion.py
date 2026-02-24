import pytest
import numpy as np
from fusion.emission_fusion import fuse_emissions

class TestEmissionFusion:
    """Test suite for emission fusion"""
    
    def test_fusion_output_dimensions(self):
        """Test fusion output has correct dimensions"""
        pt = np.random.rand(5)
        qt_probs = np.random.rand(5)
        
        yt, fused = fuse_emissions(pt, qt_probs)
        
        assert yt.shape == (10,), f"Expected concatenated vector of dim 10, got {yt.shape}"
        assert fused.shape == (5,), f"Expected fused probs of dim 5, got {fused.shape}"
    
    def test_fusion_none_handling(self):
        """Test handling of None inputs"""
        pt = np.random.rand(5)
        qt_probs = np.random.rand(5)
        
        # Test pt = None
        yt1, fused1 = fuse_emissions(None, qt_probs)
        assert np.array_equal(yt1, qt_probs)
        assert np.array_equal(fused1, qt_probs)
        
        # Test qt_probs = None
        yt2, fused2 = fuse_emissions(pt, None)
        assert np.array_equal(yt2, pt)
        assert np.array_equal(fused2, pt)
    
    def test_fusion_weights(self):
        """Test fusion weights are applied correctly"""
        pt = np.ones(5)
        qt_probs = np.zeros(5)
        
        yt, fused = fuse_emissions(pt, qt_probs, weight_cnn=0.7)
        
        expected = 0.7 * pt + 0.3 * qt_probs
        assert np.allclose(fused, expected), "Fusion weights not applied correctly"
    
    def test_concatenation(self):
        """Test that concatenation preserves both inputs"""
        pt = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
        qt_probs = np.array([0.5, 0.4, 0.3, 0.2, 0.1])
        
        yt, _ = fuse_emissions(pt, qt_probs)
        
        assert np.array_equal(yt[:5], pt), "First 5 elements should be pt"
        assert np.array_equal(yt[5:], qt_probs), "Last 5 elements should be qt_probs"
