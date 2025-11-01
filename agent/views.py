from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction
from django.utils import timezone
from decimal import Decimal
from core.models import Agent, Product, Package, Order, DepositRequest, Transaction, TenantCurrency, PackagePrice
from .serializers import (
    LoginSerializer, AgentProfileSerializer, ProductListSerializer,
    PackageListSerializer, CreateOrderSerializer, OrderSerializer,
    CreateDepositRequestSerializer, DepositRequestSerializer, TransactionSerializer
)
from providers.routing import RoutingEngine


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    tenant_code = serializer.validated_data['tenant_code']
    email = serializer.validated_data['email']
    password = serializer.validated_data['password']
    
    try:
        from core.models import Tenant
        tenant = Tenant.objects.get(tenant_code=tenant_code, status='active')
        agent = Agent.objects.get(tenant=tenant, email=email, status='active')
        
        if agent.check_password(password):
            refresh = RefreshToken()
            refresh['role'] = 'agent'
            refresh['user_id'] = agent.id
            refresh['tenant_id'] = tenant.id
            refresh['agent_id'] = agent.id
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'agent': AgentProfileSerializer(agent).data
            })
    except (Tenant.DoesNotExist, Agent.DoesNotExist):
        pass
    
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['GET'])
def profile(request):
    try:
        agent = Agent.objects.get(id=request.user.id)
        serializer = AgentProfileSerializer(agent)
        return Response(serializer.data)
    except Agent.DoesNotExist:
        return Response({'error': 'Agent not found'}, status=status.HTTP_404_NOT_FOUND)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductListSerializer
    
    def get_queryset(self):
        return Product.objects.filter(
            tenant_id=self.request.tenant_id,
            is_active=True
        ).order_by('sort_order')
    
    @action(detail=True, methods=['get'])
    def packages(self, request, pk=None):
        product = self.get_object()
        packages = Package.objects.filter(product=product, is_active=True).order_by('sort_order')
        
        try:
            agent = Agent.objects.get(id=request.user.id)
        except Agent.DoesNotExist:
            agent = None
        
        serializer = PackageListSerializer(packages, many=True, context={'agent': agent})
        return Response(serializer.data)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    
    def get_queryset(self):
        try:
            agent = Agent.objects.get(id=self.request.user.id)
            return Order.objects.filter(agent=agent).order_by('-created_at')
        except Agent.DoesNotExist:
            return Order.objects.none()
    
    def create(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            agent = Agent.objects.get(id=request.user.id)
        except Agent.DoesNotExist:
            return Response({'error': 'Agent not found'}, status=status.HTTP_404_NOT_FOUND)
        
        package_id = serializer.validated_data['package_id']
        quantity = serializer.validated_data.get('quantity')
        customer_data = serializer.validated_data.get('customer_data', {})
        customer_price_local = serializer.validated_data.get('customer_price_local')
        
        try:
            package = Package.objects.get(id=package_id, tenant_id=request.tenant_id, is_active=True)
        except Package.DoesNotExist:
            return Response({'error': 'Package not found'}, status=status.HTTP_404_NOT_FOUND)
        
        price_group = agent.price_group
        if not price_group:
            from core.models import PriceGroup
            price_group = PriceGroup.objects.filter(tenant_id=request.tenant_id, is_default=True).first()
        
        package_price = PackagePrice.objects.filter(package=package, price_group=price_group).first()
        if not package_price:
            return Response({'error': 'Package price not found'}, status=status.HTTP_400_BAD_REQUEST)
        
        if package.is_counter and quantity:
            price_usd = package.unit_price_usd * Decimal(str(quantity))
            cost_usd = package.capital_usd * Decimal(str(quantity))
        else:
            price_usd = package_price.price_usd
            cost_usd = package.capital_usd
            quantity = 1
        
        profit_usd = price_usd - cost_usd
        
        available_balance = agent.balance_usd + agent.overdraft_limit_usd
        if price_usd > available_balance:
            return Response({'error': 'Insufficient balance'}, status=status.HTTP_400_BAD_REQUEST)
        
        currency = agent.preferred_currency or TenantCurrency.objects.filter(
            tenant_id=request.tenant_id,
            is_default_for_agents=True
        ).first()
        
        exchange_rate = currency.rate_to_usd if currency else Decimal('1.000000')
        price_local = price_usd * exchange_rate
        
        customer_profit_local = None
        if customer_price_local:
            customer_profit_local = customer_price_local - price_local
        
        with db_transaction.atomic():
            agent_locked = Agent.objects.select_for_update().get(id=agent.id)
            
            order = Order.objects.create(
                tenant_id=request.tenant_id,
                agent=agent_locked,
                product=package.product,
                package=package,
                package_link_number=package.package_link_number,
                cost_usd=cost_usd,
                price_usd=price_usd,
                profit_usd=profit_usd,
                agent_currency=currency,
                price_local=price_local,
                exchange_rate=exchange_rate,
                price_group=price_group,
                quantity=quantity,
                customer_data=customer_data,
                customer_price_local=customer_price_local,
                customer_profit_local=customer_profit_local,
                status='pending',
            )
            
            balance_before = agent_locked.balance_usd
            agent_locked.balance_usd -= price_usd
            agent_locked.save()
            
            Transaction.objects.create(
                tenant_id=request.tenant_id,
                agent=agent_locked,
                type='order',
                amount_usd=-price_usd,
                balance_before_usd=balance_before,
                balance_after_usd=agent_locked.balance_usd,
                reference_type='order',
                reference_id=order.id,
                notes=f'Order {order.order_number}',
            )
        
        try:
            routing_result = RoutingEngine(order).execute()
            order.refresh_from_db()
        except Exception as e:
            order.status = 'failed'
            order.error_message = str(e)
            order.save()
        
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class DepositRequestViewSet(viewsets.ModelViewSet):
    serializer_class = DepositRequestSerializer
    
    def get_queryset(self):
        try:
            agent = Agent.objects.get(id=self.request.user.id)
            return DepositRequest.objects.filter(agent=agent).order_by('-created_at')
        except Agent.DoesNotExist:
            return DepositRequest.objects.none()
    
    def create(self, request):
        serializer = CreateDepositRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            agent = Agent.objects.get(id=request.user.id)
        except Agent.DoesNotExist:
            return Response({'error': 'Agent not found'}, status=status.HTTP_404_NOT_FOUND)
        
        amount_local = serializer.validated_data['amount_local']
        currency_code = serializer.validated_data['currency_code']
        
        try:
            currency = TenantCurrency.objects.get(
                tenant_id=request.tenant_id,
                currency_code=currency_code
            )
            exchange_rate = currency.rate_to_usd
        except TenantCurrency.DoesNotExist:
            exchange_rate = Decimal('1.000000')
        
        amount_usd = amount_local / exchange_rate
        
        deposit_request = DepositRequest.objects.create(
            tenant_id=request.tenant_id,
            agent=agent,
            amount_local=amount_local,
            currency_code=currency_code,
            exchange_rate=exchange_rate,
            amount_usd=amount_usd,
            agent_notes=serializer.validated_data.get('agent_notes', ''),
            receipt_url=serializer.validated_data.get('receipt_url', ''),
            status='pending',
        )
        
        return Response(DepositRequestSerializer(deposit_request).data, status=status.HTTP_201_CREATED)


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionSerializer
    
    def get_queryset(self):
        try:
            agent = Agent.objects.get(id=self.request.user.id)
            return Transaction.objects.filter(agent=agent).order_by('-created_at')
        except Agent.DoesNotExist:
            return Transaction.objects.none()
