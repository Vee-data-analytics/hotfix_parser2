from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Trainer
from .resources import TrainerResource


@admin.register(Trainer)
class TrainerAdmin(ImportExportModelAdmin):
    resource_class = TrainerResource
    list_display = ('name', 'surname', 'email', 'region', 'active', 'count_programs')
    list_filter = ('active', 'blacklisted', 'region', 'can_do_digital_training', 'willing_to_travel')
    search_fields = ('name', 'surname', 'email', 'contact_number')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'surname', 'email', 'contact_number')
        }),
        ('Location', {
            'fields': ('region', 'town_municipality', 'area_type')
        }),
        ('Demographics', {
            'fields': ('gender',)
        }),
        ('Status', {
            'fields': ('active', 'blacklisted')
        }),
        ('Experience', {
            'fields': ('start_year', 'tenure_with_avo', 'average_years_experience', 
                      'qualification_status', 'coaching_experience', 'languages')
        }),
        ('Business', {
            'fields': ('business_name',)
        }),
        ('Preferences', {
            'fields': ('can_do_digital_training', 'willing_to_travel', 'service_offering_suitability')
        }),
        ('Money Fo Sho Modules', {
            'classes': ('collapse',),
            'fields': (
                'program_money_fo_sho',
                'program_money_mod_1', 'program_money_mod_2', 'program_money_mod_3', 
                'program_money_mod_4', 'program_money_mod_5', 'program_money_mod_6', 
                'program_money_mod_7', 'program_money_mod_8', 'program_money_mod_9', 
                'program_money_mod_10', 'program_money_mod_11', 'program_money_mod_12', 
                'program_money_mod_13'
            )
        }),
        ('Other Programs', {
            'classes': ('collapse',),
            'fields': (
                'program_covid19_safety', 'program_agrisim', 'program_team_business',
                'program_mindset_anchor_client', 'program_business_acumen', 'program_business_fit',
                'program_gearing_for_growth', 'program_imvelo_yethu', 'program_hollard_streetwise',
                'program_abalobi', 'program_absa', 'program_seeds_for_growth',
                'program_seed_sessions', 'program_coronation_mfs', 'program_dyl',
                'program_sanlam_mfs', 'program_hollard_mfs', 'program_reel_gardening',
                'program_ikhaya_fo_sho', 'program_umastandi', 'program_gyaj',
                'program_working_for_water', 'program_whatsapp_covid', 'program_metropolitan_kickstarz',
                'program_budgeting_basics', 'program_money_online'
            )
        }),
    )
    readonly_fields = ('created_at', 'updated_at')

    