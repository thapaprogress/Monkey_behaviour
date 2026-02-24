# AIOT Monkey Deterrence System

A real-time, modular Python system for monkey behavior detection and deterrence using YOLOv8, Pose Estimation, CNN-LSTM, and HSMM.

## Project Structure
The project is contained within the `aiot-monkey-deterrence` directory.

- `app/`: Streamlit dashboard
- `models/`: YOLO and ONNX models
- `detection/`: YOLOv8 object detection
- `pose/`: YOLOv8 Pose estimation and feature engineering ($q_t$)
- `behavior/`: CNN-LSTM visual behavior inference ($p_t$)
- `fusion/`: Sensor fusion logic ($y_t$)
- `temporal/`: Markov Chain and HSMM ($X_t$)
- `config/`: Thresholds and settings

## Data Streams
- **$p_t$ (Visual Probability)**: 5-class probability vector from the CNN-LSTM model processing raw video frames.
- **$q_t$ (Pose Features)**: 14-dimensional vector describing keypoint-based features (angles, velocities, compactness).
- **$y_t$ (Fused Emission)**: The combined observation vector used by the HSMM to update state beliefs, robust to occlusion.

## Logic Overview
1. **Pose Signatures**: We explicitly map pose features (like "Wrist-to-mouth distance") to behaviors ("Feeding") to provide early warnings even if visual texture is ambiguous.
2. **HSMM vs Markov**: 
   - A simple **Markov Chain** models transition probabilities ($A \to B$).
   - The **HSMM (Hidden Semi-Markov Model)** adds explicit *duration modeling*. It prevents flickering (state jitter) by enforcing biologically plausible durations (e.g., Feeding takes time, Aggression is a burst).
3. **Aggression Risk**: We forecast risk $t+n$ frames ahead using the transition matrix and current pose escalation signs (acceleration & jitter).

## Setup instructions

1. **Install Dependencies**
   ```bash
   pip install -r aiot-monkey-deterrence/requirements.txt
   ```

2. **Setup Models**
   Run the setup script to download `yolov8n-pose.pt` and verify other models:
   ```bash
   python aiot-monkey-deterrence/scripts/setup_models.py
   ```
   *Note: `models/monkey.pt` and `models/cnn-lstm.onnx` must be present (they were migrated automatically if you ran the agent scripts).*

## Running the Application

Run the Streamlit app from the root or the project folder:

```bash
streamlit run aiot-monkey-deterrence/app/streamlit_app.py
```

- Select "Webcam" or upload a video.
- Observe Real-time detection, Pose Skeletons, and Risk Analysis.

## Ethical Note
This system is designed for **non-lethal deterrence**. It uses behavior recognition to trigger alerts or (in future) harmless deterrents (sound/ultrasound) only when specific high-risk behaviors are sustained, reducing habituation and harm.
