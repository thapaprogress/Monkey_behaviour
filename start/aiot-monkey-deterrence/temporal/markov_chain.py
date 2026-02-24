import numpy as np

class MarkovChain:
    def __init__(self, states):
        self.states = states
        self.n_states = len(states)
        self.trans_mat = self._init_transition_matrix()

    def _init_transition_matrix(self):
        # Initialize with biologically plausible transitions
        # States: A, F, G, T, V
        # Index: 0, 1, 2, 3, 4
        
        # P[i, j] = Prob(i -> j)
        P = np.array([
            # A -> A, F, G, T, V
            [0.1, 0.0, 0.0, 0.4, 0.5], # Aggression ends -> Transit or Vigilance
            
            # F -> A, F, G, T, V
            [0.05, 0.1, 0.3, 0.2, 0.35], # Feeding -> Grooming or Vigilance
            
            # G -> A, F, G, T, V
            [0.0, 0.2, 0.1, 0.2, 0.5], # Grooming -> Vigilance (interrupted)
            
            # T -> A, F, G, T, V
            [0.1, 0.4, 0.1, 0.1, 0.3], # Transit -> Feeding
            
            # V -> A, F, G, T, V
            [0.3, 0.1, 0.1, 0.4, 0.1], # Vigilance -> Aggression (escalation) or Transit
        ])
        
        # In HSMM, self-transitions are often 0 if duration is modeled explicitly.
        # But we can keep small values for robustness or if duration model allows length 1.
        # Normalizing rows
        for i in range(self.n_states):
            P[i] = P[i] / np.sum(P[i])
            
        return P

    def get_transition_matrix(self):
        return self.trans_mat

    def update_soft(self, prev_probs, curr_probs):
        # Soft counting update: N(i->j) += p(i)_t * p(j)_{t+1}
        # In a real online system, we'd accumulate counts and re-normalize periodically.
        # For this implementation, we'll keep it static or implement a simplified moving average
        pass
