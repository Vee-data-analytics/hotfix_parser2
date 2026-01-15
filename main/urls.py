from django.urls import path, reverse_lazy
from django.http import HttpResponseRedirect
from django.conf import settings
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf.urls.static import static
from GBVC_database.models import Business 
from django.contrib.auth import views as auth_views
from django.contrib import messages
#from GBVC_database.views_dash import serve_dash_assets



def main_view(request):
    """
    Main entry point with comprehensive routing logic
    Routes users based on authentication and user type
    Superusers to system dashboard
    Active business users to data capturing dashboard
    Inactive users to holding page

    """
    # Check authentication first
    if not request.user.is_authenticated: 
        return HttpResponseRedirect(reverse_lazy('GBVC_database:login'))
    
    # Route based on user type
    user = request.user
    
    # Superusers get system management dashboard
    if user.is_superuser:
        return HttpResponseRedirect(reverse_lazy('GBVC_database:superuser_dashboard'))
    
    # Staff members (admins) can also access superuser dashboard if needed
    # Uncomment if you want staff to access admin features
    # elif user.is_staff:
    #     return HttpResponseRedirect(reverse_lazy('GBVC_database:superuser_dashboard'))
    
    # Check if user is an active business
    elif hasattr(user, 'is_active') and user.is_active:
        # Active business users go to data capturing dashboard
        return HttpResponseRedirect(reverse_lazy('GBVC_database:dashboard'))
    
    # Inactive users get redirected to a holding page
    else:
        messages.warning(request, "Your account is not active. Please contact support.")
        return HttpResponseRedirect(reverse_lazy('GBVC_database:login'))


urlpatterns = [
    path('admin/', admin.site.urls),
    path('green-business/', include('GBVC_database.urls')),
    path('pwa/', include('pwa.urls')),
    path('', main_view, name='main'),

    re_path(r'^_dash-component-suites/', include('GBVC_database.urls')),
    re_path(r'^_dash-layout', include('GBVC_database.urls')),
    re_path(r'^_dash-dependencies', include('GBVC_database.urls')),
    re_path(r'^_dash-update-component', include('GBVC_database.urls')),
    re_path(r'^_reload-hash', include('GBVC_database.urls')),
    
    
    # Main application routes
    path('green-business/', include('GBVC_database.urls')),

    path('password-reset/', 
         auth_views.PasswordResetView.as_view(
             template_name='registration/password_reset_form.html',
             email_template_name='registration/password_reset_email.html',
             subject_template_name='registration/password_reset_subject.txt'
         ),
         name='password_reset'),
    
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name='registration/password_reset_done.html'
         ),
         name='password_reset_done'),
    
    path('password-reset-confirm/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(
             template_name='registration/password_reset_confirm.html'
         ),
         name='password_reset_confirm'),
    
    path('password-reset-complete/', 
         auth_views.PasswordResetCompleteView.as_view(
             template_name='registration/password_reset_complete.html'
         ),
         name='password_reset_complete'),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
