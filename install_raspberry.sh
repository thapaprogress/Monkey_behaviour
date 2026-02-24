#!/bin/bash
# Sentinel Installation Script for Raspberry Pi 5
# This script automates the setup of the Sentinel Monkey Deterrence System

echo "========================================="
echo "🛡️  Sentinel Pi 5 Installer"
echo "========================================="

# 1. Detect User and Directories
CURRENT_USER=$(whoami)
CURRENT_DIR=$(pwd)
echo "👤 User detected: $CURRENT_USER"
echo "📂 Installation dir: $CURRENT_DIR"

# 2. Make scripts executable
echo "🔑 Setting permissions..."
chmod +x start_sentinel.sh
chmod +x install_raspberry.sh

# 3. Create/Update Virtual Environment
if [ ! -d "venv" ]; then
    echo "🐍 Creating virtual environment..."
    python3 -m venv venv
else
    echo "🐍 Virtual environment already exists."
fi

# 4. Install Dependencies
echo "📦 Installing Python dependencies (this may take a few minutes)..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
deactivate

# 5. Configure Systemd Service
echo "🛠️  Configuring auto-start service..."
# Create a temporary service file with actual paths
sed "s|CURRENT_USER|$CURRENT_USER|g; s|CURRENT_DIR|$CURRENT_DIR|g" sentinel.service > temp_sentinel.service
sudo mv temp_sentinel.service /etc/systemd/system/sentinel.service

# 6. Configure Desktop Shortcut
echo "🖥️  Configuring desktop shortcut..."
sed "s|/home/pi/raspberry|$CURRENT_DIR|g; s|Exec=.*|Exec=$CURRENT_DIR/start_sentinel.sh|g; s|Path=.*|Path=$CURRENT_DIR|g" sentinel_desktop.desktop > temp.desktop
# Move to desktop if it exists
if [ -d "$HOME/Desktop" ]; then
    mv temp.desktop "$HOME/Desktop/Sentinel.desktop"
    chmod +x "$HOME/Desktop/Sentinel.desktop"
    echo "✅ Desktop shortcut created."
else
    rm temp.desktop
    echo "ℹ️ No Desktop folder found, skipping shortcut."
fi

# 7. Enable and Start Service
echo "🚀 Enabling and starting Sentinel system..."
sudo systemctl daemon-reload
sudo systemctl enable sentinel.service
sudo systemctl restart sentinel.service

echo ""
echo "========================================="
echo "🎊 Installation Successful!"
echo "========================================="
echo ""
echo "The Sentinel system is now set to start automatically on boot."
echo "Dashboard is running at: http://localhost:8501"
echo ""
echo "Commands to manage the system:"
echo "  Live Logs:   sudo journalctl -u sentinel -f"
echo "  Restart:     sudo systemctl restart sentinel"
echo "  Stop/Start:  sudo systemctl stop sentinel / start sentinel"
echo ""
echo "Note: If you are at the Pi, the dashboard should open in Chromium automagically in ~10 seconds."
echo "========================================="
