from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from import_export.formats import base_formats

from .models import Trainer
from .resources import TrainerResource, YesNoBooleanWidget


class TrainerAdmin(ImportExportModelAdmin):
    """
    Admin configuration for Trainer model with import/export functionality
    """
    resource_class = TrainerResource
    
    # List display configuration
    list_display = ('get_full_name', 'email', 'region', 'active', 'blacklisted', 'can_do_digital_training')
    list_filter = ('active', 'blacklisted', 'region', 'can_do_digital_training', 'willing_to_travel')
    search_fields = ('name', 'surname', 'email', 'region', 'town_municipality')
    
    # Form fieldsets for better organization
    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'surname', 'email', 'contact_number', 'gender')
        }),
        ('Location', {
            'fields': ('region', 'town_municipality', 'area_type')
        }),
        ('Status', {
            'fields': ('active', 'blacklisted')
        }),
        ('Experience & Qualifications', {
            'fields': ('start_year', 'tenure_with_avo', 'average_years_experience', 
                      'qualification_status', 'coaching_experience', 'languages')
        }),
        ('Business Information', {
            'fields': ('business_name',)
        }),
        ('Preferences & Capabilities', {
            'fields': ('can_do_digital_training', 'willing_to_travel', 'service_offering_suitability')
        }),
    )
    
    # Dynamically add program-specific fieldsets
    program_fields = []
    for field in Trainer._meta.fields:
        if field.name.startswith('program_'):
            program_fields.append(field.name)
            
    if program_fields:
        fieldsets = fieldsets + (
            ('Programs & Modules', {
                'fields': program_fields,
                'classes': ('collapse',)
            }),
        )
    
    # Import/Export configuration
    formats = [base_formats.CSV, base_formats.XLSX]
    
    def get_import_formats(self):
        """
        Returns available import formats
        """
        return [f for f in self.formats if f().can_import()]
        
    def get_export_formats(self):
        """
        Returns available export formats
        """
        return [f for f in self.formats if f().can_export()]
        
    def get_full_name(self, obj):
        """
        Display full name in admin
        """
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'


# Register admin classes
admin.site.register(Trainer, TrainerAdmin)


# Helper functions for data import preprocessing

def clean_trainer_data(dataset):
    """
    Preprocesses trainer data from Excel/CSV before import
    
    Args:
        dataset: TabLib Dataset containing import data
    
    Returns:
        TabLib Dataset with cleaned data
    """
    # Create a new dataset with standardized headers
    for i, row in enumerate(dataset.dict):
        # Strip whitespace from string values
        for key, value in row.items():
            if isinstance(value, str):
                row[key] = value.strip()
        
        # Standardize boolean fields using YesNoBooleanWidget
        boolean_fields = [
            'Active', 'Blacklisted', 'Can do digital training?', 'Willing to travel'
        ]
        boolean_widget = YesNoBooleanWidget()
        
        for field in boolean_fields:
            if field in row:
                row[field] = 'Yes' if boolean_widget.clean(row[field]) else 'No'
                
        # Standardize program fields
        program_fields = [k for k in row.keys() if k.startswith('Money Modular-') or 
                         k in ['Money fo\' Sho', 'COVID-19 Safety', 'AgriSim', 'Team Business']]
                         
        for field in program_fields:
            if field in row:
                row[field] = 'Yes' if boolean_widget.clean(row[field]) else 'No'
    
    return dataset


def get_trainer_by_name(name_string):
    """
    Helper function to find a trainer by name components
    
    Args:
        name_string: String containing name to search (can be full name or partial)
    
    Returns:
        Trainer object if found, None otherwise
    """
    if not name_string:
        return None
        
    name_string = name_string.strip()
    
    # Try to split into first name and surname
    name_parts = name_string.split(' ', 1)
    first_name = name_parts[0] if len(name_parts) > 0 else ''
    surname = name_parts[1] if len(name_parts) > 1 else ''
    
    # Search strategies in order of precision
    trainer = None
    try:
        # 1. Exact match on full name
        trainer = Trainer.objects.filter(name__iexact=name_string).first()
        
        # 2. Match on name and surname
        if not trainer and surname:
            trainer = Trainer.objects.filter(
                name__iexact=first_name,
                surname__iexact=surname
            ).first()
        
        # 3. Match on reversed name and surname
        if not trainer and surname:
            trainer = Trainer.objects.filter(
                name__iexact=surname,
                surname__iexact=first_name
            ).first()
            
        # 4. Partial match on first name
        if not trainer:
            trainer = Trainer.objects.filter(name__icontains=first_name).first()
            
    except Exception:
        pass
        
    return trainer