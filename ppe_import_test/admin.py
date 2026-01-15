
from django.contrib import admin

# Register your models here.
from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Participant, TrainingSession, TrainingResponse
from .resource import ParticipantResource, TrainingSessionResource, TrainingResponseResource

@admin.register(Participant)
class ParticipantAdmin(ImportExportModelAdmin):
    resource_class = ParticipantResource
    list_display = ('first_name', 'surname', 'email', 'contact_number', 'gender', 'province', 'employment_status')
    list_filter = ('gender', 'province', 'employment_status', 'south_african_citizen')
    search_fields = ('first_name', 'surname', 'email', 'contact_number')
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'surname', 'email', 'contact_number', 'date_of_birth', 'age', 'gender')
        }),
        ('Demographic Information', {
            'fields': ('ethnicity', 'province', 'monthly_income', 'employment_status', 'south_african_citizen')
        }),
    )

@admin.register(TrainingSession)
class TrainingSessionAdmin(ImportExportModelAdmin):
    resource_class = TrainingSessionResource
    list_display = ('session_number', 'session_date', 'client_name', 'trainer_name')
    list_filter = ('session_date', 'client_name', 'trainer_name')
    search_fields = ('session_number', 'client_name', 'trainer_name')
    date_hierarchy = 'session_date'

@admin.register(TrainingResponse)
class TrainingResponseAdmin(ImportExportModelAdmin):
    resource_class = TrainingResponseResource
    list_display = ('participant', 'session', 'post_begin_saving', 'post_saving_purpose', 'trainer_recommendation_likelihood')
    list_filter = (
        'post_begin_saving', 
        'post_need_definition', 
        'post_snowball_method',
        'post_50_30_20_rule',
        'course_informative',
        'course_new_skills',
        'course_enjoyed_activities',
        'course_important_for_daily_life',
        'trainer_recommendation_likelihood',
        'trainer_explained_well',
        'trainer_made_interesting',
        'trainer_knowledge',
        'trainer_punctuality',
        'trainer_language_clarity'
    )
    search_fields = ('participant__first_name', 'participant__surname', 'session__session_number')
    autocomplete_fields = ('participant', 'session')
    
    fieldsets = (
        ('Session Information', {
            'fields': ('participant', 'session', 'start_time', 'completion_time')
        }),
        ('Pre-Training Knowledge', {
            'fields': ('pre_saving_for_goal', 'pre_budgeting', 'pre_need_definition', 'pre_snowball_method', 'pre_50_30_20_rule')
        }),
        ('Post-Training Knowledge', {
            'fields': ('post_need_definition', 'post_snowball_method', 'post_50_30_20_rule', 'post_begin_saving', 'post_saving_purpose', 'post_begin_budgeting')
        }),
        ('Course Evaluation', {
            'fields': ('course_informative', 'course_new_skills', 'course_enjoyed_activities', 'course_important_for_daily_life')
        }),
        ('Trainer Evaluation', {
            'fields': ('trainer_recommendation_likelihood', 'trainer_explained_well', 'trainer_made_interesting', 'trainer_knowledge', 'trainer_punctuality', 'trainer_language_clarity')
        }),
        ('Additional Information', {
            'fields': ('additional_comments', 'advisor_topics', 'advisor_contact_number', 'advisor_contact_time')
        }),
    )