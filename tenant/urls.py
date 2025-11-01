from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('agents', views.AgentViewSet, basename='agent')
router.register('products', views.ProductViewSet, basename='product')
router.register('packages', views.PackageViewSet, basename='package')
router.register('price-groups', views.PriceGroupViewSet, basename='price-group')
router.register('currencies', views.TenantCurrencyViewSet, basename='currency')
router.register('providers', views.ProviderViewSet, basename='provider')
router.register('package-routing', views.PackageRoutingViewSet, basename='package-routing')
router.register('deposit-requests', views.DepositRequestViewSet, basename='deposit-request')
router.register('orders', views.OrderViewSet, basename='order')

urlpatterns = [
    path('auth/login', views.login, name='tenant-login'),
    path('library/products', views.global_products, name='global-products'),
    path('library/import', views.import_product, name='import-product'),
    path('', include(router.urls)),
]
