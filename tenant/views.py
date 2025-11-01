from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction
from django.utils import timezone
from decimal import Decimal
from core.models import (
    Tenant, Agent, Product, Package, PackagePrice, PriceGroup,
    TenantCurrency, Provider, PackageRouting, DepositRequest,
    GlobalProduct, GlobalPackage, Order, Transaction
)
from .serializers import (
    LoginSerializer, AgentSerializer, CreateAgentSerializer,
    ProductSerializer, PackageSerializer, PriceGroupSerializer,
    TenantCurrencySerializer, ProviderSerializer, PackageRoutingSerializer,
    DepositRequestSerializer, OrderSerializer, GlobalProductListSerializer
)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    tenant_code = serializer.validated_data['tenant_code']
    password = serializer.validated_data['password']
    
    try:
        tenant = Tenant.objects.get(tenant_code=tenant_code, status='active')
        if tenant.check_password(password):
            refresh = RefreshToken()
            refresh['role'] = 'tenant'
            refresh['user_id'] = tenant.id
            refresh['tenant_id'] = tenant.id
            refresh['tenant_code'] = tenant.tenant_code
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'tenant': {
                    'uuid': tenant.uuid,
                    'tenant_code': tenant.tenant_code,
                    'tenant_name': tenant.tenant_name,
                    'subdomain': tenant.subdomain,
                }
            })
    except Tenant.DoesNotExist:
        pass
    
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class AgentViewSet(viewsets.ModelViewSet):
    serializer_class = AgentSerializer
    
    def get_queryset(self):
        return Agent.objects.filter(tenant_id=self.request.tenant_id)
    
    def create(self, request):
        serializer = CreateAgentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        agent = Agent.objects.create(
            tenant_id=request.tenant_id,
            name=serializer.validated_data['name'],
            phone_e164=serializer.validated_data.get('phone_e164', ''),
            email=serializer.validated_data.get('email', ''),
            preferred_language=serializer.validated_data.get('preferred_language', 'ar'),
            overdraft_limit_usd=serializer.validated_data.get('overdraft_limit_usd', Decimal('0.000')),
        )
        agent.set_password(serializer.validated_data['password'])
        
        if 'preferred_currency' in serializer.validated_data:
            agent.preferred_currency_id = serializer.validated_data['preferred_currency']
        
        if 'price_group' in serializer.validated_data:
            agent.price_group_id = serializer.validated_data['price_group']
        else:
            default_group = PriceGroup.objects.filter(tenant_id=request.tenant_id, is_default=True).first()
            if default_group:
                agent.price_group = default_group
        
        agent.save()
        
        return Response(AgentSerializer(agent).data, status=status.HTTP_201_CREATED)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    
    def get_queryset(self):
        return Product.objects.filter(tenant_id=self.request.tenant_id)
    
    @action(detail=True, methods=['get'])
    def packages(self, request, pk=None):
        product = self.get_object()
        packages = Package.objects.filter(product=product)
        serializer = PackageSerializer(packages, many=True)
        return Response(serializer.data)


class PackageViewSet(viewsets.ModelViewSet):
    serializer_class = PackageSerializer
    
    def get_queryset(self):
        return Package.objects.filter(tenant_id=self.request.tenant_id)


class PriceGroupViewSet(viewsets.ModelViewSet):
    serializer_class = PriceGroupSerializer
    
    def get_queryset(self):
        return PriceGroup.objects.filter(tenant_id=self.request.tenant_id)


class TenantCurrencyViewSet(viewsets.ModelViewSet):
    serializer_class = TenantCurrencySerializer
    
    def get_queryset(self):
        return TenantCurrency.objects.filter(tenant_id=self.request.tenant_id)


class ProviderViewSet(viewsets.ModelViewSet):
    serializer_class = ProviderSerializer
    
    def get_queryset(self):
        return Provider.objects.filter(tenant_id=self.request.tenant_id)


