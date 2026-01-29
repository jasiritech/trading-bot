#!/bin/bash
# =====================================================
# FBS TRADING BOT - VPS DEPLOYMENT SCRIPT
# =====================================================
# Run this on your VPS (Ubuntu/Debian)
#
# Usage:
#   chmod +x vps_deploy.sh
#   ./vps_deploy.sh
# =====================================================

echo "=========================================="
echo "  FBS TRADING BOT - VPS SETUP"
echo "=========================================="

# Update system
echo "[1/6] Updating system..."
sudo apt update && sudo apt upgrade -y

# Install dependencies
echo "[2/6] Installing dependencies..."
sudo apt install -y python3 python3-pip python3-venv wget curl screen

# Install Wine (for MetaTrader 5)
echo "[3/6] Installing Wine for MT5..."
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install -y wine wine32 wine64 winetricks

# Create bot directory
echo "[4/6] Setting up bot directory..."
mkdir -p ~/trading_bot
cd ~/trading_bot

# Create Python virtual environment
echo "[5/6] Creating Python environment..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install MetaTrader5 numpy

# Download MT5 (FBS version)
echo "[6/6] Downloading MetaTrader 5..."
wget -O mt5setup.exe "https://download.mql5.com/cdn/web/fbs.markets.inc/mt5/fbsmarkets5setup.exe"

echo ""
echo "=========================================="
echo "  SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Install MT5:  wine mt5setup.exe"
echo "2. Login to MT5 with your FBS credentials"
echo "3. Copy fbs_trading_bot.py to ~/trading_bot/"
echo "4. Run:  screen -S bot python3 fbs_trading_bot.py"
echo ""
echo "To detach screen: Ctrl+A then D"
echo "To reattach: screen -r bot"
echo ""
