"""
FBS Trading Bot - MetaTrader 5 Integration
===========================================
Bot hii inaunganisha na FBS kupitia MetaTrader 5

MAHITAJI:
1. Install MetaTrader 5 kutoka FBS: https://fbs.com/metatrader5
2. Fungua account ya FBS (Demo au Real)
3. Login kwenye MT5 na credentials zako

USAGE:
    python fbs_trading_bot.py
"""

import sys
import time
import logging
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple
from enum import Enum

# Configure output encoding for Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fbs_trading.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
# CONFIGURATION - BADILISHA HAPA
# ============================================================

class Config:
    # FBS MT5 Account Credentials
    MT5_LOGIN = 42509822           # REAL Account
    MT5_PASSWORD = os.getenv('MT5_PASSWORD', 'YOUR_PASSWORD_HERE')  # Set via environment variable
    MT5_SERVER = "FBS-Real"        # REAL ACCOUNT!
    
    # Trading Settings - EURUSD for low margin
    SYMBOL = "EURUSD"             # EURUSD (much lower margin than XAUUSD)
    TIMEFRAME = "M5"              # M5 = more opportunities
    LOT_SIZE = 0.01               # Standard lots for EURUSD

    # Dynamic lot – safe for EURUSD
    MAX_DYNAMIC_LOT = 0.05        # Allow up to 0.05 lots
    
    # Risk Management - OPTIMIZED for EURUSD
    STOP_LOSS_PIPS = 10           # 10 pips SL (reasonable for EURUSD)
    TAKE_PROFIT_PIPS = 25         # 2.5:1 RR
    MAX_TRADES = 3                # Max 3 trades for EURUSD
    DAILY_LOSS_LIMIT_USD = 2.0    # Stop after $2 loss per day
    MAX_TRADE_HOURS = 24          # Close trades after 24 hours max
    
    # Technical Analysis
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30
    SMA_FAST = 10
    SMA_SLOW = 20
    
    # ============== PRO FEATURES ==============
    
    # 🔥 TRAILING STOP LOSS
    TRAILING_STOP_ENABLED = True
    TRAILING_STOP_PIPS = 8        # Trail by 8 pips (good for EURUSD)
    TRAILING_START_PIPS = 12      # Start trailing after +12 pips
    
    # 💰 BREAK-EVEN AUTO
    BREAKEVEN_ENABLED = True
    BREAKEVEN_TRIGGER_PIPS = 15   # Move SL to entry after +15 pips
    BREAKEVEN_PLUS_PIPS = 2       # Add 2 pips to breakeven
    
    # 🕐 SESSION FILTER (Tanzania Time = UTC+3)
    SESSION_FILTER_ENABLED = True
    TRADING_HOURS_START = 8       # Start trading at 08:00 (London open)
    TRADING_HOURS_END = 2         # Stop trading at 02:00 (next day)
    
    # 📰 NEWS FILTER
    NEWS_FILTER_ENABLED = False    # DISABLED - Trade during news time!
    NEWS_AVOID_MINUTES = 0         # No avoidance - trade anytime!
    
    # 📈 PARTIAL CLOSE
    PARTIAL_CLOSE_ENABLED = True
    PARTIAL_CLOSE_PERCENT = 30    # Close 30% at target
    PARTIAL_CLOSE_PIPS = 20       # Close 30% at +20 pips, trail remaining
    
    # 🎯 DYNAMIC LOT SIZING
    DYNAMIC_LOT_ENABLED = True
    RISK_PERCENT = 0.5            # Target ~0.5% of balance per new trade (before splitting)
    
    # 📉 DRAWDOWN PROTECTION
    DRAWDOWN_PROTECTION_ENABLED = True
    MAX_DRAWDOWN_PERCENT = 25     # Allow 25% drawdown for more trading opportunities
    
    # ⏰ MAX TRADE DURATION
    MIN_TRADE_MINUTES = 5         # Hold trade at least 5 minutes before management (balanced)
    
    # 💰 MILLIONAIRE MODE (DISABLED – focus on protecting small balance)
    MILLIONAIRE_MODE = False
    PROFIT_MILESTONE_500 = False
    PROFIT_MILESTONE_1000 = False


# ============================================================
# MT5 CONNECTION
# ============================================================

class MT5Connector:
        def close_all_positions(self, symbol: str = None) -> int:
            """Close all open positions (optionally for a specific symbol)"""
            positions = self.get_positions(symbol)
            closed = 0
            for pos in positions:
                if self.close_position(pos['ticket']):
                    closed += 1
            logger.info(f"[CLOSE ALL] Closed {closed} positions for {symbol if symbol else 'ALL symbols'}!")
            return closed

# ============================================================
# GEMINI 3 PRO ANALYZER INTEGRATION
# ============================================================
import requests