class PackageRoutingViewSet(viewsets.ModelViewSet):
    serializer_class = PackageRoutingSerializer
    
    def get_queryset(self):
        return PackageRouting.objects.filter(tenant_id=self.request.tenant_id)


class DepositRequestViewSet(viewsets.ModelViewSet):
    serializer_class = DepositRequestSerializer
    
    def get_queryset(self):
        return DepositRequest.objects.filter(tenant_id=self.request.tenant_id)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        deposit_request = self.get_object()
        
        if deposit_request.status != 'pending':
            return Response({'error': 'Deposit request already processed'}, status=status.HTTP_400_BAD_REQUEST)
        
        with db_transaction.atomic():
            agent = Agent.objects.select_for_update().get(id=deposit_request.agent_id)
            
            balance_before = agent.balance_usd
            agent.balance_usd += deposit_request.amount_usd
            agent.save()
            
            transaction = Transaction.objects.create(
                tenant_id=request.tenant_id,
                agent=agent,
                type='deposit',
                amount_usd=deposit_request.amount_usd,
                balance_before_usd=balance_before,
                balance_after_usd=agent.balance_usd,
                reference_type='deposit_request',
                reference_id=deposit_request.id,
                notes=f'Deposit approved: {deposit_request.uuid}',
            )
            
            deposit_request.status = 'approved'
            deposit_request.reviewed_at = timezone.now()
            deposit_request.tenant_notes = request.data.get('notes', '')
            deposit_request.transaction = transaction
            deposit_request.save()
        
        return Response(DepositRequestSerializer(deposit_request).data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        deposit_request = self.get_object()
        
        if deposit_request.status != 'pending':
            return Response({'error': 'Deposit request already processed'}, status=status.HTTP_400_BAD_REQUEST)
        
        deposit_request.status = 'rejected'
        deposit_request.reviewed_at = timezone.now()
        deposit_request.tenant_notes = request.data.get('notes', '')
        deposit_request.save()
        
        return Response(DepositRequestSerializer(deposit_request).data)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    
    def get_queryset(self):
        return Order.objects.filter(tenant_id=self.request.tenant_id).order_by('-created_at')


@api_view(['GET'])
def global_products(request):
    products = GlobalProduct.objects.filter(is_active=True)
    serializer = GlobalProductListSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['POST'])
def import_product(request):
    global_product_id = request.data.get('global_product_id')
    
    try:
        global_product = GlobalProduct.objects.get(id=global_product_id, is_active=True)
    except GlobalProduct.DoesNotExist:
        return Response({'error': 'Global product not found'}, status=status.HTTP_404_NOT_FOUND)
    
    existing = Product.objects.filter(tenant_id=request.tenant_id, global_product=global_product).first()
    if existing:
        return Response({'error': 'Product already imported'}, status=status.HTTP_400_BAD_REQUEST)
    
    with db_transaction.atomic():
        product = Product.objects.create(
            tenant_id=request.tenant_id,
            global_product=global_product,
            display_name=global_product.product_name,
            description=global_product.description,
            image_url=global_product.image_url,
            is_active=True,
            sort_order=global_product.sort_order,
        )
        
        global_packages = GlobalPackage.objects.filter(global_product=global_product, is_active=True)
        price_groups = PriceGroup.objects.filter(tenant_id=request.tenant_id)
        
        for global_package in global_packages:
            package = Package.objects.create(
                tenant_id=request.tenant_id,
                product=product,
                global_package=global_package,
                package_link_number=global_package.package_link_number,
                display_name=global_package.package_name,
                description=global_package.description,
                capital_usd=global_package.suggested_price_usd or Decimal('0.000'),
                is_counter=global_package.is_counter,
                is_active=True,
                sort_order=global_package.sort_order,
            )
            
            for price_group in price_groups:
                PackagePrice.objects.create(
                    package=package,
                    price_group=price_group,
                    price_usd=global_package.suggested_price_usd or Decimal('0.000'),
                )
    
    return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)
