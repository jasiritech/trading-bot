"""
LINUX VPS TRADING BOT - Uses Free Forex API
=============================================
Works on Linux without MetaTrader5!
Uses simulated trading for now (can connect to real broker API later)

For real trading, connect to:
- OANDA API (free demo)
- cTrader API
- Interactive Brokers API
"""

import sys
import time
import json
import logging
import urllib.request
from datetime import datetime
from typing import Optional, List, Dict, Tuple

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('vps_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class Config:
    SYMBOL = "EURUSD"
    BALANCE = 4.50  # Starting balance
    LOT_SIZE = 0.01
    STOP_LOSS_PIPS = 10
    TAKE_PROFIT_PIPS = 20
    MAX_TRADES = 1
    

class ForexDataAPI:
    """Get free forex data from public APIs"""
    
    def get_price(self, symbol: str) -> Optional[float]:
        """Get current price from free API"""
        try:
            # Using exchangerate API (free)
            base = symbol[:3]  # EUR
            quote = symbol[3:]  # USD
            
            url = f"https://api.exchangerate-api.com/v4/latest/{base}"
            with urllib.request.urlopen(url, timeout=10) as response:
                data = json.loads(response.read().decode())
                if quote in data['rates']:
                    return data['rates'][quote]
        except Exception as e:
            logger.error(f"API error: {e}")
        
        # Fallback: generate realistic price
        import random
        return 1.1850 + random.uniform(-0.01, 0.01)
    
    def get_historical(self, symbol: str, count: int = 50) -> List[float]:
        """Generate simulated historical data for analysis"""
        import random
        
        base_price = self.get_price(symbol) or 1.1850
        prices = []
        price = base_price - 0.01  # Start lower
        
        for i in range(count):
            # Random walk with slight upward bias
            change = random.uniform(-0.0003, 0.0004)
            price += change
            prices.append(price)
        
        return prices


class TrendAnalyzer:
    """Simple trend following analysis"""
    
    def ema(self, data: List[float], period: int) -> List[float]:
        if len(data) < period:
            return []
        mult = 2 / (period + 1)
        ema = [sum(data[:period]) / period]
        for p in data[period:]:
            ema.append((p - ema[-1]) * mult + ema[-1])
        return ema
    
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
    
    def analyze(self, prices: List[float]) -> Tuple[str, float, str]:
        if len(prices) < 30:
            return 'HOLD', 0, 'Insufficient data'
        
        ema20 = self.ema(prices, 20)
        ema10 = self.ema(prices, 10)
        rsi = self.rsi(prices)
        
        current = prices[-1]
        
        if not ema20 or not ema10:
            return 'HOLD', 0, 'No EMA data'
        
        e20 = ema20[-1]
        e10 = ema10[-1]
        
        # Trend detection
        if current > e10 > e20 and rsi < 70:
            confidence = min((current - e20) / e20 * 100 + (70 - rsi) / 100, 0.8)
            return 'BUY', confidence, f'Uptrend EMA10>EMA20, RSI:{rsi:.0f}'
        
        elif current < e10 < e20 and rsi > 30:
            confidence = min((e20 - current) / e20 * 100 + (rsi - 30) / 100, 0.8)
            return 'SELL', confidence, f'Downtrend EMA10<EMA20, RSI:{rsi:.0f}'
        
        return 'HOLD', 0, f'No clear trend, RSI:{rsi:.0f}'


class SimulatedBroker:
    """Simulated broker for testing - replace with real API"""
    
    def __init__(self, balance: float):
        self.balance = balance
        self.equity = balance
        self.positions = []
        self.trade_history = []
    
    def open_trade(self, symbol: str, direction: str, price: float, lot: float, sl: float, tp: float) -> int:
        ticket = int(time.time() * 1000) % 1000000
        
        position = {
            'ticket': ticket,
            'symbol': symbol,
            'direction': direction,
            'open_price': price,
            'lot': lot,
            'sl': sl,
            'tp': tp,
            'open_time': datetime.now().isoformat(),
            'profit': 0
        }
        
        self.positions.append(position)
        logger.info(f"[{direction}] Opened #{ticket} @ {price:.5f}")
        logger.info(f"  SL: {sl:.5f} | TP: {tp:.5f}")
        
        return ticket
    
    def update_positions(self, current_price: float):
        """Update P/L for all positions"""
        for pos in self.positions[:]:  # Copy list to allow removal
            if pos['direction'] == 'BUY':
                pips = (current_price - pos['open_price']) * 10000
            else:
                pips = (pos['open_price'] - current_price) * 10000
            
            # $0.10 per pip for 0.01 lot
            pos['profit'] = pips * 0.10
            
            # Check SL/TP
            if pos['direction'] == 'BUY':
                if current_price <= pos['sl']:
                    self.close_position(pos, current_price, 'SL Hit')
                elif current_price >= pos['tp']:
                    self.close_position(pos, current_price, 'TP Hit')
            else:
                if current_price >= pos['sl']:
                    self.close_position(pos, current_price, 'SL Hit')
                elif current_price <= pos['tp']:
                    self.close_position(pos, current_price, 'TP Hit')
        
        # Update equity
        total_profit = sum(p['profit'] for p in self.positions)
        self.equity = self.balance + total_profit
    
    def close_position(self, pos: dict, price: float, reason: str):
        if pos['direction'] == 'BUY':
            pips = (price - pos['open_price']) * 10000
        else:
            pips = (pos['open_price'] - price) * 10000
        
        profit = pips * 0.10
        self.balance += profit
        
        logger.info(f"[CLOSED] #{pos['ticket']} @ {price:.5f}")
        logger.info(f"  Reason: {reason} | P/L: ${profit:.2f}")
        
        self.positions.remove(pos)
        self.trade_history.append({**pos, 'close_price': price, 'profit': profit, 'reason': reason})
    
    def get_positions(self) -> List[dict]:
        return self.positions


class VPSBot:
    def __init__(self):
        self.api = ForexDataAPI()
        self.analyzer = TrendAnalyzer()
        self.broker = SimulatedBroker(Config.BALANCE)
    
    def run(self):
        logger.info("")
        logger.info("=" * 50)
        logger.info("  VPS TRADING BOT")
        logger.info("  Running on Linux - 24/7")
        logger.info("=" * 50)
        logger.info(f"Balance: ${self.broker.balance:.2f}")
        logger.info(f"Symbol: {Config.SYMBOL}")
        logger.info("")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.trade_cycle(cycle)
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                logger.info("Stopped by user")
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                time.sleep(30)
    
    def trade_cycle(self, cycle: int):
        logger.info("-" * 40)
        logger.info(f"[Cycle {cycle}] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get current price
        price = self.api.get_price(Config.SYMBOL)
        if not price:
            logger.warning("No price data")
            return
        
        logger.info(f"{Config.SYMBOL}: {price:.5f}")
        
        # Update positions
        self.broker.update_positions(price)
        
        # Show account status
        logger.info(f"Balance: ${self.broker.balance:.2f} | Equity: ${self.broker.equity:.2f}")
        
        positions = self.broker.get_positions()
        logger.info(f"Open positions: {len(positions)}")
        
        for pos in positions:
            logger.info(f"  #{pos['ticket']} {pos['direction']} P/L: ${pos['profit']:.2f}")
        
        # Skip if max trades reached
        if len(positions) >= Config.MAX_TRADES:
            return
        
        # Get historical data and analyze
        prices = self.api.get_historical(Config.SYMBOL, 50)
        signal, confidence, reason = self.analyzer.analyze(prices)
        
        logger.info(f"Signal: {signal} ({confidence:.0%}) - {reason}")
        
        # Execute trade
        if signal in ['BUY', 'SELL'] and confidence >= 0.40:
            point = 0.0001
            
            if signal == 'BUY':
                sl = price - Config.STOP_LOSS_PIPS * point * 10
                tp = price + Config.TAKE_PROFIT_PIPS * point * 10
            else:
                sl = price + Config.STOP_LOSS_PIPS * point * 10
                tp = price - Config.TAKE_PROFIT_PIPS * point * 10
            
            logger.info(f">>> OPENING {signal} TRADE <<<")
            self.broker.open_trade(Config.SYMBOL, signal, price, Config.LOT_SIZE, sl, tp)


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  VPS TRADING BOT")
    print("  Works on Linux without MT5!")
    print("=" * 50 + "\n")
    
    bot = VPSBot()
    bot.run()
