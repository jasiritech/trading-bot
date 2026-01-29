"""
Exchange Connectors
===================
Connect to various cryptocurrency exchanges
"""

import hmac
import hashlib
import time
import json
import urllib.request
import urllib.parse
from abc import ABC, abstractmethod
from typing import Dict, Optional, List
from dataclasses import dataclass


@dataclass
class OrderResponse:
    """Response from order execution"""
    order_id: str
    symbol: str
    side: str
    quantity: float
    price: float
    status: str
    timestamp: int


class BaseExchange(ABC):
    """Base class for exchange connectors"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
    
    @abstractmethod
    def get_balance(self, asset: str) -> float:
        """Get balance for a specific asset"""
        pass
    
    @abstractmethod
    def get_ticker(self, symbol: str) -> Dict:
        """Get current ticker data"""
        pass
    
    @abstractmethod
    def get_klines(self, symbol: str, interval: str, limit: int) -> List:
        """Get candlestick/kline data"""
        pass
    
    @abstractmethod
    def place_order(self, symbol: str, side: str, quantity: float, 
                   order_type: str = "MARKET", price: float = None) -> OrderResponse:
        """Place an order"""
        pass
    
    @abstractmethod
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order"""
        pass
    
    @abstractmethod
    def get_open_orders(self, symbol: str = None) -> List:
        """Get open orders"""
        pass


class BinanceExchange(BaseExchange):
    """Binance Exchange Connector"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        super().__init__(api_key, api_secret, testnet)
        
        if testnet:
            self.base_url = "https://testnet.binance.vision"
        else:
            self.base_url = "https://api.binance.com"
    
    def _generate_signature(self, params: Dict) -> str:
        """Generate HMAC SHA256 signature"""
        query_string = urllib.parse.urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _make_request(self, endpoint: str, method: str = "GET", 
                     params: Dict = None, signed: bool = False) -> Dict:
        """Make API request"""
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        
        if signed:
            params['timestamp'] = int(time.time() * 1000)
            params['signature'] = self._generate_signature(params)
        
        if params:
            query_string = urllib.parse.urlencode(params)
            if method == "GET":
                url = f"{url}?{query_string}"
        
        request = urllib.request.Request(url, method=method)
        request.add_header('X-MBX-APIKEY', self.api_key)
        request.add_header('Content-Type', 'application/json')
        
        if method == "POST" and params:
            request.data = query_string.encode('utf-8')
        
        try:
            with urllib.request.urlopen(request) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            error_response = json.loads(e.read().decode('utf-8'))
            raise Exception(f"API Error: {error_response}")
    
    def get_balance(self, asset: str) -> float:
        """Get balance for a specific asset"""
        response = self._make_request('/api/v3/account', signed=True)
        
        for balance in response.get('balances', []):
            if balance['asset'] == asset:
                return float(balance['free'])
        
        return 0.0
    
    def get_ticker(self, symbol: str) -> Dict:
        """Get current ticker data"""
        params = {'symbol': symbol.replace('/', '')}
        return self._make_request('/api/v3/ticker/24hr', params=params)
    
    def get_klines(self, symbol: str, interval: str = "1h", limit: int = 100) -> List:
        """Get candlestick data"""
        params = {
            'symbol': symbol.replace('/', ''),
            'interval': interval,
            'limit': limit
        }
        return self._make_request('/api/v3/klines', params=params)
    
    def place_order(self, symbol: str, side: str, quantity: float,
                   order_type: str = "MARKET", price: float = None) -> OrderResponse:
        """Place an order"""
        params = {
            'symbol': symbol.replace('/', ''),
            'side': side.upper(),
            'type': order_type.upper(),
            'quantity': quantity,
        }
        
        if order_type.upper() == "LIMIT" and price:
            params['price'] = price
            params['timeInForce'] = 'GTC'
        
        response = self._make_request('/api/v3/order', method="POST", 
                                      params=params, signed=True)
        
        return OrderResponse(
            order_id=str(response['orderId']),
            symbol=response['symbol'],
            side=response['side'],
            quantity=float(response['executedQty']),
            price=float(response.get('price', 0)),
            status=response['status'],
            timestamp=response['transactTime']
        )
    
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order"""
        params = {
            'symbol': symbol.replace('/', ''),
            'orderId': order_id
        }
        
        try:
            self._make_request('/api/v3/order', method="DELETE", 
                              params=params, signed=True)
            return True
        except Exception:
            return False
    
    def get_open_orders(self, symbol: str = None) -> List:
        """Get open orders"""
        params = {}
        if symbol:
            params['symbol'] = symbol.replace('/', '')
        
        return self._make_request('/api/v3/openOrders', params=params, signed=True)


class KrakenExchange(BaseExchange):
    """Kraken Exchange Connector (Placeholder)"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        super().__init__(api_key, api_secret, testnet)
        self.base_url = "https://api.kraken.com"
    
    def get_balance(self, asset: str) -> float:
        raise NotImplementedError("Kraken connector not fully implemented")
    
    def get_ticker(self, symbol: str) -> Dict:
        raise NotImplementedError("Kraken connector not fully implemented")
    
    def get_klines(self, symbol: str, interval: str, limit: int) -> List:
        raise NotImplementedError("Kraken connector not fully implemented")
    
    def place_order(self, symbol: str, side: str, quantity: float,
                   order_type: str = "MARKET", price: float = None) -> OrderResponse:
        raise NotImplementedError("Kraken connector not fully implemented")
    
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        raise NotImplementedError("Kraken connector not fully implemented")
    
    def get_open_orders(self, symbol: str = None) -> List:
        raise NotImplementedError("Kraken connector not fully implemented")


def get_exchange(exchange_name: str, api_key: str, api_secret: str, 
                testnet: bool = True) -> BaseExchange:
    """Factory function to get exchange connector"""
    exchanges = {
        'binance': BinanceExchange,
        'kraken': KrakenExchange,
    }
    
    exchange_class = exchanges.get(exchange_name.lower())
    if not exchange_class:
        raise ValueError(f"Unsupported exchange: {exchange_name}")
    
    return exchange_class(api_key, api_secret, testnet)
