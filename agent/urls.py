from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('products', views.ProductViewSet, basename='product')
router.register('orders', views.OrderViewSet, basename='order')
router.register('deposit-requests', views.DepositRequestViewSet, basename='deposit-request')
router.register('transactions', views.TransactionViewSet, basename='transaction')

urlpatterns = [
    path('auth/login', views.login, name='agent-login'),
    path('profile', views.profile, name='agent-profile'),
    path('', include(router.urls)),
]
