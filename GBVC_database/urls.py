from django.urls import path, re_path
from django.urls import path
from django.urls import path, re_path
from django.views.decorators.csrf import csrf_exempt
from . import views, views_dash
from django.contrib.auth import views as auth_views
from .views import (
    BusinessRegistrationView,
    StartNewReportView,
    ProductionDataListView
)

from .analytics import (
    analytics_dashboard,
    analytics_api_overview,
    analytics_api_crop_farming,
    analytics_api_charcoal,
    analytics_api_firewood,
    analytics_api_bush_clearing,
    
    analytics_api_land_restoration,
    analytics_api_livestock,
    analytics_api_briquette,
    analytics_api_biochar,
    analytics_api_herbicide,
    analytics_api_herbicide_detailed,
)
import GBVC_database.views_dash as views_dash
from . import views
app_name = 'GBVC_database'

urlpatterns = [
    
    # Main production data form (entry point)
    path('', views.ProductionDataView.as_view(), name='production_data_form'),
    
    
    # AJAX endpoint to get businesses by province
    path('get-businesses/', views.GetBusinessesView.as_view(), name='get_businesses'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='registration/logout.html', next_page='GBVC_database:login', http_method_names=['get', 'post']), name='logout'),
    path('register/', BusinessRegistrationView.as_view(), name='register'),
    path('start-new-report/', StartNewReportView.as_view(), name='start_new_report'),
    path('business-edit/', views.BusinessEditView.as_view(), name='business_edit'),


    # Success page after form submission
    path('success/', views.production_data_success, name='production_data_success'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    
    


    # Reports management
    path('reports/', views.ProductionDataListView.as_view(), name='previous_reports'),
    path('reports/<int:report_id>/', views.report_detail, name='report_detail'),
    path('reports/<int:report_id>/edit/', views.edit_report, name='edit_report'),
    
    
    # Agreement management
    path('agreements/check/', views.check_agreements, name='check_agreements'),
    path('agreements/accept/', views.accept_agreement, name='accept_agreement'),
    path('agreements/accept-all/', views.accept_all_agreements, name='accept_all_agreements'),
    path('agreements/status/', views.agreement_status, name='agreement_status'),
    

   path('agreements/modal/', views.agreement_modal_view, name='agreement_modal'),   
   # urls.py
   path('api/get-ip/', views.get_user_ip, name='get_user_ip'),


    # Analytics dashboard
    path("analytics/", analytics_dashboard, name="analytics_dashboard"),
    
    # Analytics API endpoints
    path("analytics/api/overview/", analytics_api_overview, name="analytics_api_overview"),
    path("analytics/api/crop-farming/", analytics_api_crop_farming, name="analytics_api_crop_farming"),
    path("analytics/api/charcoal/", analytics_api_charcoal, name="analytics_api_charcoal"),
    path("analytics/api/firewood/", analytics_api_firewood, name="analytics_api_firewood"),
    path("analytics/api/bush-clearing/", analytics_api_bush_clearing, name="analytics_api_bush_clearing"),
    path("analytics/api/land-restoration/", analytics_api_land_restoration, name="analytics_api_land_restoration"),
    path("analytics/api/livestock/", analytics_api_livestock, name="analytics_api_livestock"),
    path("analytics/api/briquette/", analytics_api_briquette, name="analytics_api_briquette"),
    path("analytics/api/biochar/", analytics_api_biochar, name="analytics_api_biochar"),
    path("analytics/api/herbicide/", analytics_api_herbicide, name="analytics_api_herbicide"),
    path("analytics/api/herbicide-detailed/", analytics_api_herbicide_detailed, name="analytics_api_herbicide_detailed"),

    # Superuser Management URLs
    path('admin/dashboard/', views.SuperuserDashboardView.as_view(), name='superuser_dashboard'),
    path('admin/businesses/', views.BusinessManagementView.as_view(), name='business_management'),
    path('admin/businesses/<int:pk>/edit/', views.BusinessEditView.as_view(), name='business_edit'),
    path('admin/businesses/<int:pk>/toggle/', views.toggle_business_status, name='toggle_business_status'),
    
    path('admin/production/', views.ProductionDataManagementView.as_view(), name='production_management'),
    path('admin/production/<int:pk>/', views.ProductionDataDetailView.as_view(), name='production_detail_admin'),
    path('admin/production/<int:pk>/delete/', views.delete_production_report, name='delete_production_report'),
    path('admin/production/bulk/', views.bulk_operations, name='bulk_operations'),
    
    
    # Analytics API Endpoints (existing - just ensure they're accessible)
    path('admin/api/overview/', views.analytics_api_overview, name='analytics_api_overview'),
    path('admin/api/crop-farming/', views.analytics_api_crop_farming, name='analytics_api_crop_farming'),
    path('admin/api/charcoal/', views.analytics_api_charcoal, name='analytics_api_charcoal'),
    path('admin/api/herbicide/', views.analytics_api_herbicide, name='analytics_api_herbicide'),
    path('admin/api/land-restoration/', views.analytics_api_land_restoration, name='analytics_api_land_restoration'),
    path('admin/api/firewood/', views.analytics_api_firewood, name='analytics_api_firewood'),
    path('admin/api/livestock/', views.analytics_api_livestock, name='analytics_api_livestock'),
    path('admin/api/bush-clearing/', views.analytics_api_bush_clearing, name='analytics_api_bush_clearing'),
    path('admin/api/briquette/', views.analytics_api_briquette, name='analytics_api_briquette'),
    path('admin/api/biochar/', views.analytics_api_biochar, name='analytics_api_biochar'),
    
    path('admin/analytics/', views.analytics_dashboard, name='system_analytics'),
    path('admin/export/', views.export_all_data, name='export_all_data'),
    path('analytics/dash/', views_dash.dash_app_view, name='dash_analytics_root'),
    path('admin/backup/', views.backup_dashboard, name='backup_dashboard'),
    path('admin/backup/download/', views.download_database_backup, name='download_backup'),

    


    path('profile/edit/', views.BusinessUpdateView.as_view(), name='business_edit'),
    
    # Password Change
    path('profile/password/', views.BusinessPasswordChangeView.as_view(), name='password_change'),
    
    # Admin: Edit any business (staff only)
    path('business/<int:pk>/edit/', views.AdminBusinessUpdateView.as_view(), name='admin_business_edit'),
    path('analytics/dash/', views_dash.dash_app_view, name='dash_analytics'),

    # Dash internal routes (NO authentication required for assets to load)
    
    re_path(
        r'^_reload-hash',
        csrf_exempt(views_dash.dash_assets_view),
        name='dash_reload'
    ),
    re_path(
        r'^_favicon\.ico',
        csrf_exempt(views_dash.dash_assets_view),
        name='dash_favicon'
    ),
    #
    ## Catch-all for other Dash routes (with auth)
    re_path(
        r'^analytics/dash/(?P<path>.*)$',
        views_dash.dash_app_view,
        name='dash_analytics_path'
    ),
    re_path(r'^_dash-component-suites/(?P<path>.*)$', views_dash.dash_assets_view, name='dash_assets'),
    re_path(r'^_dash-layout$', views_dash.dash_assets_view, name='dash_layout'),
    re_path(r'^_dash-dependencies$', views_dash.dash_assets_view, name='dash_dependencies'),
    re_path(r'^_dash-update-component$', views_dash.dash_assets_view, name='dash_update'),
    re_path(r'^_reload-hash$', views_dash.dash_assets_view, name='dash_reload_hash'),
    
    # Dash Analytics app (authentication required)
    path('analytics/dash/', views_dash.dash_app_view, name='dash_analytics_root'),
    re_path(r'^analytics/dash/(?P<path>.*)$', views_dash.dash_app_view, name='dash_analytics'),
    
    
    # Data export
    path('analytics/export/', views.analytics_export, name='analytics_export'),
    
    # Individual dashboard sections (if you want separate pages)
    #path('analytics/charcoal/', views.charcoal_dashboard, name='charcoal_dashboard'),
    #path('analytics/crop-farming/', views.crop_farming_dashboard, name='crop_farming_dashboard'),
]
