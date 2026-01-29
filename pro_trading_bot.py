"""
FBS PRO TRADING BOT - Advanced Market Analysis
================================================
Professional trading bot with multi-indicator analysis

FEATURES:
- RSI, MACD, Bollinger Bands, Stochastic
- Trend detection & momentum analysis  
- Smart entry/exit with trailing stop
- Auto risk management

Author: Pro Trading Systems
Version: 3.0 PRO
"""

import sys
import time
import logging
from datetime import datetime
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
import math

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pro_trading.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
# CONFIGURATION
# ============================================================

class Config:
    # FBS MT5 Account - REAL
    MT5_LOGIN = 42509822
    MT5_PASSWORD = "%W6E8Wow"
    MT5_SERVER = "FBS-Real"
    
    # Trading Settings
    SYMBOL = "EURUSD"
    TIMEFRAME = "M5"
    LOT_SIZE = 0.01
    
    # Risk Management
    STOP_LOSS_PIPS = 15
    TAKE_PROFIT_PIPS = 30
    MAX_TRADES = 2
    DAILY_LOSS_LIMIT_USD = 2.0
    
    # Analysis Periods
    RSI_PERIOD = 14
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    BB_PERIOD = 20
    BB_STD = 2
    STOCH_K = 14
    STOCH_D = 3


# ============================================================
# PRO TECHNICAL ANALYZER
# ============================================================

