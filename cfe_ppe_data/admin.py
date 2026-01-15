from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import PPESession, PPEParticipant, PPEEvaluationBugdetingBasics
from .resources import  PPEDataResource



@admin.register(PPESession)
class PPESessionAdmin(ImportExportModelAdmin):

    """
    Admin interface for PPE Sessions with import/export functionality
    """

    list_display = ['session_number', 'programe_name', 'date', 'client', 'trainer_name']
    list_filter = ['client', 'date']
    search_fields = ['session_number', 'trainer_name']
    raw_id_fields = ['registration_session', 'client']


@admin.register(PPEParticipant)
class PPEParticipantAdmin(ImportExportModelAdmin):
    
    """
    Admin interface for PPE Participants with import/export functionality
    """
    resource_class = PPEDataResource
    list_display = ['first_name', 'surname', 'ppe_session', 'gender', 'province']
    list_filter = ['gender', 'province', 'employment_status']
    search_fields = ['first_name', 'surname', 'email']
    raw_id_fields = ['ppe_session', 'registration_participant']


@admin.register(PPEEvaluationBugdetingBasics)
class PPEEvaluationBugdetingBasicsAdmin(ImportExportModelAdmin):

    """
    Admin interface for PPE Evaluations with import/export functionality
    """

    list_display = ['participant']
    raw_id_fields = ['participant']