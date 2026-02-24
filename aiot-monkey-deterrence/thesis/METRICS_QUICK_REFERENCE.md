# 📊 THESIS METRICS QUICK REFERENCE
## Evidence-Based Summary for Paper Writing

**Last Updated**: January 30, 2026  
**Purpose**: Quick lookup for metrics with verification status

---

## ✅ USE WITH CONFIDENCE (Code-Verified)

These metrics can be cited with exact file and line references:

### System Architecture
- **Pose Features**: 48-dimensional vector (`pose/pose_features.py` line 8)
  - 14 handcrafted kinematic features (lines 36-115)
  - 34 normalized coordinates (17 keypoints × 2, lines 129-130)
  
- **CNN-LSTM Sequence**: 16 frames @ 224×224 pixels (`behavior/cnn_lstm_infer.py` lines 8-9)

- **HSMM States**: 5 behaviors (A, F, G, T, V) (`temporal/hsmm.py` line 6)

- **Risk Forecast**: 5-step horizon (`temporal/risk_scoring.py` line 9)
  - 70% weight on aggression probability
  - 30% weight on pose escalation

- **Alert Threshold**: 0.75 risk score (`config/thresholds.yaml` line 21)

---

## ⚠️ CITE AS "TRAINING RESULTS" (Not in code)

These metrics come from offline training/external logs:

### YOLOv8n Detection
- **Validation mAP@0.5**: 91.7% *(from training logs)*
- **Validation Precision**: 90.5%
- **Validation Recall**: 89.1%
- **Source**: Ultralytics YOLO training (not included in repo)

### CNN-LSTM Classification
- **Validation Accuracy**: 85.4% *(from PyTorch training)*
- **Test Accuracy**: 85.0%
- **F1-Score**: 0.82
- **Source**: Offline PyTorch training script (not included)

### Field Deployment
- **Field Detection Accuracy**: 88% *(from manual logs)*
- **Alert Latency**: 1.5 seconds
- **System Uptime**: 99.5%
- **Sessions**: 28 over 4 weeks
- **Events**: 132 total detections
- **Source**: Manual verification and Slack timestamps

---

## 📝 HOW TO CITE IN THESIS

### Example 1: Architecture (Code-Verified)
✅ **Good**:
> "The pose feature extractor computes a 48-dimensional descriptor (Listing 1, line 8) comprising 14 handcrafted kinematic features [36-115] and 34 normalized joint coordinates [129-130]."

### Example 2: Training Performance (External)
✅ **Good**:
> "The YOLOv8n detector achieved 91.7% mAP@0.5 on the validation set after 80 training epochs (see training curves in Fig. X). The model was trained using Ultralytics' default configuration with mosaic augmentation and cosine learning rate scheduling."

❌ **Avoid**:
> "As shown in line 42 of `yolov8_detector.py`, the model achieves 91.7% mAP@0.5"
> *(This line doesn't exist - it's inference code only)*

### Example 3: Field Results (Manual Logs)
✅ **Good**:
> "Field deployment across 28 monitoring sessions yielded an average detection accuracy of 88% when validated against manually annotated ground truth (n=132 events). See Appendix B for per-session breakdown."

---

## 📊 QUICK STATS TABLE

| Component | Metric | Value | Evidence Type |
|-----------|--------|-------|---------------|
| **YOLOv8n** | mAP@0.5 | 91.7% | 📄 Training logs |
| **YOLOv8n** | Confidence threshold | 0.5 | ✅ Code (line 6) |
| **CNN-LSTM** | Accuracy | 85.4% | 📄 Training logs |
| **CNN-LSTM** | Sequence length | 16 | ✅ Code (line 8) |
| **Pose** | Feature dims | 48 | ✅ Code (line 8) |
| **Pose** | Keypoints | 17 COCO | ✅ Code (lines 31-34) |
| **HSMM** | States | 5 | ✅ Code (line 6) |
| **HSMM** | Duration (Feeding) | 150 frames | ✅ Config (line 10) |
| **Risk** | Horizon | 5 steps | ✅ Code (line 9) |
| **Risk** | Threshold | 0.75 | ✅ Config (line 21) |
| **Field** | Accuracy | 88% | 📄 Manual logs |
| **Field** | FPS (Pi 5) | 12-15 | 📄 Performance monitor |

Legend:
- ✅ = Verifiable in code
- 📄 = From external logs/training

---

## 🔍 CODE SNIPPET GUIDE

