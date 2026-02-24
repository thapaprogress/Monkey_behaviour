# 🛡️ Sentinel Behavioral AI: Raspberry Pi 5 Deployment Guide

This guide details how to deploy, configure, and automate the **Sentinel Behavioral AI** on your Raspberry Pi 5.

---

## 🚀 1. Initial Setup & Installation

### 📋 Prerequisites
- **Hardware**: Raspberry Pi 5 (8GB recommended).
- **OS**: 64-bit Raspberry Pi OS (Bookworm).
- **Environment**: You must be connected to the Internet for the first run to download AI libraries.

### 📥 Step-by-Step Installation
1.  **Transfer Folder**: Copy the `testRun` folder to your Pi (e.g., to `/home/pi/Desktop/testRun`).
2.  **Open Terminal**: Navigate to the folder:
    ```bash
    cd ~/Desktop/testRun
    ```
3.  **Run the Launcher**:
    ```bash
    bash run_pi.sh
    ```
    *This script will automatically create a Virtual Environment (`venv`) and install all necessary AI libraries.*

### 🛠️ Troubleshooting Installation
If you see errors like `ModuleNotFoundError` or `Failed to install numpy`, run this manual fix:
```bash
sudo apt update && sudo apt install -y python3-numpy python3-opencv python3-plotly
```

---

## 📡 2. Remote Access (Headless Mode)

You don't need a monitor connected to the Pi to see the dashboard. You can access it from your Laptop or Phone:

1.  **Look at the Terminal**: After running `bash run_pi.sh`, it will print:
    `🔗 Access your dashboard at: http://192.168.x.x:8501`
2.  **Open Browser**: On your other device (connected to the same Wi-Fi), enter that URL.

---

## 🧠 3. Advanced Monitoring Features

### 📱 Slack Alerts (Phone Notifications)
- **Automatic Alerts**: The system is pre-configured with your Slack token.
- **Multi-Monkey Detection**: If **2 or more monkeys** are detected, a special "Group Detected" alert with a screenshot is sent to Slack.
- **High Risk**: Individual alerts are sent if a monkey's Aggression Risk exceeds the threshold.

### 🔮 Predictive Intent Gauge
- The dashboard features a **"Future Intent"** meter.
- It calculates the probability of aggression **0.5 seconds into the future** using the HSMM engine.
- If the meter turns **Red**, the monkey is highly likely to escalate soon.

### 💾 Data Logging & Session Persistence
- **Behavioral Logs**: Every movement and risk score is saved to `testRun/logs/Behavior_logs.csv`.
- **Evidence Images**: High-risk screenshots are saved automatically in the session folder.
- **Save Session**: Click the **"💾 Export & Save Session"** button in the sidebar to bundle all data into a research summary.

---

## 🔄 4. Enable Autonomous Startup (Boot to AI)

If the autostart is "not working", it is likely because the **User** or **Path** in the service file doesn't match your system. Follow these steps to fix it:

### 🛠️ Fix Autostart in 3 Steps:
1.  **Find your correct details**:
    Run these commands in your terminal:
    -   `whoami` (This is your **User**)
    -   `pwd` (This is your **WorkingDirectory**)
2.  **Edit the Service File**:
    Open `sentinel.service` and update lines 6, 7, and 11 with the results from the commands above.
    *Example for user 'progress':*
    ```ini
    ExecStart=/bin/bash /home/progress/Desktop/testRun/run_pi.sh
    WorkingDirectory=/home/progress/Desktop/testRun
    User=progress
    ```
3.  **Apply and Start**:
    ```bash
    # Replace [PATH_TO_TESTRUN] with your actual path from 'pwd'
    sudo cp ~/Desktop/testRun/sentinel.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable sentinel.service
    sudo systemctl restart sentinel.service
    ```

### 🔍 How to Debug if it fails:
If it still doesn't start, run this to see the exact error:
```bash
sudo systemctl status sentinel.service
# Or see live logs:
journalctl -u sentinel.service -f
```

---

## ⚙️ 5. Performance Tips for Pi 5
- **Threading**: The code is locked to 4 threads to match the Pi 5's quad-core architecture.
- **Cooling**: Ensure your Pi 5 has an Active Cooler. If it gets too hot, the AI inference speed will drop.
- **Camera**: For best results, use the Raspberry Pi Camera Module 3 or a high-speed USB webcam.
