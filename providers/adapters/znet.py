import os
import requests
from typing import Any, Dict, List
from decimal import Decimal

DEFAULT_TIMEOUT = (5, 20)


class ZNETError(Exception):
    pass


class ZNETAdapter:
    def __init__(self, config: Dict[str, Any]):
        self.base_url = config.get('base_url', '').rstrip('/')
        self.kod = config.get('kod', '')
        self.sifre = config.get('sifre', '')
        self.simulate = os.getenv('DJ_ZNET_SIMULATE', '0') == '1'
    
    def _auth_params(self):
        return {'kod': self.kod, 'sifre': self.sifre}
    
    def get_balance(self):
        if self.simulate:
            return {'balance': 1000.00, 'currency': 'TRY', 'success': True}
        
        try:
            url = f"{self.base_url}/servis/bakiye_kontrol.php"
            resp = requests.get(url, params=self._auth_params(), timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            body = resp.text.strip()
            
            if body.startswith('{'):
                data = resp.json()
                balance = data.get('balance') or data.get('bakiye', 0)
                return {'balance': float(balance), 'currency': 'TRY', 'success': True}
            
            parts = body.split('|')
            if parts and parts[0].upper() == 'OK' and len(parts) >= 2:
                return {'balance': float(parts[1].replace(',', '.')), 'currency': 'TRY', 'success': True}
            
            return {'balance': 0, 'currency': 'TRY', 'success': False, 'error': body}
        except Exception as e:
            return {'balance': 0, 'currency': 'TRY', 'success': False, 'error': str(e)}
    
    def list_products(self):
        if self.simulate:
            return [
                {'externalId': '1001', 'name': 'PUBG 60 UC', 'basePrice': 10.0, 'currency': 'TRY'},
                {'externalId': '1002', 'name': 'PUBG 325 UC', 'basePrice': 50.0, 'currency': 'TRY'},
            ]
        
        try:
            url = f"{self.base_url}/servis/pin_listesi.php"
            resp = requests.get(url, params=self._auth_params(), timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            
            if not isinstance(data, dict) or not data.get('success'):
                return []
            
            products = []
            for item in data.get('result', []):
                if not isinstance(item, dict):
                    continue
                
                external_id = str(item.get('id') or item.get('kupur', ''))
                name = item.get('adi') or item.get('name') or f'Package {external_id}'
                price = float(item.get('fiyat') or item.get('price') or 0)
                
                products.append({
                    'externalId': external_id,
                    'name': name,
                    'basePrice': price,
                    'currency': 'TRY',
                    'meta': {
                        'oyun_bilgi_id': item.get('oyun_bilgi_id'),
                        'kupur': item.get('kupur'),
                    }
                })
            
            return products
        except Exception as e:
            print(f"ZNET list_products error: {e}")
            return []
    
    def place_order(self, package_link_number: int, customer_data: Dict[str, Any], order_id: str):
        if self.simulate:
            return {
                'success': True,
                'status': 'completed',
                'externalOrderId': order_id,
                'cost': 10.0,
                'balance': 990.0,
                'code': 'SIM-CODE-12345',
            }
        
        try:
            import time
            import random
            referans = str(int(time.time() * 1000)) + str(random.randint(100, 999))
            
            url = f"{self.base_url}/servis/pin_ekle.php"
            params = {
                **self._auth_params(),
                'oyun': customer_data.get('oyun_bilgi_id', package_link_number),
                'kupur': package_link_number,
                'referans': referans,
                'oyuncu_bilgi': customer_data.get('userIdentifier', ''),
                'musteri_tel': customer_data.get('extraField', ''),
            }
            
            resp = requests.get(url, params=params, timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            body = resp.text.strip()
            
            parts = body.split('|')
            if parts and parts[0].upper() == 'OK':
                cost = float(parts[1]) if len(parts) >= 2 else 0
                balance = float(parts[2]) if len(parts) >= 3 else 0
                return {
                    'success': True,
                    'status': 'completed',
                    'externalOrderId': referans,
                    'cost': cost,
                    'balance': balance,
                    'response': body,
                }
            
            return {
                'success': False,
                'status': 'failed',
                'error': body,
            }
        except Exception as e:
            return {
                'success': False,
                'status': 'failed',
                'error': str(e),
            }
    
    def fetch_status(self, external_order_id: str):
        if self.simulate:
            return {'status': 'completed', 'code': 'SIM-CODE-12345'}
        
        return {'status': 'unknown'}
