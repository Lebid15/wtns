from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('tenants', views.TenantViewSet, basename='tenant')
router.register('global-products', views.GlobalProductViewSet, basename='global-product')
router.register('global-packages', views.GlobalPackageViewSet, basename='global-package')

urlpatterns = [
    path('auth/login', views.login, name='super-admin-login'),
    path('', include(router.urls)),
]
