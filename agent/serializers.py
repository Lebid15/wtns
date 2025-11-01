from rest_framework import serializers
from core.models import Agent, Product, Package, Order, DepositRequest, Transaction


class LoginSerializer(serializers.Serializer):
    tenant_code = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class AgentProfileSerializer(serializers.ModelSerializer):
    available_balance = serializers.SerializerMethodField()
    tenant_name = serializers.CharField(source='tenant.tenant_name', read_only=True)
    currency_code = serializers.CharField(source='preferred_currency.currency_code', read_only=True)
    currency_symbol = serializers.CharField(source='preferred_currency.currency_symbol', read_only=True)
    price_group_name = serializers.CharField(source='price_group.group_name', read_only=True)
    
    class Meta:
        model = Agent
        fields = [
            'uuid', 'name', 'email', 'phone_e164', 'tenant_name',
            'balance_usd', 'overdraft_limit_usd', 'available_balance',
            'current_month_sales_usd', 'currency_code', 'currency_symbol',
            'price_group_name', 'preferred_language', 'status'
        ]
    
    def get_available_balance(self, obj):
        return obj.balance_usd + obj.overdraft_limit_usd


class ProductListSerializer(serializers.ModelSerializer):
    packages_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'uuid', 'display_name', 'description', 'image_url',
            'counter_enabled', 'packages_count', 'sort_order'
        ]
    
    def get_packages_count(self, obj):
        return obj.packages.filter(is_active=True).count()


class PackageListSerializer(serializers.ModelSerializer):
    price = serializers.SerializerMethodField()
    
    class Meta:
        model = Package
        fields = [
            'uuid', 'display_name', 'description', 'package_link_number',
            'is_counter', 'unit_price_usd', 'min_quantity', 'max_quantity',
            'price', 'sort_order'
        ]
    
    def get_price(self, obj):
        agent = self.context.get('agent')
        if not agent or not agent.price_group:
            return None
        
        from core.models import PackagePrice
        package_price = PackagePrice.objects.filter(
            package=obj,
            price_group=agent.price_group
        ).first()
        
        return float(package_price.price_usd) if package_price else None


class CreateOrderSerializer(serializers.Serializer):
    package_id = serializers.IntegerField()
    quantity = serializers.IntegerField(required=False)
    customer_data = serializers.JSONField(required=False)
    customer_price_local = serializers.DecimalField(max_digits=18, decimal_places=3, required=False)


class OrderSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.display_name', read_only=True)
    package_name = serializers.CharField(source='package.display_name', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'uuid', 'order_number', 'product_name', 'package_name',
            'price_usd', 'price_local', 'customer_price_local',
            'customer_profit_local', 'quantity', 'status',
            'error_message', 'provider_response', 'created_at',
            'completed_at', 'failed_at'
        ]


class CreateDepositRequestSerializer(serializers.Serializer):
    amount_local = serializers.DecimalField(max_digits=18, decimal_places=3)
    currency_code = serializers.CharField(max_length=10)
    agent_notes = serializers.CharField(required=False, allow_blank=True)
    receipt_url = serializers.CharField(required=False, allow_blank=True)


class DepositRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepositRequest
        fields = [
            'uuid', 'amount_local', 'currency_code', 'exchange_rate',
            'amount_usd', 'status', 'agent_notes', 'tenant_notes',
            'receipt_url', 'submitted_at', 'reviewed_at'
        ]


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            'uuid', 'type', 'amount_usd', 'balance_before_usd',
            'balance_after_usd', 'notes', 'created_at'
        ]
