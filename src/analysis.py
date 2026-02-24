import numpy as np
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class HSMMEngine:
    def __init__(self, states=None):
        self.states = states or config.BEHAVIORS
        self.num_states = len(self.states)
        
        # 1. Transition Matrix (P)
        self.P = np.eye(self.num_states) * 0.7 + 0.3 / self.num_states
        self.P /= self.P.sum(axis=1, keepdims=True)
        
        # State estimation (Alpha)
        self.alpha = np.ones(self.num_states) / self.num_states
        
        # Duration Modeling (Time Delay)
        # We track how long we've been in the current estimated state.
        self.current_state_idx = 0 
        self.duration = 0
        self.min_duration_table = {0: 10, 1: 30, 2: 30, 3: 5, 4: 15} # Frame thresholds (Aggression=Short, Feed=Long)

        # Mapping
        self.state_map = {name: i for i, name in enumerate(self.states)}

    def _heuristic_pose_probs(self, keypoints):
        """Generates q_t based on simple geometric rules."""
        # ... (Same as before, kept for brevity in this replace block context) ...
        # (Assuming the tool keeps the existing method if I don't touch it? 
        #  Wait, replace_file_content replaces the BLOCK. I need to be careful not to delete _heuristic_pose_probs
        #  if I selected the range covering it. 
        #  Actually, the previous tool call inserted it. I should just update __init__ and update/fuse methods.
        #  I will assume I am replacing the Class definition parts. 
        #  Safest is to rewrite the whole class to avoid context errors given the complexity.)
        
        # RE-INJECTING _heuristic_pose_probs for safety since I am replacing the whole class structure in many ways
        probs = np.ones(self.num_states) * 0.1 
        if keypoints is None or len(keypoints) == 0: return probs / probs.sum()
        kp = np.array(keypoints)
        if len(kp.shape) == 3: kp = kp[0]
        if kp.shape != (17, 3): return probs / probs.sum()

        def get_p(idx): return kp[idx][:2]
        nose = get_p(0)
        l_wrist, r_wrist = get_p(9), get_p(10)
        l_shoulder, r_shoulder = get_p(5), get_p(6)
        
        d_ln, d_rn = np.linalg.norm(l_wrist - nose), np.linalg.norm(r_wrist - nose)
        if d_ln < 40 or d_rn < 40: probs[1] += 0.6 
        if l_wrist[1] < l_shoulder[1] or r_wrist[1] < r_shoulder[1]: probs[0] += 0.5 
        d_hands = np.linalg.norm(l_wrist - r_wrist)
        if d_hands < 30: probs[2] += 0.4 
        avg_shoulder_y = (l_shoulder[1] + r_shoulder[1]) / 2
        if nose[1] < avg_shoulder_y - 20: probs[4] += 0.3 
        return probs / probs.sum()

    def fuse_emissions(self, cnn_probs, pose_features):
        pose_probs = self._heuristic_pose_probs(pose_features)
        w_cnn, w_pose = 0.7, 0.3
        y_t = (w_cnn * cnn_probs) + (w_pose * pose_probs)
        y_t /= y_t.sum()
        return y_t, pose_probs

    def update(self, cnn_probs, pose_features=None):
        """
        Algorithm 2: HSMM Online Update with Explicit Duration (Time Delay).
        """
        if cnn_probs is None:
            return self.states[self.current_state_idx], {}

        # 1. Fusion
        emission_probs, pose_probs = self.fuse_emissions(cnn_probs, pose_features)

        # 2. HSMM Forward (Alpha update)
        alpha_pred = np.dot(self.alpha, self.P)
        alpha_new = alpha_pred * emission_probs
        norm_val = np.sum(alpha_new)
        self.alpha = alpha_new / norm_val if norm_val > 0 else alpha_pred
        
        # 3. Explicit Duration (Time Delay) Logic ("Solving Jitter")
        # Soft Counting: We prefer to stay in current state until evidence is strong OR duration > min
        
        dataset_proposed_idx = np.argmax(self.alpha)
        min_dur = self.min_duration_table.get(self.current_state_idx, 10)
        
        smoothed_idx = self.current_state_idx # Default: stick
        
        if dataset_proposed_idx == self.current_state_idx:
            self.duration += 1
            smoothed_idx = self.current_state_idx
        else:
            # Proposed change
            # Rule: Only switch if (Duration > Min) OR (Confidence > High Threshold)
            # This implements the "Time Delay" visually
            confidence = self.alpha[dataset_proposed_idx]
            if self.duration > min_dur or confidence > 0.8:
                self.current_state_idx = dataset_proposed_idx
                self.duration = 0 # Reset
                smoothed_idx = dataset_proposed_idx
            else:
                # Squelch the change (Jitter solved)
                self.duration += 1
                smoothed_idx = self.current_state_idx

        debug_info = {
            "raw_cnn_probs": cnn_probs,
            "connected_pose_probs": pose_probs,
            "fused_probs": emission_probs,
            "alpha": self.alpha,
            "duration": self.duration,
            "min_threshold": min_dur,
            "action": "Switching" if smoothed_idx == dataset_proposed_idx and self.current_state_idx != dataset_proposed_idx else "Holding",
            "raw_state": self.states[np.argmax(cnn_probs)], 
            "smoothed_state": self.states[smoothed_idx]
        }
        
        return self.states[smoothed_idx], debug_info

