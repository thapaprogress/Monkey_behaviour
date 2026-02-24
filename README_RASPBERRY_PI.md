# 🛡️ Sentinel Monkey Deterrence System - Raspberry Pi Package

## Quick Start (3 Steps)

### 1️⃣ Copy to Raspberry Pi
Transfer this entire `raspberry` folder to your Raspberry Pi 5:
```bash
scp -r raspberry pi@<your-pi-ip>:/home/pi/
```

### 2️⃣ Run Installation
SSH into your Pi and run:
```bash
cd /home/pi/raspberry
chmod +x install_raspberry.sh
./install_raspberry.sh
```

### 3️⃣ Access Dashboard
Open browser: `http://<your-pi-ip>:8501`

## ✅ What This Does

- ✅ Installs all dependencies automatically
- ✅ Sets up auto-start on boot
- ✅ Starts the application immediately
- ✅ Configures systemd service

## 📁 Package Contents

```
raspberry/
├── aiot-monkey-deterrence/    # Main application
├── models/                    # AI models
├── start_sentinel.sh          # Startup script
├── sentinel.service           # Auto-start service
├── install_raspberry.sh       # Installation script
└── requirements.txt           # Dependencies
```

## 🔧 Management Commands

```bash
# Check status
sudo systemctl status sentinel

# View logs
sudo journalctl -u sentinel -f

# Restart
sudo systemctl restart sentinel

# Stop
sudo systemctl stop sentinel
```

## 📖 Full Documentation

See `raspberry_pi_deployment.md` for complete deployment guide.

## 🚨 Alerts

Slack alerts are pre-configured and will trigger when 2+ monkeys are detected.

---

**Ready to deploy!** Just copy, run install script, and you're done! 🚀
