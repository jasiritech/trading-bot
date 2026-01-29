# Trading Bot
# Advanced Automated Trading System

## Overview
This trading bot provides automated trading capabilities with:
- Technical Analysis (RSI, MACD, Moving Averages, Bollinger Bands)
- Auto Trading based on signals
- Risk Management (Position Sizing, Stop Loss, Take Profit)
- Real-time Position Monitoring

## Features

### 🔍 Technical Analysis
- **RSI (Relative Strength Index)**: Identifies overbought/oversold conditions
- **MACD**: Trend direction and momentum
- **Moving Averages**: SMA and EMA for trend identification
- **Bollinger Bands**: Volatility-based support/resistance
- **ATR**: For dynamic stop-loss calculation

### 📈 Trading Signals
- **STRONG_BUY**: Multiple indicators confirm bullish
- **BUY**: Some indicators suggest buying
- **NEUTRAL**: No clear direction
- **SELL**: Some indicators suggest selling
- **STRONG_SELL**: Multiple indicators confirm bearish

### 💰 Risk Management
- Position sizing based on account risk percentage
- Dynamic stop-loss using ATR
- Risk-reward based take profit
- Maximum daily loss limits
- Maximum open trades limit

## Installation

```bash
# Clone or download the TradingBot folder
cd TradingBot

# Install dependencies (optional for real trading)
pip install requests websocket-client

# Run the bot
python trading_bot.py
```

## Configuration

Edit `config.py` to customize:

```python
# Trading Settings
TRADING_CONFIG = {
    "symbol": "BTC/USDT",      # Trading pair
    "account_balance": 10000,   # Starting balance
    "demo_mode": True,          # True for paper trading
}

# Risk Settings
RISK_CONFIG = {
    "max_risk_per_trade": 0.02,  # 2% per trade
    "max_daily_loss": 0.05,      # 5% daily max loss
    "risk_reward_ratio": 2.0,    # 1:2 risk-reward
}
```

## Usage

### Demo Mode (Paper Trading)
```python
from trading_bot import TradingBot

bot = TradingBot(
    symbol="BTC/USDT",
    account_balance=10000.0,
    demo_mode=True
)

bot.run(interval=5, max_iterations=100)
```

### Real Trading (Use with caution!)
```python
from trading_bot import TradingBot

bot = TradingBot(
    symbol="BTC/USDT",
    account_balance=10000.0,
    demo_mode=False  # ⚠️ REAL MONEY!
)

bot.run(interval=60)  # Check every minute
```

## File Structure

```
TradingBot/
├── trading_bot.py    # Main bot logic
├── config.py         # Configuration settings
├── exchanges.py      # Exchange API connectors
├── README.md         # This file
└── trading_bot.log   # Log file (created on run)
```

## Exchange Support

Currently supports:
- **Binance** (Full support)
- **Kraken** (Placeholder)

To add your API keys:
1. Edit `config.py`
2. Set `testnet: True` for testing
3. Add your API key and secret

## Trading Strategy

The bot uses a combination strategy:

1. **Entry Signals**:
   - RSI < 30 (oversold) → BUY signal
   - RSI > 70 (overbought) → SELL signal
   - MACD histogram positive → BUY bias
   - Price below lower BB → BUY signal
   - SMA20 > SMA50 → Bullish trend

2. **Exit Rules**:
   - Stop Loss: 2x ATR from entry
   - Take Profit: Based on risk-reward ratio
   - Manual close on bot shutdown

## Risk Warnings

⚠️ **IMPORTANT WARNINGS**:

1. **Demo First**: Always test with demo mode before using real money
2. **Start Small**: When going live, start with small amounts
3. **No Guarantees**: Past performance doesn't guarantee future results
4. **Volatile Markets**: Crypto markets are highly volatile
5. **API Security**: Never share your API keys
6. **Monitor**: Check the bot regularly
7. **Losses**: Only trade what you can afford to lose

## Sample Output

```
╔══════════════════════════════════════════════════════════╗
║         🤖 ADVANCED TRADING BOT v1.0                     ║
╚══════════════════════════════════════════════════════════╝

2026-01-25 10:30:15 - INFO - Trading Bot initialized for BTC/USDT
2026-01-25 10:30:15 - INFO - Account Balance: $10,000.00
2026-01-25 10:30:20 - INFO - 🟢 OPENED BUY @ $45,230.50
2026-01-25 10:30:20 - INFO -    Quantity: 0.0044 | SL: $44,780.20 | TP: $46,130.70
2026-01-25 10:35:45 - INFO - ✅ CLOSED BUY @ $46,130.70 | P/L: $396.00 | Reason: Take Profit Hit

============================================================
🤖 TRADING BOT STATUS - 2026-01-25 10:40:00
============================================================
Symbol: BTC/USDT
Account Balance: $10,396.00
Total P/L: $396.00 (+3.96%)
Open Trades: 0
Closed Trades: 1
Win Rate: 100.0%
============================================================
```

## License

MIT License - Use at your own risk!

## Disclaimer

This software is for educational purposes only. Trading cryptocurrencies involves substantial risk of loss. The developers are not responsible for any financial losses incurred through the use of this software.

---

**Created by Elite Trading Systems**
