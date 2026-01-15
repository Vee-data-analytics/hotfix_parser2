from import_export import resources, fields
from import_export.widgets import BooleanWidget, CharWidget
from .models import Trainer


class YesNoBooleanWidget(BooleanWidget):
    """
    Custom widget that converts 'Yes'/'No' strings to boolean values
    """
    TRUE_VALUES = ['Yes', 'yes', 'Y', 'y', True, 1, '1']
    FALSE_VALUES = ['No', 'no', 'N', 'n', False, 0, '0', '']

    def clean(self, value, row=None, *args, **kwargs):
        if value in self.TRUE_VALUES:
            return True
        if value in self.FALSE_VALUES:
            return False
        return None


class TrainerResource(resources.ModelResource):
    """Resource for importing Trainer data"""
    
    # Custom field mappings
    name = fields.Field(column_name='Name', attribute='name')
    surname = fields.Field(column_name='Surname', attribute='surname')
    email = fields.Field(column_name='Email Address', attribute='email')
    contact_number = fields.Field(column_name='Contact Number', attribute='contact_number')
    
    # Location information
    region = fields.Field(column_name='Region', attribute='region')
    town_municipality = fields.Field(column_name='Town/ Municipality', attribute='town_municipality')
    area_type = fields.Field(column_name='Rural or Urban', attribute='area_type')
    
    # Demographics
    gender = fields.Field(column_name='Gender', attribute='gender')
    
    # Status flags
    active = fields.Field(column_name='Active', attribute='active', widget=YesNoBooleanWidget())
    blacklisted = fields.Field(column_name='Blacklisted', attribute='blacklisted', widget=YesNoBooleanWidget())
    
    # Experience and skills
    start_year = fields.Field(column_name='Start year with Avo', attribute='start_year')
    tenure_with_avo = fields.Field(column_name='Tenure with Avo', attribute='tenure_with_avo')
    average_years_experience = fields.Field(column_name='Average years experience', attribute='average_years_experience')
    qualification_status = fields.Field(column_name='Qualification/Accreditation Status', attribute='qualification_status')
    coaching_experience = fields.Field(column_name='Coaching experience or qualification', attribute='coaching_experience')
    languages = fields.Field(column_name='Languages', attribute='languages')
    
    # Business information
    business_name = fields.Field(column_name='Business Name', attribute='business_name')
    
    # Preferences and capabilities
    can_do_digital_training = fields.Field(column_name='Can do digital training?', attribute='can_do_digital_training', widget=YesNoBooleanWidget())
    willing_to_travel = fields.Field(column_name='Willing to travel', attribute='willing_to_travel', widget=YesNoBooleanWidget())
    service_offering_suitability = fields.Field(column_name='Service offering suitability', attribute='service_offering_suitability')
    
    # Program capabilities
    program_money_fo_sho = fields.Field(column_name='Money fo\' Sho', attribute='program_money_fo_sho', widget=YesNoBooleanWidget())
    program_money_mod_1 = fields.Field(column_name='Money Modular- Module 1', attribute='program_money_mod_1', widget=YesNoBooleanWidget())
    program_money_mod_2 = fields.Field(column_name='Money Modular- Module 2', attribute='program_money_mod_2', widget=YesNoBooleanWidget())
    program_money_mod_3 = fields.Field(column_name='Money Modular- Module 3', attribute='program_money_mod_3', widget=YesNoBooleanWidget())
    program_money_mod_4 = fields.Field(column_name='Money Modular- Module 4', attribute='program_money_mod_4', widget=YesNoBooleanWidget())
    program_money_mod_5 = fields.Field(column_name='Money Modular- Module 5', attribute='program_money_mod_5', widget=YesNoBooleanWidget())
    program_money_mod_6 = fields.Field(column_name='Money Modular- Module 6', attribute='program_money_mod_6', widget=YesNoBooleanWidget())
    program_money_mod_7 = fields.Field(column_name='Money Modular- Module 7', attribute='program_money_mod_7', widget=YesNoBooleanWidget())
    program_money_mod_8 = fields.Field(column_name='Money Modular- Module 8', attribute='program_money_mod_8', widget=YesNoBooleanWidget())
    program_money_mod_9 = fields.Field(column_name='Money Modular- Module 9', attribute='program_money_mod_9', widget=YesNoBooleanWidget())
    program_money_mod_10 = fields.Field(column_name='Money Modular- Module 10', attribute='program_money_mod_10', widget=YesNoBooleanWidget())
    program_money_mod_11 = fields.Field(column_name='Money Modular- Module 11', attribute='program_money_mod_11', widget=YesNoBooleanWidget())
    program_money_mod_12 = fields.Field(column_name='Money Modular- Module 12', attribute='program_money_mod_12', widget=YesNoBooleanWidget())
    program_money_mod_13 = fields.Field(column_name='Money Modular- Module 13', attribute='program_money_mod_13', widget=YesNoBooleanWidget())
    
    # Other programs
    program_covid19_safety = fields.Field(column_name='COVID-19 Safety', attribute='program_covid19_safety', widget=YesNoBooleanWidget())
    program_agrisim = fields.Field(column_name='AgriSim', attribute='program_agrisim', widget=YesNoBooleanWidget())
    program_team_business = fields.Field(column_name='Team Business', attribute='program_team_business', widget=YesNoBooleanWidget())
    program_mindset_anchor_client = fields.Field(column_name='Mindset the Anchor Client', attribute='program_mindset_anchor_client', widget=YesNoBooleanWidget())
    program_business_acumen = fields.Field(column_name='Business Acumen/Clear to Grow', attribute='program_business_acumen', widget=YesNoBooleanWidget())
    program_business_fit = fields.Field(column_name='Business Fit', attribute='program_business_fit', widget=YesNoBooleanWidget())
    program_gearing_for_growth = fields.Field(column_name='Gearing for Growth', attribute='program_gearing_for_growth', widget=YesNoBooleanWidget())
    program_imvelo_yethu = fields.Field(column_name='Imvelo Yethu', attribute='program_imvelo_yethu', widget=YesNoBooleanWidget())
    program_hollard_streetwise = fields.Field(column_name='Hollard- StreetWise Finance', attribute='program_hollard_streetwise', widget=YesNoBooleanWidget())
    program_abalobi = fields.Field(column_name='Abalobi', attribute='program_abalobi', widget=YesNoBooleanWidget())
    program_absa = fields.Field(column_name='ABSA', attribute='program_absa', widget=YesNoBooleanWidget())
    program_seeds_for_growth = fields.Field(column_name='Seeds for Growth', attribute='program_seeds_for_growth', widget=YesNoBooleanWidget())
    program_seed_sessions = fields.Field(column_name='Seed Sessions', attribute='program_seed_sessions', widget=YesNoBooleanWidget())
    program_coronation_mfs = fields.Field(column_name='Coronation MFS', attribute='program_coronation_mfs', widget=YesNoBooleanWidget())
    program_dyl = fields.Field(column_name='DYL (Drive your life)', attribute='program_dyl', widget=YesNoBooleanWidget())
    program_sanlam_mfs = fields.Field(column_name='Sanlam MFS', attribute='program_sanlam_mfs', widget=YesNoBooleanWidget())
    program_hollard_mfs = fields.Field(column_name='Hollard MFS', attribute='program_hollard_mfs', widget=YesNoBooleanWidget())
    program_reel_gardening = fields.Field(column_name='Reel Gardening', attribute='program_reel_gardening', widget=YesNoBooleanWidget())
    program_ikhaya_fo_sho = fields.Field(column_name='iKhaya fo\' Sho', attribute='program_ikhaya_fo_sho', widget=YesNoBooleanWidget())
    program_umastandi = fields.Field(column_name='uMaStandi Digital Simulation', attribute='program_umastandi', widget=YesNoBooleanWidget())
    program_gyaj = fields.Field(column_name='GYAJ (Give yourself a Job)', attribute='program_gyaj', widget=YesNoBooleanWidget())
    program_working_for_water = fields.Field(column_name='Working for Water', attribute='program_working_for_water', widget=YesNoBooleanWidget())
    program_whatsapp_covid = fields.Field(column_name='WhatsApp Surviving COVID', attribute='program_whatsapp_covid', widget=YesNoBooleanWidget())
    program_metropolitan_kickstarz = fields.Field(column_name='Metropolitan KickStarz (face-to-face)', attribute='program_metropolitan_kickstarz', widget=YesNoBooleanWidget())
    program_budgeting_basics = fields.Field(column_name='Budgeting Basics (WhatsApp)', attribute='program_budgeting_basics', widget=YesNoBooleanWidget())
    program_money_online = fields.Field(column_name='Money Online (zoom/MS Teams)', attribute='program_money_online', widget=YesNoBooleanWidget())
    
    class Meta:
        model = Trainer
        import_id_fields = ['email']  # Use email as unique identifier
        skip_unchanged = True
        report_skipped = True
        fields = [
            'name',
            'surname',
            'email',
            'contact_number',
            'region',
            'town_municipality',
            'area_type',
            'gender',
            'active',
            'blacklisted',
            'start_year',
            'tenure_with_avo',
            'average_years_experience',
            'qualification_status',
            'coaching_experience',
            'languages',
            'business_name',
            'can_do_digital_training',
            'willing_to_travel',
            'service_offering_suitability',
        ]
        # Add the program fields dynamically to make the code cleaner
        for field in model._meta.fields:
            if field.name.startswith('program_'):
                fields.append(field.name)
                
    def before_import_row(self, row, **kwargs):
        """
        Clean up data before import
        """
        # Strip whitespace from string values
        for key, value in row.items():
            if isinstance(value, str):
                row[key] = value.strip()
        
        # Handle empty values
        for key in row:
            if row[key] == '':
                row[key] = None
                
        return row