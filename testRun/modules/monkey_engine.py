import numpy as np
import collections
from modules.pose_features import PoseFeatureExtractor
from modules.hsmm import HSMM
from modules.online_decoder import OnlineDecoder
from modules.risk_scoring import RiskScorer

class MonkeyEngine:
    def __init__(self, track_id, states, durations, trans_mat, risk_weights):
        self.track_id = track_id
        self.states = states
        self.pfe = PoseFeatureExtractor()
        self.hsmm = HSMM(states, durations, trans_mat)
        self.decoder = OnlineDecoder(self.hsmm)
        self.risk_scorer = RiskScorer(self.hsmm.alpha, trans_mat, risk_weights)
        
        # State buffers
        self.cnn_buffer = []
        self.qt_history = collections.deque(maxlen=100)
        self.state_timeline = []
        self.last_state_record = None
        
        # Latest Analysis Results
        self.curr_state = "Scanning..."
        self.alpha = np.ones(len(states)) / len(states)
        self.fused_probs = self.alpha.copy()
        self.p_probs = self.alpha.copy() 
        self.q_probs = self.alpha.copy() 
        self.qt = np.zeros(48)
        self.current_risk = 0.0
        self.future_risk = 0.0
        self.history = collections.deque(maxlen=1000) # For CSV export

    def update_timeline(self, state_name, current_time):
        if self.last_state_record and self.last_state_record['state'] == state_name:
            self.last_state_record['end'] = current_time
            self.last_state_record['duration'] = current_time - self.last_state_record['start']
        else:
            new_record = {
                'state': state_name,
                'start': current_time,
                'end': current_time,
                'duration': 0.0
            }
            self.state_timeline.append(new_record)
            self.last_state_record = new_record
            if len(self.state_timeline) > 50:
                self.state_timeline.pop(0)

    def get_log_record(self, timestamp):
        return {
            'timestamp': timestamp,
            'track_id': self.track_id,
            'state': self.curr_state,
            'risk': self.current_risk,
            'future_risk': self.future_risk,
            'accel': self.qt[12],
            'jitter': self.qt[13]
        }
