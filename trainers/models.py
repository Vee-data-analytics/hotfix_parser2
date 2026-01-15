from django.db import models
from phonenumber_field.modelfields import PhoneNumberField

class Trainer(models.Model):
    """
    Comprehensive trainer model used across the platform
    """
    # Basic information
    name = models.CharField(max_length=100, null=True, blank=True)
    surname = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    contact_number = PhoneNumberField(null=True, blank=True)
    
    # Location information
    region = models.CharField(max_length=100, null=True, blank=True)
    town_municipality = models.CharField(max_length=100, null=True, blank=True)
    area_type = models.CharField(max_length=50, null=True, blank=True)
    
    # Demographics
    gender = models.CharField(max_length=20, null=True, blank=True)
    
    # Status flags
    active = models.BooleanField(default=True)
    blacklisted = models.BooleanField(default=False)
    
    # Experience and skills
    start_year = models.IntegerField(null=True, blank=True)
    tenure_with_avo = models.CharField(max_length=50, null=True, blank=True)
    average_years_experience = models.CharField(max_length=50, null=True, blank=True)
    qualification_status = models.CharField(max_length=100, null=True, blank=True)
    coaching_experience = models.TextField(null=True, blank=True)
    languages = models.CharField(max_length=200, null=True, blank=True)
    
    # Business information
    business_name = models.CharField(max_length=100, null=True, blank=True)
    
    # Preferences and capabilities
    can_do_digital_training = models.BooleanField(default=False)
    willing_to_travel = models.BooleanField(default=False)
    service_offering_suitability = models.TextField(null=True, blank=True)
    
    # Program capabilities - Money Fo Sho
    program_money_fo_sho = models.BooleanField(default=False)
    program_money_mod_1 = models.BooleanField(default=False)
    program_money_mod_2 = models.BooleanField(default=False)
    program_money_mod_3 = models.BooleanField(default=False)
    program_money_mod_4 = models.BooleanField(default=False)
    program_money_mod_5 = models.BooleanField(default=False)
    program_money_mod_6 = models.BooleanField(default=False)
    program_money_mod_7 = models.BooleanField(default=False)
    program_money_mod_8 = models.BooleanField(default=False)
    program_money_mod_9 = models.BooleanField(default=False)
    program_money_mod_10 = models.BooleanField(default=False)
    program_money_mod_11 = models.BooleanField(default=False)
    program_money_mod_12 = models.BooleanField(default=False)
    program_money_mod_13 = models.BooleanField(default=False)
    
    # Other programs
    program_covid19_safety = models.BooleanField(default=False)
    program_agrisim = models.BooleanField(default=False)
    program_team_business = models.BooleanField(default=False)
    program_mindset_anchor_client = models.BooleanField(default=False)
    program_business_acumen = models.BooleanField(default=False)
    program_business_fit = models.BooleanField(default=False)
    program_gearing_for_growth = models.BooleanField(default=False)
    program_imvelo_yethu = models.BooleanField(default=False)
    program_hollard_streetwise = models.BooleanField(default=False)
    program_abalobi = models.BooleanField(default=False)
    program_absa = models.BooleanField(default=False)
    program_seeds_for_growth = models.BooleanField(default=False)
    program_seed_sessions = models.BooleanField(default=False)
    program_coronation_mfs = models.BooleanField(default=False)
    program_dyl = models.BooleanField(default=False)
    program_sanlam_mfs = models.BooleanField(default=False)
    program_hollard_mfs = models.BooleanField(default=False)
    program_reel_gardening = models.BooleanField(default=False)
    program_ikhaya_fo_sho = models.BooleanField(default=False)
    program_umastandi = models.BooleanField(default=False)
    program_gyaj = models.BooleanField(default=False)
    program_working_for_water = models.BooleanField(default=False)
    program_whatsapp_covid = models.BooleanField(default=False)
    program_metropolitan_kickstarz = models.BooleanField(default=False)
    program_budgeting_basics = models.BooleanField(default=False)
    program_money_online = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)
    
    def __str__(self):
        return f"{self.name} {self.surname}".strip()
    
    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()
    
    def count_programs(self):
        """Returns the number of programs this trainer is qualified for"""
        program_count = 0
        for field in self._meta.fields:
            if field.name.startswith('program_') and getattr(self, field.name):
                program_count += 1
        return program_count
        
    class Meta:
        app_label = 'trainers'

