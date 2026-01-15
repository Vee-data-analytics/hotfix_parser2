from django.shortcuts import redirect
from django.urls import reverse
from django.http import JsonResponse
from .models import ServiceProviderAgreement


class AgreementCheckMiddleware:
    """
    Middleware to check if user has signed all agreements
    Redirects to agreement page if not signed
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        
        # URLs that don't require agreement check
        self.exempt_urls = [
            reverse('GBVC_database:login'),
            reverse('GBVC_database:logout'),
            reverse('GBVC_database:accept_agreement'),
            reverse('GBVC_database:accept_all_agreements'),
            reverse('GBVC_database:check_agreements'),
            reverse('GBVC_database:agreement_modal'),
            reverse('GBVC_database:agreement_status'),
            reverse('GBVC_database:get_user_ip'),
            
            
            '/_dash-component-suites/',
            '/_dash-dependencies',
            '/_dash-layout',
            '/_dash-update-component',
            '/_reload-hash',
            
            '/admin/',
            '/static/',
            '/media/',
        ]
        
        # Dash internal routes (these need CSRF exemption too)
        self.dash_internal_prefixes = [
            '/green-business/analytics/dash/_dash-',
            '/green-business/analytics/dash/_reload-hash',
        ]
    
    def __call__(self, request):
        if request.user.is_authenticated:
            path = request.path
            path_without_slash = path.rstrip('/')
            
            # Check if it's a Dash internal route
            is_dash_internal = any(
                path.startswith(prefix) for prefix in self.dash_internal_prefixes
            )
            
            is_exempt = is_dash_internal or any(
                path.startswith(url) or 
                path_without_slash.startswith(url.rstrip('/')) or
                path == url or
                path_without_slash == url.rstrip('/')
                for url in self.exempt_urls
            )
            
            if not is_exempt:
                agreement, created = ServiceProviderAgreement.objects.get_or_create(
                    user=request.user
                )
                
                if not agreement.all_agreements_signed:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'redirect': True,
                            'pending_agreements': agreement.pending_agreements
                        }, status=403)
                    
                    request.session['next_url'] = request.get_full_path()
        
        response = self.get_response(request)
        return response