class GeminiAnalyzer:
        """Gemini 3 Pro Analyzer for signals and advice - MILLIONAIRE MODE"""
        def __init__(self, api_key: str):
            self.api_key = api_key
            self.url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-001:generateContent"

        def get_advice(self, prompt: str) -> str:
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            params = {"key": self.api_key}
            try:
                response = requests.post(self.url, headers=headers, params=params, json=data, timeout=10)
                if response.status_code == 200:
                    result = response.json()
                    return result['candidates'][0]['content']['parts'][0]['text']
                else:
                    logger.error(f"Gemini API error: {response.status_code} {response.text}")
            except Exception as e:
                logger.error(f"Gemini API exception: {e}")
            return ""
        
        def analyze_market(self, symbol: str, current_price: float, balance: float, open_positions: int) -> Dict:
            """Advanced market analysis for millionaire profits - with fallback"""
            prompt = f"""
            You are an AGGRESSIVE forex trader specializing in {symbol} (EUR/USD currency pair) with profit-focused strategy.
            Current price: {current_price}
            Account balance: ${balance}
            Open positions: {open_positions}
            
            GOAL: Make consistent profits, trade frequently with good risk management.
            
            Analyze the EURUSD market and give profitable trading signals:
            1. Direction: BUY/SELL/HOLD (be willing to trade EURUSD)
            2. Confidence: 60-100% (lower threshold for more opportunities)
            3. Risk level: LOW/MEDIUM/HIGH
            4. Profit potential: HIGH/MEDIUM (focus on profitable EURUSD trades)
            5. Recommended action: OPEN/CLOSE/WAIT (OPEN when you see good EURUSD opportunities)
            6. Lot size suggestion (0.01-0.05 lots for FBS EURUSD - suggest 0.01-0.03 for good profits)
            
            BE PROFITABLE - trade more frequently, focus on winning trades.
            Don't be too conservative, take good opportunities when they appear.
            """
            
            advice = self.get_advice(prompt)
            logger.info(f"🤖 Gemini Market Analysis: {advice}")
            
            # If Gemini fails, return HOLD with low confidence
            if not advice or "error" in advice.lower():
                logger.warning("🤖 Gemini API failed - using technical analysis fallback")
                return {
                    'direction': 'HOLD',
                    'confidence': 30,
                    'risk': 'MEDIUM',
                    'profit_potential': 'LOW',
                    'action': 'WAIT',
                    'lot_suggestion': 0.01
                }
            
            # Parse response (simple parsing)
            direction = "HOLD"
            confidence = 50
            risk = "MEDIUM"
            profit_potential = "MEDIUM"
            action = "WAIT"
            lot_suggestion = 0.01
            
            if "BUY" in advice.upper():
                direction = "BUY"
            elif "SELL" in advice.upper():
                direction = "SELL"
            
            if "OPEN" in advice.upper():
                action = "OPEN"
            elif "CLOSE" in advice.upper():
                action = "CLOSE"
            
            # Extract numbers
            import re
            confidence_match = re.search(r'(\d+)%', advice)
            if confidence_match:
                confidence = int(confidence_match.group(1))
                logger.info(f"🤖 Parsed confidence: {confidence}%")
            
            lot_match = re.search(r'lot size[^:]*[:\s]*(\d+\.\d+)', advice.lower())
            if lot_match:
                lot_suggestion = float(lot_match.group(1))
                # Ensure lot size is valid for FBS (minimum 0.01)
                lot_suggestion = max(0.01, min(0.05, lot_suggestion))
                logger.info(f"🤖 Parsed lot size: {lot_suggestion}")
            else:
                logger.warning(f"🤖 Could not parse lot size from: {advice[-200:]}")
            
            return {
                'direction': direction,
                'confidence': confidence,
                'risk': risk,
                'profit_potential': profit_potential,
                'action': action,
                'lot_suggestion': lot_suggestion
            }

# ============================================================
# MT5 CONNECTION
# ============================================================