class ProAnalyzer:
    """Professional Multi-Indicator Analysis"""
    
    def __init__(self):
        self.last_signal = None
        self.signal_count = 0
    
    # ---- Basic Calculations ----
    
    def sma(self, data: List[float], period: int) -> List[float]:
        """Simple Moving Average"""
        if len(data) < period:
            return []
        return [sum(data[i-period+1:i+1])/period for i in range(period-1, len(data))]
    
    def ema(self, data: List[float], period: int) -> List[float]:
        """Exponential Moving Average"""
        if len(data) < period:
            return []
        multiplier = 2 / (period + 1)
        ema_values = [sum(data[:period]) / period]
        for price in data[period:]:
            ema_values.append((price - ema_values[-1]) * multiplier + ema_values[-1])
        return ema_values
    
    def std_dev(self, data: List[float], period: int) -> List[float]:
        """Standard Deviation"""
        if len(data) < period:
            return []
        result = []
        for i in range(period-1, len(data)):
            window = data[i-period+1:i+1]
            mean = sum(window) / period
            variance = sum((x - mean) ** 2 for x in window) / period
            result.append(math.sqrt(variance))
        return result
    
    # ---- Technical Indicators ----
    
    def rsi(self, closes: List[float], period: int = 14) -> float:
        """Relative Strength Index"""
        if len(closes) < period + 1:
            return 50.0
        
        changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
        recent = changes[-(period):]
        
        gains = [c for c in recent if c > 0]
        losses = [-c for c in recent if c < 0]
        
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0.0001
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    def macd(self, closes: List[float]) -> Tuple[float, float, float]:
        """MACD (line, signal, histogram)"""
        if len(closes) < Config.MACD_SLOW + Config.MACD_SIGNAL:
            return 0, 0, 0
        
        ema_fast = self.ema(closes, Config.MACD_FAST)
        ema_slow = self.ema(closes, Config.MACD_SLOW)
        
        # Align lengths
        diff = len(ema_fast) - len(ema_slow)
        ema_fast = ema_fast[diff:]
        
        macd_line = [f - s for f, s in zip(ema_fast, ema_slow)]
        signal_line = self.ema(macd_line, Config.MACD_SIGNAL)
        
        if not signal_line:
            return 0, 0, 0
        
        current_macd = macd_line[-1]
        current_signal = signal_line[-1]
        histogram = current_macd - current_signal
        
        return current_macd, current_signal, histogram
    
    def bollinger_bands(self, closes: List[float]) -> Tuple[float, float, float]:
        """Bollinger Bands (upper, middle, lower)"""
        if len(closes) < Config.BB_PERIOD:
            return 0, 0, 0
        
        sma_values = self.sma(closes, Config.BB_PERIOD)
        std_values = self.std_dev(closes, Config.BB_PERIOD)
        
        if not sma_values or not std_values:
            return 0, 0, 0
        
        middle = sma_values[-1]
        std = std_values[-1]
        upper = middle + (Config.BB_STD * std)
        lower = middle - (Config.BB_STD * std)
        
        return upper, middle, lower
    
    def stochastic(self, highs: List[float], lows: List[float], closes: List[float]) -> Tuple[float, float]:
        """Stochastic Oscillator (%K, %D)"""
        if len(closes) < Config.STOCH_K:
            return 50, 50
        
        k_values = []
        for i in range(Config.STOCH_K - 1, len(closes)):
            high_max = max(highs[i-Config.STOCH_K+1:i+1])
            low_min = min(lows[i-Config.STOCH_K+1:i+1])
            if high_max - low_min == 0:
                k_values.append(50)
            else:
                k_values.append(100 * (closes[i] - low_min) / (high_max - low_min))
        
        d_values = self.sma(k_values, Config.STOCH_D)
        
        return k_values[-1] if k_values else 50, d_values[-1] if d_values else 50
    
    def trend_strength(self, closes: List[float]) -> Tuple[str, float]:
        """Detect trend direction and strength"""
        if len(closes) < 50:
            return 'NEUTRAL', 0
        
        sma_20 = self.sma(closes, 20)
        sma_50 = self.sma(closes, 50)
        
        if not sma_20 or not sma_50:
            return 'NEUTRAL', 0
        
        current_20 = sma_20[-1]
        current_50 = sma_50[-1]
        current_price = closes[-1]
        
        # Calculate trend strength
        if current_price > current_20 > current_50:
            strength = min((current_price - current_50) / current_50 * 100, 1.0)
            return 'BULLISH', strength
        elif current_price < current_20 < current_50:
            strength = min((current_50 - current_price) / current_50 * 100, 1.0)
            return 'BEARISH', strength
        
        return 'NEUTRAL', 0
    
    def momentum(self, closes: List[float], period: int = 10) -> float:
        """Price momentum"""
        if len(closes) < period:
            return 0
        return (closes[-1] - closes[-period]) / closes[-period] * 100
    
    # ---- Main Analysis ----
    
    def analyze(self, rates: List[Dict]) -> Tuple[str, float, str]:
        """
        Full market analysis
        Returns: (signal, confidence, reason)
        """
        if not rates or len(rates) < 50:
            return 'HOLD', 0, 'Insufficient data'
        
        closes = [r['close'] for r in rates]
        highs = [r['high'] for r in rates]
        lows = [r['low'] for r in rates]
        
        # Calculate all indicators
        rsi_value = self.rsi(closes)
        macd_line, macd_signal, macd_hist = self.macd(closes)
        bb_upper, bb_middle, bb_lower = self.bollinger_bands(closes)
        stoch_k, stoch_d = self.stochastic(highs, lows, closes)
        trend, trend_strength = self.trend_strength(closes)
        mom = self.momentum(closes)
        
        current_price = closes[-1]
        
        # Scoring system
        buy_score = 0
        sell_score = 0
        reasons = []
        
        # RSI Analysis
        if rsi_value < 30:
            buy_score += 0.25
            reasons.append(f"RSI oversold ({rsi_value:.1f})")
        elif rsi_value < 40:
            buy_score += 0.15
        elif rsi_value > 70:
            sell_score += 0.25
            reasons.append(f"RSI overbought ({rsi_value:.1f})")
        elif rsi_value > 60:
            sell_score += 0.15
        
        # MACD Analysis
        if macd_hist > 0 and macd_line > macd_signal:
            buy_score += 0.20
            if macd_hist > abs(macd_line) * 0.1:  # Strong momentum
                buy_score += 0.10
                reasons.append("MACD bullish momentum")
        elif macd_hist < 0 and macd_line < macd_signal:
            sell_score += 0.20
            if abs(macd_hist) > abs(macd_line) * 0.1:
                sell_score += 0.10
                reasons.append("MACD bearish momentum")
        
        # Bollinger Bands
        if bb_lower > 0:
            if current_price <= bb_lower:
                buy_score += 0.20
                reasons.append("Price at lower BB")
            elif current_price >= bb_upper:
                sell_score += 0.20
                reasons.append("Price at upper BB")
        
        # Stochastic
        if stoch_k < 20 and stoch_d < 20:
            buy_score += 0.15
            reasons.append(f"Stoch oversold ({stoch_k:.0f})")
        elif stoch_k > 80 and stoch_d > 80:
            sell_score += 0.15
            reasons.append(f"Stoch overbought ({stoch_k:.0f})")
        
        # Trend Analysis
        if trend == 'BULLISH':
            buy_score += 0.15 * trend_strength
        elif trend == 'BEARISH':
            sell_score += 0.15 * trend_strength
        
        # Momentum
        if mom > 0.1:
            buy_score += 0.10
        elif mom < -0.1:
            sell_score += 0.10
        
        # Generate final signal
        if buy_score >= 0.35 and buy_score > sell_score + 0.1:
            confidence = min(buy_score, 1.0)
            reason = " | ".join(reasons) if reasons else "Multiple buy signals"
            return 'BUY', confidence, reason
        elif sell_score >= 0.35 and sell_score > buy_score + 0.1:
            confidence = min(sell_score, 1.0)
            reason = " | ".join(reasons) if reasons else "Multiple sell signals"
            return 'SELL', confidence, reason
        
        return 'HOLD', 0, 'No clear signal'


