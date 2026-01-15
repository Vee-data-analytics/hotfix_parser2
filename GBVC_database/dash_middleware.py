"""
Django middleware to serve Dash app.
"""

import logging
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.serving import run_simple

logger = logging.getLogger(__name__)


class DashAppView(View):
    """
    Django view that serves the Dash app.
    """
    
    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def get(self, request, *args, **kwargs):
        """Handle GET requests."""
        from GBVC_database.app import server as dash_server
        
        # Store Django user info in environ for Dash to access
        request.environ['HTTP_X_DJANGO_USER_ID'] = str(request.user.id)
        request.environ['HTTP_X_DJANGO_USER_EMAIL'] = getattr(request.user, 'email', '')
        request.environ['HTTP_X_DJANGO_IS_ADMIN'] = str(request.user.is_staff or request.user.is_superuser)
        
        if hasattr(request.user, 'name'):
            request.environ['HTTP_X_DJANGO_BUSINESS_NAME'] = request.user.name
            request.environ['HTTP_X_DJANGO_COHORT'] = request.user.cohort_name or ''
            request.environ['HTTP_X_DJANGO_PROVINCE'] = request.user.province or ''
        
        # Create WSGI environ
        environ = request.environ
        
        # Call Dash app
        try:
            response_data = []
            def start_response(status, headers):
                response_data.append((status, headers))
            
            app_iter = dash_server(environ, start_response)
            
            if response_data:
                status, headers = response_data[0]
                status_code = int(status.split(' ')[0])
                
                response = HttpResponse(
                    b''.join(app_iter),
                    status=status_code
                )
                
                for header, value in headers:
                    response[header] = value
                
                return response
            
        except Exception as e:
            logger.error(f"Error serving Dash app: {e}", exc_info=True)
            return HttpResponse(
                f"Error loading dashboard: {str(e)}",
                status=500
            )
    
    def post(self, request, *args, **kwargs):
        """Handle POST requests (for Dash callbacks)."""
        return self.get(request, *args, **kwargs)