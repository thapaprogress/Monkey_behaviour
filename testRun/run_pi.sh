#!/bin/bash

# Pi-Sentinel Launcher for Raspberry Pi 5
# This script sets up the environment and runs the AI application

echo "🚀 Starting Pi-Sentinel Deployment..."

# 1. Navigate to the script directory
cd "$(dirname "$0")"

# 2. Check for Virtual Environment
if [ ! -d "venv" ]; then
    echo "📦 Creating Virtual Environment..."
    python3 -m venv venv
fi

# 3. Activate and Install Dependencies
source venv/bin/activate
echo "🛠️ Checking Dependencies..."
pip install --upgrade pip

# Check for internet if packages are missing
if ! pip install -r requirements_pi.txt; then
    echo "❌ ERROR: Failed to install dependencies."
    echo "🌐 Please ensure your Raspberry Pi is connected to the Internet."
    echo "💡 TRY THIS: Run 'sudo apt update && sudo apt install -y python3-numpy python3-opencv python3-plotly' manually."
    exit 1
fi

# 4. Optimize CPU performance for inference
# Pi 5 Performance Mode (Optional)
# sudo vcgencmd measure_temp

# 5. Launch Application
LOCAL_IP=$(hostname -I | awk '{print $1}')
if [ -z "$LOCAL_IP" ]; then
    LOCAL_IP="localhost"
fi

echo "🛰️ Launching Sentinel Dashboard..."
echo "🔗 Access your dashboard at: http://$LOCAL_IP:8501"
streamlit run main.py --server.port 8501 --server.address 0.0.0.0
