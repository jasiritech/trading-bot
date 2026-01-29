"""
Advanced Trading Bot with Market Analysis
==========================================
Features:
- Technical Analysis (RSI, MACD, Moving Averages, Bollinger Bands)
- Auto Trading based on signals
- Risk Management (Stop Loss, Take Profit)
- Position Management
- Real-time monitoring

Author: Elite Trading Systems
"""

import time
import json
import logging
from datetime import datetime
from dataclasses import dataclass
from typing import Optional, List, Dict
from enum import Enum
import random  # For demo - replace with real API

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class OrderType(Enum):
    BUY = "BUY"
    SELL = "SELL"


class SignalStrength(Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    NEUTRAL = "NEUTRAL"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


@dataclass
class Trade:
    """Represents an open trade"""
    id: str
    symbol: str
    order_type: OrderType
    entry_price: float
    quantity: float
    stop_loss: float
    take_profit: float
    timestamp: datetime
    status: str = "OPEN"
    exit_price: Optional[float] = None
    profit_loss: Optional[float] = None


@dataclass
class MarketData:
    """Market data structure"""
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    timestamp: datetime


class TechnicalAnalyzer:
    """Technical Analysis Engine"""
    
    def __init__(self):
        self.price_history: List[float] = []
        self.volume_history: List[float] = []
    
    def update(self, price: float, volume: float):
        """Update price and volume history"""
        self.price_history.append(price)
        self.volume_history.append(volume)
        
        # Keep last 200 candles
        if len(self.price_history) > 200:
            self.price_history = self.price_history[-200:]
            self.volume_history = self.volume_history[-200:]
    
    def calculate_sma(self, period: int) -> Optional[float]:
        """Calculate Simple Moving Average"""
        if len(self.price_history) < period:
            return None
        return sum(self.price_history[-period:]) / period
    
    def calculate_ema(self, period: int) -> Optional[float]:
        """Calculate Exponential Moving Average"""
        if len(self.price_history) < period:
            return None
        
        multiplier = 2 / (period + 1)
        ema = self.price_history[0]
        
        for price in self.price_history[1:]:
            ema = (price - ema) * multiplier + ema
        
        return ema
    
    def calculate_rsi(self, period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index"""
        if len(self.price_history) < period + 1:
            return None
        
        gains = []
        losses = []
        
        for i in range(1, len(self.price_history)):
            change = self.price_history[i] - self.price_history[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def calculate_macd(self) -> Optional[Dict]:
        """Calculate MACD (12, 26, 9)"""
        ema12 = self.calculate_ema(12)
        ema26 = self.calculate_ema(26)
        
        if ema12 is None or ema26 is None:
            return None
        
        macd_line = ema12 - ema26
        
        # Signal line (9-period EMA of MACD)
        # Simplified calculation
        signal_line = macd_line * 0.9  # Approximation
        
        histogram = macd_line - signal_line
        
        return {
            "macd": macd_line,
            "signal": signal_line,
            "histogram": histogram
        }
    
    def calculate_bollinger_bands(self, period: int = 20, std_dev: float = 2.0) -> Optional[Dict]:
        """Calculate Bollinger Bands"""
        if len(self.price_history) < period:
            return None
        
        sma = self.calculate_sma(period)
        
        # Calculate standard deviation
        variance = sum((x - sma) ** 2 for x in self.price_history[-period:]) / period
        std = variance ** 0.5
        
        return {
            "upper": sma + (std_dev * std),
            "middle": sma,
            "lower": sma - (std_dev * std)
        }
    
    def calculate_atr(self, period: int = 14) -> Optional[float]:
        """Calculate Average True Range"""
        if len(self.price_history) < period + 1:
            return None
        
        true_ranges = []
        for i in range(1, len(self.price_history)):
            high = self.price_history[i] * 1.002  # Approximation
            low = self.price_history[i] * 0.998
            prev_close = self.price_history[i-1]
            
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            true_ranges.append(tr)
        
        return sum(true_ranges[-period:]) / period
    
    def get_signal(self) -> SignalStrength:
        """Generate trading signal based on all indicators"""
        signals = []
        
        # RSI Signal
        rsi = self.calculate_rsi()
        if rsi:
            if rsi < 30:
                signals.append(2)  # Oversold - Buy
            elif rsi > 70:
                signals.append(-2)  # Overbought - Sell
            else:
                signals.append(0)
        
        # MACD Signal
        macd = self.calculate_macd()
        if macd:
            if macd["histogram"] > 0:
                signals.append(1)  # Bullish
            else:
                signals.append(-1)  # Bearish
        
        # Moving Average Signal
        sma20 = self.calculate_sma(20)
        sma50 = self.calculate_sma(50)
        if sma20 and sma50:
            if sma20 > sma50:
                signals.append(1)  # Golden cross
            else:
                signals.append(-1)  # Death cross
        
        # Bollinger Bands Signal
        bb = self.calculate_bollinger_bands()
        if bb and self.price_history:
            current_price = self.price_history[-1]
            if current_price < bb["lower"]:
                signals.append(2)  # Price below lower band - Buy
            elif current_price > bb["upper"]:
                signals.append(-2)  # Price above upper band - Sell
            else:
                signals.append(0)
        
        if not signals:
            return SignalStrength.NEUTRAL
        
        avg_signal = sum(signals) / len(signals)
        
        if avg_signal >= 1.5:
            return SignalStrength.STRONG_BUY
        elif avg_signal >= 0.5:
            return SignalStrength.BUY
        elif avg_signal <= -1.5:
            return SignalStrength.STRONG_SELL
        elif avg_signal <= -0.5:
            return SignalStrength.SELL
        else:
            return SignalStrength.NEUTRAL


class RiskManager:
    """Risk Management System"""
    
    def __init__(self, 
                 max_risk_per_trade: float = 0.02,
                 max_daily_loss: float = 0.05,
                 max_open_trades: int = 5):
        self.max_risk_per_trade = max_risk_per_trade  # 2% per trade
        self.max_daily_loss = max_daily_loss  # 5% daily max loss
        self.max_open_trades = max_open_trades
        self.daily_pnl = 0.0
        self.trade_count = 0
    
    def calculate_position_size(self, 
                                account_balance: float, 
                                entry_price: float, 
                                stop_loss: float) -> float:
        """Calculate position size based on risk"""
        risk_amount = account_balance * self.max_risk_per_trade
        risk_per_unit = abs(entry_price - stop_loss)
        
        if risk_per_unit == 0:
            return 0
        
        position_size = risk_amount / risk_per_unit
        return round(position_size, 4)
    
    def calculate_stop_loss(self, entry_price: float, order_type: OrderType, atr: float) -> float:
        """Calculate stop loss based on ATR"""
        atr_multiplier = 2.0
        
        if order_type == OrderType.BUY:
            return entry_price - (atr * atr_multiplier)
        else:
            return entry_price + (atr * atr_multiplier)
    
    def calculate_take_profit(self, entry_price: float, stop_loss: float, order_type: OrderType, rr_ratio: float = 2.0) -> float:
        """Calculate take profit based on risk-reward ratio"""
        risk = abs(entry_price - stop_loss)
        
        if order_type == OrderType.BUY:
            return entry_price + (risk * rr_ratio)
        else:
            return entry_price - (risk * rr_ratio)
    
    def can_trade(self, account_balance: float, open_trades: int) -> bool:
        """Check if new trade is allowed"""
        if open_trades >= self.max_open_trades:
            logger.warning("Maximum open trades reached")
            return False
        
        if abs(self.daily_pnl) >= account_balance * self.max_daily_loss:
            logger.warning("Daily loss limit reached")
            return False
        
        return True
    
    def update_daily_pnl(self, pnl: float):
        """Update daily P&L"""
        self.daily_pnl += pnl
    
    def reset_daily(self):
        """Reset daily statistics"""
        self.daily_pnl = 0.0
        self.trade_count = 0


class TradingBot:
    """Main Trading Bot Class"""
    
    def __init__(self, 
                 symbol: str = "BTC/USDT",
                 account_balance: float = 10000.0,
                 demo_mode: bool = True):
        self.symbol = symbol
        self.account_balance = account_balance
        self.initial_balance = account_balance
        self.demo_mode = demo_mode
        
        self.analyzer = TechnicalAnalyzer()
        self.risk_manager = RiskManager()
        
        self.open_trades: List[Trade] = []
        self.closed_trades: List[Trade] = []
        self.trade_counter = 0
        
        self.is_running = False
        
        logger.info(f"Trading Bot initialized for {symbol}")
        logger.info(f"Account Balance: ${account_balance:,.2f}")
        logger.info(f"Demo Mode: {demo_mode}")
    
    def get_market_data(self) -> MarketData:
        """Get current market data (demo mode uses random data)"""
        if self.demo_mode:
            # Simulate market data
            base_price = 45000 if "BTC" in self.symbol else 100
            
            if self.analyzer.price_history:
                last_price = self.analyzer.price_history[-1]
                change = random.uniform(-0.005, 0.005)
                price = last_price * (1 + change)
            else:
                price = base_price
            
            return MarketData(
                symbol=self.symbol,
                open=price * 0.999,
                high=price * 1.002,
                low=price * 0.998,
                close=price,
                volume=random.uniform(1000, 5000),
                timestamp=datetime.now()
            )
        else:
            # TODO: Implement real API connection
            # Example: Binance, Kraken, etc.
            raise NotImplementedError("Real API not implemented")
    
    def execute_trade(self, order_type: OrderType, price: float, quantity: float, stop_loss: float, take_profit: float) -> Optional[Trade]:
        """Execute a trade"""
        if self.demo_mode:
            self.trade_counter += 1
            trade = Trade(
                id=f"TRADE_{self.trade_counter:05d}",
                symbol=self.symbol,
                order_type=order_type,
                entry_price=price,
                quantity=quantity,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now()
            )
            
            self.open_trades.append(trade)
            
            logger.info(f"{'🟢' if order_type == OrderType.BUY else '🔴'} OPENED {order_type.value} @ ${price:,.2f}")
            logger.info(f"   Quantity: {quantity:.4f} | SL: ${stop_loss:,.2f} | TP: ${take_profit:,.2f}")
            
            return trade
        else:
            # TODO: Implement real order execution
            raise NotImplementedError("Real trading not implemented")
    
    def close_trade(self, trade: Trade, exit_price: float, reason: str = "Manual"):
        """Close a trade"""
        trade.status = "CLOSED"
        trade.exit_price = exit_price
        
        if trade.order_type == OrderType.BUY:
            trade.profit_loss = (exit_price - trade.entry_price) * trade.quantity
        else:
            trade.profit_loss = (trade.entry_price - exit_price) * trade.quantity
        
        self.account_balance += trade.profit_loss
        self.risk_manager.update_daily_pnl(trade.profit_loss)
        
        self.open_trades.remove(trade)
        self.closed_trades.append(trade)
        
        pnl_emoji = "✅" if trade.profit_loss >= 0 else "❌"
        logger.info(f"{pnl_emoji} CLOSED {trade.order_type.value} @ ${exit_price:,.2f} | P/L: ${trade.profit_loss:,.2f} | Reason: {reason}")
    
    def check_open_trades(self, current_price: float):
        """Check and manage open trades"""
        for trade in self.open_trades[:]:  # Copy list to avoid modification during iteration
            # Check Stop Loss
            if trade.order_type == OrderType.BUY:
                if current_price <= trade.stop_loss:
                    self.close_trade(trade, trade.stop_loss, "Stop Loss Hit")
                elif current_price >= trade.take_profit:
                    self.close_trade(trade, trade.take_profit, "Take Profit Hit")
            else:  # SELL
                if current_price >= trade.stop_loss:
                    self.close_trade(trade, trade.stop_loss, "Stop Loss Hit")
                elif current_price <= trade.take_profit:
                    self.close_trade(trade, trade.take_profit, "Take Profit Hit")
    
    def analyze_and_trade(self):
        """Main trading logic"""
        # Get market data
        data = self.get_market_data()
        current_price = data.close
        
        # Update analyzer
        self.analyzer.update(current_price, data.volume)
        
        # Check open trades first
        self.check_open_trades(current_price)
        
        # Check if we can open new trades
        if not self.risk_manager.can_trade(self.account_balance, len(self.open_trades)):
            return
        
        # Get trading signal
        signal = self.analyzer.get_signal()
        
        # Calculate ATR for stop loss
        atr = self.analyzer.calculate_atr()
        if atr is None:
            atr = current_price * 0.01  # Default 1% ATR
        
        # Execute trades based on signals
        if signal in [SignalStrength.STRONG_BUY, SignalStrength.BUY]:
            stop_loss = self.risk_manager.calculate_stop_loss(current_price, OrderType.BUY, atr)
            take_profit = self.risk_manager.calculate_take_profit(current_price, stop_loss, OrderType.BUY)
            quantity = self.risk_manager.calculate_position_size(self.account_balance, current_price, stop_loss)
            
            if quantity > 0:
                self.execute_trade(OrderType.BUY, current_price, quantity, stop_loss, take_profit)
        
        elif signal in [SignalStrength.STRONG_SELL, SignalStrength.SELL]:
            stop_loss = self.risk_manager.calculate_stop_loss(current_price, OrderType.SELL, atr)
            take_profit = self.risk_manager.calculate_take_profit(current_price, stop_loss, OrderType.SELL)
            quantity = self.risk_manager.calculate_position_size(self.account_balance, current_price, stop_loss)
            
            if quantity > 0:
                self.execute_trade(OrderType.SELL, current_price, quantity, stop_loss, take_profit)
    
    def print_status(self):
        """Print current bot status"""
        print("\n" + "="*60)
        print(f"🤖 TRADING BOT STATUS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        print(f"Symbol: {self.symbol}")
        print(f"Account Balance: ${self.account_balance:,.2f}")
        print(f"Initial Balance: ${self.initial_balance:,.2f}")
        
        total_pnl = self.account_balance - self.initial_balance
        pnl_pct = (total_pnl / self.initial_balance) * 100
        print(f"Total P/L: ${total_pnl:,.2f} ({pnl_pct:+.2f}%)")
        
        print(f"\nOpen Trades: {len(self.open_trades)}")
        for trade in self.open_trades:
            print(f"  - {trade.id}: {trade.order_type.value} @ ${trade.entry_price:,.2f}")
        
        print(f"\nClosed Trades: {len(self.closed_trades)}")
        
        if self.closed_trades:
            winning = sum(1 for t in self.closed_trades if t.profit_loss >= 0)
            win_rate = (winning / len(self.closed_trades)) * 100
            print(f"Win Rate: {win_rate:.1f}%")
        
        print("="*60 + "\n")
    
    def run(self, interval: int = 5, max_iterations: int = None):
        """Run the trading bot"""
        self.is_running = True
        iteration = 0
        
        logger.info("🚀 Trading Bot Started!")
        
        try:
            while self.is_running:
                iteration += 1
                
                if max_iterations and iteration > max_iterations:
                    logger.info("Maximum iterations reached")
                    break
                
                # Run analysis and trading
                self.analyze_and_trade()
                
                # Print status every 10 iterations
                if iteration % 10 == 0:
                    self.print_status()
                
                # Wait for next iteration
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("\n⛔ Bot stopped by user")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the trading bot"""
        self.is_running = False
        
        # Close all open trades
        if self.open_trades:
            logger.info("Closing all open trades...")
            data = self.get_market_data()
            for trade in self.open_trades[:]:
                self.close_trade(trade, data.close, "Bot Shutdown")
        
        self.print_status()
        logger.info("🛑 Trading Bot Stopped")


def main():
    """Main entry point"""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║         🤖 ADVANCED TRADING BOT v1.0                     ║
    ║         ════════════════════════════                     ║
    ║   Features:                                              ║
    ║   • Technical Analysis (RSI, MACD, MA, BB)              ║
    ║   • Auto Trading with Signals                           ║
    ║   • Risk Management (Position Sizing, SL/TP)            ║
    ║   • Real-time Monitoring                                ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    # Create bot instance
    bot = TradingBot(
        symbol="BTC/USDT",
        account_balance=10000.0,
        demo_mode=True  # Set to False for real trading
    )
    
    # Run bot (100 iterations for demo)
    bot.run(interval=2, max_iterations=100)


if __name__ == "__main__":
    main()
