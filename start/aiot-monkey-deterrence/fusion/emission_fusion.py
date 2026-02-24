import numpy as np

def fuse_emissions(pt, qt_probs, weight_cnn=0.6):
    """
    Fuse CNN probabilities (pt) and Pose probabilities (qt_probs).
    
    Args:
        pt: (5,) np.array - Visual probabilities
        qt_probs: (5,) np.array - Pose-based probabilities
        weight_cnn: float - Weight given to CNN stream (0.0 to 1.0)
        
    Returns:
        yt: (5,) np.array - Fused probability vector
    """
    # print(f"DEBUG: Fuse pt={pt is None} qt={qt_probs is None}")
    if pt is None:
        return qt_probs, qt_probs
    if qt_probs is None:
        return pt, pt
        
    # Weighted Average or Bayesian Fusion?
    # Prompt says: yt = [pt ; qt] which implies concatenation for HSMM emission?
    # "Online HSMM Update ... bj(yt)"
    # Usually b_j(y_t) is the probability of observing y_t given state j.
    # If yt is concatenation, then b_j is multidimensional PDF.
    # HOWEVER, simplified approach often treats fusion as probability mixing
    # or Product of Experts.
    
    # "Comparative Data Streams: Fused yt = [pt ; qt]"
    # This implies the HSMM 'observation' is the concatenated vector (dim 10 or dim 5+14=19).
    # But for "Streamlit ... Behavior probability bars", we usually display a fused probability.
    
    # Let's return the concatenated vector for the HSMM to handle, 
    # BUT also provide a fused 'display' probability.
    
    # Since HSMM logic usually defines 'bj(yt)' as P(yt | state_j),
    # we need to know what yt is.
    # If the user says yt = [pt; qt], then yt is indeed the vector.
    
    yt = np.concatenate([pt, qt_probs]) # (10,)
    
    # Simple weighted fusion for display/debug
    fused_probs = (pt * weight_cnn) + (qt_probs * (1 - weight_cnn))
    
    return yt, fused_probs
