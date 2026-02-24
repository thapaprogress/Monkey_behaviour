# 🧠 Technical Report: Markov Model & HSMM Architecture

This report details the mathematical implementation of the behavioral AI used in the **Sentinel AI** system. The system combines three layers: **Markov Chains** (History), **HSMM** (Time), and **Risk Scoring** (Future).

---

## 1. The Markov Chain Layer (`markov_chain.py`)

The Markov Chain defines the "Biological Logic" of how a monkey moves from one behavior to another.

### 📝 The Transition Matrix ($P$)
The core of the model is the **Transition Matrix**, where each cell $P[i, j]$ represents the probability of moving from state $i$ to state $j$.

| From \ To | Aggression | Feeding | Grooming | Transit | Vigilance |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Aggression** | 0.1 | 0.0 | 0.0 | 0.4 | 0.5 |
| **Feeding** | 0.05 | 0.1 | 0.3 | 0.2 | 0.35 |
| **Grooming** | 0.0 | 0.2 | 0.1 | 0.2 | 0.5 |
| **Transit** | 0.1 | 0.4 | 0.1 | 0.1 | 0.3 |
| **Vigilance** | 0.3 | 0.1 | 0.1 | 0.4 | 0.1 |

#### **Logic Example:**
- `Vigilance -> Aggression (0.3)`: A monkey watching carefully (Vigilance) is likely to attack if it feels threatened.
- `Aggression -> Feeding (0.0)`: A monkey is biologically unlikely to start eating immediately after an aggressive outburst without first scanning (Vigilance) or leaving (Transit).

---

## 2. The HSMM Engine (`hsmm.py`)

Standard HMMs only care about the sequence. The **Hidden Semi-Markov Model (HSMM)** adds **Duration**.

### 🧬 Input: Emission Fusion
The model receives a fused vector $y_t$ (from `emission_fusion.py`):
- **Visual Stream ($p_t$):** CNN-LSTM output (e.g., "Mouth moving" -> Feeding).
- **Pose Stream ($q_t$):** Pose-based kinetics (e.g., "High Jitter" -> Aggression).
- **Output:** A fused probability vector that tells the HSMM what the AI *sees* right now.

### ⏳ Time-Aware Filtering
The HSMM uses a **Prior Distribution** for duration. If the `thresholds.yaml` says "Feeding" should last ~30 frames ($E[d]=30$):
- **Input**: Current Belief $\alpha_{t-1}$ + New AI Detection $E_t$.
- **Process**:
  ```python
  prediction_prior = np.dot(self.alpha, self.trans_mat) # Markov Step
  alpha_new = prediction_prior * emission_probs # Visual Step
  ```
- **Result**: The system ignores "eye blinks" or temporary vision glitches. It will only switch states if the new behavior is seen consistently for a duration that makes sense.

---

## 3. Proactive Risk Projection (`risk_scoring.py`)

This is the system's "Time Machine." It uses the Transition Matrix to look $n$ steps ahead.

### 🔮 Equation: $n$-Step Prediction
To project where the monkey will be in 0.5 seconds (15 frames), we calculate:
$$\pi_{t+n} = \pi_{t} \cdot P^{n}$$

- **Input**: Current Belief State $\pi_t$.
- **Process**:
  ```python
  future_dist = state_probs
  for _ in range(horizon_n): # Loop 15 times
      future_dist = np.dot(future_dist, self.P)
  ```
- **Output**: The probability of the monkey being in an **Aggressive** state half a second from now. 

### ⚡ Combining with Kinetics
The final **Risk Score** combines this future projection with the current "energy" of the monkey:
$$Risk = (W_{Future} \cdot P_{Aggression\_Future}) + (W_{Pose} \cdot (Accel + Jitter))$$

---

## 🚀 Summary of Data Flow

1.  **AI Vision**: Sees current keypoints and pixels.
2.  **Fusion**: Combines vision + pose into a single "Observation."
3.  **HSMM**: Applies the **Markov Matrix** and **Duration Filter** to decide the current behavior.
4.  **Matrix Powering**: Powers the Markov Matrix ($P^{15}$) to predict the future.
5.  **Dashboard**: Displays the results in the table and the "Future Intent" meter.
