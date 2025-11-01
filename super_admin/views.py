from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import check_password
from core.models import SuperAdmin, Tenant, GlobalProduct, GlobalPackage, GlobalPackageLinkNumber
from .serializers import (
    SuperAdminSerializer, LoginSerializer, TenantSerializer, CreateTenantSerializer,
    GlobalProductSerializer, GlobalPackageSerializer, GlobalPackageLinkNumberSerializer
)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    email = serializer.validated_data['email']
    password = serializer.validated_data['password']
    
    try:
        admin = SuperAdmin.objects.get(email=email, is_active=True)
        if check_password(password, admin.password):
            refresh = RefreshToken()
            refresh['role'] = 'super_admin'
            refresh['user_id'] = admin.id
            refresh['email'] = admin.email
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': SuperAdminSerializer(admin).data
            })
    except SuperAdmin.DoesNotExist:
        pass
    
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class TenantViewSet(viewsets.ModelViewSet):
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    
    def create(self, request):
        serializer = CreateTenantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tenant = Tenant.objects.create(
            tenant_code=serializer.validated_data['tenant_code'],
            tenant_name=serializer.validated_data['tenant_name'],
            subdomain=serializer.validated_data['subdomain'],
            owner_email=serializer.validated_data['owner_email'],
            owner_phone=serializer.validated_data.get('owner_phone', ''),
            default_language=serializer.validated_data.get('default_language', 'ar'),
        )
        tenant.set_password(serializer.validated_data['password'])
        tenant.save()
        
        from core.models import TenantCurrency
        TenantCurrency.objects.create(
            tenant=tenant,
            currency_code='USD',
            currency_symbol='$',
            rate_to_usd=1.000000,
            is_default_for_agents=True,
            display_name='US Dollar'
        )
        
        from core.models import PriceGroup
        PriceGroup.objects.create(
            tenant=tenant,
            group_name='Default',
            is_default=True,
            tier_icon='user',
            tier_color='gray'
        )
        
        return Response(TenantSerializer(tenant).data, status=status.HTTP_201_CREATED)


class GlobalProductViewSet(viewsets.ModelViewSet):
    queryset = GlobalProduct.objects.all()
    serializer_class = GlobalProductSerializer
    
    @action(detail=True, methods=['get'])
    def packages(self, request, pk=None):
        product = self.get_object()
        packages = GlobalPackage.objects.filter(global_product=product)
        serializer = GlobalPackageSerializer(packages, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def link_numbers(self, request, pk=None):
        product = self.get_object()
        link_numbers = GlobalPackageLinkNumber.objects.filter(global_product=product)
        serializer = GlobalPackageLinkNumberSerializer(link_numbers, many=True)
        return Response(serializer.data)


class GlobalPackageViewSet(viewsets.ModelViewSet):
    queryset = GlobalPackage.objects.all()
    serializer_class = GlobalPackageSerializer
