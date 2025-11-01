import os
import requests
from typing import Any, Dict, List
from decimal import Decimal

DEFAULT_TIMEOUT = (5, 20)


class BarakatError(Exception):
    pass


class BarakatAdapter:
    def __init__(self, config: Dict[str, Any]):
        self.base_url = config.get('base_url', 'https://api.x-stor.net').rstrip('/')
        self.api_token = config.get('api_token', '')
        self.simulate = os.getenv('DJ_BARAKAT_SIMULATE', '0') == '1'
    
    def _headers(self):
        return {
            'api-token': self.api_token,
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
    
    def get_balance(self):
        if self.simulate:
            return {'balance': 5000.00, 'currency': 'USD', 'success': True}
        
        try:
            url = f"{self.base_url}/balance"
            resp = requests.get(url, headers=self._headers(), timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            
            balance = data.get('balance', 0)
            return {'balance': float(balance), 'currency': 'USD', 'success': True}
        except Exception as e:
            return {'balance': 0, 'currency': 'USD', 'success': False, 'error': str(e)}
    
    def list_products(self):
        if self.simulate:
            return [
                {'externalId': '2001', 'name': 'iTunes $10', 'basePrice': 10.0, 'currency': 'USD'},
                {'externalId': '2002', 'name': 'iTunes $25', 'basePrice': 25.0, 'currency': 'USD'},
            ]
        
        try:
            url = f"{self.base_url}/products"
            resp = requests.get(url, headers=self._headers(), timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            
            products = []
            for item in data.get('products', []):
                if not isinstance(item, dict):
                    continue
                
                external_id = str(item.get('id', ''))
                name = item.get('name') or f'Product {external_id}'
                price = float(item.get('price') or 0)
                
                products.append({
                    'externalId': external_id,
                    'name': name,
                    'basePrice': price,
                    'currency': 'USD',
                })
            
            return products
        except Exception as e:
            print(f"Barakat list_products error: {e}")
            return []
    
    def place_order(self, package_link_number: int, customer_data: Dict[str, Any], order_id: str):
        if self.simulate:
            return {
                'success': True,
                'status': 'completed',
                'externalOrderId': order_id,
                'cost': 10.0,
                'balance': 4990.0,
                'code': 'BARAKAT-CODE-67890',
            }
        
        try:
            url = f"{self.base_url}/orders"
            payload = {
                'product_id': package_link_number,
                'quantity': customer_data.get('quantity', 1),
                'reference': order_id,
                'customer_identifier': customer_data.get('userIdentifier', ''),
            }
            
            resp = requests.post(url, headers=self._headers(), json=payload, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            
            if data.get('success'):
                return {
                    'success': True,
                    'status': 'completed',
                    'externalOrderId': data.get('order_id', order_id),
                    'cost': float(data.get('cost', 0)),
                    'balance': float(data.get('balance', 0)),
                    'code': data.get('code', ''),
                }
            
            return {
                'success': False,
                'status': 'failed',
                'error': data.get('message', 'Unknown error'),
            }
        except Exception as e:
            return {
                'success': False,
                'status': 'failed',
                'error': str(e),
            }
    
    def fetch_status(self, external_order_id: str):
        if self.simulate:
            return {'status': 'completed', 'code': 'BARAKAT-CODE-67890'}
        
        try:
            url = f"{self.base_url}/orders/{external_order_id}"
            resp = requests.get(url, headers=self._headers(), timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            
            return {
                'status': data.get('status', 'unknown'),
                'code': data.get('code', ''),
            }
        except Exception as e:
            return {'status': 'unknown', 'error': str(e)}
