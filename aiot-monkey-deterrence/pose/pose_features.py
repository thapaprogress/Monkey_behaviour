import numpy as np
from scipy.spatial.distance import euclidean

class PoseFeatureExtractor:
    def __init__(self, window_size=30):
        self.history = [] # List of keypoints (17, 3)
        self.window_size = window_size
        self.prev_qt = np.zeros(48) # Updated size 14->48
    
    def update(self, keypoints):
        """
        Update history and compute features qt for the current frame.
        Args:
            keypoints: (17, 3) np.array [x, y, conf]
        Returns:
            qt: (14,) np.array features
        """
        if keypoints is None:
            # Return zero vector or previous vector if no pose detected
            return np.zeros(48)

        self.history.append(keypoints)
        if len(self.history) > self.window_size:
            self.history.pop(0)
            
        return self._compute_features(keypoints)
        
    def _compute_features(self, kpts):
        """
        Compute the 14 core pose features.
        Keypoint Map:
        0: nose, 1: leye, 2: reye, 3: lear, 4: rear
        5: lsho, 6: rsho, 7: lelb, 8: relb, 9: lwri, 10: rwri
        11: lhip, 12: rhip, 13: lkne, 14: rkne, 15: lank, 16: rank
        """
        features = np.zeros(14)

        # Helper to get point
        def p(idx): return kpts[idx, :2]

        # f1: Head angle (angle of line connecting ears relative to horizontal, or nose-neck verticality)
        # Using Nose (0) to Mid-Shoulder as head inclination (approx) for "Head Angle"
        mid_shoulder = (p(5) + p(6)) / 2
        nose = p(0)
        vec_head = nose - mid_shoulder
        f1_angle = np.arctan2(vec_head[1], vec_head[0]) # Radians
        features[0] = f1_angle

        # f3: Torso pitch (Mid-Hip to Mid-Shoulder angle)
        mid_hip = (p(11) + p(12)) / 2
        vec_torso = mid_shoulder - mid_hip
        f3_angle = np.arctan2(vec_torso[1], vec_torso[0])
        features[2] = f3_angle

        # f7: Wrist-to-mouth distance (min of left/right wrist to nose)
        d_lw_nose = euclidean(p(9), p(0))
        d_rw_nose = euclidean(p(10), p(0))
        features[6] = min(d_lw_nose, d_rw_nose)

        # f10: Limb extension magnitude (average dist of wrist-shoulder, ankle-hip)
        ext_arms = (euclidean(p(9), p(5)) + euclidean(p(10), p(6))) / 2
        ext_legs = (euclidean(p(15), p(11)) + euclidean(p(16), p(12))) / 2
        features[9] = ext_arms + ext_legs

        # f11: Body compactness (ratio of bounding box area to torso length squared?)
        # Approximating with average distance of all points to centroid
        centroid = np.mean(kpts[:, :2], axis=0)
        dist_sum = np.sum([euclidean(kpts[i, :2], centroid) for i in range(17)])
        features[10] = 1.0 / (dist_sum + 1e-5) # Higher = more compact

        # f12: Upright posture score (verticality of torso vector)
        # -PI/2 is vertical up. deviation from -PI/2
        features[11] = abs(f3_angle - (-np.pi/2)) # Lower is more upright

        # Temporal Features (need history)
        if len(self.history) >= 2:
            prev_kpts = self.history[-2]
            dt = 1.0 # Assume frame steps are constant unit

            # f2: Head ang vel
            prev_head = prev_kpts[0, :2] - ((prev_kpts[5, :2] + prev_kpts[6, :2])/2)
            prev_f1 = np.arctan2(prev_head[1], prev_head[0])
            features[1] = abs(f1_angle - prev_f1)

            # f4: Torso pitch vel
            prev_torso = ((prev_kpts[5]+prev_kpts[6])/2) - ((prev_kpts[11]+prev_kpts[12])/2)
            prev_f3 = np.arctan2(prev_torso[1], prev_torso[0])
            features[3] = abs(f3_angle - prev_f3)

            # f5, f6: Wrist speeds
            features[4] = euclidean(p(9), prev_kpts[9, :2])
            features[5] = euclidean(p(10), prev_kpts[10, :2])

            # f8: Hip centroid velocity
            prev_mid_hip = (prev_kpts[11, :2] + prev_kpts[12, :2]) / 2
            features[7] = euclidean(mid_hip, prev_mid_hip)

            # f9: Step frequency (Proxy: ankle velocity magnitude average)
            l_ank_vel = euclidean(p(15), prev_kpts[15, :2])
            r_ank_vel = euclidean(p(16), prev_kpts[16, :2])
            features[8] = (l_ank_vel + r_ank_vel) / 2

            # f13: Acceleration magnitude (change in centroid velocity)
            # Need 3 frames for accel, using difference of 'velocity' feature for approx
            features[12] = abs(features[7] - self.prev_qt[7]) 
            
            # f14: Pose jitter (variance of keypoints over small window)
            # Simplified: sum of all keypoint movements
            movements = np.sum([euclidean(kpts[i, :2], prev_kpts[i, :2]) for i in range(17)])
            features[13] = movements

            # f14: Pose jitter (variance of keypoints over small window)
            # Simplified: sum of all keypoint movements
            movements = np.sum([euclidean(kpts[i, :2], prev_kpts[i, :2]) for i in range(17)])
            features[13] = movements

        # --- NEW: Centroid-Normalized Coordinates (34 values) ---
        # Calculate centroid
        centroid = np.mean(kpts[:, :2], axis=0)
        
        # Calculate scale (e.g., max distance from centroid, or torso length)
        # Using torso length (mid_shoulder to mid_hip) as scale factor to be invariant to size
        # If torso length is too small (e.g. partial detection), fallback to 1.0
        torso_len = np.linalg.norm((p(5)+p(6))/2 - (p(11)+p(12))/2)
        scale = torso_len if torso_len > 1.0 else 1.0
        
        # Compute normalized coordinates
        # Shape: (17, 2) -> flatten to (34,)
        norm_coords = (kpts[:, :2] - centroid) / scale
        norm_coords_flat = norm_coords.flatten()
        
        # Concatenate: [14 handcrafted] + [34 raw normalized] = 48 features
        final_qt = np.concatenate([features, norm_coords_flat])

        self.prev_qt = final_qt
        return final_qt

    def compute_probabilities(self, qt):
        """
        Heuristic mapping of pose features qt to behavior probabilities.
        Classes: [Aggression, Feeding, Grooming, Transit, Vigilance]
        Returns:
            probs: (5,) np.array summing to 1
        """
        # qt indices:
        # 0:f1_head_ang, 1:f2_head_vel, 2:f3_torso_ang, 3:f4_torso_vel
        # 4:f5_lw_spd, 5:f6_rw_spd, 6:f7_w2m_dist, 7:f8_hip_vel
        # 8:f9_step_freq, 9:f10_limb_ext, 10:f11_compact, 11:f12_upright
        # 12:f13_accel, 13:f14_jitter

        scores = np.zeros(5) # A, F, G, T, V

        # --- Rule Implementations ---

        # Feeding (F): Low head angle, Repetitive wrist, Small w2m dist, Low hip vel
        # Index 1.
        s_feed = 0
        if qt[6] < 50: s_feed += 2.0 # Close w2m
        if qt[4] > 2 or qt[5] > 2: s_feed += 1.0 # Wrist motion
        if qt[7] < 2: s_feed += 1.0 # Low hip vel
        scores[1] = s_feed

        # Grooming (G): Small wrist motion, very low loco, high compact
        # Index 2.
        s_groom = 0
        if qt[10] > 0.01: s_groom += 1.5 # Compact
        if qt[7] < 1: s_groom += 2.0 # Stationary
        if 0.5 < qt[4] < 5: s_groom += 1.0 # Small wrist motion
        scores[2] = s_groom

        # Transit (T): High hip vel, High step freq, Extended
        # Index 3.
        s_trans = 0
        if qt[7] > 5: s_trans += 3.0 # Moving
        if qt[8] > 5: s_trans += 2.0 # Stepping
        if qt[9] > 100: s_trans += 1.0 # Extended
        scores[3] = s_trans

        # Vigilance (V): High head rot vel, Upright, Low loco
        # Index 4.
        s_vig = 0
        if qt[1] > 0.1: s_vig += 2.0 # Head scanning
        if qt[11] < 0.5: s_vig += 2.0 # Upright
        if qt[7] < 3: s_vig += 1.0 # Not moving much
        scores[4] = s_vig

        # Aggression (A): Forward lean, Rapid ext, High accel/jitter
        # Index 0.
        s_aggr = 0
        if qt[2] > 0: s_aggr += 1.0 # Crunched/Forward lean?
        if qt[12] > 5: s_aggr += 2.0 # Accel
        if qt[13] > 10: s_aggr += 2.0 # Jitter
        scores[0] = s_aggr

        # Softmax
        exp_scores = np.exp(scores)
        probs = exp_scores / np.sum(exp_scores)
        return probs
