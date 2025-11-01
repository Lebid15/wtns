from rest_framework import serializers
from core.models import SuperAdmin, Tenant, GlobalProduct, GlobalPackage, GlobalPackageLinkNumber


class SuperAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = SuperAdmin
        fields = ['uuid', 'display_name', 'full_name', 'email', 'is_active', 'created_at']
        read_only_fields = ['uuid', 'created_at']


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = [
            'uuid', 'tenant_code', 'display_name', 'tenant_name', 'subdomain',
            'owner_email', 'owner_phone', 'balance_usd', 'subscription_price_usd',
            'subscription_status', 'default_language', 'is_internal_provider',
            'logo_url', 'status', 'created_at'
        ]
        read_only_fields = ['uuid', 'balance_usd', 'created_at']


class CreateTenantSerializer(serializers.Serializer):
    tenant_code = serializers.CharField(max_length=12)
    tenant_name = serializers.CharField(max_length=255)
    subdomain = serializers.CharField(max_length=255)
    owner_email = serializers.EmailField()
    owner_phone = serializers.CharField(max_length=50, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    default_language = serializers.CharField(max_length=10, default='ar')


class GlobalProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalProduct
        fields = [
            'uuid', 'product_code', 'product_name', 'display_name', 'description',
            'image_url', 'icon_url', 'suggested_capital_usd', 'is_active',
            'sort_order', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class GlobalPackageLinkNumberSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalPackageLinkNumber
        fields = ['id', 'link_number', 'is_counter', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class GlobalPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalPackage
        fields = [
            'uuid', 'global_product', 'package_link_number', 'package_name',
            'display_name', 'description', 'suggested_price_usd', 'is_counter',
            'is_active', 'sort_order', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']
