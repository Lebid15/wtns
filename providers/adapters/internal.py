from typing import Any, Dict
from decimal import Decimal
from django.db import transaction as db_transaction
from core.models import Tenant, Agent, Package, Order, Transaction


class InternalAdapter:
    def __init__(self, config: Dict[str, Any]):
        self.target_tenant_id = config.get('target_tenant_id')
        self.agent_id = config.get('agent_id')
    
    def get_balance(self):
        try:
            agent = Agent.objects.get(id=self.agent_id, tenant_id=self.target_tenant_id)
            available = agent.balance_usd + agent.overdraft_limit_usd
            return {
                'balance': float(available),
                'currency': 'USD',
                'success': True,
            }
        except Agent.DoesNotExist:
            return {
                'balance': 0,
                'currency': 'USD',
                'success': False,
                'error': 'Agent not found',
            }
    
    def place_order(self, package_link_number: int, customer_data: Dict[str, Any], parent_order: Order):
        try:
            with db_transaction.atomic():
                agent = Agent.objects.select_for_update().get(
                    id=self.agent_id,
                    tenant_id=self.target_tenant_id
                )
                
                package = Package.objects.get(
                    tenant_id=self.target_tenant_id,
                    package_link_number=package_link_number,
                    is_active=True
                )
                
                price_group = agent.price_group
                if not price_group:
                    from core.models import PriceGroup
                    price_group = PriceGroup.objects.filter(
                        tenant_id=self.target_tenant_id,
                        is_default=True
                    ).first()
                
                from core.models import PackagePrice
                package_price = PackagePrice.objects.filter(
                    package=package,
                    price_group=price_group
                ).first()
                
                if not package_price:
                    return {
                        'success': False,
                        'status': 'failed',
                        'error': 'Package price not found',
                    }
                
                price_usd = package_price.price_usd
                cost_usd = package.capital_usd
                profit_usd = price_usd - cost_usd
                
                available_balance = agent.balance_usd + agent.overdraft_limit_usd
                if price_usd > available_balance:
                    return {
                        'success': False,
                        'status': 'failed',
                        'error': 'Insufficient balance',
                    }
                
                child_order = Order.objects.create(
                    tenant_id=self.target_tenant_id,
                    agent=agent,
                    product=package.product,
                    package=package,
                    package_link_number=package_link_number,
                    cost_usd=cost_usd,
                    price_usd=price_usd,
                    profit_usd=profit_usd,
                    agent_currency=agent.preferred_currency or agent.tenant.currencies.filter(is_default_for_agents=True).first(),
                    price_local=price_usd,
                    exchange_rate=Decimal('1.000000'),
                    price_group=price_group,
                    parent_order=parent_order,
                    routing_level=parent_order.routing_level + 1,
                    customer_data=customer_data,
                    status='pending',
                )
                
                balance_before = agent.balance_usd
                agent.balance_usd -= price_usd
                agent.save()
                
                Transaction.objects.create(
                    tenant_id=self.target_tenant_id,
                    agent=agent,
                    type='order',
                    amount_usd=-price_usd,
                    balance_before_usd=balance_before,
                    balance_after_usd=agent.balance_usd,
                    reference_type='order',
                    reference_id=child_order.id,
                    notes=f'Internal order {child_order.order_number}',
                )
                
                return {
                    'success': True,
                    'status': 'pending',
                    'child_order_id': child_order.id,
                    'cost': float(price_usd),
                }
        except Exception as e:
            return {
                'success': False,
                'status': 'failed',
                'error': str(e),
            }
