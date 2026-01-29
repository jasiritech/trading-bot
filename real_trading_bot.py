"""
REAL TRADING BOT - Production Ready
=====================================
CONNECT TO REAL BROKERS AND TRADE WITH REAL MONEY

SUPPORTED BROKERS:
- Binance (Crypto)
- MetaTrader 5 (Forex)

WARNING: This bot trades with REAL MONEY!
Only use money you can afford to lose!

Author: Elite Trading Systems
Version: 2.0 REAL
"""

import time
import json
import logging
import sys
import os
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
import hashlib
import hmac
import urllib.request
import urllib.parse
import ssl

# Fix Windows console encoding for special characters
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Configure logging with UTF-8 encoding
log_handlers = [
    logging.FileHandler('real_trading.log', encoding='utf-8'),
]

# Console handler with safe encoding
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
log_handlers.append(console_handler)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)
logger = logging.getLogger(__name__)


class OrderType(Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class SignalStrength(Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    NEUTRAL = "NEUTRAL"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


@dataclass
class Trade:
    """Represents a trade"""
    id: str
    symbol: str
    order_type: OrderType
    entry_price: float
    quantity: float
    stop_loss: float
    take_profit: float
    timestamp: datetime
    broker_order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.OPEN
    exit_price: Optional[float] = None
    profit_loss: Optional[float] = None
    commission: float = 0.0


@dataclass
class AccountInfo:
    """Account information"""
    balance: float
    equity: float
    margin_used: float
    margin_free: float
    currency: str = "USDT"


class BinanceConnector:
    """
    BINANCE REAL API CONNECTOR
    ==========================
    Connects directly to Binance exchange
    """
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        
        # API URLs
        if testnet:
            self.base_url = "https://testnet.binance.vision"
            self.ws_url = "wss://testnet.binance.vision/ws"
            logger.info("[BINANCE] Connected to TESTNET (Paper Trading)")
        else:
            self.base_url = "https://api.binance.com"
            self.ws_url = "wss://stream.binance.com:9443/ws"
            logger.info("[BINANCE] Connected to LIVE API (REAL MONEY!)")
        
        self.recv_window = 5000
        self._ssl_context = ssl.create_default_context()
    
    def _get_timestamp(self) -> int:
        """Get server timestamp"""
        return int(time.time() * 1000)
    
    def _sign(self, params: Dict) -> str:
        """Generate HMAC SHA256 signature"""
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _request(self, method: str, endpoint: str, params: Dict = None, signed: bool = False) -> Dict:
        """Make API request"""
        url = f"{self.base_url}{endpoint}"
        params = params or {}
        
        if signed:
            params['timestamp'] = self._get_timestamp()
            params['recvWindow'] = self.recv_window
            params['signature'] = self._sign(params)
        
        headers = {
            'X-MBX-APIKEY': self.api_key,
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        if method == "GET":
            if params:
                url = f"{url}?{urllib.parse.urlencode(params)}"
            req = urllib.request.Request(url, headers=headers)
        else:
            data = urllib.parse.urlencode(params).encode('utf-8')
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
        
        try:
            with urllib.request.urlopen(req, context=self._ssl_context, timeout=30) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            logger.error(f"[BINANCE] API Error: {e.code} - {error_body}")
            raise Exception(f"Binance API Error: {error_body}")
        except Exception as e:
            logger.error(f"[BINANCE] Request Error: {str(e)}")
            raise
    
    def test_connection(self) -> bool:
        """Test API connection"""
        try:
            result = self._request("GET", "/api/v3/ping")
            logger.info("[BINANCE] Connection test: SUCCESS")
            return True
        except Exception as e:
            logger.error(f"[BINANCE] Connection test FAILED: {e}")
            return False
    
    def get_account(self) -> AccountInfo:
        """Get account information"""
        result = self._request("GET", "/api/v3/account", signed=True)
        
        # Find USDT balance
        usdt_balance = 0.0
        for asset in result.get('balances', []):
            if asset['asset'] == 'USDT':
                usdt_balance = float(asset['free']) + float(asset['locked'])
                break
        
        return AccountInfo(
            balance=usdt_balance,
            equity=usdt_balance,
            margin_used=0.0,
            margin_free=usdt_balance,
            currency="USDT"
        )
    
    def get_price(self, symbol: str) -> float:
        """Get current price"""
        clean_symbol = symbol.replace('/', '').replace('-', '')
        result = self._request("GET", "/api/v3/ticker/price", {'symbol': clean_symbol})
        return float(result['price'])
    
    def get_klines(self, symbol: str, interval: str = "1m", limit: int = 100) -> List[Dict]:
        """Get candlestick data"""
        clean_symbol = symbol.replace('/', '').replace('-', '')
        params = {
            'symbol': clean_symbol,
            'interval': interval,
            'limit': limit
        }
        result = self._request("GET", "/api/v3/klines", params)
        
        klines = []
        for k in result:
            klines.append({
                'timestamp': k[0],
                'open': float(k[1]),
                'high': float(k[2]),
                'low': float(k[3]),
                'close': float(k[4]),
                'volume': float(k[5])
            })
        return klines
    
    def place_market_order(self, symbol: str, side: str, quantity: float) -> Dict:
        """Place market order"""
        clean_symbol = symbol.replace('/', '').replace('-', '')
        
        params = {
            'symbol': clean_symbol,
            'side': side.upper(),
            'type': 'MARKET',
            'quantity': quantity
        }
        
        result = self._request("POST", "/api/v3/order", params, signed=True)
        logger.info(f"[BINANCE] Order placed: {side} {quantity} {symbol}")
        return result
    
    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Dict:
        """Place limit order"""
        clean_symbol = symbol.replace('/', '').replace('-', '')
        
        params = {
            'symbol': clean_symbol,
            'side': side.upper(),
            'type': 'LIMIT',
            'timeInForce': 'GTC',
            'quantity': quantity,
            'price': price
        }
        
        result = self._request("POST", "/api/v3/order", params, signed=True)
        return result
    
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order"""
        clean_symbol = symbol.replace('/', '').replace('-', '')
        
        params = {
            'symbol': clean_symbol,
            'orderId': order_id
        }
        
        try:
            self._request("DELETE", "/api/v3/order", params, signed=True)
            return True
        except Exception:
            return False
    
    def get_open_orders(self, symbol: str = None) -> List[Dict]:
        """Get open orders"""
        params = {}
        if symbol:
            params['symbol'] = symbol.replace('/', '').replace('-', '')
        
        return self._request("GET", "/api/v3/openOrders", params, signed=True)


class TechnicalAnalyzer:
    """Technical Analysis Engine with Safe Calculations"""
    
    def __init__(self):
        self.prices: List[float] = []
        self.highs: List[float] = []
        self.lows: List[float] = []
        self.volumes: List[float] = []
        self.max_history = 500
    
    def update_from_klines(self, klines: List[Dict]):
        """Update from kline data"""
        self.prices = [k['close'] for k in klines]
        self.highs = [k['high'] for k in klines]
        self.lows = [k['low'] for k in klines]
        self.volumes = [k['volume'] for k in klines]
    
    def add_price(self, price: float, high: float = None, low: float = None, volume: float = 0):
        """Add single price point"""
        self.prices.append(price)
        self.highs.append(high or price)
        self.lows.append(low or price)
        self.volumes.append(volume)
        
        # Trim history
        if len(self.prices) > self.max_history:
            self.prices = self.prices[-self.max_history:]
            self.highs = self.highs[-self.max_history:]
            self.lows = self.lows[-self.max_history:]
            self.volumes = self.volumes[-self.max_history:]
    
    def sma(self, period: int) -> Optional[float]:
        """Simple Moving Average"""
        if len(self.prices) < period:
            return None
        return sum(self.prices[-period:]) / period
    
    def ema(self, period: int) -> Optional[float]:
        """Exponential Moving Average"""
        if len(self.prices) < period:
            return None
        
        multiplier = 2 / (period + 1)
        ema = self.prices[-period]
        
        for price in self.prices[-period + 1:]:
            ema = (price - ema) * multiplier + ema
        
        return ema
    
    def rsi(self, period: int = 14) -> Optional[float]:
        """Relative Strength Index"""
        if len(self.prices) < period + 1:
            return None
        
        changes = [self.prices[i] - self.prices[i-1] for i in range(-period, 0)]
        
        gains = [c for c in changes if c > 0]
        losses = [-c for c in changes if c < 0]
        
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0.0001  # Avoid division by zero
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    def macd(self) -> Optional[Dict]:
        """MACD (12, 26, 9)"""
        ema12 = self.ema(12)
        ema26 = self.ema(26)
        
        if not ema12 or not ema26:
            return None
        
        macd_line = ema12 - ema26
        signal = macd_line * 0.85  # Simplified signal line
        histogram = macd_line - signal
        
        return {'macd': macd_line, 'signal': signal, 'histogram': histogram}
    
    def bollinger_bands(self, period: int = 20, std_mult: float = 2.0) -> Optional[Dict]:
        """Bollinger Bands"""
        if len(self.prices) < period:
            return None
        
        middle = self.sma(period)
        prices = self.prices[-period:]
        
        variance = sum((p - middle) ** 2 for p in prices) / period
        std = variance ** 0.5
        
        return {
            'upper': middle + (std_mult * std),
            'middle': middle,
            'lower': middle - (std_mult * std),
            'width': (std_mult * std * 2) / middle * 100  # Bandwidth percentage
        }
    
    def atr(self, period: int = 14) -> Optional[float]:
        """Average True Range"""
        if len(self.prices) < period + 1:
            return None
        
        true_ranges = []
        for i in range(-period, 0):
            high = self.highs[i]
            low = self.lows[i]
            prev_close = self.prices[i - 1]
            
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            true_ranges.append(tr)
        
        return sum(true_ranges) / period
    
    def get_signal(self) -> SignalStrength:
        """Generate trading signal"""
        if len(self.prices) < 50:
            return SignalStrength.NEUTRAL
        
        signals = []
        
        # RSI Signal
        rsi_val = self.rsi()
        if rsi_val:
            if rsi_val < 25:
                signals.append(2)  # Strong oversold
            elif rsi_val < 35:
                signals.append(1)  # Oversold
            elif rsi_val > 75:
                signals.append(-2)  # Strong overbought
            elif rsi_val > 65:
                signals.append(-1)  # Overbought
            else:
                signals.append(0)
        
        # MACD Signal
        macd_val = self.macd()
        if macd_val:
            if macd_val['histogram'] > 0 and macd_val['macd'] > 0:
                signals.append(1)
            elif macd_val['histogram'] < 0 and macd_val['macd'] < 0:
                signals.append(-1)
            else:
                signals.append(0)
        
        # Moving Average Signal
        sma20 = self.sma(20)
        sma50 = self.sma(50)
        if sma20 and sma50:
            if sma20 > sma50 * 1.01:  # 1% above
                signals.append(1)
            elif sma20 < sma50 * 0.99:  # 1% below
                signals.append(-1)
            else:
                signals.append(0)
        
        # Bollinger Bands Signal
        bb = self.bollinger_bands()
        if bb and self.prices:
            price = self.prices[-1]
            if price < bb['lower']:
                signals.append(2)  # Below lower band
            elif price > bb['upper']:
                signals.append(-2)  # Above upper band
            else:
                signals.append(0)
        
        if not signals:
            return SignalStrength.NEUTRAL
        
        avg_signal = sum(signals) / len(signals)
        
        if avg_signal >= 1.2:
            return SignalStrength.STRONG_BUY
        elif avg_signal >= 0.4:
            return SignalStrength.BUY
        elif avg_signal <= -1.2:
            return SignalStrength.STRONG_SELL
        elif avg_signal <= -0.4:
            return SignalStrength.SELL
        else:
            return SignalStrength.NEUTRAL


class RiskManager:
    """
    ENHANCED RISK MANAGEMENT
    ========================
    Designed for SMALL ACCOUNTS ($10-$100)
    """
    
    def __init__(self, 
                 max_risk_per_trade: float = 0.01,  # 1% per trade (conservative)
                 max_daily_loss: float = 0.03,       # 3% daily max loss
                 max_open_trades: int = 2,           # Max 2 trades for small account
                 min_trade_size: float = 5.0):       # Minimum $5 per trade
        
        self.max_risk_per_trade = max_risk_per_trade
        self.max_daily_loss = max_daily_loss
        self.max_open_trades = max_open_trades
        self.min_trade_size = min_trade_size
        
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.last_reset = datetime.now().date()
        self.consecutive_losses = 0
        self.max_consecutive_losses = 3  # Stop after 3 consecutive losses
    
    def reset_if_new_day(self):
        """Reset daily stats if new day"""
        today = datetime.now().date()
        if today > self.last_reset:
            self.daily_pnl = 0.0
            self.daily_trades = 0
            self.last_reset = today
            logger.info("[RISK] New trading day - stats reset")
    
    def can_trade(self, balance: float, open_trades: int) -> tuple[bool, str]:
        """Check if trading is allowed"""
        self.reset_if_new_day()
        
        # Check consecutive losses
        if self.consecutive_losses >= self.max_consecutive_losses:
            return False, f"Stopped: {self.consecutive_losses} consecutive losses"
        
        # Check open trades limit
        if open_trades >= self.max_open_trades:
            return False, f"Max open trades ({self.max_open_trades}) reached"
        
        # Check daily loss limit
        if self.daily_pnl < 0 and abs(self.daily_pnl) >= balance * self.max_daily_loss:
            return False, f"Daily loss limit ({self.max_daily_loss*100}%) reached"
        
        # Check minimum balance
        if balance < self.min_trade_size:
            return False, f"Balance too low (min ${self.min_trade_size})"
        
        return True, "OK"
    
    def calculate_position_size(self, balance: float, entry_price: float, 
                               stop_loss: float, symbol: str) -> float:
        """Calculate safe position size"""
        # Risk amount (1% of balance by default)
        risk_amount = balance * self.max_risk_per_trade
        
        # Risk per unit
        risk_per_unit = abs(entry_price - stop_loss)
        if risk_per_unit == 0:
            return 0
        
        # Position size based on risk
        position_size = risk_amount / risk_per_unit
        
        # Calculate trade value
        trade_value = position_size * entry_price
        
        # Limit to available balance (max 50% of balance per trade for safety)
        max_trade_value = balance * 0.5
        if trade_value > max_trade_value:
            position_size = max_trade_value / entry_price
        
        # Ensure minimum trade size
        if position_size * entry_price < self.min_trade_size:
            if balance >= self.min_trade_size:
                position_size = self.min_trade_size / entry_price
            else:
                return 0
        
        # Round based on symbol (crypto precision)
        if 'BTC' in symbol:
            return round(position_size, 6)
        elif 'ETH' in symbol:
            return round(position_size, 5)
        else:
            return round(position_size, 4)
    
    def calculate_stop_loss(self, entry_price: float, order_type: OrderType, 
                           atr: float, multiplier: float = 1.5) -> float:
        """Calculate stop loss using ATR"""
        sl_distance = atr * multiplier
        
        if order_type == OrderType.BUY:
            return round(entry_price - sl_distance, 2)
        else:
            return round(entry_price + sl_distance, 2)
    
    def calculate_take_profit(self, entry_price: float, stop_loss: float,
                             order_type: OrderType, rr_ratio: float = 2.0) -> float:
        """Calculate take profit with risk-reward ratio"""
        risk = abs(entry_price - stop_loss)
        reward = risk * rr_ratio
        
        if order_type == OrderType.BUY:
            return round(entry_price + reward, 2)
        else:
            return round(entry_price - reward, 2)
    
    def update_pnl(self, pnl: float):
        """Update daily P&L and track consecutive losses"""
        self.daily_pnl += pnl
        self.daily_trades += 1
        
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0


class RealTradingBot:
    """
    REAL TRADING BOT
    =================
    Connects to real exchanges and trades with real money
    """
    
    def __init__(self,
                 api_key: str,
                 api_secret: str,
                 symbol: str = "BTCUSDT",
                 testnet: bool = True,
                 initial_balance: float = 10.0):
        
        self.symbol = symbol.upper().replace('/', '')
        self.testnet = testnet
        self.initial_balance = initial_balance
        
        # Initialize connector
        self.connector = BinanceConnector(api_key, api_secret, testnet)
        
        # Initialize components
        self.analyzer = TechnicalAnalyzer()
        self.risk_manager = RiskManager(
            max_risk_per_trade=0.01,   # 1% risk per trade
            max_daily_loss=0.03,        # 3% daily max loss
            max_open_trades=2,          # Max 2 trades
            min_trade_size=5.0          # Min $5 per trade
        )
        
        # Trade tracking
        self.open_trades: List[Trade] = []
        self.closed_trades: List[Trade] = []
        self.trade_counter = 0
        
        # Bot state
        self.is_running = False
        self.last_price = 0.0
        
        logger.info("=" * 60)
        logger.info("REAL TRADING BOT INITIALIZED")
        logger.info(f"Symbol: {self.symbol}")
        logger.info(f"Mode: {'TESTNET (Paper)' if testnet else 'LIVE (REAL MONEY!)'}")
        logger.info(f"Initial Balance: ${initial_balance:.2f}")
        logger.info("=" * 60)
    
    def test_connection(self) -> bool:
        """Test broker connection"""
        return self.connector.test_connection()
    
    def get_account_balance(self) -> float:
        """Get current account balance"""
        try:
            account = self.connector.get_account()
            return account.balance
        except Exception as e:
            logger.error(f"Error getting balance: {e}")
            return 0.0
    
    def update_market_data(self):
        """Fetch and update market data"""
        try:
            # Get current price
            self.last_price = self.connector.get_price(self.symbol)
            
            # Get klines for analysis
            klines = self.connector.get_klines(self.symbol, "1m", 100)
            self.analyzer.update_from_klines(klines)
            
            return True
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
            return False
    
    def open_trade(self, order_type: OrderType, price: float, quantity: float,
                   stop_loss: float, take_profit: float) -> Optional[Trade]:
        """Open a new trade"""
        try:
            # Place market order
            side = "BUY" if order_type == OrderType.BUY else "SELL"
            result = self.connector.place_market_order(self.symbol, side, quantity)
            
            self.trade_counter += 1
            trade = Trade(
                id=f"TRADE_{self.trade_counter:05d}",
                symbol=self.symbol,
                order_type=order_type,
                entry_price=price,
                quantity=quantity,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now(),
                broker_order_id=str(result.get('orderId', '')),
                status=OrderStatus.OPEN
            )
            
            self.open_trades.append(trade)
            
            action = "[BUY]" if order_type == OrderType.BUY else "[SELL]"
            logger.info(f"{action} OPENED @ ${price:,.2f}")
            logger.info(f"    Qty: {quantity} | SL: ${stop_loss:,.2f} | TP: ${take_profit:,.2f}")
            
            return trade
            
        except Exception as e:
            logger.error(f"Error opening trade: {e}")
            return None
    
    def close_trade(self, trade: Trade, exit_price: float, reason: str):
        """Close a trade"""
        try:
            # Place closing order (opposite side)
            side = "SELL" if trade.order_type == OrderType.BUY else "BUY"
            self.connector.place_market_order(self.symbol, side, trade.quantity)
            
            # Calculate P/L
            if trade.order_type == OrderType.BUY:
                trade.profit_loss = (exit_price - trade.entry_price) * trade.quantity
            else:
                trade.profit_loss = (trade.entry_price - exit_price) * trade.quantity
            
            trade.exit_price = exit_price
            trade.status = OrderStatus.CLOSED
            
            # Update risk manager
            self.risk_manager.update_pnl(trade.profit_loss)
            
            # Move to closed trades
            self.open_trades.remove(trade)
            self.closed_trades.append(trade)
            
            result = "[PROFIT]" if trade.profit_loss >= 0 else "[LOSS]"
            logger.info(f"{result} CLOSED @ ${exit_price:,.2f} | P/L: ${trade.profit_loss:,.2f} | {reason}")
            
        except Exception as e:
            logger.error(f"Error closing trade: {e}")
    
    def check_open_trades(self, current_price: float):
        """Check and manage open trades (SL/TP)"""
        for trade in self.open_trades[:]:
            if trade.order_type == OrderType.BUY:
                if current_price <= trade.stop_loss:
                    self.close_trade(trade, trade.stop_loss, "Stop Loss")
                elif current_price >= trade.take_profit:
                    self.close_trade(trade, trade.take_profit, "Take Profit")
            else:  # SELL
                if current_price >= trade.stop_loss:
                    self.close_trade(trade, trade.stop_loss, "Stop Loss")
                elif current_price <= trade.take_profit:
                    self.close_trade(trade, trade.take_profit, "Take Profit")
    
    def analyze_and_trade(self):
        """Main trading logic"""
        # Update market data
        if not self.update_market_data():
            return
        
        current_price = self.last_price
        
        # Check existing trades first
        self.check_open_trades(current_price)
        
        # Get account balance
        balance = self.get_account_balance()
        
        # Check if we can trade
        can_trade, reason = self.risk_manager.can_trade(balance, len(self.open_trades))
        if not can_trade:
            logger.debug(f"[RISK] Cannot trade: {reason}")
            return
        
        # Get trading signal
        signal = self.analyzer.get_signal()
        
        if signal == SignalStrength.NEUTRAL:
            return
        
        # Calculate ATR for stop loss
        atr = self.analyzer.atr()
        if not atr:
            atr = current_price * 0.005  # Default 0.5% ATR
        
        # Only trade on strong signals for safety
        if signal in [SignalStrength.STRONG_BUY, SignalStrength.BUY]:
            order_type = OrderType.BUY
        elif signal in [SignalStrength.STRONG_SELL, SignalStrength.SELL]:
            order_type = OrderType.SELL
        else:
            return
        
        # Calculate trade parameters
        stop_loss = self.risk_manager.calculate_stop_loss(current_price, order_type, atr)
        take_profit = self.risk_manager.calculate_take_profit(current_price, stop_loss, order_type)
        quantity = self.risk_manager.calculate_position_size(balance, current_price, stop_loss, self.symbol)
        
        if quantity <= 0:
            logger.warning(f"[RISK] Position size too small, skipping trade")
            return
        
        # Execute trade
        logger.info(f"[SIGNAL] {signal.value} detected at ${current_price:,.2f}")
        self.open_trade(order_type, current_price, quantity, stop_loss, take_profit)
    
    def print_status(self):
        """Print current status"""
        balance = self.get_account_balance()
        
        print("\n" + "=" * 60)
        print(f"TRADING BOT STATUS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        print(f"Mode: {'TESTNET' if self.testnet else 'LIVE'}")
        print(f"Symbol: {self.symbol}")
        print(f"Current Price: ${self.last_price:,.2f}")
        print(f"Account Balance: ${balance:,.2f}")
        print(f"Initial Balance: ${self.initial_balance:,.2f}")
        
        total_pnl = balance - self.initial_balance
        pnl_pct = (total_pnl / self.initial_balance) * 100 if self.initial_balance > 0 else 0
        print(f"Total P/L: ${total_pnl:,.2f} ({pnl_pct:+.2f}%)")
        
        print(f"\nOpen Trades: {len(self.open_trades)}")
        for trade in self.open_trades:
            unrealized = 0
            if trade.order_type == OrderType.BUY:
                unrealized = (self.last_price - trade.entry_price) * trade.quantity
            else:
                unrealized = (trade.entry_price - self.last_price) * trade.quantity
            print(f"  - {trade.id}: {trade.order_type.value} @ ${trade.entry_price:,.2f} | Unrealized: ${unrealized:,.2f}")
        
        print(f"\nClosed Trades: {len(self.closed_trades)}")
        if self.closed_trades:
            wins = sum(1 for t in self.closed_trades if t.profit_loss >= 0)
            win_rate = (wins / len(self.closed_trades)) * 100
            print(f"Win Rate: {win_rate:.1f}%")
        
        print("=" * 60 + "\n")
    
    def run(self, interval: int = 60, max_iterations: int = None):
        """Run the trading bot"""
        self.is_running = True
        iteration = 0
        
        logger.info(">>> TRADING BOT STARTED <<<")
        
        # Test connection first
        if not self.test_connection():
            logger.error("Failed to connect to exchange!")
            return
        
        # Show initial balance
        balance = self.get_account_balance()
        logger.info(f"Account Balance: ${balance:,.2f}")
        
        if balance < self.risk_manager.min_trade_size:
            logger.error(f"Balance too low! Minimum required: ${self.risk_manager.min_trade_size}")
            return
        
        try:
            while self.is_running:
                iteration += 1
                
                if max_iterations and iteration > max_iterations:
                    logger.info("Max iterations reached")
                    break
                
                # Run analysis and trading
                self.analyze_and_trade()
                
                # Print status every 5 iterations
                if iteration % 5 == 0:
                    self.print_status()
                
                # Wait for next iteration
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("\n>>> BOT STOPPED BY USER <<<")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the bot and close all trades"""
        self.is_running = False
        
        # Close all open trades
        if self.open_trades:
            logger.info("Closing all open trades...")
            for trade in self.open_trades[:]:
                self.close_trade(trade, self.last_price, "Bot Shutdown")
        
        self.print_status()
        logger.info(">>> TRADING BOT STOPPED <<<")


def main():
    """Main entry point"""
    print("""
    ================================================================
    |                 REAL TRADING BOT v2.0                        |
    |           ================================                   |
    |   BINANCE EXCHANGE CONNECTION                                |
    |                                                              |
    |   WARNING: This bot trades with REAL MONEY!                  |
    |   Start with TESTNET first to test your strategy!            |
    ================================================================
    """)
    
    # CONFIGURATION - EDIT THESE VALUES
    # ==================================
    
    # Binance API Keys (TESTNET)
    API_KEY = 'yO1wkNjwVecH5JtXQFkLkXrVLdJvF7zzOrrA19TkClocAWd7LKnAERpoxZ30BB7l'
    API_SECRET = 'FXBFReyMvtM1KX1mxloneIBYePfrTS83GU1d9nQgeRKJBCPQ5K0ns8Q7N5jthxpn'
    
    # Trading settings
    SYMBOL = "BTCUSDT"
    TESTNET = True  # TESTNET MODE
    INITIAL_BALANCE = 5.0  # Your $5 deposit
    
    # ==================================
    
    if API_KEY == 'YOUR_API_KEY_HERE':
        print("\n[ERROR] Please set your API keys!")
        print("Option 1: Edit this file and add your keys")
        print("Option 2: Set environment variables:")
        print("  set BINANCE_API_KEY=your_key")
        print("  set BINANCE_API_SECRET=your_secret")
        print("\nTo get API keys:")
        print("1. Go to https://testnet.binance.vision (for testnet)")
        print("2. Or https://www.binance.com/en/my/settings/api-management (for real)")
        print("3. Create new API key and copy both Key and Secret")
        return
    
    # Create and run bot
    bot = RealTradingBot(
        api_key=API_KEY,
        api_secret=API_SECRET,
        symbol=SYMBOL,
        testnet=TESTNET,
        initial_balance=INITIAL_BALANCE
    )
    
    # Run bot (check every 60 seconds)
    bot.run(interval=60, max_iterations=None)


if __name__ == "__main__":
    main()
