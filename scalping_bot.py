"""
PROFESSIONAL SCALPING BOT v1.0
==============================
Makes 20-50 small trades per day
Target: $0.50-$2 profit per trade
Daily Goal: $10-$50

Strategy:
- Quick entries and exits (1-5 minutes)
- Tight stop loss (5 pips)
- Small take profit (8-10 pips)
- Uses momentum + RSI for fast signals
- Trades during high volatility times

Account: FBS Real $4.50
"""

import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scalping_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class Config:
    # FBS Account
    MT5_LOGIN = 42509822
    MT5_PASSWORD = "%W6E8Wow"
    MT5_SERVER = "FBS-Real"
    
    # Scalping Settings
    SYMBOL = "EURUSD"
    LOT_SIZE = 0.01
    
    # Tight Risk Management for Scalping
    STOP_LOSS_PIPS = 5      # Very tight SL
    TAKE_PROFIT_PIPS = 8    # Quick profit
    
    MAX_TRADES_PER_DAY = 30
    MAX_OPEN_TRADES = 1
    DAILY_PROFIT_TARGET = 2.0   # Stop when $2 profit
    DAILY_LOSS_LIMIT = 1.0      # Stop when $1 loss
    
    # Speed - check every 10 seconds for scalping
    CYCLE_SECONDS = 10


class ScalpingAnalyzer:
    """Fast momentum-based analysis for scalping"""
    
    def __init__(self):
        self.last_prices = []
        self.trade_count = 0
    
    def ema(self, data: List[float], period: int) -> float:
        if len(data) < period:
            return data[-1] if data else 0
        mult = 2 / (period + 1)
        ema = sum(data[:period]) / period
        for p in data[period:]:
            ema = (p - ema) * mult + ema
        return ema
    
    def rsi(self, closes: List[float], period: int = 7) -> float:
        """Fast RSI for scalping (period 7)"""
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
    
    def momentum(self, closes: List[float], period: int = 5) -> float:
        """Price momentum over last N candles"""
        if len(closes) < period:
            return 0
        return (closes[-1] - closes[-period]) / closes[-period] * 10000  # In pips
    
    def volatility(self, closes: List[float], period: int = 10) -> float:
        """Check if market is moving enough for scalping"""
        if len(closes) < period:
            return 0
        high = max(closes[-period:])
        low = min(closes[-period:])
        return (high - low) * 10000  # Range in pips
    
    def analyze(self, m1_rates: List[Dict]) -> Tuple[str, float, str]:
        """
        Fast scalping analysis on M1 timeframe
        Returns: (signal, confidence, reason)
        """
        if not m1_rates or len(m1_rates) < 20:
            return 'HOLD', 0, 'Insufficient data'
        
        closes = [r['close'] for r in m1_rates]
        current = closes[-1]
        
        # Fast indicators
        rsi = self.rsi(closes, 7)
        mom = self.momentum(closes, 5)
        vol = self.volatility(closes, 10)
        ema5 = self.ema(closes, 5)
        ema10 = self.ema(closes, 10)
        
        # Need enough volatility (at least 5 pips movement)
        if vol < 5:
            return 'HOLD', 0, f'Low volatility ({vol:.1f} pips)'
        
        # === SCALP BUY SIGNALS ===
        buy_score = 0
        sell_score = 0
        reasons = []
        
        # RSI Oversold + Momentum Up
        if rsi < 35:
            buy_score += 0.4
            reasons.append(f'RSI oversold ({rsi:.0f})')
        elif rsi < 45:
            buy_score += 0.2
        
        # Price above fast EMA (momentum)
        if current > ema5 > ema10:
            buy_score += 0.3
            reasons.append('EMA bullish')
        
        # Positive momentum (price moving up)
        if mom > 3:  # 3+ pips up
            buy_score += 0.3
            reasons.append(f'Momentum +{mom:.1f}')
        elif mom > 1:
            buy_score += 0.15
        
        # === SCALP SELL SIGNALS ===
        # RSI Overbought + Momentum Down
        if rsi > 65:
            sell_score += 0.4
            reasons.append(f'RSI overbought ({rsi:.0f})')
        elif rsi > 55:
            sell_score += 0.2
        
        # Price below fast EMA
        if current < ema5 < ema10:
            sell_score += 0.3
            reasons.append('EMA bearish')
        
        # Negative momentum
        if mom < -3:  # 3+ pips down
            sell_score += 0.3
            reasons.append(f'Momentum {mom:.1f}')
        elif mom < -1:
            sell_score += 0.15
        
        # Generate signal
        if buy_score >= 0.5 and buy_score > sell_score:
            return 'BUY', min(buy_score, 0.9), ' | '.join(reasons) if reasons else 'Buy setup'
        elif sell_score >= 0.5 and sell_score > buy_score:
            return 'SELL', min(sell_score, 0.9), ' | '.join(reasons) if reasons else 'Sell setup'
        
        return 'HOLD', 0, f'No scalp setup (RSI:{rsi:.0f}, Mom:{mom:.1f})'


