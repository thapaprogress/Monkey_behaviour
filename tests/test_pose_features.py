
import sys
import os
import numpy as np

# Adjust path to find modules
# aiot-monkey-deterrence is in the parent directory relative to tests/
# We want to import from 'pose', which is inside 'aiot-monkey-deterrence'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../aiot-monkey-deterrence')))

from pose.pose_features import PoseFeatureExtractor

def test_feature_vector_size():
    pfe = PoseFeatureExtractor()
    
    # Mock keypoints: 17 keypoints, (x, y, conf)
    # Just random values
    keypoints = np.random.rand(17, 3) * 640 
    
    qt = pfe.update(keypoints)
    
    print(f"Feature vector size: {len(qt)}")
    
    if len(qt) == 48:
        print("SUCCESS: Feature vector size is 48.")
        
        # Check if first 14 are not all zero (some should be non-zero due to random input)
        # Note: some might be zero if history is not full, but let's check basic sanity
        print(f"First 14 features (derived): {qt[:14]}")
        
        # Check if last 34 are normalized coordinates
        print(f"Last 34 features (coords): {qt[14:]}")
        
        # Check for NaNs
        if np.isnan(qt).any():
             print("FAILURE: NaN values found in feature vector.")
        else:
             print("SUCCESS: No NaNs found.")

    else:
        print(f"FAILURE: Expected size 48, got {len(qt)}")

if __name__ == "__main__":
    test_feature_vector_size()
