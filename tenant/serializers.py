from rest_framework import serializers
from core.models import (
    Tenant, Agent, Product, Package, PackagePrice, PriceGroup,
    TenantCurrency, Provider, PackageRouting, DepositRequest,
    GlobalProduct, GlobalPackage, Order
)


class LoginSerializer(serializers.Serializer):
    tenant_code = serializers.CharField()
    password = serializers.CharField(write_only=True)


class AgentSerializer(serializers.ModelSerializer):
    balance_usd = serializers.DecimalField(max_digits=18, decimal_places=3, read_only=True)
    available_balance = serializers.SerializerMethodField()
    
    class Meta:
        model = Agent
        fields = [
            'uuid', 'display_name', 'name', 'phone_e164', 'email',
            'preferred_currency', 'preferred_language', 'price_group',
            'current_month_sales_usd', 'balance_usd', 'overdraft_limit_usd',
            'available_balance', 'is_internal_account', 'status', 'created_at'
        ]
        read_only_fields = ['uuid', 'balance_usd', 'current_month_sales_usd', 'created_at']
    
    def get_available_balance(self, obj):
        return obj.balance_usd + obj.overdraft_limit_usd


class CreateAgentSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    phone_e164 = serializers.CharField(max_length=50, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    preferred_currency = serializers.IntegerField(required=False)
    preferred_language = serializers.CharField(max_length=10, default='ar')
    price_group = serializers.IntegerField(required=False)
    overdraft_limit_usd = serializers.DecimalField(max_digits=18, decimal_places=3, default=0)


class ProductSerializer(serializers.ModelSerializer):
    packages_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'uuid', 'global_product', 'display_name', 'description', 'image_url',
            'uses_custom_image', 'supports_codes', 'counter_enabled',
            'counter_unit_price_usd', 'counter_min_quantity', 'counter_max_quantity',
            'is_active', 'sort_order', 'packages_count', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']
    
    def get_packages_count(self, obj):
        return obj.packages.filter(is_active=True).count()


class PackagePriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackagePrice
        fields = ['id', 'price_group', 'price_usd']


class PackageSerializer(serializers.ModelSerializer):
    prices = PackagePriceSerializer(many=True, read_only=True)
    
    class Meta:
        model = Package
        fields = [
            'uuid', 'product', 'global_package', 'package_link_number',
            'display_name', 'description', 'capital_usd', 'is_counter',
            'unit_price_usd', 'min_quantity', 'max_quantity', 'decimal_precision',
            'is_active', 'sort_order', 'prices', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class PriceGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceGroup
        fields = [
            'id', 'group_name', 'is_default', 'tier_icon', 'tier_color',
            'target_sales_usd', 'next_tier', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class TenantCurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantCurrency
        fields = [
            'uuid', 'display_name', 'currency_code', 'currency_symbol',
            'rate_to_usd', 'is_default_for_agents', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class ProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = [
            'uuid', 'provider_type', 'display_name', 'base_url',
            'is_active', 'config_json', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class PackageRoutingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageRouting
        fields = [
            'id', 'package', 'provider_a_type', 'provider_a',
            'provider_b_type', 'provider_b', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class DepositRequestSerializer(serializers.ModelSerializer):
    agent_name = serializers.CharField(source='agent.name', read_only=True)
    
    class Meta:
        model = DepositRequest
        fields = [
            'uuid', 'agent', 'agent_name', 'amount_local', 'currency_code',
            'exchange_rate', 'amount_usd', 'status', 'agent_notes',
            'tenant_notes', 'receipt_url', 'submitted_at', 'reviewed_at', 'created_at'
        ]
        read_only_fields = ['uuid', 'submitted_at', 'reviewed_at', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    agent_name = serializers.CharField(source='agent.name', read_only=True)
    product_name = serializers.CharField(source='product.display_name', read_only=True)
    package_name = serializers.CharField(source='package.display_name', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'uuid', 'order_number', 'agent', 'agent_name', 'product', 'product_name',
            'package', 'package_name', 'package_link_number', 'cost_usd', 'price_usd',
            'profit_usd', 'price_local', 'exchange_rate', 'quantity', 'parent_order',
            'routing_level', 'customer_data', 'provider_response', 'status',
            'error_message', 'completed_at', 'failed_at', 'created_at'
        ]
        read_only_fields = ['uuid', 'order_number', 'created_at']


class GlobalProductListSerializer(serializers.ModelSerializer):
    packages_count = serializers.SerializerMethodField()
    
    class Meta:
        model = GlobalProduct
        fields = [
            'uuid', 'product_code', 'product_name', 'display_name',
            'image_url', 'icon_url', 'suggested_capital_usd',
            'packages_count', 'is_active'
        ]
    
    def get_packages_count(self, obj):
        return obj.packages.filter(is_active=True).count()
