from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.contrib.auth.hashers import make_password, check_password
from decimal import Decimal
import random
import string


def generate_uuid(prefix):
    """Generate UUID in format: wtn-{prefix}-{6_random_chars}"""
    chars = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"wtn-{prefix}-{chars}"


class SuperAdminManager(BaseUserManager):
    def create_superuser(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.is_active = True
        user.save(using=self._db)
        return user


class SuperAdmin(AbstractBaseUser):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    display_name = models.CharField(max_length=255, blank=True)
    full_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SuperAdminManager()
    USERNAME_FIELD = 'email'
    
    class Meta:
        db_table = 'super_admins'

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('admin')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class Tenant(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant_code = models.CharField(max_length=12, unique=True)
    display_name = models.CharField(max_length=255, blank=True)
    tenant_name = models.CharField(max_length=255)
    subdomain = models.CharField(max_length=255, unique=True)
    owner_email = models.EmailField(blank=True)
    owner_phone = models.CharField(max_length=50, blank=True)
    password_hash = models.CharField(max_length=255)
    balance_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    subscription_price_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('50.000'))
    subscription_start_date = models.DateTimeField(null=True, blank=True)
    subscription_end_date = models.DateTimeField(null=True, blank=True)
    subscription_status = models.CharField(max_length=20, default='active')
    grace_period_end = models.DateTimeField(null=True, blank=True)
    docs_json = models.JSONField(null=True, blank=True)
    default_language = models.CharField(max_length=10, default='ar')
    is_internal_provider = models.BooleanField(default=False)
    logo_url = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=20, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tenants'

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('tenant')
        super().save(*args, **kwargs)
    
    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return self.tenant_name


class TenantCurrency(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    display_name = models.CharField(max_length=255, blank=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='currencies')
    currency_code = models.CharField(max_length=10)
    currency_symbol = models.CharField(max_length=10)
    rate_to_usd = models.DecimalField(max_digits=18, decimal_places=6)
    is_default_for_agents = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tenant_currencies'
        unique_together = [['tenant', 'currency_code']]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('currency')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.currency_code} ({self.tenant.tenant_name})"


class PriceGroup(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='price_groups')
    group_name = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)
    tier_icon = models.CharField(max_length=50, blank=True)
    tier_color = models.CharField(max_length=50, blank=True)
    target_sales_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    next_tier = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='previous_tiers')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'price_groups'
        unique_together = [['tenant', 'group_name']]

    def __str__(self):
        return f"{self.group_name} ({self.tenant.tenant_name})"


class Agent(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    display_name = models.CharField(max_length=255, blank=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='agents')
    name = models.CharField(max_length=255)
    phone_e164 = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    password_hash = models.CharField(max_length=255)
    preferred_currency = models.ForeignKey(TenantCurrency, on_delete=models.SET_NULL, null=True, blank=True, related_name='agents')
    preferred_language = models.CharField(max_length=10, default='ar')
    price_group = models.ForeignKey(PriceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='agents')
    current_month_sales_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    last_tier_update = models.DateTimeField(null=True, blank=True)
    balance_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    overdraft_limit_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    is_internal_account = models.BooleanField(default=False)
    status = models.CharField(max_length=20, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agents'

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('agent')
        super().save(*args, **kwargs)
    
    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return f"{self.name} ({self.tenant.tenant_name})"


class GlobalProduct(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    product_code = models.CharField(max_length=100, unique=True)
    product_name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    image_url = models.CharField(max_length=500, blank=True)
    icon_url = models.CharField(max_length=500, blank=True)
    suggested_capital_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'global_products'

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('product')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.product_name


class GlobalPackageLinkNumber(models.Model):
    global_product = models.ForeignKey(GlobalProduct, on_delete=models.CASCADE, related_name='link_numbers')
    link_number = models.IntegerField()
    is_counter = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'global_package_link_numbers'
        unique_together = [['global_product', 'link_number']]

    def __str__(self):
        return f"{self.global_product.product_name} - {self.link_number}"


class GlobalPackage(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    global_product = models.ForeignKey(GlobalProduct, on_delete=models.CASCADE, related_name='packages')
    package_link_number = models.IntegerField()
    package_name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    suggested_price_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    is_counter = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'global_packages'
        unique_together = [['global_product', 'package_link_number']]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('package')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.package_name}"


class Product(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='products')
    global_product = models.ForeignKey(GlobalProduct, on_delete=models.CASCADE, related_name='tenant_products')
    display_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    image_url = models.CharField(max_length=500, blank=True)
    uses_custom_image = models.BooleanField(default=False)
    supports_codes = models.BooleanField(default=False)
    counter_enabled = models.BooleanField(default=False)
    counter_unit_price_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    counter_min_quantity = models.IntegerField(null=True, blank=True)
    counter_max_quantity = models.IntegerField(null=True, blank=True)
    counter_decimal_precision = models.IntegerField(default=2)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'products'
        unique_together = [['tenant', 'global_product']]
        indexes = [
            models.Index(fields=['tenant', 'is_active']),
        ]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('product')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name} ({self.tenant.tenant_name})"


class Package(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='packages')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='packages')
    global_package = models.ForeignKey(GlobalPackage, on_delete=models.SET_NULL, null=True, blank=True, related_name='tenant_packages')
    package_link_number = models.IntegerField()
    display_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    capital_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    is_counter = models.BooleanField(default=False)
    unit_price_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    min_quantity = models.IntegerField(null=True, blank=True)
    max_quantity = models.IntegerField(null=True, blank=True)
    decimal_precision = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'packages'
        unique_together = [['tenant', 'product', 'package_link_number']]
        indexes = [
            models.Index(fields=['product', 'is_active']),
            models.Index(fields=['product', 'is_counter']),
        ]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('package')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name}"


