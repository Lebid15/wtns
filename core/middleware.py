from django.utils.deprecation import MiddlewareMixin
from core.models import Tenant


class TenantMiddleware(MiddlewareMixin):
    def process_request(self, request):
        tenant_host = request.META.get('HTTP_X_TENANT_HOST', '')
        
        if not tenant_host:
            host = request.get_host().split(':')[0]
            if host != 'localhost' and host != '127.0.0.1':
                tenant_host = host
        
        request.tenant = None
        request.tenant_id = None
        
        if tenant_host:
            subdomain = tenant_host.split('.')[0] if '.' in tenant_host else tenant_host
            try:
                tenant = Tenant.objects.get(subdomain=subdomain, status='active')
                request.tenant = tenant
                request.tenant_id = tenant.id
            except Tenant.DoesNotExist:
                pass
        
        return None
