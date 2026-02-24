Raspberry Pi 5 Deployment Walkthrough
This guide explains how to deploy the bundled Sentinel AI application to your Raspberry Pi 5.

1. Transfer Files

Copy the entire start folder from your PC to your Raspberry Pi 5.

You can rename the folder to something like Sentinel_System if you wish.

Recommended location: /home/pi/Desktop/Sentinel_System or /home/pi/Sentinel_System.

2. Run Installation

Open a terminal on the Raspberry Pi.
Navigate to the folder you just copied:

cd /home/pi/Sentinel_System  # Adjust path if different

Run the installation script:

./install_raspberry.sh

This script will:

Create a python virtual environment.

Install all dependencies (including NCNN, PyTorch, Streamlit).
Create a desktop shortcut.

Register a systemd service to auto-start the app on boot.

3. Verify Deployment

Automatic Start: The application should start automatically on boot.
Manual Start: You can double-click the "Sentinel" shortcut on the Desktop.
Access Dashboard: Open the Chromium browser and go to:
http://localhost:8501
Check Status:
sudo systemctl status sentinel.service

4. Updates & Maintenance
Logs: To see what the app is doing:
sudo journalctl -u sentinel -f
Update Code: If you change code on your PC, just copy the modified files into the aiot-monkey-deterrence folder on the Pi and restart the service:
sudo systemctl restart sentinel