class PackagePrice(models.Model):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='prices')
    price_group = models.ForeignKey(PriceGroup, on_delete=models.CASCADE, related_name='package_prices')
    price_usd = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal('0.000'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'package_prices'
        unique_together = [['package', 'price_group']]

    def __str__(self):
        return f"{self.package.display_name} - {self.price_group.group_name}: ${self.price_usd}"


class Order(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    order_number = models.CharField(max_length=50, unique=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='orders')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='orders')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='orders')
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='orders')
    package_link_number = models.IntegerField()
    cost_usd = models.DecimalField(max_digits=18, decimal_places=3)
    price_usd = models.DecimalField(max_digits=18, decimal_places=3)
    profit_usd = models.DecimalField(max_digits=18, decimal_places=3)
    agent_currency = models.ForeignKey(TenantCurrency, on_delete=models.CASCADE, related_name='orders')
    price_local = models.DecimalField(max_digits=18, decimal_places=3)
    exchange_rate = models.DecimalField(max_digits=18, decimal_places=6)
    price_group = models.ForeignKey(PriceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    customer_price_local = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    customer_profit_local = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    quantity = models.IntegerField(null=True, blank=True)
    unit_price_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    unit_cost_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    parent_order = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='child_orders')
    routing_level = models.IntegerField(default=1)
    customer_data = models.JSONField(null=True, blank=True)
    provider_response = models.JSONField(null=True, blank=True)
    source = models.CharField(max_length=20, default='web')
    order_uuid = models.CharField(max_length=36, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, default='pending')
    error_message = models.TextField(blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        indexes = [
            models.Index(fields=['tenant', 'created_at']),
            models.Index(fields=['agent', 'created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['parent_order']),
        ]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('order')
        if not self.order_number:
            import time
            self.order_number = f"ORD-{int(time.time())}-{random.randint(1000, 9999)}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order_number}"


class Transaction(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='transactions')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, null=True, blank=True, related_name='transactions')
    type = models.CharField(max_length=20)
    amount_usd = models.DecimalField(max_digits=18, decimal_places=3)
    balance_before_usd = models.DecimalField(max_digits=18, decimal_places=3)
    balance_after_usd = models.DecimalField(max_digits=18, decimal_places=3)
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.IntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by_type = models.CharField(max_length=20, blank=True)
    created_by_id = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transactions'
        indexes = [
            models.Index(fields=['tenant', 'created_at']),
            models.Index(fields=['agent', 'created_at']),
            models.Index(fields=['reference_type', 'reference_id']),
        ]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('transaction')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.type} - ${self.amount_usd}"


class Provider(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='providers')
    provider_type = models.CharField(max_length=50)
    display_name = models.CharField(max_length=255)
    base_url = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    config_json = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'providers'

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('provider')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name} ({self.provider_type})"


class PackageRouting(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='package_routings')
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='routings')
    provider_a_type = models.CharField(max_length=50, default='manual')
    provider_a = models.ForeignKey(Provider, on_delete=models.SET_NULL, null=True, blank=True, related_name='routing_a')
    provider_b_type = models.CharField(max_length=50, default='closed')
    provider_b = models.ForeignKey(Provider, on_delete=models.SET_NULL, null=True, blank=True, related_name='routing_b')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'package_routing'
        unique_together = [['tenant', 'package']]

    def __str__(self):
        return f"{self.package.display_name} routing"


class DepositRequest(models.Model):
    uuid = models.CharField(max_length=20, unique=True, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='deposit_requests')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='deposit_requests')
    amount_local = models.DecimalField(max_digits=18, decimal_places=3)
    currency_code = models.CharField(max_length=10)
    exchange_rate = models.DecimalField(max_digits=18, decimal_places=6)
    amount_usd = models.DecimalField(max_digits=18, decimal_places=3)
    status = models.CharField(max_length=20, default='pending')
    agent_notes = models.TextField(blank=True)
    tenant_notes = models.TextField(blank=True)
    receipt_url = models.CharField(max_length=500, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    transaction = models.ForeignKey(Transaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='deposit_requests')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'deposit_requests'
        indexes = [
            models.Index(fields=['tenant', 'status', 'created_at']),
            models.Index(fields=['agent', 'created_at']),
            models.Index(fields=['status']),
        ]

    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = generate_uuid('deposit')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Deposit {self.uuid} - {self.agent.name}"


class AgentTierHistory(models.Model):
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='tier_history')
    old_price_group = models.ForeignKey(PriceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='old_tier_history')
    new_price_group = models.ForeignKey(PriceGroup, on_delete=models.CASCADE, related_name='new_tier_history')
    sales_amount_usd = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    month_year = models.CharField(max_length=20, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_tier_history'
        indexes = [
            models.Index(fields=['agent', 'changed_at']),
        ]

    def __str__(self):
        return f"{self.agent.name} tier change"


class StockCode(models.Model):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='stock_codes')
    code = models.CharField(max_length=500)
    status = models.CharField(max_length=20, default='available')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_codes')
    expiry_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'stock_codes'
        indexes = [
            models.Index(fields=['package', 'status']),
        ]

    def __str__(self):
        return f"Stock code for {self.package.display_name}"