class RiskForecaster:
    def __init__(self, hsmm_engine):
        self.engine = hsmm_engine
        # Risk weights for behaviors: [Aggression, Feeding, Grooming, Transit, Vigilance]
        self.risk_weights = np.array([0.9, 0.2, 0.1, 0.3, 0.5]) 
        self.w_A = 0.8
        self.w_e = 0.2
        self.state_map = hsmm_engine.state_map

    def _calculate_pose_escalation(self, pose_features):
        """
        Calculates e_t based on keypoints (e.g., hands raised).
        """
        if pose_features is None or len(pose_features) == 0:
            return 0.0
            
        kp = np.array(pose_features)
        if len(kp.shape) == 3: kp = kp[0]
        if kp.shape != (17, 3): return 0.0
        
        # Simple Rule: Hands (9, 10) above Head (0, 1, 2) -> High Escalation
        # Note: YOLO coordinates, y=0 is top. So Smaller Y = Higher.
        
        nose_y = kp[0][1]
        l_wrist_y = kp[9][1]
        r_wrist_y = kp[10][1]
        
        # If wrists are above (less than) nose
        escalation = 0.0
        if l_wrist_y < nose_y: escalation += 0.4
        if r_wrist_y < nose_y: escalation += 0.4
        
        return min(escalation, 1.0)

    def forecast(self, current_state, pose_features=None, lookahead=5):
        """
        Calculates the risk score based on future state probabilities + Pose Escalation.
        """
        if current_state not in self.engine.state_map:
            return 0.0, np.zeros(self.engine.num_states)
            
        current_idx = self.engine.state_map[current_state]
        
        # 1. Transition Risk (Markov)
        future_risk_accum = 0.0
        future_dist = np.zeros(self.engine.num_states)
        
        # 2. Pose Escalation (e_t)
        # This solves the "Jitter" by adding a physical confirmation layer
        # If model flickers to "Aggression" but hands are down, risk stays lower.
        pose_escalation = self._calculate_pose_escalation(pose_features)

        for k in range(1, lookahead + 1):
            P_k = np.linalg.matrix_power(self.engine.P, k)
            dist_k = P_k[current_idx, :]
            
            # Risk for this step
            step_risk = np.sum(dist_k * self.risk_weights)
            future_risk_accum += step_risk
            
            if k == lookahead:
                future_dist = dist_k 

        # Weighted Sum: Forecasted Behavior Risk + Physical Pose Escalation
        total_risk = (self.w_A * (future_risk_accum / lookahead)) + (self.w_e * pose_escalation)
        
        return min(max(total_risk, 0.0), 1.0), future_dist

    def predict_trajectory(self, current_state, steps=5):
        """
        Returns the detailed prediction chain for the dashboard table.
        """
        if current_state not in self.engine.state_map:
            return []
            
        current_idx = self.engine.state_map[current_state]
        trajectory = []
        
        # Initial state vector
        vec = np.zeros(self.engine.num_states)
        vec[current_idx] = 1.0
        
        for k in range(1, steps + 1):
            # Propagate
            vec = np.dot(vec, self.engine.P)
            
            # Find most likely state
            max_idx = np.argmax(vec)
            prob = vec[max_idx]
            predicted_state = self.engine.states[max_idx]
            
            # Risk contribution
            risk_val = self.risk_weights[max_idx]
            
            trajectory.append({
                "Step": f"t+{k}",
                "Predicted Behavior": predicted_state,
                "Probability": prob,
                "Risk Contribution": risk_val
            })
            
        return trajectory
