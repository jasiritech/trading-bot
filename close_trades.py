"""Close all losing trades"""
import MetaTrader5 as mt5

mt5.initialize()
mt5.login(42509822, "%W6E8Wow", "FBS-Real")

positions = mt5.positions_get()
if positions:
    for p in positions:
        print(f"Closing #{p.ticket} P/L: ${p.profit:.2f}")
        
        info = mt5.symbol_info(p.symbol)
        otype = mt5.ORDER_TYPE_SELL if p.type == 0 else mt5.ORDER_TYPE_BUY
        price = info.bid if p.type == 0 else info.ask
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": p.symbol,
            "volume": p.volume,
            "type": otype,
            "position": p.ticket,
            "price": price,
            "deviation": 20,
            "magic": 999999,
            "comment": "Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"  Closed successfully!")
        else:
            print(f"  Failed: {result.comment}")
else:
    print("No open positions")

acc = mt5.account_info()
print(f"\nBalance: ${acc.balance:.2f}")
print(f"Equity: ${acc.equity:.2f}")

mt5.shutdown()
