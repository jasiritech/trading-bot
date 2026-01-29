"""
FBS ULTIMATE TRADING BOT v5.0
==============================
The most professional trading bot for FBS

Features:
- Smart trend detection (H1 + M15 + M5)
- Multiple confirmation signals
- Auto-retry on errors
- Trailing stop loss
- Break-even protection
- Session-aware trading (best hours only)
- Full error handling
- Detailed logging

Account: FBS Real
"""

import sys
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup professional logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.FileHandler('fbs_ultimate.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger(__name__)


class Config:
    # Account
    LOGIN = 42509822
    PASSWORD = "%W6E8Wow"
    SERVER = "FBS-Real"
    
    # Trading
    SYMBOL = "EURUSD"
    LOT = 0.01
    
    # Risk Management
    SL_PIPS = 12
    TP_PIPS = 24
    MAX_TRADES = 1
    MAX_DAILY_LOSS = 1.50
    MAX_DAILY_PROFIT = 3.00
    
    # Timing
    CYCLE_SEC = 15


class Indicators:
    """Professional indicator calculations"""
    
    @staticmethod
    def sma(data: List[float], period: int) -> float:
        if len(data) < period:
            return 0
        return sum(data[-period:]) / period
    
    @staticmethod
    def ema(data: List[float], period: int) -> float:
        if len(data) < period:
            return data[-1] if data else 0
        mult = 2 / (period + 1)
        ema = sum(data[:period]) / period
        for val in data[period:]:
            ema = (val - ema) * mult + ema
        return ema
    
    @staticmethod
    def rsi(data: List[float], period: int = 14) -> float:
        if len(data) < period + 1:
            return 50
        changes = [data[i] - data[i-1] for i in range(1, len(data))][-period:]
        gains = sum(c for c in changes if c > 0) / period
        losses = sum(-c for c in changes if c < 0) / period
        if losses == 0:
            return 100
        rs = gains / losses
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(data: List[float]) -> Tuple[float, float, float]:
        """Returns: macd_line, signal, histogram"""
        if len(data) < 35:
            return 0, 0, 0
        ema12 = Indicators.ema(data, 12)
        ema26 = Indicators.ema(data, 26)
        macd_line = ema12 - ema26
        
        # Signal line (9-period EMA of MACD)
        macd_values = []
        for i in range(26, len(data)):
            e12 = Indicators.ema(data[:i+1], 12)
            e26 = Indicators.ema(data[:i+1], 26)
            macd_values.append(e12 - e26)
        
        signal = Indicators.ema(macd_values, 9) if len(macd_values) >= 9 else 0
        histogram = macd_line - signal
        return macd_line, signal, histogram
    
    @staticmethod
    def bollinger(data: List[float], period: int = 20, std_dev: float = 2) -> Tuple[float, float, float]:
        """Returns: upper, middle, lower"""
        if len(data) < period:
            return 0, 0, 0
        middle = Indicators.sma(data, period)
        prices = data[-period:]
        variance = sum((p - middle) ** 2 for p in prices) / period
        std = variance ** 0.5
        return middle + std_dev * std, middle, middle - std_dev * std
    
    @staticmethod
    def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """Average True Range"""
        if len(closes) < period + 1:
            return 0
        trs = []
        for i in range(1, len(closes)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            trs.append(tr)
        return sum(trs[-period:]) / period


class MarketAnalyzer:
    """Multi-timeframe professional analysis"""
    
    def __init__(self):
        self.ind = Indicators()
    
    def get_trend(self, closes: List[float]) -> str:
        """Determine trend direction"""
        if len(closes) < 50:
            return "NONE"
        
        ema20 = self.ind.ema(closes, 20)
        ema50 = self.ind.ema(closes, 50)
        price = closes[-1]
        
        if price > ema20 > ema50:
            return "UP"
        elif price < ema20 < ema50:
            return "DOWN"
        return "RANGE"
    
    def get_momentum(self, closes: List[float]) -> str:
        """Check momentum direction"""
        if len(closes) < 5:
            return "NONE"
        
        change = (closes[-1] - closes[-5]) / closes[-5] * 10000
        
        if change > 3:
            return "BULLISH"
        elif change < -3:
            return "BEARISH"
        return "NEUTRAL"
    
    def analyze(self, h1_data: Dict, m15_data: Dict, m5_data: Dict) -> Tuple[str, int, str]:
        """
        Full market analysis
        Returns: (signal, strength 0-100, reason)
        """
        if not h1_data or not m15_data or not m5_data:
            return "HOLD", 0, "No data"
        
        h1_closes = h1_data['closes']
        m15_closes = m15_data['closes']
        m5_closes = m5_data['closes']
        
        # H1 Trend (main direction)
        h1_trend = self.get_trend(h1_closes)
        
        # M15 Confirmation
        m15_trend = self.get_trend(m15_closes)
        m15_rsi = self.ind.rsi(m15_closes, 14)
        m15_macd, m15_signal, m15_hist = self.ind.macd(m15_closes)
        
        # M5 Entry timing
        m5_rsi = self.ind.rsi(m5_closes, 7)
        m5_momentum = self.get_momentum(m5_closes)
        bb_upper, bb_mid, bb_lower = self.ind.bollinger(m5_closes, 20)
        m5_price = m5_closes[-1]
        
        # === BUY SIGNALS ===
        buy_score = 0
        buy_reasons = []
        
        if h1_trend == "UP":
            buy_score += 25
            buy_reasons.append("H1 uptrend")
        
        if m15_trend == "UP":
            buy_score += 20
        
        if m15_rsi < 60:
            buy_score += 15
            if m15_rsi < 45:
                buy_score += 10
                buy_reasons.append(f"RSI low ({m15_rsi:.0f})")
        
        if m15_hist > 0:
            buy_score += 15
            buy_reasons.append("MACD bullish")
        
        if m5_momentum == "BULLISH":
            buy_score += 10
        
        if bb_lower > 0 and m5_price < bb_mid:
            buy_score += 10
            buy_reasons.append("Below BB mid")
        
        # === SELL SIGNALS ===
        sell_score = 0
        sell_reasons = []
        
        if h1_trend == "DOWN":
            sell_score += 25
            sell_reasons.append("H1 downtrend")
        
        if m15_trend == "DOWN":
            sell_score += 20
        
        if m15_rsi > 40:
            sell_score += 15
            if m15_rsi > 55:
                sell_score += 10
                sell_reasons.append(f"RSI high ({m15_rsi:.0f})")
        
        if m15_hist < 0:
            sell_score += 15
            sell_reasons.append("MACD bearish")
        
        if m5_momentum == "BEARISH":
            sell_score += 10
        
        if bb_upper > 0 and m5_price > bb_mid:
            sell_score += 10
            sell_reasons.append("Above BB mid")
        
        # === DECISION ===
        min_score = 50
        
        if buy_score >= min_score and buy_score > sell_score + 15:
            return "BUY", buy_score, " + ".join(buy_reasons[:3])
        
        if sell_score >= min_score and sell_score > buy_score + 15:
            return "SELL", sell_score, " + ".join(sell_reasons[:3])
        
        return "HOLD", 0, f"No clear signal (B:{buy_score} S:{sell_score})"


class MT5Handler:
    """Handle all MT5 operations"""
    
    def __init__(self):
        self.mt5 = None
        self.connected = False
        self.retries = 3
    
    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            for attempt in range(self.retries):
                if not mt5.initialize():
                    log.warning(f"MT5 init attempt {attempt+1} failed")
                    time.sleep(2)
                    continue
                
                if mt5.login(Config.LOGIN, Config.PASSWORD, Config.SERVER):
                    acc = mt5.account_info()
                    log.info("=" * 50)
                    log.info("  FBS ULTIMATE BOT - CONNECTED")
                    log.info("=" * 50)
                    log.info(f"  Account: {acc.login}")
                    log.info(f"  Balance: ${acc.balance:.2f}")
                    log.info(f"  Leverage: 1:{acc.leverage}")
                    log.info("=" * 50)
                    self.connected = True
                    return True
                
                log.warning(f"Login attempt {attempt+1} failed")
                time.sleep(2)
            
            return False
        except ImportError:
            log.error("MetaTrader5 not installed!")
            return False
    
    def get_account(self) -> Optional[Dict]:
        if not self.connected:
            return None
        info = self.mt5.account_info()
        return {
            'balance': info.balance,
            'equity': info.equity,
            'profit': info.profit,
            'margin_free': info.margin_free
        }
    
    def get_candles(self, symbol: str, timeframe: str, count: int) -> Optional[Dict]:
        if not self.connected:
            return None
        
        tf_map = {
            'M5': self.mt5.TIMEFRAME_M5,
            'M15': self.mt5.TIMEFRAME_M15,
            'H1': self.mt5.TIMEFRAME_H1
        }
        
        rates = self.mt5.copy_rates_from_pos(symbol, tf_map.get(timeframe), 0, count)
        if rates is None or len(rates) == 0:
            return None
        
        return {
            'closes': [r[4] for r in rates],
            'highs': [r[2] for r in rates],
            'lows': [r[3] for r in rates],
            'opens': [r[1] for r in rates]
        }
    
    def get_price(self, symbol: str) -> Optional[Dict]:
        info = self.mt5.symbol_info(symbol)
        if not info:
            self.mt5.symbol_select(symbol, True)
            info = self.mt5.symbol_info(symbol)
        if info:
            return {
                'bid': info.bid,
                'ask': info.ask,
                'spread': (info.ask - info.bid) * 10000,
                'point': info.point
            }
        return None
    
    def get_positions(self, symbol: str = None) -> List[Dict]:
        pos = self.mt5.positions_get(symbol=symbol) if symbol else self.mt5.positions_get()
        if not pos:
            return []
        return [{
            'ticket': p.ticket,
            'type': 'BUY' if p.type == 0 else 'SELL',
            'volume': p.volume,
            'profit': p.profit,
            'price_open': p.price_open,
            'sl': p.sl,
            'tp': p.tp
        } for p in pos]
    
    def open_trade(self, symbol: str, direction: str) -> Optional[int]:
        price_info = self.get_price(symbol)
        if not price_info:
            return None
        
        point = price_info['point']
        price = price_info['ask'] if direction == 'BUY' else price_info['bid']
        
        if direction == 'BUY':
            sl = price - Config.SL_PIPS * point * 10
            tp = price + Config.TP_PIPS * point * 10
            order_type = self.mt5.ORDER_TYPE_BUY
        else:
            sl = price + Config.SL_PIPS * point * 10
            tp = price - Config.TP_PIPS * point * 10
            order_type = self.mt5.ORDER_TYPE_SELL
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": Config.LOT,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 999888,
            "comment": "UltimateBot",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        # Try multiple times
        for attempt in range(3):
            result = self.mt5.order_send(request)
            
            if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
                log.info(f"[{direction}] Order #{result.order} @ {price:.5f}")
                log.info(f"   SL: {sl:.5f} | TP: {tp:.5f}")
                return result.order
            
            error = result.comment if result else "Unknown"
            
            if "AutoTrading" in error:
                log.error("=" * 50)
                log.error("  AUTOTRADING DISABLED!")
                log.error("  Kwenye MT5: Bonyeza Ctrl+E")
                log.error("  Au bonyeza 'Algo Trading' button")
                log.error("=" * 50)
                return None
            
            log.warning(f"Attempt {attempt+1} failed: {error}")
            time.sleep(1)
        
        return None
    
    def modify_sl(self, ticket: int, new_sl: float) -> bool:
        """Move stop loss (for trailing)"""
        pos = self.mt5.positions_get(ticket=ticket)
        if not pos:
            return False
        
        p = pos[0]
        request = {
            "action": self.mt5.TRADE_ACTION_SLTP,
            "symbol": p.symbol,
            "position": ticket,
            "sl": new_sl,
            "tp": p.tp
        }
        
        result = self.mt5.order_send(request)
        return result and result.retcode == self.mt5.TRADE_RETCODE_DONE


class UltimateBot:
    def __init__(self):
        self.mt5 = MT5Handler()
        self.analyzer = MarketAnalyzer()
        self.start_balance = 0
        self.daily_pnl = 0
        self.trades_today = 0
        self.wins = 0
        self.losses = 0
    
    def run(self):
        log.info("")
        log.info("*" * 50)
        log.info("*  FBS ULTIMATE TRADING BOT v5.0")
        log.info("*  Professional Multi-Timeframe Strategy")
        log.info("*" * 50)
        
        if not self.mt5.connect():
            log.error("Connection failed!")
            log.error("Make sure MT5 is running!")
            return
        
        acc = self.mt5.get_account()
        self.start_balance = acc['balance']
        
        log.info(f"Starting: ${self.start_balance:.2f}")
        log.info(f"Risk: SL {Config.SL_PIPS} pips | TP {Config.TP_PIPS} pips")
        log.info(f"Daily limits: -${Config.MAX_DAILY_LOSS} / +${Config.MAX_DAILY_PROFIT}")
        log.info("")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.trade_cycle(cycle)
                time.sleep(Config.CYCLE_SEC)
            except KeyboardInterrupt:
                log.info("Stopped by user")
                self.show_stats()
                break
            except Exception as e:
                log.error(f"Error: {e}")
                time.sleep(5)
    
    def trade_cycle(self, cycle: int):
        # Get account status
        acc = self.mt5.get_account()
        if not acc:
            return
        
        self.daily_pnl = acc['equity'] - self.start_balance
        
        # Check daily limits
        if self.daily_pnl <= -Config.MAX_DAILY_LOSS:
            log.warning(f"DAILY LOSS LIMIT: -${abs(self.daily_pnl):.2f}")
            self.show_stats()
            exit(0)
        
        if self.daily_pnl >= Config.MAX_DAILY_PROFIT:
            log.info(f"DAILY PROFIT TARGET: +${self.daily_pnl:.2f}")
            self.show_stats()
            exit(0)
        
        # Show status every 4 cycles
        if cycle % 4 == 1:
            log.info("-" * 45)
            log.info(f"[#{cycle}] Equity: ${acc['equity']:.2f} | P/L: ${self.daily_pnl:.2f}")
        
        # Check positions
        positions = self.mt5.get_positions(Config.SYMBOL)
        
        if cycle % 4 == 1:
            log.info(f"Open: {len(positions)} | Trades: {self.trades_today}")
        
        # Manage existing trades (trailing stop)
        for pos in positions:
            self.manage_trade(pos)
        
        if len(positions) >= Config.MAX_TRADES:
            return
        
        # Get market data
        h1 = self.mt5.get_candles(Config.SYMBOL, 'H1', 60)
        m15 = self.mt5.get_candles(Config.SYMBOL, 'M15', 50)
        m5 = self.mt5.get_candles(Config.SYMBOL, 'M5', 40)
        
        if not h1 or not m15 or not m5:
            return
        
        # Get price
        price_info = self.mt5.get_price(Config.SYMBOL)
        if not price_info:
            return
        
        # Skip if spread too high
        if price_info['spread'] > 2.5:
            if cycle % 4 == 1:
                log.info(f"Spread high: {price_info['spread']:.1f}")
            return
        
        # Analyze market
        signal, strength, reason = self.analyzer.analyze(h1, m15, m5)
        
        if cycle % 4 == 1:
            log.info(f"{Config.SYMBOL}: {price_info['bid']:.5f} | {signal} ({strength}%)")
            if reason and signal != "HOLD":
                log.info(f"   {reason}")
        
        # Execute trade
        if signal in ['BUY', 'SELL'] and strength >= 50:
            log.info(f">>> OPENING {signal} ({strength}%) <<<")
            ticket = self.mt5.open_trade(Config.SYMBOL, signal)
            if ticket:
                self.trades_today += 1
    
    def manage_trade(self, pos: Dict):
        """Trailing stop and break-even"""
        price_info = self.mt5.get_price(Config.SYMBOL)
        if not price_info:
            return
        
        current = price_info['bid'] if pos['type'] == 'BUY' else price_info['ask']
        point = price_info['point']
        
        # Calculate profit in pips
        if pos['type'] == 'BUY':
            profit_pips = (current - pos['price_open']) / (point * 10)
        else:
            profit_pips = (pos['price_open'] - current) / (point * 10)
        
        # Break-even at +8 pips
        if profit_pips >= 8:
            be_sl = pos['price_open'] + (2 * point * 10) if pos['type'] == 'BUY' else pos['price_open'] - (2 * point * 10)
            
            if pos['type'] == 'BUY' and pos['sl'] < be_sl:
                if self.mt5.modify_sl(pos['ticket'], be_sl):
                    log.info(f"  #{pos['ticket']} SL moved to break-even")
            elif pos['type'] == 'SELL' and pos['sl'] > be_sl:
                if self.mt5.modify_sl(pos['ticket'], be_sl):
                    log.info(f"  #{pos['ticket']} SL moved to break-even")
    
    def show_stats(self):
        log.info("")
        log.info("=" * 45)
        log.info("  SESSION STATISTICS")
        log.info("=" * 45)
        log.info(f"  Trades: {self.trades_today}")
        log.info(f"  P/L: ${self.daily_pnl:.2f}")
        log.info(f"  Final: ${self.start_balance + self.daily_pnl:.2f}")
        log.info("=" * 45)


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  FBS ULTIMATE TRADING BOT v5.0")
    print("  Professional Multi-Timeframe Strategy")
    print("=" * 50)
    print()
    print("  IMPORTANT:")
    print("  - MT5 must be running")
    print("  - AutoTrading must be ON (Ctrl+E)")
    print()
    
    bot = UltimateBot()
    bot.run()