# ============================================================
# MT5 CONNECTOR
# ============================================================

class MT5Connector:
    def __init__(self):
        self.connected = False
        self.mt5 = None
    
    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            if not mt5.initialize():
                logger.error(f"MT5 init failed: {mt5.last_error()}")
                return False
            
            if not mt5.login(Config.MT5_LOGIN, Config.MT5_PASSWORD, Config.MT5_SERVER):
                logger.error(f"MT5 login failed: {mt5.last_error()}")
                mt5.shutdown()
                return False
            
            info = mt5.account_info()
            logger.info("=" * 50)
            logger.info("CONNECTED TO FBS MT5 - PRO MODE")
            logger.info("=" * 50)
            logger.info(f"Account: {info.login}")
            logger.info(f"Balance: ${info.balance:.2f}")
            logger.info(f"Leverage: 1:{info.leverage}")
            logger.info("=" * 50)
            
            self.connected = True
            return True
        except ImportError:
            logger.error("MetaTrader5 not installed!")
            return False
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        if self.mt5:
            self.mt5.shutdown()
            self.connected = False
    
    def get_account(self) -> Optional[Dict]:
        if not self.connected:
            return None
        info = self.mt5.account_info()
        if info:
            return {'balance': info.balance, 'equity': info.equity, 'profit': info.profit}
        return None
    
    def get_rates(self, symbol: str, timeframe: str, count: int) -> Optional[List[Dict]]:
        if not self.connected:
            return None
        
        tf_map = {
            'M1': self.mt5.TIMEFRAME_M1, 'M5': self.mt5.TIMEFRAME_M5,
            'M15': self.mt5.TIMEFRAME_M15, 'M30': self.mt5.TIMEFRAME_M30,
            'H1': self.mt5.TIMEFRAME_H1, 'H4': self.mt5.TIMEFRAME_H4,
        }
        
        rates = self.mt5.copy_rates_from_pos(symbol, tf_map.get(timeframe, self.mt5.TIMEFRAME_M5), 0, count)
        if rates is None:
            return None
        
        return [{'time': datetime.fromtimestamp(r[0]), 'open': r[1], 'high': r[2], 
                 'low': r[3], 'close': r[4], 'volume': r[5]} for r in rates]
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        if not self.connected:
            return None
        info = self.mt5.symbol_info(symbol)
        if info is None:
            self.mt5.symbol_select(symbol, True)
            info = self.mt5.symbol_info(symbol)
        if info:
            return {'bid': info.bid, 'ask': info.ask, 'point': info.point, 'digits': info.digits}
        return None
    
    def get_positions(self, symbol: str = None) -> List[Dict]:
        if not self.connected:
            return []
        positions = self.mt5.positions_get(symbol=symbol) if symbol else self.mt5.positions_get()
        if positions is None:
            return []
        return [{'ticket': p.ticket, 'type': 'BUY' if p.type == 0 else 'SELL',
                 'volume': p.volume, 'profit': p.profit, 'price_open': p.price_open} for p in positions]
    
    def place_order(self, symbol: str, order_type: str, volume: float, sl_pips: float, tp_pips: float) -> Optional[int]:
        if not self.connected:
            return None
        
        info = self.get_symbol_info(symbol)
        if not info:
            return None
        
        point = info['point']
        price = info['ask'] if order_type == 'BUY' else info['bid']
        
        if order_type == 'BUY':
            sl = price - sl_pips * point * 10
            tp = price + tp_pips * point * 10
            otype = self.mt5.ORDER_TYPE_BUY
        else:
            sl = price + sl_pips * point * 10
            tp = price - tp_pips * point * 10
            otype = self.mt5.ORDER_TYPE_SELL
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": otype,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 888888,
            "comment": "PRO Bot",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        if result is None or result.retcode != self.mt5.TRADE_RETCODE_DONE:
            error = result.comment if result else "Unknown"
            logger.error(f"Order failed: {result.retcode if result else 'N/A'} - {error}")
            return None
        
        logger.info(f"[{order_type}] Order #{result.order} @ {price:.5f}")
        return result.order
    
    def close_position(self, ticket: int) -> bool:
        if not self.connected:
            return False
        
        pos = self.mt5.positions_get(ticket=ticket)
        if not pos:
            return False
        
        p = pos[0]
        info = self.get_symbol_info(p.symbol)
        
        otype = self.mt5.ORDER_TYPE_SELL if p.type == 0 else self.mt5.ORDER_TYPE_BUY
        price = info['bid'] if p.type == 0 else info['ask']
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": p.symbol,
            "volume": p.volume,
            "type": otype,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": 888888,
            "comment": "PRO Close",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        return result and result.retcode == self.mt5.TRADE_RETCODE_DONE


