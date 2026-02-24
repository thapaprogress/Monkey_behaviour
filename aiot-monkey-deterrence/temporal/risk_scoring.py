import numpy as np

class RiskScorer:
    def __init__(self, current_state_probs, trans_mat, weights={'w_A': 0.7, 'w_E': 0.3}):
        self.w_A = weights['w_A']
        self.w_E = weights['w_E']
        self.P = trans_mat # (5, 5)

    def compute_risk(self, state_probs, qt, horizon_n=5):
        """
        Compute aggression risk t+n frames ahead.
        """
        # 1. Future State Projection
        # pi(t+n) = pi(t) * P^n
        future_dist = state_probs
        for _ in range(horizon_n):
            future_dist = np.dot(future_dist, self.P)
            
        prob_aggression_future = future_dist[0] # Index 0 is A
        
        # 2. Pose Escalation Score (wE)
        # Based on specific features in qt (e.g. accel, jitter)
        # qt indices: 12:accel, 13:jitter
        accel = qt[12]
        jitter = qt[13]
        
        # Normalize/Sigmoid these
        pose_risk = np.tanh((accel + jitter) / 20.0) # Heuristic normalization
        
        # 3. Total Risk
        risk_score = (self.w_A * prob_aggression_future) + (self.w_E * pose_risk)
        
        return min(max(risk_score, 0.0), 1.0)
