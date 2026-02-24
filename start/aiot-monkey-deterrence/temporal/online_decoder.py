from .hsmm import HSMM

class OnlineDecoder:
    def __init__(self, hsmm_instance):
        self.hsmm = hsmm_instance
        
    def decode(self, emission_probs):
        """
        Wrapper to update HSMM and return the most likely state.
        """
        alpha, state_idx = self.hsmm.update(emission_probs)
        return state_idx, alpha
