from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
import logging

logger = logging.getLogger(__name__)


@csrf_exempt
def dash_assets_view(request, path=''):
    """
    Serve Dash static assets and internal routes WITHOUT authentication.
    """
    from GBVC_database.app import server as dash_server
    
    # Build the full Dash path
    full_path = request.path
    # Strip Django prefix to get Dash-relative path
    dash_path = full_path.replace('/green-business/analytics/dash', '')
    if not dash_path:
        dash_path = '/'
    
    environ = request.environ.copy()
    environ['PATH_INFO'] = dash_path
    
    response_data = []
    
    def start_response(status, response_headers):
        response_data.append((status, response_headers))
    
    try:
        app_iter = dash_server(environ, start_response)
        
        if response_data:
            status, headers = response_data[0]
            status_code = int(status.split(' ')[0])
            
            response = HttpResponse(
                b''.join(app_iter),
                status=status_code
            )
            
            for header_name, header_value in headers:
                if header_name.lower() != 'content-length':
                    response[header_name] = header_value
            
            return response
        else:
            return HttpResponse("No response from Dash app", status=500)
            
    except Exception as e:
        logger.error(f"Error serving Dash assets: {e}", exc_info=True)
        return HttpResponse(f"Error: {str(e)}", status=500)


@csrf_exempt
@login_required
def dash_app_view(request, path=''):
    """
    Serve the Dash app through Django with authentication.
    """
    from GBVC_database.app import server as dash_server
    
    # Add user context
    request.environ['HTTP_X_DJANGO_USER_ID'] = str(request.user.id)
    request.environ['HTTP_X_DJANGO_IS_ADMIN'] = str(request.user.is_staff or request.user.is_superuser)
    
    if hasattr(request.user, 'name'):
        request.environ['HTTP_X_DJANGO_BUSINESS_NAME'] = request.user.name
        request.environ['HTTP_X_DJANGO_COHORT'] = getattr(request.user, 'cohort_name', '') or ''
        request.environ['HTTP_X_DJANGO_PROVINCE'] = getattr(request.user, 'province', '') or ''
    
    # Build Dash-relative path
    full_path = request.path
    dash_path = full_path.replace('/green-business/analytics/dash', '')
    if not dash_path:
        dash_path = '/'
    
    environ = request.environ.copy()
    environ['PATH_INFO'] = dash_path
    
    response_data = []
    
    def start_response(status, response_headers):
        response_data.append((status, response_headers))
    
    try:
        app_iter = dash_server(environ, start_response)
        
        if response_data:
            status, headers = response_data[0]
            status_code = int(status.split(' ')[0])
            
            response = HttpResponse(
                b''.join(app_iter),
                status=status_code
            )
            
            for header_name, header_value in headers:
                if header_name.lower() != 'content-length':
                    response[header_name] = header_value
            
            return response
        else:
            return HttpResponse("No response from Dash app", status=500)
            
    except Exception as e:
        logger.error(f"Error serving Dash app: {e}", exc_info=True)
        return HttpResponse(
            f"<h1>Dashboard Error</h1><p>Error loading dashboard: {str(e)}</p>",
            status=500
        )