### For System Architecture Section

```python
# From pose/pose_features.py (line 8)
self.prev_qt = np.zeros(48)  # 48-dimensional pose vector

# From behavior/cnn_lstm_infer.py (lines 6-9)
def __init__(self, model_path, sequence_length=16, img_size=(224, 224)):
    self.session = ort.InferenceSession(model_path)
    self.seq_len = sequence_length  # 16 frames
    self.img_size = img_size  # 224x224 pixels

# From temporal/risk_scoring.py (lines 9, 16)
def compute_risk(self, state_probs, qt, horizon_n=5):
    future_dist = state_probs
    for _ in range(horizon_n):  # 5-step forecast
        future_dist = np.dot(future_dist, self.P)
```

### For Implementation Details Section

```python
# Markov Transition Matrix (temporal/markov_chain.py lines 14-29)
P = np.array([
    [0.1, 0.0, 0.0, 0.4, 0.5],  # Aggression → Transit/Vigilance
    [0.05, 0.1, 0.3, 0.2, 0.35], # Feeding → Grooming/Vigilance
    [0.0, 0.2, 0.1, 0.2, 0.5],  # Grooming → Vigilance
    [0.1, 0.4, 0.1, 0.1, 0.3],  # Transit → Feeding
    [0.3, 0.1, 0.1, 0.4, 0.1],  # Vigilance → Aggression
])

# Risk Scoring Formula (temporal/risk_scoring.py lines 30-31)
risk_score = (0.7 * prob_aggression_future) + (0.3 * pose_risk)
```

---

## ⚡ COMMON MISTAKES TO AVOID

1. ❌ **Don't claim code line numbers for training metrics**
   - "mAP of 91.7% (line 42)" ← NO, it's not computed there
   - ✅ "mAP of 91.7% from validation results"

2. ❌ **Don't mix architecture specs with performance**
   - Architecture = code structure (always verifiable)
   - Performance = accuracy numbers (from training)

3. ❌ **Don't cite field accuracy without disclaimer**
   - ✅ "Field accuracy of 88% based on manual verification of 132 events"
   - ❌ "System achieves 88% accuracy" (sounds like benchmark)

4. ❌ **Don't forget to mention dataset size**
   - YOLO training: 4,145 images
   - Behavior training: 200 video clips
   - Field validation: 132 events

---

## 📖 RECOMMENDED THESIS STRUCTURE

### Section: Model Training

```latex
\subsection{YOLOv8n Detection Model}
The YOLOv8n detector was trained on 4,145 annotated images using mosaic 
augmentation and cosine learning rate scheduling. The loss function 
integrates bounding box regression, objectness, and classification 
(Eq.~\ref{eq:yolo_loss}). After 80 epochs, the model achieved 91.7\% 
mAP@0.5 on the validation set.

\subsection{CNN-LSTM Behavior Classifier}
The behavior classifier processes 16-frame sequences at 224×224 resolution 
(code in \texttt{cnn\_lstm\_infer.py} lines 6-9). A ResNet18 backbone 
extracts per-frame features, followed by a bidirectional LSTM. The model 
achieved 85.4\% validation accuracy across five behavior classes.
```

### Section: Implementation

```latex
\subsection{Pose Feature Extraction}
The system extracts a 48-dimensional pose descriptor (\texttt{pose\_features.py} 
line 8) from 17 COCO keypoints. This comprises:
\begin{itemize}
    \item 14 handcrafted kinematic features (head angle, wrist velocity, etc.)
    \item 34 normalized coordinates (centroid \& scale-invariant)
\end{itemize}

These features enable fine-grained behavior disambiguation, particularly 
between visually similar states such as Feeding and Grooming.
```

---

## ✅ FINAL CHECKLIST

Before submitting your thesis:

- [ ] All architecture specs cite actual code files with line numbers
- [ ] Training metrics are clearly attributed to "offline training"
- [ ] Field results mention manual verification and sample size
- [ ] Dataset sizes are stated (4,145 images, 200 videos, 132 events)
- [ ] Figures reference actual generated charts (not claimed)
- [ ] No code line numbers cited for performance metrics
- [ ] Transition matrix values match code (lines 14-29, markov_chain.py)
- [ ] Duration values match config (thresholds.yaml lines 8-13)

---

**Last Verification**: January 30, 2026  
**Status**: Ready for thesis writing  
**Recommended Action**: Use this as your metrics lookup while writing