class MT5Connector:
    """MetaTrader 5 Connection Handler"""
    
    def __init__(self):
        self.connected = False
        self.mt5 = None
        
    def connect(self) -> bool:
        """Connect to MetaTrader 5"""
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            # Initialize MT5
            if not mt5.initialize():
                logger.error(f"MT5 initialize() failed: {mt5.last_error()}")
                return False
            
            # Login to account
            authorized = mt5.login(
                login=Config.MT5_LOGIN,
                password=Config.MT5_PASSWORD,
                server=Config.MT5_SERVER
            )
            
            if not authorized:
                logger.error(f"MT5 login failed: {mt5.last_error()}")
                mt5.shutdown()
                return False
            
            # Get account info
            account_info = mt5.account_info()
            if account_info is None:
                logger.error("Failed to get account info")
                return False
            
            logger.info("=" * 50)
            logger.info("CONNECTED TO FBS MT5")
            logger.info("=" * 50)
            logger.info(f"Account: {account_info.login}")
            logger.info(f"Name: {account_info.name}")
            logger.info(f"Server: {account_info.server}")
            logger.info(f"Balance: ${account_info.balance:.2f}")
            logger.info(f"Leverage: 1:{account_info.leverage}")
            logger.info("=" * 50)
            
            self.connected = True
            return True
            
        except ImportError:
            logger.error("MetaTrader5 library not installed!")
            logger.info("Install with: pip install MetaTrader5")
            return False
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MT5"""
        if self.mt5:
            self.mt5.shutdown()
            self.connected = False
            logger.info("Disconnected from MT5")
    
    def get_account_info(self) -> Optional[Dict]:
        """Get current account information"""
        if not self.connected:
            return None
        
        info = self.mt5.account_info()
        if info is None:
            return None
        
        return {
            'balance': info.balance,
            'equity': info.equity,
            'margin': info.margin,
            'free_margin': info.margin_free,
            'profit': info.profit,
            'leverage': info.leverage
        }
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """Get symbol information"""
        if not self.connected:
            return None
        
        info = self.mt5.symbol_info(symbol)
        if info is None:
            # Try to enable symbol
            if not self.mt5.symbol_select(symbol, True):
                logger.error(f"Symbol {symbol} not found")
                return None
            info = self.mt5.symbol_info(symbol)
        
        if info is None:
            return None
        
        return {
            'bid': info.bid,
            'ask': info.ask,
            'spread': info.spread,
            'digits': info.digits,
            'point': info.point,
            'trade_tick_value': info.trade_tick_value,
            'volume_min': info.volume_min,
            'volume_max': info.volume_max
        }
    
    def get_rates(self, symbol: str, timeframe: str, count: int = 100) -> Optional[List]:
        """Get historical price data"""
        if not self.connected:
            return None
        
        # Convert timeframe string to MT5 constant
        tf_map = {
            'M1': self.mt5.TIMEFRAME_M1,
            'M5': self.mt5.TIMEFRAME_M5,
            'M15': self.mt5.TIMEFRAME_M15,
            'M30': self.mt5.TIMEFRAME_M30,
            'H1': self.mt5.TIMEFRAME_H1,
            'H4': self.mt5.TIMEFRAME_H4,
            'D1': self.mt5.TIMEFRAME_D1,
        }
        
        tf = tf_map.get(timeframe, self.mt5.TIMEFRAME_M5)
        rates = self.mt5.copy_rates_from_pos(symbol, tf, 0, count)
        
        if rates is None:
            return None
        
        return [
            {
                'time': datetime.fromtimestamp(r[0]),
                'open': r[1],
                'high': r[2],
                'low': r[3],
                'close': r[4],
                'volume': r[5]
            }
            for r in rates
        ]
    
    def get_positions(self, symbol: str = None) -> List[Dict]:
        """Get open positions"""
        if not self.connected:
            return []
        
        if symbol:
            positions = self.mt5.positions_get(symbol=symbol)
        else:
            positions = self.mt5.positions_get()
        
        if positions is None:
            return []
        
        return [
            {
                'ticket': p.ticket,
                'symbol': p.symbol,
                'type': 'BUY' if p.type == 0 else 'SELL',
                'volume': p.volume,
                'price_open': p.price_open,
                'price_current': p.price_current,
                'sl': p.sl,
                'tp': p.tp,
                'profit': p.profit,
                'time': datetime.fromtimestamp(p.time)
            }
            for p in positions
        ]
    
    def place_order(self, symbol: str, order_type: str, volume: float, 
                    sl_pips: float = None, tp_pips: float = None) -> Optional[int]:
        """Place a market order"""
        if not self.connected:
            return None
        
        symbol_info = self.get_symbol_info(symbol)
        if symbol_info is None:
            logger.error(f"Cannot get symbol info for {symbol}")
            return None
        
        point = symbol_info['point']
        price = symbol_info['ask'] if order_type == 'BUY' else symbol_info['bid']
        
        # Calculate SL and TP
        if order_type == 'BUY':
            sl = price - (sl_pips * point * 10) if sl_pips else 0
            tp = price + (tp_pips * point * 10) if tp_pips else 0
            order_type_mt5 = self.mt5.ORDER_TYPE_BUY
        else:
            sl = price + (sl_pips * point * 10) if sl_pips else 0
            tp = price - (tp_pips * point * 10) if tp_pips else 0
            order_type_mt5 = self.mt5.ORDER_TYPE_SELL
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type_mt5,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 123456,
            "comment": "FBS Trading Bot",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        
        if result is None:
            logger.error(f"Order send failed: {self.mt5.last_error()}")
            return None
        
        if result.retcode != self.mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.retcode} - {result.comment}")
            return None
        
        logger.info(f"[{order_type}] Order placed: Ticket #{result.order}")
        logger.info(f"  Symbol: {symbol}, Volume: {volume}, Price: {price:.5f}")
        logger.info(f"  SL: {sl:.5f}, TP: {tp:.5f}")
        
        return result.order
    
    def close_position(self, ticket: int) -> bool:
        """Close a specific position"""
        if not self.connected:
            return False
        
        position = self.mt5.positions_get(ticket=ticket)
        if position is None or len(position) == 0:
            logger.error(f"Position {ticket} not found")
            return False
        
        pos = position[0]
        symbol_info = self.get_symbol_info(pos.symbol)
        
        # Determine close type and price
        if pos.type == 0:  # BUY position
            order_type = self.mt5.ORDER_TYPE_SELL
            price = symbol_info['bid']
        else:  # SELL position
            order_type = self.mt5.ORDER_TYPE_BUY
            price = symbol_info['ask']
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "volume": pos.volume,
            "type": order_type,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": 123456,
            "comment": "FBS Bot Close",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        
        if result is None or result.retcode != self.mt5.TRADE_RETCODE_DONE:
            logger.error(f"Close failed: {result.comment if result else 'Unknown error'}")
            return False
        
        logger.info(f"[CLOSE] Position #{ticket} closed at {price:.5f}")
        return True
    
    def close_partial(self, ticket: int, percent: float = 50) -> bool:
        """Close partial position (e.g., 50%)"""
        if not self.connected:
            return False
        
        position = self.mt5.positions_get(ticket=ticket)
        if position is None or len(position) == 0:
            return False
        
        pos = position[0]
        close_volume = round(pos.volume * (percent / 100), 2)
        
        # Ensure minimum lot
        if close_volume < 0.01:
            return False
        
        symbol_info = self.get_symbol_info(pos.symbol)
        
        if pos.type == 0:  # BUY
            order_type = self.mt5.ORDER_TYPE_SELL
            price = symbol_info['bid']
        else:  # SELL
            order_type = self.mt5.ORDER_TYPE_BUY
            price = symbol_info['ask']
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "volume": close_volume,
            "type": order_type,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": 123456,
            "comment": "Partial Close",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            logger.info(f"📈 Partial close {percent}% of #{ticket}: {close_volume} lots")
            return True
        return False
    
    def modify_sl(self, ticket: int, new_sl: float) -> bool:
        """Modify stop loss of a position"""
        if not self.connected:
            return False
        
        position = self.mt5.positions_get(ticket=ticket)
        if position is None or len(position) == 0:
            return False
        
        pos = position[0]
        
        request = {
            "action": self.mt5.TRADE_ACTION_SLTP,
            "symbol": pos.symbol,
            "position": ticket,
            "sl": new_sl,
            "tp": pos.tp,
        }
        
        result = self.mt5.order_send(request)
        
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            return True
        return False


# ============================================================
# TECHNICAL ANALYSIS
# ============================================================

class TechnicalAnalyzer:
    """Technical Analysis for Trading Signals"""
    
    @staticmethod
    def calculate_sma(prices: List[float], period: int) -> List[float]:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return []
        
        sma = []
        for i in range(period - 1, len(prices)):
            avg = sum(prices[i - period + 1:i + 1]) / period
            sma.append(avg)
        return sma
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """Calculate RSI"""
        if len(prices) < period + 1:
            return 50.0
        
        changes = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        recent_changes = changes[-(period):]
        
        gains = [c for c in recent_changes if c > 0]
        losses = [-c for c in recent_changes if c < 0]
        
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def analyze(self, rates: List[Dict]) -> Tuple[str, float]:
        """
        Analyze market and return signal - AGGRESSIVE MODE
        Returns: (signal, confidence)
        signal: 'BUY', 'SELL', or 'HOLD'
        confidence: 0.0 to 1.0
        """
        if not rates or len(rates) < 30:
            return 'HOLD', 0.0
        
        closes = [r['close'] for r in rates]
        highs = [r['high'] for r in rates]
        lows = [r['low'] for r in rates]
        
        # Calculate indicators
        rsi = self.calculate_rsi(closes, Config.RSI_PERIOD)
        sma_fast = self.calculate_sma(closes, Config.SMA_FAST)
        sma_slow = self.calculate_sma(closes, Config.SMA_SLOW)
        
        if not sma_fast or not sma_slow:
            return 'HOLD', 0.0
        
        current_price = closes[-1]
        prev_price = closes[-2]
        fast_ma = sma_fast[-1]
        slow_ma = sma_slow[-1]
        prev_fast = sma_fast[-2] if len(sma_fast) > 1 else fast_ma
        prev_slow = sma_slow[-2] if len(sma_slow) > 1 else slow_ma
        
        # Generate signals - MORE AGGRESSIVE
        signals = []
        
        # RSI Signal (stronger weight)
        if rsi < 35:  # More sensitive
            signals.append(('BUY', 0.35))
        elif rsi < Config.RSI_OVERSOLD:
            signals.append(('BUY', 0.25))
        elif rsi > 65:  # More sensitive
            signals.append(('SELL', 0.35))
        elif rsi > Config.RSI_OVERBOUGHT:
            signals.append(('SELL', 0.25))
        
        # MA Crossover (detect fresh crossovers)
        if fast_ma > slow_ma and prev_fast <= prev_slow:  # Fresh bullish crossover!
            signals.append(('BUY', 0.4))
        elif fast_ma > slow_ma:
            signals.append(('BUY', 0.2))
        elif fast_ma < slow_ma and prev_fast >= prev_slow:  # Fresh bearish crossover!
            signals.append(('SELL', 0.4))
        elif fast_ma < slow_ma:
            signals.append(('SELL', 0.2))
        
        # Price momentum (last 3 candles)
        if closes[-1] > closes[-2] > closes[-3]:
            signals.append(('BUY', 0.15))
        elif closes[-1] < closes[-2] < closes[-3]:
            signals.append(('SELL', 0.15))
        
        # Price vs MA
        if current_price > fast_ma:
            signals.append(('BUY', 0.1))
        else:
            signals.append(('SELL', 0.1))
        
        # Aggregate signals
        buy_score = sum(conf for sig, conf in signals if sig == 'BUY')
        sell_score = sum(conf for sig, conf in signals if sig == 'SELL')
        
        # LOWER THRESHOLD = MORE TRADES = MORE WINNING OPPORTUNITIES
        if buy_score >= 0.5 and buy_score > sell_score:  # Was 0.3 - MORE CERTAIN
            return 'BUY', min(buy_score, 1.0)
        elif sell_score >= 0.5 and sell_score > buy_score:  # Was 0.3 - MORE CERTAIN
            return 'SELL', min(sell_score, 1.0)
        
        return 'HOLD', 0.0


# ============================================================
# RISK MANAGER
# ============================================================

class RiskManager:
    """Risk Management System - PRO VERSION"""
    
    def __init__(self):
        self.daily_pnl = 0.0
        self.last_reset = datetime.now().date()
        self.peak_balance = 0.0
        self.starting_balance = 0.0
    
    def set_starting_balance(self, balance: float):
        """Set starting balance for drawdown calculation"""
        self.starting_balance = balance
        self.peak_balance = balance
    
    def update_peak_balance(self, current_balance: float):
        """Update peak balance for drawdown tracking"""
        if current_balance > self.peak_balance:
            self.peak_balance = current_balance
    
    def reset_if_new_day(self):
        """Reset daily PnL if new day"""
        today = datetime.now().date()
        if today > self.last_reset:
            self.daily_pnl = 0.0
            self.last_reset = today
            logger.info("🔄 Daily PnL reset - New trading day!")
    
    def update_pnl(self, pnl: float):
        """Update daily PnL"""
        self.daily_pnl += pnl
    
    def check_drawdown(self, current_balance: float) -> Tuple[bool, float]:
        """Check if max drawdown exceeded"""
        if not Config.DRAWDOWN_PROTECTION_ENABLED or self.peak_balance == 0:
            return True, 0.0
        
        drawdown = ((self.peak_balance - current_balance) / self.peak_balance) * 100
        
        if drawdown >= Config.MAX_DRAWDOWN_PERCENT:
            return False, drawdown
        
        return True, drawdown
    
    def is_trading_session(self) -> Tuple[bool, str]:
        """Check if current time is within trading session (handles overnight sessions)"""
        if not Config.SESSION_FILTER_ENABLED:
            return True, "Session filter disabled"
        current_hour = datetime.now().hour
        start = Config.TRADING_HOURS_START
        end = Config.TRADING_HOURS_END
        # If end < start, session crosses midnight (e.g., 8 to 2)
        if start < end:
            in_session = start <= current_hour < end
        else:
            in_session = (current_hour >= start or current_hour < end)
        if in_session:
            return True, f"Active session ({current_hour}:00)"
        else:
            return False, f"Outside trading hours ({start}:00 - {end}:00)"
    
    def is_news_time(self) -> Tuple[bool, str]:
        """Check if it's near major news time - avoid high volatility"""
        if not Config.NEWS_FILTER_ENABLED:
            return False, "News filter disabled"
        
        now = datetime.now()
        current_hour = now.hour
        current_minute = now.minute
        
        # Major news times (approximate - usually at :30 or :00)
        # NFP = First Friday of month at 15:30 Tanzania time
        # Other major news typically at 10:00, 15:30, 17:00
        major_news_hours = [10, 15, 17, 20]  # Tanzania time
        
        for news_hour in major_news_hours:
            # Check if within 30 minutes of news
            news_time_minutes = news_hour * 60
            current_minutes = current_hour * 60 + current_minute
            
            if abs(current_minutes - news_time_minutes) <= Config.NEWS_AVOID_MINUTES:
                return True, f"Near potential news time ({news_hour}:00)"
        
        return False, "No major news nearby"
    
    def calculate_dynamic_lot(self, balance: float, sl_pips: float) -> float:
        """Calculate lot size based on risk percentage"""
        if not Config.DYNAMIC_LOT_ENABLED:
            return Config.LOT_SIZE
        
        # Risk amount in USD
        risk_amount = balance * (Config.RISK_PERCENT / 100)
        
        # For XAUUSD: 1 pip = $0.10 per 0.01 lot (may vary by broker, adjust if needed)
        pip_value = 0.10  # Per 0.01 lot for XAUUSD
        if Config.SYMBOL == "XAUUSD":
            pip_value = 0.10
        # Calculate lot size
        lot_size = risk_amount / (sl_pips * pip_value * 100)
        # Round to 2 decimal places and ensure minimum
        lot_size = max(0.01, round(lot_size, 2))
        # Cap at 0.19 for testing many trades
        lot_size = min(lot_size, getattr(Config, 'MAX_DYNAMIC_LOT', 0.19))
        return lot_size
    
    def can_trade(self, current_positions: int, current_balance: float = 0) -> Tuple[bool, str]:
        """Check if trading is allowed - FULL PRO CHECKS"""
        self.reset_if_new_day()
        
        # Check daily loss limit
        if self.daily_pnl < -Config.DAILY_LOSS_LIMIT_USD:
            return False, f"❌ Daily loss limit reached: ${self.daily_pnl:.2f}"
        
        # Check max positions
        if current_positions >= Config.MAX_TRADES:
            return False, f"❌ Max positions reached: {current_positions}"
        
        # Check trading session
        in_session, session_msg = self.is_trading_session()
        if not in_session:
            return False, f"⏰ {session_msg}"
        
        # Check news time
        is_news, news_msg = self.is_news_time()
        if is_news:
            return False, f"📰 {news_msg}"
        
        # Check drawdown
        if current_balance > 0:
            ok, drawdown = self.check_drawdown(current_balance)
            if not ok:
                return False, f"📉 Max drawdown exceeded: {drawdown:.1f}%"
        
        return True, "✅ OK"


