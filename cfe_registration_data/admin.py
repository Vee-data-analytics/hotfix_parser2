from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Client, Session, Participant, SessionParticipant


from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Client, Participant, Session, SessionParticipant
from .resources import CombinedSessionParticipantResource


# Custom admin site titles
admin.site.site_header = "Avo OIS Management System"
admin.site.site_title = "Avo OIS Admin"
admin.site.index_title = "Simple Data Import"




@admin.register(Client)
class ClientAdmin(ImportExportModelAdmin):
    """Client admin using CombinedSessionParticipantResource for unified import"""
    resource_class = CombinedSessionParticipantResource
    
    list_display = ['name']
    search_fields = ['name']
    
    # Optional: Add custom help text for import
    def get_import_formats(self):
        """Show available import formats"""
        formats = super().get_import_formats()
        return formats
    
    def get_export_formats(self):
        """Show available export formats"""
        formats = super().get_export_formats()
        return formats


@admin.register(Participant)
class ParticipantAdmin(ImportExportModelAdmin):
    """Participant admin using CombinedSessionParticipantResource for unified import"""
    resource_class = CombinedSessionParticipantResource
    
    list_display = ['learner_no', 'name', 'surname', 'dob', 'gender', 'age', 'age_group']
    list_filter = ['gender', 'age_group', 'employment_status', 'education_level']
    search_fields = ['learner_no', 'name', 'surname', 'contact_number']
    readonly_fields = ['id']
    
    # Add fieldsets for better organization
    fieldsets = (
        ('Basic Information', {
            'fields': ('learner_no', 'name', 'surname', 'dob', 'age', 'age_group')
        }),
        ('Demographics', {
            'fields': ('gender', 'ethnic_group')
        }),
        ('Socioeconomic', {
            'fields': ('income', 'employment_status', 'education_level')
        }),
        ('Contact', {
            'fields': ('contact_number',)
        }),
    )


@admin.register(Session)
class SessionAdmin(ImportExportModelAdmin):
    """Session admin using CombinedSessionParticipantResource for unified import"""
    resource_class = CombinedSessionParticipantResource
    
    list_display = ['session_number', 'client', 'date', 'programe_name', 'facilitator_name', 'province', 'municipality']
    list_filter = ['client', 'province', 'municipality', 'date', 'activity_type']
    search_fields = ['session_number', 'facilitator_name', 'programe_name', 'worksite_name']
    date_hierarchy = 'date'
    
    # Add fieldsets for better organization
    fieldsets = (
        ('Session Details', {
            'fields': ('session_number', 'date', 'programe_name', 'client')
        }),
        ('Facilitator Information', {
            'fields': ('facilitator_name', 'facilitator_signature')
        }),
        ('Location', {
            'fields': ('province', 'municipality', 'worksite_name', 'venue', 'u_r')
        }),
        ('Module Information', {
            'fields': ('module_name', 'module_number', 'activity_type')
        }),
    )


@admin.register(SessionParticipant)
class SessionParticipantAdmin(ImportExportModelAdmin):
    """SessionParticipant admin using CombinedSessionParticipantResource for unified import"""
    resource_class = CombinedSessionParticipantResource
    
    
    list_display = ('session', 'participant', 'module_name', 'module_number', 'signature')
    list_filter = ('module_name', 'module_number', 'session__date')
    search_fields = [
        'session__session_number', 
        'participant__learner_no', 
        'participant__name', 
        'participant__surname'
    ]
    raw_id_fields = ['session', 'participant']  # For better performance with large datasets
    
    def get_session_date(self, obj):
        """Display session date in list view"""
        return obj.session.date if obj.session.date else 'No date'
    get_session_date.short_description = 'Session Date'
    get_session_date.admin_order_field = 'session__date'
    
    def get_participant_details(self, obj):
        """Display participant name and learner number"""
        return f"{obj.participant.name} {obj.participant.surname} ({obj.participant.learner_no or 'No learner #'})"
    get_participant_details.short_description = 'Participant Details'
    get_participant_details.admin_order_field = 'participant__name'
    
    # Add fieldsets
    fieldsets = (
        ('Relationship', {
            'fields': ('session', 'participant')
        }),
        ('Participation Details', {
            'fields': ('signature',)
        }),
    )


