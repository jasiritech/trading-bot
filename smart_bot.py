"""
SMART TREND TRADING BOT v4.0
============================
FOLLOWS TREND ONLY - Never trades against the market!

Strategy:
- Only trades WITH the trend (not against it)
- Uses H1 trend + M5 entry timing
- Only 1 trade at a time
- Waits for pullback to enter
"""

import sys
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple
import math

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('smart_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class Config:
    # FBS Account
    MT5_LOGIN = 42509822
    MT5_PASSWORD = "%W6E8Wow"
    MT5_SERVER = "FBS-Real"
    
    SYMBOL = "EURUSD"
    LOT_SIZE = 0.01
    
    # Risk - VERY TIGHT
    STOP_LOSS_PIPS = 10
    TAKE_PROFIT_PIPS = 20
    MAX_TRADES = 1  # Only 1 trade at a time!
    DAILY_LOSS_LIMIT = 1.0  # Stop if lose $1


class SmartAnalyzer:
    """TREND FOLLOWING ONLY"""
    
    def ema(self, data: List[float], period: int) -> List[float]:
        if len(data) < period:
            return []
        mult = 2 / (period + 1)
        ema = [sum(data[:period]) / period]
        for p in data[period:]:
            ema.append((p - ema[-1]) * mult + ema[-1])
        return ema
    
    def get_trend(self, closes: List[float]) -> Tuple[str, float]:
        """Get main trend direction using EMA 20 vs EMA 50"""
        if len(closes) < 50:
            return 'NONE', 0
        
        ema20 = self.ema(closes, 20)
        ema50 = self.ema(closes, 50)
        
        if not ema20 or not ema50:
            return 'NONE', 0
        
        current = closes[-1]
        e20 = ema20[-1]
        e50 = ema50[-1]
        
        # Strong uptrend: price > EMA20 > EMA50
        if current > e20 > e50:
            strength = (current - e50) / e50 * 1000  # pip difference
            return 'UP', min(strength, 100)
        
        # Strong downtrend: price < EMA20 < EMA50
        elif current < e20 < e50:
            strength = (e50 - current) / e50 * 1000
            return 'DOWN', min(strength, 100)
        
        return 'NONE', 0
    
    def is_pullback(self, closes: List[float], trend: str) -> bool:
        """Check if price pulled back (good entry)"""
        if len(closes) < 5:
            return False
        
        recent = closes[-5:]
        
        if trend == 'UP':
            # Pullback = price dropped slightly then recovering
            return recent[-1] > recent[-2] and min(recent) < recent[0]
        elif trend == 'DOWN':
            # Pullback = price rose slightly then falling
            return recent[-1] < recent[-2] and max(recent) > recent[0]
        
        return False
    
    def rsi(self, closes: List[float], period: int = 14) -> float:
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
    
    def analyze(self, h1_rates: List[Dict], m5_rates: List[Dict]) -> Tuple[str, float, str]:
        """
        Multi-timeframe analysis:
        - H1 for trend direction
        - M5 for entry timing
        """
        if not h1_rates or not m5_rates:
            return 'HOLD', 0, 'No data'
        
        h1_closes = [r['close'] for r in h1_rates]
        m5_closes = [r['close'] for r in m5_rates]
        
        # 1. Get H1 trend (main direction)
        trend, strength = self.get_trend(h1_closes)
        
        if trend == 'NONE':
            return 'HOLD', 0, 'No clear trend - waiting'
        
        # 2. Check M5 for entry timing
        rsi = self.rsi(m5_closes)
        pullback = self.is_pullback(m5_closes, trend)
        
        # 3. Generate signal
        if trend == 'UP':
            # Buy when trend is up and RSI not overbought
            if rsi < 60:
                # Good entry - RSI low in uptrend
                conf = 0.6 + (60 - rsi) / 100  # 60-70% confidence
                return 'BUY', min(conf, 0.8), f'Uptrend + RSI low ({rsi:.0f})'
            elif rsi < 70 and pullback:
                conf = 0.5
                return 'BUY', conf, f'Uptrend + pullback (RSI:{rsi:.0f})'
            else:
                return 'HOLD', 0, f'Uptrend but RSI high ({rsi:.0f})'
        
        elif trend == 'DOWN':
            # Sell when trend is down and RSI not oversold
            if rsi > 40:
                # Good entry - RSI high in downtrend
                conf = 0.6 + (rsi - 40) / 100  # 60-70% confidence
                return 'SELL', min(conf, 0.8), f'Downtrend + RSI high ({rsi:.0f})'
            elif rsi > 30 and pullback:
                conf = 0.5
                return 'SELL', conf, f'Downtrend + pullback (RSI:{rsi:.0f})'
            else:
                return 'HOLD', 0, f'Downtrend but RSI low ({rsi:.0f})'
        
        return 'HOLD', 0, 'No setup'


class MT5Client:
    def __init__(self):
        self.mt5 = None
        self.connected = False
    
    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            if not mt5.initialize():
                logger.error(f"MT5 init failed")
                return False
            
            if not mt5.login(Config.MT5_LOGIN, Config.MT5_PASSWORD, Config.MT5_SERVER):
                logger.error(f"Login failed")
                return False
            
            info = mt5.account_info()
            logger.info("=" * 50)
            logger.info("SMART TREND BOT - CONNECTED")
            logger.info("=" * 50)
            logger.info(f"Account: {info.login}")
            logger.info(f"Balance: ${info.balance:.2f}")
            logger.info(f"Equity: ${info.equity:.2f}")
            logger.info("=" * 50)
            
            self.connected = True
            return True
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def get_account(self):
        if not self.connected:
            return None
        info = self.mt5.account_info()
        return {'balance': info.balance, 'equity': info.equity, 'profit': info.profit}
    
    def get_rates(self, symbol: str, timeframe: str, count: int) -> List[Dict]:
        tf_map = {
            'M5': self.mt5.TIMEFRAME_M5,
            'M15': self.mt5.TIMEFRAME_M15,
            'H1': self.mt5.TIMEFRAME_H1,
        }
        rates = self.mt5.copy_rates_from_pos(symbol, tf_map.get(timeframe), 0, count)
        if rates is None:
            return []
        return [{'close': r[4], 'high': r[2], 'low': r[3]} for r in rates]
    
    def get_positions(self, symbol=None) -> List:
        pos = self.mt5.positions_get(symbol=symbol) if symbol else self.mt5.positions_get()
        return list(pos) if pos else []
    
    def get_symbol_info(self, symbol: str):
        info = self.mt5.symbol_info(symbol)
        if not info:
            self.mt5.symbol_select(symbol, True)
            info = self.mt5.symbol_info(symbol)
        return info
    
    def open_trade(self, symbol: str, direction: str) -> bool:
        info = self.get_symbol_info(symbol)
        if not info:
            return False
        
        point = info.point
        price = info.ask if direction == 'BUY' else info.bid
        
        if direction == 'BUY':
            sl = price - Config.STOP_LOSS_PIPS * point * 10
            tp = price + Config.TAKE_PROFIT_PIPS * point * 10
            otype = self.mt5.ORDER_TYPE_BUY
        else:
            sl = price + Config.STOP_LOSS_PIPS * point * 10
            tp = price - Config.TAKE_PROFIT_PIPS * point * 10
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
            "magic": 999999,
            "comment": "SmartBot",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            logger.info(f"[{direction}] Opened @ {price:.5f} | SL: {sl:.5f} | TP: {tp:.5f}")
            return True
        else:
            error = result.comment if result else "Unknown"
            logger.error(f"Order failed: {error}")
            return False
    
    def close_all(self, symbol: str):
        positions = self.get_positions(symbol)
        for p in positions:
            info = self.get_symbol_info(p.symbol)
            otype = self.mt5.ORDER_TYPE_SELL if p.type == 0 else self.mt5.ORDER_TYPE_BUY
            price = info.bid if p.type == 0 else info.ask
            
            request = {
                "action": self.mt5.TRADE_ACTION_DEAL,
                "symbol": p.symbol,
                "volume": p.volume,
                "type": otype,
                "position": p.ticket,
                "price": price,
                "deviation": 20,
                "magic": 999999,
                "comment": "Close",
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": self.mt5.ORDER_FILLING_IOC,
            }
            result = self.mt5.order_send(request)
            if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
                logger.info(f"Closed position #{p.ticket}")


class SmartBot:
    def __init__(self):
        self.client = MT5Client()
        self.analyzer = SmartAnalyzer()
        self.daily_pnl = 0
        self.start_balance = 0
    
    def run(self):
        logger.info("")
        logger.info("=" * 50)
        logger.info("  SMART TREND BOT v4.0")
        logger.info("  Follows trend only - never fights the market!")
        logger.info("=" * 50)
        
        if not self.client.connect():
            logger.error("Failed to connect!")
            return
        
        acc = self.client.get_account()
        self.start_balance = acc['balance']
        
        logger.info(f"Starting balance: ${self.start_balance:.2f}")
        logger.info(f"Max loss today: ${Config.DAILY_LOSS_LIMIT:.2f}")
        logger.info(f"Max trades: {Config.MAX_TRADES}")
        logger.info("")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.trade_cycle(cycle)
                time.sleep(30)
            except KeyboardInterrupt:
                logger.info("Stopped by user")
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                time.sleep(10)
    
    def trade_cycle(self, cycle: int):
        logger.info("-" * 40)
        logger.info(f"[Cycle {cycle}] {datetime.now().strftime('%H:%M:%S')}")
        
        # Get account status
        acc = self.client.get_account()
        self.daily_pnl = acc['equity'] - self.start_balance
        
        logger.info(f"Equity: ${acc['equity']:.2f} | P/L: ${self.daily_pnl:.2f}")
        
        # Check daily loss limit
        if self.daily_pnl < -Config.DAILY_LOSS_LIMIT:
            logger.warning(f"Daily loss limit reached! Stopping...")
            self.client.close_all(Config.SYMBOL)
            exit(0)
        
        # Check positions
        positions = self.client.get_positions(Config.SYMBOL)
        logger.info(f"Open positions: {len(positions)}")
        
        if len(positions) >= Config.MAX_TRADES:
            # Show position status
            for p in positions:
                logger.info(f"  #{p.ticket} {'BUY' if p.type==0 else 'SELL'} P/L: ${p.profit:.2f}")
            return
        
        # Get market data - H1 for trend, M5 for entry
        h1_rates = self.client.get_rates(Config.SYMBOL, 'H1', 100)
        m5_rates = self.client.get_rates(Config.SYMBOL, 'M5', 50)
        
        if not h1_rates or not m5_rates:
            logger.warning("No market data")
            return
        
        # Current price
        info = self.client.get_symbol_info(Config.SYMBOL)
        logger.info(f"{Config.SYMBOL}: {info.bid:.5f}")
        
        # Analyze
        signal, confidence, reason = self.analyzer.analyze(h1_rates, m5_rates)
        logger.info(f"Signal: {signal} ({confidence:.0%}) - {reason}")
        
        # Execute only strong signals
        if signal in ['BUY', 'SELL'] and confidence >= 0.40:
            logger.info(f">>> OPENING {signal} TRADE <<<")
            self.client.open_trade(Config.SYMBOL, signal)


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  SMART TREND BOT v4.0")
    print("  - Follows trend ONLY")
    print("  - Max 1 trade at a time")
    print("  - Waits for pullback entry")
    print("=" * 50 + "\n")
    
    bot = SmartBot()
    bot.run()