# ============================================================
# MAIN TRADING BOT
# ============================================================

class FBSTradingBot:
    """Main FBS Trading Bot - PRO VERSION"""
    
    def __init__(self):
        self.connector = MT5Connector()
        self.analyzer = TechnicalAnalyzer()
        self.risk_manager = RiskManager()
        self.gemini = GeminiAnalyzer(api_key=os.getenv('GEMINI_API_KEY', 'YOUR_GEMINI_API_KEY_HERE'))
        self.running = False
        self.trade_open_times = {}  # Track when trades were opened
        self.partial_closed = set()  # Track which trades had partial close
        self.breakeven_set = set()   # Track which trades have breakeven
    
    def start(self):
        """Start the trading bot"""
        logger.info("")
        logger.info("=" * 60)
        logger.info("     FBS TRADING BOT - PRO VERSION 🚀")
        logger.info("=" * 60)
        logger.info("")
        logger.info("🔥 PRO Features Enabled:")
        logger.info(f"  • Trailing Stop: {Config.TRAILING_STOP_ENABLED}")
        logger.info(f"  • Break-Even Auto: {Config.BREAKEVEN_ENABLED}")
        logger.info(f"  • Session Filter: {Config.SESSION_FILTER_ENABLED} ({Config.TRADING_HOURS_START}:00-{Config.TRADING_HOURS_END}:00)")
        logger.info(f"  • News Filter: {Config.NEWS_FILTER_ENABLED}")
        logger.info(f"  • Partial Close: {Config.PARTIAL_CLOSE_ENABLED}")
        logger.info(f"  • Dynamic Lot: {Config.DYNAMIC_LOT_ENABLED}")
        logger.info(f"  • Drawdown Protection: {Config.DRAWDOWN_PROTECTION_ENABLED}")
        logger.info(f"  • Gemini 3 Pro AI: ENABLED")
        logger.info(f"  • Millionaire Mode: {Config.MILLIONAIRE_MODE}")
        logger.info("")
        
        # Connect to MT5
        if not self.connector.connect():
            logger.error("Failed to connect to MT5!")
            logger.info("")
            logger.info("TROUBLESHOOTING:")
            logger.info("1. Download MT5 from: https://fbs.com/metatrader5")
            logger.info("2. Login to MT5 with your FBS credentials")
            logger.info("3. Keep MT5 running while using this bot")
            logger.info("4. Update Config with your account details")
            return
        
        # Initialize risk manager with starting balance
        account = self.connector.get_account_info()
        if account:
            self.risk_manager.set_starting_balance(account['balance'])
        
        self.running = True
        self.run_loop()
    
    def run_loop(self):
        """Main trading loop"""
        logger.info(f"Trading {Config.SYMBOL} on {Config.TIMEFRAME} timeframe")
        logger.info(f"Base lot size: {Config.LOT_SIZE}")
        logger.info("")
        
        cycle_count = 0
        while self.running:
            try:
                cycle_count += 1
                self.trading_cycle()
                
                # Wait before next cycle (20 seconds for faster management)
                logger.info(f"Cycle #{cycle_count} done. Waiting 20 seconds...")
                time.sleep(20)
                
            except KeyboardInterrupt:
                logger.info("Bot stopped by user (Ctrl+C)")
                self.stop()
                break
            except Exception as e:
                logger.error(f"Error in trading cycle: {e}")
                logger.info("Retrying in 15 seconds...")
                time.sleep(15)
    
    def trading_cycle(self):
        """Execute one trading cycle - PRO VERSION"""
        logger.info("-" * 40)
        logger.info(f"[CYCLE] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get account info
        account = self.connector.get_account_info()
        if account:
            logger.info(f"💰 Balance: ${account['balance']:.2f} | Equity: ${account['equity']:.2f}")
            self.risk_manager.update_peak_balance(account['balance'])
        
        # Get current positions
        positions = self.connector.get_positions(Config.SYMBOL)
        logger.info(f"📊 Open positions: {len(positions)}")
        
        # ============== PRO POSITION MANAGEMENT ==============
        if positions:
            self.manage_open_positions(positions)
        
        # Check if we can trade
        current_balance = account['balance'] if account else 0
        can_trade, reason = self.risk_manager.can_trade(len(positions), current_balance)
        if not can_trade:
            logger.warning(f"Cannot trade: {reason}")
            return
        
        # Get market data
        rates = self.connector.get_rates(Config.SYMBOL, Config.TIMEFRAME, 100)
        if not rates:
            logger.warning("Cannot get market data")
            return
        
        current_price = rates[-1]['close']
        logger.info(f"{Config.SYMBOL}: {current_price:.5f}")
        
        # ============== GEMINI 3 PRO MARKET ANALYSIS ==============
        gemini_analysis = self.gemini.analyze_market(
            Config.SYMBOL, current_price, current_balance, len(positions)
        )
        
        logger.info(f"🤖 Gemini Direction: {gemini_analysis['direction']} ({gemini_analysis['confidence']}%)")
        logger.info(f"🤖 Gemini Action: {gemini_analysis['action']} | Risk: {gemini_analysis['risk']}")
        
        # ============== MILLIONAIRE PROFIT-TAKING (DISABLED) ==============
        # For small real accounts we don't use aggressive milestone closes.
        
        # ============== GEMINI-DRIVEN TRADING ==============
        if gemini_analysis['action'] == 'CLOSE' and positions:
            logger.info("🤖 Gemini says CLOSE - Closing all positions!")
            self.connector.close_all_positions(Config.SYMBOL)
            return
        
        if gemini_analysis['action'] == 'OPEN' and gemini_analysis['confidence'] >= 60 and gemini_analysis['direction'] in ['BUY', 'SELL']:  # Lower to 60% for more trading opportunities
            # Remaining slots based on MAX_TRADES
            available_slots = max(0, Config.MAX_TRADES - len(positions))
            if available_slots <= 0:
                logger.info("Max trades already open, skipping new Gemini orders.")
            else:
                # Use Gemini's lot suggestion or calculate dynamically
                raw_lot = gemini_analysis['lot_suggestion'] or self.risk_manager.calculate_dynamic_lot(
                    current_balance, Config.STOP_LOSS_PIPS
                )
                # For very strong confidence allow up to 2 new trades, otherwise 1
                desired_trades = 2 if gemini_analysis['confidence'] >= 95 else 1
                num_trades = min(desired_trades, available_slots)
                # Split raw risk across new trades and clamp per-trade lot
                per_trade_lot = raw_lot / max(1, num_trades + len(positions))
                lot_size = max(Config.LOT_SIZE, min(per_trade_lot, Config.MAX_DYNAMIC_LOT))
                logger.info(f"🤖 CERTAIN SIGNAL DETECTED! Opening {num_trades} trades with lot {lot_size} each")
                self.execute_trade(gemini_analysis['direction'], num_trades=num_trades, lot_size=lot_size)
        
        # Fallback to technical analysis if Gemini is uncertain
        elif gemini_analysis['confidence'] < 60:
            signal, confidence = self.analyzer.analyze(rates)
            logger.info(f"📊 Technical Signal: {signal} ({confidence:.1%})")
            
            if signal in ['BUY', 'SELL'] and confidence >= 0.6:  # keep only higher-confidence trades
                available_slots = max(0, Config.MAX_TRADES - len(positions))
                if available_slots <= 0:
                    logger.info("Max trades already open, skipping technical signal orders.")
                else:
                    raw_lot = self.risk_manager.calculate_dynamic_lot(
                        current_balance, Config.STOP_LOSS_PIPS
                    ) if Config.DYNAMIC_LOT_ENABLED else Config.LOT_SIZE
                    # For high confidence allow up to 2 trades, otherwise 1
                    desired_trades = 2 if confidence >= 0.8 else 1
                    num_trades = min(desired_trades, available_slots)
                    per_trade_lot = raw_lot / max(1, num_trades + len(positions))
                    lot_size = max(Config.LOT_SIZE, min(per_trade_lot, Config.MAX_DYNAMIC_LOT))
                    logger.info(f"📊 Technical signal - Opening {num_trades} trades with lot {lot_size} each...")
                    self.execute_trade(signal, num_trades=num_trades, lot_size=lot_size)
    
    def manage_open_positions(self, positions: List[Dict]):
        """PRO Position Management - Trailing Stop, Break-Even, Partial Close, Time Limit"""
        symbol_info = self.connector.get_symbol_info(Config.SYMBOL)
        if not symbol_info:
            return
        
        point = symbol_info['point']
        
        for pos in positions:
            ticket = pos['ticket']
            pos_type = pos['type']
            open_price = pos['price_open']
            current_price = pos['price_current']
            current_sl = pos['sl']
            profit_pips = 0
            
            # Calculate profit in pips
            if pos_type == 'BUY':
                profit_pips = (current_price - open_price) / (point * 10)
            else:  # SELL
                profit_pips = (open_price - current_price) / (point * 10)
            
            # Track open time
            if ticket not in self.trade_open_times:
                self.trade_open_times[ticket] = datetime.now()
            
            # Check minimum hold time before management
            trade_age_minutes = (datetime.now() - self.trade_open_times[ticket]).total_seconds() / 60
            if trade_age_minutes < Config.MIN_TRADE_MINUTES:
                continue  # Skip management for new trades
            
            # ============== 1. CHECK MAX TRADE DURATION ==============
            trade_age = (datetime.now() - self.trade_open_times[ticket]).total_seconds() / 3600
            if trade_age >= Config.MAX_TRADE_HOURS:
                logger.info(f"⏰ Trade #{ticket} open > {Config.MAX_TRADE_HOURS}h, closing...")
                self.connector.close_position(ticket)
                continue
            
            # ============== 2. PARTIAL CLOSE ==============
            if Config.PARTIAL_CLOSE_ENABLED and ticket not in self.partial_closed:
                if profit_pips >= Config.PARTIAL_CLOSE_PIPS:
                    if self.connector.close_partial(ticket, Config.PARTIAL_CLOSE_PERCENT):
                        self.partial_closed.add(ticket)
                        logger.info(f"📈 Partial close triggered at +{profit_pips:.1f} pips!")
            
            # ============== 3. BREAK-EVEN ==============
            if Config.BREAKEVEN_ENABLED and ticket not in self.breakeven_set:
                if profit_pips >= Config.BREAKEVEN_TRIGGER_PIPS:
                    # Set SL to entry + small profit
                    if pos_type == 'BUY':
                        new_sl = open_price + (Config.BREAKEVEN_PLUS_PIPS * point * 10)
                        if new_sl > current_sl:
                            if self.connector.modify_sl(ticket, new_sl):
                                self.breakeven_set.add(ticket)
                                logger.info(f"💰 Break-even set for #{ticket} at {new_sl:.5f}")
                    else:  # SELL
                        new_sl = open_price - (Config.BREAKEVEN_PLUS_PIPS * point * 10)
                        if current_sl == 0 or new_sl < current_sl:
                            if self.connector.modify_sl(ticket, new_sl):
                                self.breakeven_set.add(ticket)
                                logger.info(f"💰 Break-even set for #{ticket} at {new_sl:.5f}")
            
            # ============== 4. TRAILING STOP ==============
            if Config.TRAILING_STOP_ENABLED and profit_pips >= Config.TRAILING_START_PIPS:
                if pos_type == 'BUY':
                    # Trail below current price
                    trail_sl = current_price - (Config.TRAILING_STOP_PIPS * point * 10)
                    if trail_sl > current_sl and trail_sl > open_price:
                        if self.connector.modify_sl(ticket, trail_sl):
                            logger.info(f"🔥 Trailing stop updated #{ticket}: SL → {trail_sl:.5f}")
                else:  # SELL
                    trail_sl = current_price + (Config.TRAILING_STOP_PIPS * point * 10)
                    if current_sl == 0 or (trail_sl < current_sl and trail_sl < open_price):
                        if self.connector.modify_sl(ticket, trail_sl):
                            logger.info(f"🔥 Trailing stop updated #{ticket}: SL → {trail_sl:.5f}")
    
    def execute_trade(self, signal: str, num_trades: int = 1, lot_size: float = None):
        """Execute trades – supports multiple small trades per signal with hard safety limits"""
        if lot_size is None:
            lot_size = Config.LOT_SIZE

        # Hard safety: never exceed configured max lot or drop below base lot
        lot_size = max(Config.LOT_SIZE, min(lot_size, Config.MAX_DYNAMIC_LOT))
        
        successful = 0
        for i in range(num_trades):
            ticket = self.connector.place_order(
                symbol=Config.SYMBOL,
                order_type=signal,
                volume=lot_size,
                sl_pips=Config.STOP_LOSS_PIPS,
                tp_pips=Config.TAKE_PROFIT_PIPS
            )
            
            if ticket:
                successful += 1
                self.trade_open_times[ticket] = datetime.now()
                logger.info(f"[SUCCESS] Trade {i+1}/{num_trades} executed: #{ticket}")
            else:
                logger.error(f"[FAILED] Trade {i+1}/{num_trades} execution failed")
        
        if num_trades > 1:
            logger.info(f"💰 Opened {successful}/{num_trades} trades - Twende kuzalisha!")
    
    def stop(self):
        """Stop the bot"""
        self.running = False
        self.connector.disconnect()
        logger.info("Bot stopped")


# ============================================================
# DEMO MODE (bila MT5)
# ============================================================

def run_demo_mode():
    """Run in demo mode without MT5"""
    import random
    
    logger.info("")
    logger.info("=" * 60)
    logger.info("     FBS TRADING BOT - DEMO MODE")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Running in demo mode (MT5 not connected)")
    logger.info("This simulates trading without real money")
    logger.info("")
    
    balance = 10.0
    positions = []
    analyzer = TechnicalAnalyzer()
    
    # Generate fake price data
    price = 1.0850  # EURUSD starting price
    
    for cycle in range(20):
        logger.info("-" * 40)
        logger.info(f"[CYCLE {cycle + 1}] {datetime.now().strftime('%H:%M:%S')}")
        
        # Simulate price movement
        change = random.uniform(-0.0020, 0.0020)
        price += change
        
        logger.info(f"Balance: ${balance:.2f}")
        logger.info(f"EURUSD: {price:.5f}")
        
        # Generate random signal for demo
        signal = random.choice(['BUY', 'SELL', 'HOLD', 'HOLD'])
        confidence = random.uniform(0.3, 0.8)
        
        logger.info(f"Signal: {signal} ({confidence:.1%})")
        
        if signal in ['BUY', 'SELL'] and confidence > 0.5 and len(positions) < 2:
            # Open demo position
            positions.append({
                'type': signal,
                'price': price,
                'volume': 0.01
            })
            logger.info(f"[{signal}] Demo position opened at {price:.5f}")
        
        # Close old positions randomly
        if positions and random.random() > 0.7:
            pos = positions.pop(0)
            pnl = (price - pos['price']) * 10000 * pos['volume']
            if pos['type'] == 'SELL':
                pnl = -pnl
            balance += pnl
            result = "PROFIT" if pnl > 0 else "LOSS"
            logger.info(f"[{result}] Closed: ${pnl:.2f}")
        
        time.sleep(2)
    
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"Demo finished. Final balance: ${balance:.2f}")
    logger.info("=" * 60)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    print("")
    print("=" * 50)
    print("   FBS TRADING BOT - REAL ACCOUNT")
    print("   Balance: $10.00 | Leverage: 1:500")
    print("=" * 50)
    print("")
    
    # Auto-start with MT5
    try:
        import MetaTrader5
        print("Starting bot... (Press Ctrl+C to stop)")
        print("")
        bot = FBSTradingBot()
        bot.start()
    except ImportError:
        print("")
        print("MetaTrader5 library not installed!")
        print("Run: pip install MetaTrader5")
        print("")
    except Exception as e:
        print(f"Error: {e}")
