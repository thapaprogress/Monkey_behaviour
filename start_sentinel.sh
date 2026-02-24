#!/bin/bash
# Sentinel Monkey Deterrence System - Enhanced Startup Script
# For Raspberry Pi 5

# Set working directory to the directory of this script
CDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$CDIR"

echo "📍 Working directory: $CDIR"

# Activate virtual environment
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
else
    echo "⚠️ No virtual environment found. Running with system python."
fi

# Kill any existing streamlit processes to avoid port conflicts
pkill -f streamlit

# Start the Streamlit application in the background
echo "🚀 Starting Sentinel Streamlit App..."
streamlit run aiot-monkey-deterrence/app/streamlit_app.py \
    --server.port=8501 \
    --server.address=0.0.0.0 \
    --server.headless=true \
    --browser.gatherUsageStats=false &

# Wait for Streamlit to start up
echo "⏳ Waiting for server to initialize..."
sleep 10

# If there is a display, open the browser automatically
if [ -n "$DISPLAY" ]; then
    echo "🌐 Display detected. Opening Dashboard in Browser..."
    # Try chromium-browser first (standard on Pi), then default x-www-browser
    if command -v chromium-browser > /dev/null; then
        chromium-browser --start-fullscreen http://localhost:8501 &
    else
        x-www-browser http://localhost:8501 &
    fi
else
    echo "🖥️ No display detected. Running in headless mode."
    echo "Dashboard available at: http://$(hostname -I | awk '{print $1}'):8501"
fi

# Keep the script running to monitor the process
wait
