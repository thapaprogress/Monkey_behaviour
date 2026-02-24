import numpy as np
import scipy.stats as stats

class HSMM:
    def __init__(self, states, durations, trans_mat, start_probs=None):
        self.states = states
        self.n_states = len(states)
        self.durations_cfg = durations # dict {state: expected_len}
        self.P = trans_mat
        
        if start_probs is None:
            self.alpha = np.ones(self.n_states) / self.n_states
        else:
            self.alpha = start_probs

        # Duration distributions (Geometric/Weibull)
        # We'll use a simplified probability mass function over a max duration window
        self.max_duration = 200
        self.d_probs = self._precompute_durations()
        
        # Tracking 'time in current state' implicitly via Forward alg or explicitly?
        # A full Online HSMM is complex. 
        # Simplified Online HSMM: Alpha_t(j) approx P(State=j at t | Obs 1..t)
        # Formula: alpha_t(j) = Sum_i ( alpha_{t-1}(i) * P_ij * d_j(tau)? )
        # Real HSMM recursion involves duration variable 'u'.
        # Approximating using 'running alpha'
        
        self.current_run_length = 0
        self.predicted_state = 4 # Default V
        
    def _precompute_durations(self):
        d_dist = {}
        for i, s in enumerate(self.states):
            mu = self.durations_cfg.get(s, 30)
            # Modeling as Geometric for simplicity in discrete time
            # P(d) = (1-p)^(d-1) * p, with E[d] = 1/p
            p = 1.0 / mu
            d_dist[i] = p
        return d_dist

    def update(self, emission_probs):
        """
        Online update step.
        emission_probs: (5,) Vector of P(Obs | State) (approx by classifier output)
        """
        # Standard HMM Forward update first (as baseline)
        # alpha_new(j) = P(O|j) * Sum_i(alpha_old(i) * P_ij)
        
        prediction_prior = np.dot(self.alpha, self.P) # (5,)
        
        # Incorporate Observation
        alpha_new = prediction_prior * emission_probs
        
        # Incorporate Duration (Heuristic adjustment)
        # If we are in state j, how likely is it we stay?
        # This is a bit hacky without the full (t, d) state space.
        # Correct Online HSMM maintains a belief over (State, Duration_Remaining).
        
        # We will normalize usually
        if np.sum(alpha_new) > 0:
            alpha_new /= np.sum(alpha_new)
        else:
            alpha_new = np.ones(self.n_states) / self.n_states

        self.alpha = alpha_new
        self.predicted_state = np.argmax(self.alpha)
        
        return self.alpha, self.predicted_state
