from django.core.management.base import BaseCommand
from django.db import transaction
from decimal import Decimal
from core.models import (
    SuperAdmin, Tenant, TenantCurrency, PriceGroup, Agent,
    GlobalProduct, GlobalPackage, GlobalPackageLinkNumber,
    Product, Package, PackagePrice, Provider
)


class Command(BaseCommand):
    help = 'Seed database with test data for WTN platform'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        with transaction.atomic():
            self.create_super_admin()
            self.create_global_products()
            self.create_tenants()
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))
    
    def create_super_admin(self):
        admin, created = SuperAdmin.objects.get_or_create(
            email='admin@wtn.com',
            defaults={
                'display_name': 'Super Admin',
                'full_name': 'WTN Super Administrator',
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(f'Created Super Admin: {admin.email}')
    
    def create_global_products(self):
        pubg, created = GlobalProduct.objects.get_or_create(
            product_code='PUBG',
            defaults={
                'product_name': 'PUBG Mobile',
                'display_name': 'PUBG Mobile UC',
                'description': 'PUBG Mobile Unknown Cash',
                'suggested_capital_usd': Decimal('10.000'),
                'is_active': True,
                'sort_order': 1,
            }
        )
        
        if created:
            self.stdout.write(f'Created Global Product: {pubg.product_name}')
            
            link_numbers = [60, 325, 660, 1800, 3850]
            for link_num in link_numbers:
                GlobalPackageLinkNumber.objects.create(
                    global_product=pubg,
                    link_number=link_num,
                    is_counter=False,
                    is_active=True
                )
            
            packages_data = [
                (60, 'PUBG 60 UC', Decimal('1.000')),
                (325, 'PUBG 325 UC', Decimal('5.000')),
                (660, 'PUBG 660 UC', Decimal('10.000')),
                (1800, 'PUBG 1800 UC', Decimal('25.000')),
                (3850, 'PUBG 3850 UC', Decimal('50.000')),
            ]
            
            for link_num, name, price in packages_data:
                GlobalPackage.objects.create(
                    global_product=pubg,
                    package_link_number=link_num,
                    package_name=name,
                    display_name=name,
                    suggested_price_usd=price,
                    is_counter=False,
                    is_active=True,
                )
            
            self.stdout.write(f'Created {len(packages_data)} global packages for PUBG')
    
    def create_tenants(self):
        alsham = self.create_tenant(
            'ALSHAM',
            'الشام',
            'alsham',
            'owner@alsham.com',
            'alsham123'
        )
        
        shamtech = self.create_tenant(
            'SHAMTECH',
            'شام تيك',
            'shamtech',
            'owner@shamtech.com',
            'shamtech123'
        )
        
        self.import_products_for_tenant(alsham)
        self.import_products_for_tenant(shamtech)
        
        self.create_agents_for_tenant(alsham)
        self.create_agents_for_tenant(shamtech)
        
        self.create_internal_routing(alsham, shamtech)
    
    def create_tenant(self, code, name, subdomain, email, password):
        tenant, created = Tenant.objects.get_or_create(
            tenant_code=code,
            defaults={
                'tenant_name': name,
                'subdomain': subdomain,
                'owner_email': email,
                'default_language': 'ar',
                'status': 'active',
            }
        )
        
        if created:
            tenant.set_password(password)
            tenant.save()
            self.stdout.write(f'Created Tenant: {tenant.tenant_name}')
            
            TenantCurrency.objects.create(
                tenant=tenant,
                currency_code='USD',
                currency_symbol='$',
                rate_to_usd=Decimal('1.000000'),
                is_default_for_agents=True,
                display_name='US Dollar'
            )
            
            TenantCurrency.objects.create(
                tenant=tenant,
                currency_code='SAR',
                currency_symbol='ر.س',
                rate_to_usd=Decimal('3.750000'),
                is_default_for_agents=False,
                display_name='Saudi Riyal'
            )
            
            default_group = PriceGroup.objects.create(
                tenant=tenant,
                group_name='Default',
                is_default=True,
                tier_icon='user',
                tier_color='gray',
                target_sales_usd=None,
            )
            
            vip1_group = PriceGroup.objects.create(
                tenant=tenant,
                group_name='VIP1',
                is_default=False,
                tier_icon='star',
                tier_color='blue',
                target_sales_usd=Decimal('1000.000'),
            )
            
            vip2_group = PriceGroup.objects.create(
                tenant=tenant,
                group_name='VIP2',
                is_default=False,
                tier_icon='crown',
                tier_color='purple',
                target_sales_usd=Decimal('3000.000'),
            )
            
            gold_group = PriceGroup.objects.create(
                tenant=tenant,
                group_name='Gold',
                is_default=False,
                tier_icon='trophy',
                tier_color='gold',
                target_sales_usd=Decimal('5000.000'),
            )
            
            default_group.next_tier = vip1_group
            default_group.save()
            vip1_group.next_tier = vip2_group
            vip1_group.save()
            vip2_group.next_tier = gold_group
            vip2_group.save()
            
            self.stdout.write(f'Created price groups for {tenant.tenant_name}')
        
        return tenant
    
    def import_products_for_tenant(self, tenant):
        global_products = GlobalProduct.objects.filter(is_active=True)
        price_groups = PriceGroup.objects.filter(tenant=tenant)
        
        for global_product in global_products:
            product, created = Product.objects.get_or_create(
                tenant=tenant,
                global_product=global_product,
                defaults={
                    'display_name': global_product.product_name,
                    'description': global_product.description,
                    'image_url': global_product.image_url,
                    'is_active': True,
                    'sort_order': global_product.sort_order,
                }
            )
            
            if created:
                global_packages = GlobalPackage.objects.filter(global_product=global_product, is_active=True)
                
                for global_package in global_packages:
                    package = Package.objects.create(
                        tenant=tenant,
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
                    
                    for i, price_group in enumerate(price_groups):
                        discount = Decimal('0.94') if i == 1 else Decimal('0.88') if i == 2 else Decimal('0.80') if i == 3 else Decimal('1.00')
                        price = (global_package.suggested_price_usd or Decimal('0.000')) * discount
                        
                        PackagePrice.objects.create(
                            package=package,
                            price_group=price_group,
                            price_usd=price,
                        )
                
                self.stdout.write(f'Imported {global_product.product_name} for {tenant.tenant_name}')
    
    def create_agents_for_tenant(self, tenant):
        default_group = PriceGroup.objects.filter(tenant=tenant, is_default=True).first()
        currency = TenantCurrency.objects.filter(tenant=tenant, currency_code='USD').first()
        
        agent1, created = Agent.objects.get_or_create(
            tenant=tenant,
            email=f'agent1@{tenant.subdomain}.com',
            defaults={
                'name': f'Agent 1 - {tenant.tenant_name}',
                'phone_e164': '+966501234567',
                'preferred_currency': currency,
                'preferred_language': 'ar',
                'price_group': default_group,
                'balance_usd': Decimal('100.000'),
                'overdraft_limit_usd': Decimal('50.000'),
                'status': 'active',
            }
        )
        
        if created:
            agent1.set_password('agent123')
            agent1.save()
            self.stdout.write(f'Created Agent: {agent1.name}')
        
        agent2, created = Agent.objects.get_or_create(
            tenant=tenant,
            email=f'agent2@{tenant.subdomain}.com',
            defaults={
                'name': f'Agent 2 - {tenant.tenant_name}',
                'phone_e164': '+966507654321',
                'preferred_currency': currency,
                'preferred_language': 'ar',
                'price_group': default_group,
                'balance_usd': Decimal('200.000'),
                'overdraft_limit_usd': Decimal('100.000'),
                'status': 'active',
            }
        )
        
        if created:
            agent2.set_password('agent123')
            agent2.save()
            self.stdout.write(f'Created Agent: {agent2.name}')
    
    def create_internal_routing(self, source_tenant, target_tenant):
        internal_agent, created = Agent.objects.get_or_create(
            tenant=target_tenant,
            email=f'internal_{source_tenant.tenant_code.lower()}@{target_tenant.subdomain}.com',
            defaults={
                'name': f'Internal Account for {source_tenant.tenant_name}',
                'preferred_language': 'ar',
                'price_group': PriceGroup.objects.filter(tenant=target_tenant, is_default=True).first(),
                'balance_usd': Decimal('1000.000'),
                'overdraft_limit_usd': Decimal('500.000'),
                'is_internal_account': True,
                'status': 'active',
            }
        )
        
        if created:
            internal_agent.set_password('internal123')
            internal_agent.save()
            
            provider = Provider.objects.create(
                tenant=source_tenant,
                provider_type='internal',
                display_name=f'Internal Provider - {target_tenant.tenant_name}',
                is_active=True,
                config_json={
                    'target_tenant_id': target_tenant.id,
                    'agent_id': internal_agent.id,
                }
            )
            
            self.stdout.write(f'Created internal routing from {source_tenant.tenant_name} to {target_tenant.tenant_name}')