class MT5Scalper:
    def __init__(self):
        self.mt5 = None
        self.connected = False
    
    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            
            if not mt5.initialize():
                logger.error("MT5 init failed")
                return False
            
            if not mt5.login(Config.MT5_LOGIN, Config.MT5_PASSWORD, Config.MT5_SERVER):
                logger.error("Login failed")
                return False
            
            acc = mt5.account_info()
            logger.info("=" * 55)
            logger.info("  SCALPING BOT CONNECTED - FBS REAL")
            logger.info("=" * 55)
            logger.info(f"  Account: {acc.login}")
            logger.info(f"  Balance: ${acc.balance:.2f}")
            logger.info(f"  Leverage: 1:{acc.leverage}")
            logger.info("=" * 55)
            
            self.connected = True
            return True
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def get_account(self) -> Dict:
        info = self.mt5.account_info()
        return {'balance': info.balance, 'equity': info.equity, 'profit': info.profit}
    
    def get_m1_rates(self, symbol: str, count: int = 30) -> List[Dict]:
        """Get M1 candles for fast analysis"""
        rates = self.mt5.copy_rates_from_pos(symbol, self.mt5.TIMEFRAME_M1, 0, count)
        if rates is None:
            return []
        return [{'close': r[4], 'high': r[2], 'low': r[3], 'open': r[1]} for r in rates]
    
    def get_symbol_info(self, symbol: str):
        info = self.mt5.symbol_info(symbol)
        if not info:
            self.mt5.symbol_select(symbol, True)
            info = self.mt5.symbol_info(symbol)
        return info
    
    def get_positions(self, symbol: str = None) -> List:
        pos = self.mt5.positions_get(symbol=symbol) if symbol else self.mt5.positions_get()
        return list(pos) if pos else []
    
    def scalp_trade(self, symbol: str, direction: str) -> Optional[int]:
        """Execute scalp trade with tight SL/TP"""
        info = self.get_symbol_info(symbol)
        if not info:
            return None
        
        point = info.point
        price = info.ask if direction == 'BUY' else info.bid
        
        # Tight scalping stops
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
            "deviation": 10,  # Tight slippage for scalping
            "magic": 777777,
            "comment": "Scalp",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            logger.info(f"[SCALP {direction}] #{result.order} @ {price:.5f}")
            logger.info(f"  SL: {sl:.5f} | TP: {tp:.5f}")
            return result.order
        else:
            error = result.comment if result else "Unknown"
            logger.error(f"Scalp failed: {error}")
            return None
    
    def close_position(self, ticket: int) -> bool:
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
            "deviation": 10,
            "magic": 777777,
            "comment": "ScalpClose",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            logger.info(f"[CLOSED] #{ticket} P/L: ${p.profit:.2f}")
            return True
        return False