# Optional: Add a custom admin action for bulk operations
class BulkImportMixin:
    """Mixin to add bulk import functionality"""
    
    def get_actions(self, request):
        """Add custom bulk actions"""
        actions = super().get_actions(request)
        
        # Add bulk import action
        def bulk_import_action(modeladmin, request, queryset):
            # This could redirect to a custom bulk import page
            # For now, just show a message
            modeladmin.message_user(
                request,
                f"Use the Import button above to bulk import {modeladmin.model._meta.verbose_name_plural}. "
                f"The CombinedSessionParticipantResource will handle all related models automatically."
            )
        
        bulk_import_action.short_description = "Bulk import with CombinedResource"
        actions['bulk_import'] = (bulk_import_action, 'bulk_import', bulk_import_action.short_description)
        
        return actions


# Optional: Custom admin site configuration
class CustomAdminSite(admin.AdminSite):
    """Custom admin site with unified import messaging"""
    
    site_header = "Data Management System"
    site_title = "Data Management"
    index_title = "Welcome to the Data Management System"
    
    def index(self, request, extra_context=None):
        """Custom index with import instructions"""
        extra_context = extra_context or {}
        extra_context['import_instructions'] = {
            'title': 'Unified Import System',
            'description': 'All models now use the CombinedSessionParticipantResource for imports. '
                          'This means you can import comprehensive CSV files that contain session, '
                          'participant, and client data all at once.',
            'features': [
                'Automatic Client creation/update',
                'Automatic Session creation/update', 
                'Automatic Participant creation/update',
                'Automatic SessionParticipant relationship creation',
                'Duplicate detection and handling',
                'Comprehensive error reporting'
            ]
        }
        return super().index(request, extra_context)

# Uncomment to use custom admin site:
# admin_site = CustomAdminSite(name='custom_admin')
# admin_site.register(Client, ClientAdmin)
# admin_site.register(Participant, ParticipantAdmin)
# admin_site.register(Session, SessionAdmin)
# admin_site.register(SessionParticipant, SessionParticipantAdmin)


# Usage Instructions (as comments):
"""
IMPORT WORKFLOW RECOMMENDATIONS:

1. For new system setup:
   - First import Clients using ClientResource
   - Then import Sessions using SessionResource 
   - Then import Participants using ParticipantResource
   - Finally create relationships using SessionParticipantResource

2. For ongoing operations:
   - Use the main admin interfaces (Client, Session, Participant, SessionParticipant)
   - Each has multiple resource options for different data quality levels

3. For debugging empty preview issues:
   - Use DebugParticipantResource to see what data is being received
   - Use SimpleParticipantResource for basic testing
   - Use ParticipantResource for full functionality

4. Resource selection guide:
   - Use Simple* resources when you have clean, validated data
   - Use main resources when you need validation and error handling
   - SessionParticipantResource handles complex participant identification

5. File format requirements:
   - participant_identifier can be either:
     * learner_no (if participant has one)
     * name|surname|dob (for participants without learner_no)
   - client_name should match existing client names exactly
   - session_number should be unique across all sessions

6. Troubleshooting empty preview:
   - First try the command line: python manage.py import_excel file.xlsx --model participant --dry-run --verbose
   - If command line works but admin doesn't, use DebugParticipantResource
   - Check that column names in Excel exactly match field names in resource
   - Ensure there are no hidden characters or formatting issues in Excel
"""

# Apply the mixin to all admin classes if you want bulk import actions
# Uncomment the following lines to enable:

# @admin.register(Client)
# class ClientAdmin(BulkImportMixin, ImportExportModelAdmin):
#     # ... rest of the configuration remains the same

# @admin.register(Participant) 
# class ParticipantAdmin(BulkImportMixin, ImportExportModelAdmin):
#     # ... rest of the configuration remains the same

# @admin.register(Session)
# class SessionAdmin(BulkImportMixin, ImportExportModelAdmin):
#     # ... rest of the configuration remains the same

# @admin.register(SessionParticipant)
# class SessionParticipantAdmin(BulkImportMixin, ImportExportModelAdmin):
#     # ... rest of the configuration remains the same
