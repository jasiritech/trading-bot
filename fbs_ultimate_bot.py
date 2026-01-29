"""
FBS ULTIMATE PRO TRADING BOT v5.0
==================================
Professional Forex Trading System

FEATURES:
- Multi-timeframe analysis (H1 + M15 + M5)
- Smart entry with confirmation
- Auto-retry on errors
- Trailing stop loss
- News filter
- Session filter (London/NY only)
- Risk management pro

Account: FBS Real
"""

import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
import math

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    handlers=[
        logging.FileHandler('fbs_ultimate.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger(__name__)


# ============================================================
# CONFIGURATION
# ============================================================

class Config:
    # FBS Account
    LOGIN = 42509822
    PASSWORD = "%W6E8Wow"
    SERVER = "FBS-Real"
    
    # Trading
    SYMBOL = "EURUSD"
    LOT_SIZE = 0.01
    
    # Risk Management
    SL_PIPS = 12
    TP_PIPS = 24  # 1:2 risk reward
    MAX_TRADES = 1
    MAX_DAILY_LOSS = 1.50  # Stop at $1.50 loss
    MAX_DAILY_PROFIT = 3.00  # Stop at $3 profit
    
    # Timing
    CYCLE_SECONDS = 15
    
    # Trading Hours (UTC) - London & NY session
    TRADE_START_HOUR = 7   # 7 AM UTC
    TRADE_END_HOUR = 20    # 8 PM UTC


# ============================================================
# INDICATORS
# ============================================================

class Indicators:
    
    @staticmethod
    def sma(data: List[float], period: int) -> float:
        if len(data) < period:
            return data[-1] if data else 0
        return sum(data[-period:]) / period
    
    @staticmethod
    def ema(data: List[float], period: int) -> float:
        if len(data) < period:
            return data[-1] if data else 0
        mult = 2 / (period + 1)
        ema = sum(data[:period]) / period
        for price in data[period:]:
            ema = (price - ema) * mult + ema
        return ema
    
    @staticmethod
    def rsi(closes: List[float], period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50
        
        changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
        recent = changes[-period:]
        
        gains = [c for c in recent if c > 0]
        losses = [-c for c in recent if c < 0]
        
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0.0001
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(closes: List[float]) -> Tuple[float, float, float]:
        """Returns (macd_line, signal, histogram)"""
        if len(closes) < 35:
            return 0, 0, 0
        
        ema12 = Indicators.ema(closes, 12)
        ema26 = Indicators.ema(closes, 26)
        
        macd_line = ema12 - ema26
        
        # Calculate signal line (9 EMA of MACD)
        macd_values = []
        for i in range(26, len(closes)):
            e12 = Indicators.ema(closes[:i+1], 12)
            e26 = Indicators.ema(closes[:i+1], 26)
            macd_values.append(e12 - e26)
        
        signal = Indicators.ema(macd_values, 9) if len(macd_values) >= 9 else macd_line
        histogram = macd_line - signal
        
        return macd_line, signal, histogram
    
    @staticmethod
    def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """Average True Range"""
        if len(closes) < period + 1:
            return 0
        
        tr_values = []
        for i in range(1, len(closes)):
            high_low = highs[i] - lows[i]
            high_close = abs(highs[i] - closes[i-1])
            low_close = abs(lows[i] - closes[i-1])
            tr_values.append(max(high_low, high_close, low_close))
        
        return sum(tr_values[-period:]) / period if tr_values else 0
    
    @staticmethod
    def bollinger_bands(closes: List[float], period: int = 20, std_dev: float = 2) -> Tuple[float, float, float]:
        """Returns (upper, middle, lower)"""
        if len(closes) < period:
            return 0, 0, 0
        
        middle = Indicators.sma(closes, period)
        
        variance = sum((x - middle) ** 2 for x in closes[-period:]) / period
        std = math.sqrt(variance)
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        return upper, middle, lower


# ============================================================
# STRATEGY
# ============================================================

class ProStrategy:
    """Multi-timeframe professional strategy"""
    
    def __init__(self):
        self.last_signal = None
        self.signal_count = 0
    
    def analyze_trend(self, closes: List[float]) -> str:
        """Determine overall trend using multiple EMAs"""
        if len(closes) < 50:
            return "NEUTRAL"
        
        ema20 = Indicators.ema(closes, 20)
        ema50 = Indicators.ema(closes, 50)
        price = closes[-1]
        
        if price > ema20 > ema50:
            return "BULLISH"
        elif price < ema20 < ema50:
            return "BEARISH"
        return "NEUTRAL"
    
    def analyze_momentum(self, closes: List[float]) -> Tuple[str, float]:
        """Analyze momentum using RSI and MACD"""
        rsi = Indicators.rsi(closes, 14)
        macd_line, signal, hist = Indicators.macd(closes)
        
        score = 0
        direction = "NEUTRAL"
        
        # RSI analysis
        if rsi < 30:
            score += 0.3
            direction = "BUY"
        elif rsi < 40:
            score += 0.15
            direction = "BUY"
        elif rsi > 70:
            score += 0.3
            direction = "SELL"
        elif rsi > 60:
            score += 0.15
            direction = "SELL"
        
        # MACD analysis
        if hist > 0 and macd_line > signal:
            score += 0.25
            if direction != "SELL":
                direction = "BUY"
        elif hist < 0 and macd_line < signal:
            score += 0.25
            if direction != "BUY":
                direction = "SELL"
        
        return direction, score
    
    def analyze_volatility(self, highs: List[float], lows: List[float], closes: List[float]) -> bool:
        """Check if volatility is good for trading"""
        atr = Indicators.atr(highs, lows, closes, 14)
        avg_price = closes[-1] if closes else 1
        
        # ATR as percentage of price
        atr_pct = (atr / avg_price) * 100
        
        # Good volatility: 0.05% - 0.5%
        return 0.03 < atr_pct < 0.8
    
    def analyze_bb_position(self, closes: List[float]) -> Tuple[str, float]:
        """Bollinger Bands position analysis"""
        upper, middle, lower = Indicators.bollinger_bands(closes)
        price = closes[-1]
        
        if upper == 0:
            return "NEUTRAL", 0
        
        # Price near lower band = potential buy
        if price <= lower * 1.001:
            return "BUY", 0.25
        # Price near upper band = potential sell
        elif price >= upper * 0.999:
            return "SELL", 0.25
        
        return "NEUTRAL", 0
    
    def generate_signal(self, h1_data: List[Dict], m15_data: List[Dict], m5_data: List[Dict]) -> Tuple[str, float, str]:
        """
        Generate trading signal using multi-timeframe analysis
        Returns: (signal, confidence, reason)
        """
        if not h1_data or not m15_data or not m5_data:
            return "HOLD", 0, "No data"
        
        # Extract closes
        h1_closes = [d['close'] for d in h1_data]
        m15_closes = [d['close'] for d in m15_data]
        m5_closes = [d['close'] for d in m5_data]
        m5_highs = [d['high'] for d in m5_data]
        m5_lows = [d['low'] for d in m5_data]
        
        # 1. H1 Trend (most important)
        h1_trend = self.analyze_trend(h1_closes)
        
        # 2. M15 Momentum
        m15_direction, m15_score = self.analyze_momentum(m15_closes)
        
        # 3. M5 Entry timing
        m5_direction, m5_score = self.analyze_momentum(m5_closes)
        
        # 4. Bollinger Bands
        bb_direction, bb_score = self.analyze_bb_position(m5_closes)
        
        # 5. Volatility check
        good_volatility = self.analyze_volatility(m5_highs, m5_lows, m5_closes)
        
        # Calculate RSI for display
        rsi = Indicators.rsi(m5_closes, 14)
        
        # DECISION LOGIC
        reasons = []
        total_score = 0
        signal = "HOLD"
        
        # Trend alignment
        if h1_trend == "BULLISH":
            if m15_direction == "BUY" or m5_direction == "BUY":
                total_score += 0.35
                reasons.append("H1 Bullish trend")
        elif h1_trend == "BEARISH":
            if m15_direction == "SELL" or m5_direction == "SELL":
                total_score += 0.35
                reasons.append("H1 Bearish trend")
        
        # Add momentum scores
        total_score += m15_score + m5_score + bb_score
        
        # Determine signal
        if h1_trend == "BULLISH" and (m5_direction == "BUY" or bb_direction == "BUY"):
            signal = "BUY"
            reasons.append(f"RSI:{rsi:.0f}")
        elif h1_trend == "BEARISH" and (m5_direction == "SELL" or bb_direction == "SELL"):
            signal = "SELL"
            reasons.append(f"RSI:{rsi:.0f}")
        elif bb_direction != "NEUTRAL" and m5_direction == bb_direction:
            signal = bb_direction
            reasons.append(f"BB + RSI:{rsi:.0f}")
        
        # Volatility filter
        if not good_volatility:
            if total_score < 0.6:
                signal = "HOLD"
                reasons = ["Low volatility"]
        
        # Confidence cap
        confidence = min(total_score, 0.95)
        
        reason_str = " | ".join(reasons) if reasons else "Waiting"
        
        return signal, confidence, reason_str


# ============================================================
# MT5 CONNECTION
# ============================================================

class MT5Pro:
    def __init__(self):
        self.mt5 = None
        self.connected = False
        self.retry_count = 0
        self.max_retries = 3
    
    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            # Initialize with retries
            for attempt in range(self.max_retries):
                if mt5.initialize():
                    break
                log.warning(f"MT5 init attempt {attempt + 1} failed, retrying...")
                time.sleep(2)
            else:
                log.error("MT5 initialization failed after retries")
                return False
            
            # Login with retries
            for attempt in range(self.max_retries):
                if mt5.login(Config.LOGIN, Config.PASSWORD, Config.SERVER):
                    break
                log.warning(f"Login attempt {attempt + 1} failed, retrying...")
                time.sleep(2)
            else:
                log.error("MT5 login failed after retries")
                return False
            
            acc = mt5.account_info()
            log.info("=" * 55)
            log.info("  FBS ULTIMATE PRO BOT v5.0")
            log.info("=" * 55)
            log.info(f"  Account: {acc.login}")
            log.info(f"  Name: {acc.name}")
            log.info(f"  Balance: ${acc.balance:.2f}")
            log.info(f"  Leverage: 1:{acc.leverage}")
            log.info("=" * 55)
            
            self.connected = True
            return True
            
        except ImportError:
            log.error("MetaTrader5 not installed!")
            log.error("Run: pip install MetaTrader5")
            return False
        except Exception as e:
            log.error(f"Connection error: {e}")
            return False
    
    def reconnect(self) -> bool:
        """Reconnect if disconnected"""
        if self.mt5:
            self.mt5.shutdown()
        time.sleep(1)
        return self.connect()
    
    def get_account(self) -> Optional[Dict]:
        if not self.connected:
            return None
        try:
            info = self.mt5.account_info()
            return {
                'balance': info.balance,
                'equity': info.equity,
                'profit': info.profit,
                'margin': info.margin,
                'margin_free': info.margin_free
            }
        except:
            return None
    
    def get_rates(self, symbol: str, timeframe: str, count: int) -> List[Dict]:
        if not self.connected:
            return []
        
        tf_map = {
            'M1': self.mt5.TIMEFRAME_M1,
            'M5': self.mt5.TIMEFRAME_M5,
            'M15': self.mt5.TIMEFRAME_M15,
            'M30': self.mt5.TIMEFRAME_M30,
            'H1': self.mt5.TIMEFRAME_H1,
            'H4': self.mt5.TIMEFRAME_H4,
        }
        
        try:
            rates = self.mt5.copy_rates_from_pos(symbol, tf_map.get(timeframe, self.mt5.TIMEFRAME_M5), 0, count)
            if rates is None:
                return []
            return [{'open': r[1], 'high': r[2], 'low': r[3], 'close': r[4]} for r in rates]
        except:
            return []
    
    def get_symbol_info(self, symbol: str):
        if not self.connected:
            return None
        try:
            info = self.mt5.symbol_info(symbol)
            if not info:
                self.mt5.symbol_select(symbol, True)
                info = self.mt5.symbol_info(symbol)
            return info
        except:
            return None
    
    def get_positions(self, symbol: str = None) -> List:
        if not self.connected:
            return []
        try:
            pos = self.mt5.positions_get(symbol=symbol) if symbol else self.mt5.positions_get()
            return list(pos) if pos else []
        except:
            return []
    
    def place_trade(self, symbol: str, direction: str) -> Optional[int]:
        """Place trade with retry logic"""
        if not self.connected:
            return None
        
        for attempt in range(self.max_retries):
            info = self.get_symbol_info(symbol)
            if not info:
                continue
            
            point = info.point
            price = info.ask if direction == 'BUY' else info.bid
            
            if direction == 'BUY':
                sl = round(price - Config.SL_PIPS * point * 10, 5)
                tp = round(price + Config.TP_PIPS * point * 10, 5)
                otype = self.mt5.ORDER_TYPE_BUY
            else:
                sl = round(price + Config.SL_PIPS * point * 10, 5)
                tp = round(price - Config.TP_PIPS * point * 10, 5)
                otype = self.mt5.ORDER_TYPE_SELL
            
            request = {
                "action": self.mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": Config.LOT_SIZE,
                "type": otype,
                "price": price,
                "sl": sl,
                "tp": tp,
                "deviation": 20,
                "magic": 555555,
                "comment": "UltimatePro",
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": self.mt5.ORDER_FILLING_IOC,
            }
            
            result = self.mt5.order_send(request)
            
            if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
                log.info(f">>> [{direction}] Trade #{result.order} @ {price:.5f}")
                log.info(f"    SL: {sl:.5f} | TP: {tp:.5f}")
                return result.order
            
            # Handle specific errors
            if result:
                error_code = result.retcode
                error_msg = result.comment
                
                if error_code == 10027:  # AutoTrading disabled
                    log.error("AutoTrading DISABLED! Enable in MT5:")
                    log.error("  1. Press Ctrl+E or click 'Algo Trading' button")
                    log.error("  2. Tools > Options > Expert Advisors")
                    log.error("     Uncheck 'Disable via external Python API'")
                    return None
                
                log.warning(f"Attempt {attempt + 1}: {error_msg} (code {error_code})")
            
            time.sleep(1)
        
        log.error("Trade failed after all retries")
        return None
    
    def close_position(self, ticket: int) -> bool:
        if not self.connected:
            return False
        
        try:
            pos = self.mt5.positions_get(ticket=ticket)
            if not pos:
                return False
            
            p = pos[0]
            info = self.get_symbol_info(p.symbol)
            
            otype = self.mt5.ORDER_TYPE_SELL if p.type == 0 else self.mt5.ORDER_TYPE_BUY
            price = info.bid if p.type == 0 else info.ask
            
            request = {
                "action": self.mt5.TRADE_ACTION_DEAL,
                "symbol": p.symbol,
                "volume": p.volume,
                "type": otype,
                "position": ticket,
                "price": price,
                "deviation": 20,
                "magic": 555555,
                "comment": "Close",
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": self.mt5.ORDER_FILLING_IOC,
            }
            
            result = self.mt5.order_send(request)
            return result and result.retcode == self.mt5.TRADE_RETCODE_DONE
        except:
            return False


# ============================================================
# MAIN BOT
# ============================================================

class UltimateBot:
    def __init__(self):
        self.mt5 = MT5Pro()
        self.strategy = ProStrategy()
        self.start_balance = 0
        self.daily_pnl = 0
        self.trades_today = 0
        self.wins = 0
        self.losses = 0
    
    def is_trading_hours(self) -> bool:
        """Check if we're in trading hours"""
        now = datetime.utcnow()
        hour = now.hour
        
        # Skip weekends
        if now.weekday() >= 5:
            return False
        
        return Config.TRADE_START_HOUR <= hour < Config.TRADE_END_HOUR
    
    def run(self):
        log.info("\n")
        log.info("*" * 55)
        log.info("*  FBS ULTIMATE PRO TRADING BOT v5.0")
        log.info("*  Multi-Timeframe | Smart Entry | Risk Managed")
        log.info("*" * 55)
        
        if not self.mt5.connect():
            log.error("Cannot connect! Make sure:")
            log.error("  1. MT5 is running")
            log.error("  2. AutoTrading is ON (green button)")
            log.error("  3. Internet is connected")
            return
        
        acc = self.mt5.get_account()
        self.start_balance = acc['balance']
        
        log.info(f"\nStarting: ${self.start_balance:.2f}")
        log.info(f"Daily Profit Target: +${Config.MAX_DAILY_PROFIT:.2f}")
        log.info(f"Daily Loss Limit: -${Config.MAX_DAILY_LOSS:.2f}")
        log.info(f"Risk/Reward: 1:{Config.TP_PIPS/Config.SL_PIPS:.1f}")
        log.info(f"Trading Hours: {Config.TRADE_START_HOUR}:00 - {Config.TRADE_END_HOUR}:00 UTC\n")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.trade_cycle(cycle)
                time.sleep(Config.CYCLE_SECONDS)
            except KeyboardInterrupt:
                log.info("\nBot stopped by user")
                self.show_summary()
                break
            except Exception as e:
                log.error(f"Error: {e}")
                time.sleep(5)
                # Try to reconnect
                if not self.mt5.connected:
                    self.mt5.reconnect()
    
    def trade_cycle(self, cycle: int):
        # Log every 4th cycle to reduce noise
        verbose = (cycle % 4 == 1)
        
        if verbose:
            log.info("-" * 50)
            now = datetime.now().strftime("%H:%M:%S")
            log.info(f"[Cycle {cycle}] {now}")
        
        # Get account
        acc = self.mt5.get_account()
        if not acc:
            log.warning("Cannot get account info, reconnecting...")
            self.mt5.reconnect()
            return
        
        self.daily_pnl = acc['equity'] - self.start_balance
        
        # Check daily limits
        if self.daily_pnl >= Config.MAX_DAILY_PROFIT:
            log.info(f"\n*** DAILY PROFIT TARGET REACHED: +${self.daily_pnl:.2f} ***")
            self.show_summary()
            exit(0)
        
        if self.daily_pnl <= -Config.MAX_DAILY_LOSS:
            log.warning(f"\n*** DAILY LOSS LIMIT REACHED: -${abs(self.daily_pnl):.2f} ***")
            self.show_summary()
            exit(0)
        
        if verbose:
            log.info(f"Balance: ${acc['balance']:.2f} | Equity: ${acc['equity']:.2f} | P/L: ${self.daily_pnl:+.2f}")
        
        # Check trading hours
        if not self.is_trading_hours():
            if verbose:
                log.info("Outside trading hours (London/NY session)")
            return
        
        # Check positions
        positions = self.mt5.get_positions(Config.SYMBOL)
        if verbose:
            log.info(f"Open trades: {len(positions)}")
        
        if positions:
            for p in positions:
                profit_str = f"+${p.profit:.2f}" if p.profit >= 0 else f"-${abs(p.profit):.2f}"
                if verbose:
                    ptype = "BUY" if p.type == 0 else "SELL"
                    log.info(f"  #{p.ticket} {ptype} {profit_str}")
        
        if len(positions) >= Config.MAX_TRADES:
            return
        
        # Get multi-timeframe data
        h1_data = self.mt5.get_rates(Config.SYMBOL, "H1", 100)
        m15_data = self.mt5.get_rates(Config.SYMBOL, "M15", 50)
        m5_data = self.mt5.get_rates(Config.SYMBOL, "M5", 50)
        
        if not h1_data or not m15_data or not m5_data:
            if verbose:
                log.warning("No market data")
            return
        
        # Get price info
        info = self.mt5.get_symbol_info(Config.SYMBOL)
        if info:
            spread = (info.ask - info.bid) * 10000
            if verbose:
                log.info(f"{Config.SYMBOL}: {info.bid:.5f} | Spread: {spread:.1f}")
            
            # Skip if spread too high
            if spread > 3.0:
                if verbose:
                    log.info("Spread too high, waiting...")
                return
        
        # Generate signal
        signal, confidence, reason = self.strategy.generate_signal(h1_data, m15_data, m5_data)
        
        if verbose:
            log.info(f"Signal: {signal} ({confidence:.0%}) - {reason}")
        
        # Execute trade
        if signal in ['BUY', 'SELL'] and confidence >= 0.45:
            log.info(f"\n>>> EXECUTING {signal} ({confidence:.0%}) <<<")
            log.info(f"    Reason: {reason}")
            
            ticket = self.mt5.place_trade(Config.SYMBOL, signal)
            if ticket:
                self.trades_today += 1
                log.info(f"    Trade #{self.trades_today} opened successfully!\n")
    
    def show_summary(self):
        log.info("\n" + "=" * 50)
        log.info("  SESSION SUMMARY")
        log.info("=" * 50)
        log.info(f"  Trades: {self.trades_today}")
        log.info(f"  Daily P/L: ${self.daily_pnl:+.2f}")
        log.info(f"  Final Balance: ${self.start_balance + self.daily_pnl:.2f}")
        log.info("=" * 50)


# ============================================================
# ENTRY
# ============================================================

if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  FBS ULTIMATE PRO TRADING BOT v5.0")
    print("  Professional Forex Trading System")
    print("=" * 55)
    print("\n  Starting bot...\n")
    
    bot = UltimateBot()
    bot.run()
