# Real Trading Bot - Setup Guide
# ================================

## Quick Start (5 Minutes)

### Step 1: Get Binance Testnet API Keys (FREE - Paper Trading)

1. Go to: https://testnet.binance.vision/
2. Click "Log In with GitHub" (create GitHub account if needed)
3. After login, click "Generate HMAC_SHA256 Key"
4. Copy both **API Key** and **Secret Key**

### Step 2: Configure the Bot

Edit `real_trading_bot.py` and replace:

```python
API_KEY = 'YOUR_API_KEY_HERE'        # Paste your API Key
API_SECRET = 'YOUR_API_SECRET_HERE'  # Paste your Secret Key
TESTNET = True                        # Keep True for testing
INITIAL_BALANCE = 10.0               # Set your test balance
```

### Step 3: Run the Bot

```bash
cd TradingBot
python real_trading_bot.py
```

---

## For REAL Trading (Binance Live)

### Step 1: Create Binance Account
1. Go to: https://www.binance.com/
2. Create account and complete verification
3. Deposit at least $10 USDT

### Step 2: Create API Key
1. Go to: https://www.binance.com/en/my/settings/api-management
2. Click "Create API"
3. Choose "System generated"
4. Give it a label like "TradingBot"
5. Complete 2FA verification
6. Copy the API Key and Secret

**IMPORTANT API Settings:**
- Enable "Enable Spot & Margin Trading"
- DISABLE "Enable Withdrawals" (for safety!)
- Restrict to your IP address (recommended)

### Step 3: Configure for Live Trading

```python
API_KEY = 'your_live_api_key'
API_SECRET = 'your_live_api_secret'
TESTNET = False  # REAL MONEY!
INITIAL_BALANCE = 10.0  # Your actual deposit
```

---

## Risk Management Settings

The bot has built-in safety features:

```python
max_risk_per_trade = 0.01   # Risk only 1% per trade
max_daily_loss = 0.03       # Stop if 3% daily loss
max_open_trades = 2         # Maximum 2 trades open
min_trade_size = 5.0        # Minimum $5 per trade
max_consecutive_losses = 3  # Stop after 3 losses in a row
```

---

## Environment Variables (Optional)

Instead of editing the file, you can use environment variables:

**Windows CMD:**
```cmd
set BINANCE_API_KEY=your_api_key
set BINANCE_API_SECRET=your_secret_key
python real_trading_bot.py
```

**Windows PowerShell:**
```powershell
$env:BINANCE_API_KEY = "your_api_key"
$env:BINANCE_API_SECRET = "your_secret_key"
python real_trading_bot.py
```

---

## Important Warnings

1. **TEST FIRST**: Always use Testnet before real money
2. **START SMALL**: Begin with minimum deposit ($10-$20)
3. **NO GUARANTEES**: Trading involves risk of loss
4. **MONITOR**: Check the bot regularly
5. **API SECURITY**: Never share your API keys
6. **WITHDRAWAL DISABLED**: Disable withdrawal permission on API

---

## Troubleshooting

### "Connection Error"
- Check your internet connection
- Verify API key is correct
- Make sure API is not IP-restricted (or add your IP)

### "Balance too low"
- Minimum balance needed: $5
- Deposit more funds or reduce min_trade_size

### "Order rejected"
- Check if trading pair exists
- Verify minimum order size for the pair
- Ensure sufficient balance

### "Rate limited"
- Bot is making too many requests
- Increase interval (e.g., from 60 to 120 seconds)

---

## Supported Trading Pairs

Any Binance spot trading pair:
- BTCUSDT (Bitcoin)
- ETHUSDT (Ethereum)
- BNBUSDT (Binance Coin)
- SOLUSDT (Solana)
- And 100+ more...

---

## Need Help?

1. Check Binance API docs: https://binance-docs.github.io/apidocs/
2. Binance Testnet: https://testnet.binance.vision/
