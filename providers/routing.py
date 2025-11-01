from typing import Dict, Any, Optional, Tuple
from decimal import Decimal
from django.db import transaction as db_transaction
from core.models import Order, Package, PackageRouting, Provider, Agent, Transaction
from providers.adapters import ZNETAdapter, BarakatAdapter, InternalAdapter
import json


class RoutingEngine:
    MAX_ROUTING_LEVEL = 5
    
    def __init__(self, order: Order):
        self.order = order
        self.package = order.package
        self.tenant = order.tenant
    
    def execute(self) -> Dict[str, Any]:
        """Execute routing logic: Stock -> External -> Internal -> Manual"""
        if self.order.routing_level >= self.MAX_ROUTING_LEVEL:
            return self._fail_order('Maximum routing level reached')
        
        result = self._try_stock()
        if result['success']:
            return result
        
        routing = PackageRouting.objects.filter(
            tenant=self.tenant,
            package=self.package
        ).first()
        
        if routing:
            if routing.provider_a_type != 'manual':
                result = self._try_provider(routing.provider_a, routing.provider_a_type)
                if result['success']:
                    return result
            
            if routing.provider_b_type != 'closed':
                result = self._try_provider(routing.provider_b, routing.provider_b_type)
                if result['success']:
                    return result
        
        return self._fail_order('No available fulfillment source')
    
    def _try_stock(self) -> Dict[str, Any]:
        """Try to fulfill from stock"""
        from core.models import StockCode as StockCodeModel
        
        try:
            with db_transaction.atomic():
                stock_code = StockCodeModel.objects.select_for_update().filter(
                    package=self.package,
                    status='available'
                ).order_by('created_at').first()
                
                if not stock_code:
                    return {'success': False, 'reason': 'No stock available'}
                
                stock_code.status = 'used'
                stock_code.order = self.order
                stock_code.save()
                
                self.order.status = 'completed'
                self.order.provider_response = {'source': 'stock', 'code': stock_code.code}
                self.order.save()
                
                self._cascade_status_update('completed')
                
                return {
                    'success': True,
                    'source': 'stock',
                    'code': stock_code.code,
                    'status': 'completed'
                }
        except Exception as e:
            return {'success': False, 'reason': str(e)}
    
    def _try_provider(self, provider: Optional[Provider], provider_type: str) -> Dict[str, Any]:
        """Try to fulfill from external or internal provider"""
        if not provider:
            return {'success': False, 'reason': 'Provider not configured'}
        
        if provider_type == 'external':
            return self._try_external_provider(provider)
        elif provider_type == 'internal':
            return self._try_internal_provider(provider)
        
        return {'success': False, 'reason': f'Unknown provider type: {provider_type}'}
    
    def _try_external_provider(self, provider: Provider) -> Dict[str, Any]:
        """Try to fulfill from external provider (ZNET, Barakat)"""
        try:
            adapter = self._get_adapter(provider)
            if not adapter:
                return {'success': False, 'reason': 'Provider adapter not found'}
            
            customer_data = self.order.customer_data or {}
            result = adapter.place_order(
                self.package.package_link_number,
                customer_data,
                self.order.order_number
            )
            
            if result.get('success'):
                self.order.status = 'completed'
                self.order.provider_response = result
                self.order.cost_usd = Decimal(str(result.get('cost', 0)))
                self.order.save()
                
                self._cascade_status_update('completed')
                
                return {
                    'success': True,
                    'source': 'external',
                    'provider': provider.display_name,
                    'code': result.get('code', ''),
                    'status': 'completed'
                }
            
            return {'success': False, 'reason': result.get('error', 'Provider error')}
        except Exception as e:
            return {'success': False, 'reason': str(e)}
    
    def _try_internal_provider(self, provider: Provider) -> Dict[str, Any]:
        """Try to fulfill from internal provider (another tenant)"""
        try:
            config = provider.config_json or {}
            adapter = InternalAdapter(config)
            
            customer_data = self.order.customer_data or {}
            result = adapter.place_order(
                self.package.package_link_number,
                customer_data,
                self.order
            )
            
            if result.get('success'):
                child_order_id = result.get('child_order_id')
                self.order.provider_response = {'source': 'internal', 'child_order_id': child_order_id}
                self.order.status = 'pending'
                self.order.save()
                
                child_order = Order.objects.get(id=child_order_id)
                child_result = RoutingEngine(child_order).execute()
                
                if child_result.get('success'):
                    self.order.status = 'completed'
                    self.order.save()
                    self._cascade_status_update('completed')
                    
                    return {
                        'success': True,
                        'source': 'internal',
                        'child_order_id': child_order_id,
                        'status': 'completed'
                    }
                else:
                    self.order.status = 'failed'
                    self.order.error_message = child_result.get('reason', 'Internal routing failed')
                    self.order.save()
                    self._cascade_status_update('failed')
                    
                    return {'success': False, 'reason': child_result.get('reason')}
            
            return {'success': False, 'reason': result.get('error', 'Internal provider error')}
        except Exception as e:
            return {'success': False, 'reason': str(e)}
    
    def _get_adapter(self, provider: Provider):
        """Get provider adapter instance"""
        config = provider.config_json or {}
        
        if provider.provider_type == 'znet':
            return ZNETAdapter(config)
        elif provider.provider_type == 'barakat':
            return BarakatAdapter(config)
        
        return None
    
    def _fail_order(self, reason: str) -> Dict[str, Any]:
        """Mark order as failed"""
        self.order.status = 'failed'
        self.order.error_message = reason
        self.order.save()
        
        self._cascade_status_update('failed')
        
        return {'success': False, 'reason': reason, 'status': 'failed'}
    
    def _cascade_status_update(self, status: str):
        """Update parent order status if this is a child order"""
        if self.order.parent_order:
            parent = self.order.parent_order
            parent.status = status
            if status == 'failed':
                parent.error_message = f'Child order failed: {self.order.error_message}'
            parent.save()
            
            if parent.parent_order:
                RoutingEngine(parent)._cascade_status_update(status)