class ScalpingBot:
    def __init__(self):
        self.client = MT5Scalper()
        self.analyzer = ScalpingAnalyzer()
        self.start_balance = 0
        self.trades_today = 0
        self.daily_pnl = 0
        self.wins = 0
        self.losses = 0
    
    def run(self):
        logger.info("")
        logger.info("*" * 55)
        logger.info("*  PROFESSIONAL SCALPING BOT v1.0")
        logger.info("*  Target: 20-50 trades/day, $0.50-$2 per trade")
        logger.info("*" * 55)
        
        if not self.client.connect():
            logger.error("Failed to connect! Check MT5 AutoTrading!")
            return
        
        acc = self.client.get_account()
        self.start_balance = acc['balance']
        
        logger.info(f"Starting: ${self.start_balance:.2f}")
        logger.info(f"Daily Target: +${Config.DAILY_PROFIT_TARGET:.2f}")
        logger.info(f"Daily Limit: -${Config.DAILY_LOSS_LIMIT:.2f}")
        logger.info(f"SL: {Config.STOP_LOSS_PIPS} pips | TP: {Config.TAKE_PROFIT_PIPS} pips")
        logger.info("")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.scalp_cycle(cycle)
                time.sleep(Config.CYCLE_SECONDS)
            except KeyboardInterrupt:
                logger.info("Stopped by user")
                self.show_summary()
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                time.sleep(5)
    
    def scalp_cycle(self, cycle: int):
        # Only log every 3rd cycle to reduce noise
        verbose = (cycle % 3 == 1)
        
        if verbose:
            logger.info("-" * 45)
            logger.info(f"[Scalp #{cycle}] {datetime.now().strftime('%H:%M:%S')}")
        
        # Get account
        acc = self.client.get_account()
        self.daily_pnl = acc['equity'] - self.start_balance
        
        # Check daily limits
        if self.daily_pnl >= Config.DAILY_PROFIT_TARGET:
            logger.info(f"DAILY TARGET REACHED! +${self.daily_pnl:.2f}")
            self.show_summary()
            exit(0)
        
        if self.daily_pnl <= -Config.DAILY_LOSS_LIMIT:
            logger.warning(f"DAILY LOSS LIMIT! -${abs(self.daily_pnl):.2f}")
            self.show_summary()
            exit(0)
        
        if self.trades_today >= Config.MAX_TRADES_PER_DAY:
            logger.info(f"Max trades reached: {self.trades_today}")
            return
        
        if verbose:
            logger.info(f"Equity: ${acc['equity']:.2f} | Day P/L: ${self.daily_pnl:.2f}")
        
        # Check open positions
        positions = self.client.get_positions(Config.SYMBOL)
        
        if verbose:
            logger.info(f"Open: {len(positions)} | Trades today: {self.trades_today}")
        
        if len(positions) >= Config.MAX_OPEN_TRADES:
            # Show position status
            for p in positions:
                if verbose:
                    status = "+" if p.profit >= 0 else ""
                    logger.info(f"  #{p.ticket} {status}${p.profit:.2f}")
            return
        
        # Get M1 data for scalping
        rates = self.client.get_m1_rates(Config.SYMBOL, 30)
        if not rates:
            return
        
        # Current price
        info = self.client.get_symbol_info(Config.SYMBOL)
        spread = (info.ask - info.bid) * 10000
        
        if verbose:
            logger.info(f"{Config.SYMBOL}: {info.bid:.5f} (spread: {spread:.1f})")
        
        # Skip if spread too high for scalping
        if spread > 2.0:
            if verbose:
                logger.info(f"Spread too high for scalping: {spread:.1f}")
            return
        
        # Analyze for scalp
        signal, confidence, reason = self.analyzer.analyze(rates)
        
        if verbose:
            logger.info(f"Signal: {signal} ({confidence:.0%}) - {reason}")
        
        # Execute scalp trade
        if signal in ['BUY', 'SELL'] and confidence >= 0.50:
            logger.info(f">>> SCALPING {signal} <<<")
            ticket = self.client.scalp_trade(Config.SYMBOL, signal)
            if ticket:
                self.trades_today += 1
                logger.info(f"Trade #{self.trades_today} opened!")
    
    def show_summary(self):
        logger.info("")
        logger.info("=" * 45)
        logger.info("  SCALPING SESSION SUMMARY")
        logger.info("=" * 45)
        logger.info(f"  Trades: {self.trades_today}")
        logger.info(f"  Daily P/L: ${self.daily_pnl:.2f}")
        logger.info(f"  Final Equity: ${self.start_balance + self.daily_pnl:.2f}")
        logger.info("=" * 45)


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  PROFESSIONAL SCALPING BOT")
    print("  Quick trades, quick profits!")
    print("  SL: 5 pips | TP: 8 pips")
    print("=" * 55 + "\n")
    
    bot = ScalpingBot()
    bot.run()