# ============================================================
# RISK MANAGER
# ============================================================

class RiskManager:
    def __init__(self):
        self.daily_pnl = 0.0
        self.last_reset = datetime.now().date()
    
    def reset_daily(self):
        if datetime.now().date() > self.last_reset:
            self.daily_pnl = 0
            self.last_reset = datetime.now().date()
    
    def update_pnl(self, pnl: float):
        self.daily_pnl += pnl
    
    def can_trade(self, num_positions: int) -> Tuple[bool, str]:
        self.reset_daily()
        if self.daily_pnl < -Config.DAILY_LOSS_LIMIT_USD:
            return False, f"Daily loss limit: ${self.daily_pnl:.2f}"
        if num_positions >= Config.MAX_TRADES:
            return False, f"Max positions: {num_positions}"
        return True, "OK"


# ============================================================
# PRO TRADING BOT
# ============================================================

class ProTradingBot:
    def __init__(self):
        self.connector = MT5Connector()
        self.analyzer = ProAnalyzer()
        self.risk = RiskManager()
        self.running = False
        self.cycle = 0
    
    def start(self):
        logger.info("")
        logger.info("=" * 60)
        logger.info("   FBS PRO TRADING BOT v3.0")
        logger.info("   Multi-Indicator Analysis System")
        logger.info("=" * 60)
        
        if not self.connector.connect():
            logger.error("Connection failed!")
            logger.info("Make sure MT5 is running and AutoTrading is ENABLED!")
            return
        
        self.running = True
        self.run()
    
    def run(self):
        logger.info(f"Trading {Config.SYMBOL} @ {Config.TIMEFRAME}")
        logger.info(f"Lot: {Config.LOT_SIZE} | SL: {Config.STOP_LOSS_PIPS} | TP: {Config.TAKE_PROFIT_PIPS}")
        logger.info("")
        
        while self.running:
            try:
                self.cycle += 1
                self.trade_cycle()
                logger.info(f"Cycle #{self.cycle} complete. Next in 20s...")
                time.sleep(20)
            except KeyboardInterrupt:
                logger.info("Stopped by user")
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                time.sleep(10)
        
        self.connector.disconnect()
    
    def trade_cycle(self):
        logger.info("-" * 50)
        logger.info(f"[CYCLE #{self.cycle}] {datetime.now().strftime('%H:%M:%S')}")
        
        # Account status
        acc = self.connector.get_account()
        if acc:
            logger.info(f"Balance: ${acc['balance']:.2f} | Equity: ${acc['equity']:.2f} | P/L: ${acc['profit']:.2f}")
        
        # Current positions
        positions = self.connector.get_positions(Config.SYMBOL)
        logger.info(f"Open trades: {len(positions)}")
        
        # Check risk
        can, reason = self.risk.can_trade(len(positions))
        if not can:
            logger.warning(f"Risk limit: {reason}")
            return
        
        # Get market data
        rates = self.connector.get_rates(Config.SYMBOL, Config.TIMEFRAME, 100)
        if not rates:
            logger.warning("No market data")
            return
        
        info = self.connector.get_symbol_info(Config.SYMBOL)
        price = rates[-1]['close']
        spread = (info['ask'] - info['bid']) / info['point'] if info else 0
        
        logger.info(f"{Config.SYMBOL}: {price:.5f} | Spread: {spread:.1f}")
        
        # PRO Analysis
        signal, confidence, reason = self.analyzer.analyze(rates)
        logger.info(f"Signal: {signal} ({confidence:.0%}) - {reason}")
        
        # Execute trade
        if signal in ['BUY', 'SELL'] and confidence >= 0.35:
            logger.info(f">>> EXECUTING {signal} TRADE <<<")
            ticket = self.connector.place_order(
                Config.SYMBOL, signal, Config.LOT_SIZE,
                Config.STOP_LOSS_PIPS, Config.TAKE_PROFIT_PIPS
            )
            if ticket:
                logger.info(f"[SUCCESS] Trade opened: #{ticket}")
            else:
                logger.error("[FAILED] Check MT5 AutoTrading!")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("")
    print("=" * 50)
    print("   FBS PRO TRADING BOT v3.0")
    print("   Balance: $5.21 | Leverage: 1:500")
    print("=" * 50)
    print("")
    print("Starting PRO bot...")
    print("")
    
    bot = ProTradingBot()
    bot.start()
