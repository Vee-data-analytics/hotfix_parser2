from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User
from django.utils import timezone
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
user = User



PROVINCE_CHOICES = [
    ('EC', 'Eastern Cape'),
    ('LP', 'Limpopo'),
    ('MP', 'Mpumalanga'),
    ('NW', 'North West'),
    ('WC', 'Western Cape'),
]

ACTIVITY_CHOICES = [
    ('burning', 'Burning'),
    ('clearing', 'Clearing / thinning'),
    ('transporting', 'Transporting'),
    ('packaging', 'Packaging charcoal'),
    ('sorting', 'Sorting'),
    ('stacking', 'Stacking'),
    ('land Restoration', 'Land restoration'),
    ('cross_cutting', 'Cross - cutting'),
    ('transport_biomass', 'Transporting biomass to burning site'),
    ('non_production', 'Non production (no work was done)'),
    ('firewood', 'Firewood production'),
    ('livestock_feed', 'Livestock Feed Production'),
    ('potato', 'Potato Production Activities'),
    ('other', 'Other'),
]


class Province(models.Model):
    province_name = models.CharField(max_length=2, null=True, blank=True, choices=PROVINCE_CHOICES)
    

class ProductionActivity(models.Model):
    production_activity = models.CharField(max_length=50, null=True, blank=True, choices=ACTIVITY_CHOICES )


class BusinessManager(BaseUserManager):
    def create_user(self, email, name, province, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        if not name:
            raise ValueError('The Business Name field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, province=province, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, province, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, name, province, password, **extra_fields)

class Business(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=False)  # ✅ Allow shared emails
    name = models.CharField(max_length=255, unique=True)  # ✅ Names must be unique
    province = models.CharField(max_length=2, choices=PROVINCE_CHOICES)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    
    # Cohort and category choices
    COHORT_CHOICES = [
        ('matatiele_incubation', 'Matatiele Incubation'),
        ('limpopo', 'Limpopo'),
        ('north_west', 'North West'),
        ('mpumalanga', 'Mpumalanga'),
        ('nedbank_green_ventures', 'Nedbank Green Ventures'),
    ]
    
    CATEGORY_CHOICES = [
        ('restoration', 'Restoration'),
        ('crop_management', 'Crop Management'),
        ('animal_husbandry', 'Animal Husbandry'),
        ('charcoal_production', 'Charcoal Production'),
        ('other', 'Other'),
    ]
    
    cohort_name = models.CharField(max_length=50, choices=COHORT_CHOICES, blank=True, null=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, blank=True, null=True)
    business_owner = models.CharField(max_length=255, blank=True, null=True)
    
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this business belongs to.',
        related_name='business_set',
        related_query_name='business',
    )
    
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this business.',
        related_name='business_set',
        related_query_name='business',
    )

    objects = BusinessManager()

    USERNAME_FIELD = 'name'  # Official login field
    REQUIRED_FIELDS = ['email', 'province']  # Required when creating user

    def __str__(self):
        cohort_display = self.get_cohort_name_display() if self.cohort_name else 'No Cohort'
        return f"{self.name} ({cohort_display})"

    class Meta:
        verbose_name_plural = "Businesses"
        ordering = ['cohort_name', 'name']


class ProductionData(models.Model):
    
    email = models.EmailField()
    activity_date = models.DateField(default=timezone.now)
    
    
    activities = models.JSONField(help_text="List of activities performed")
    other_activity = models.CharField(max_length=255, blank=True, null=True)
    
    
    province = models.CharField(max_length=2, choices=PROVINCE_CHOICES)
    
    business = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='production_data'
    )
    
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    timestamp = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Form Submission Timestamp",
        help_text="Original timestamp from Google Forms submission"
    )
    def __str__(self):
        return f"Production Data - {self.business.name} - {self.activity_date}"
    
    class Meta:
        verbose_name_plural = "Production Data"
        ordering = ['-activity_date']



class LandRestoration(models.Model):
    production_data = models.OneToOneField(
        'ProductionData', 
        on_delete=models.CASCADE,
        related_name='land_restoration',
    )
    
    # Hectares restored
    hectares_restored = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Total area (hectares) restored today",
        help_text="Enter the total hectares restored today"
    )
    
    # KML file attachment
    kml_file = models.FileField(
        upload_to='restoration/kml/', 
        blank=True, 
        null=True,
        verbose_name="KML file of restored hectares",
        help_text="Attach KML file showing the areas restored"
    )
    
    LAND_USE_CHOICES = [
    ('ponding ','Ponding'),
    ('stone packing','Stone packing'), 
    ('brush packing','Brush packing'),
    ]
    
    methods_used = models.TextField(
        choices=LAND_USE_CHOICES,
        blank=True,
        null=True,
        verbose_name="Equipment or tools used",
        help_text="List all equipment and tools used for restoration"
    )
    
    # Erosion control implementation
    erosion_control_implemented = models.BooleanField(
        default=False,
        verbose_name="Was erosion control implemented today?"
    )
    
    EROSION_CONTROL_CHOICES = [
        ('bunds', 'Bunds'),
        ('terracing', 'Terracing'),
        ('ponding', 'Ponding'),
        ('brush_packing', 'Brush Packing'),
        ('stone_packing', 'Stone Packing'),
        ('other', 'Other'),
    ]
    
    erosion_control_methods = models.TextField(
        choices=EROSION_CONTROL_CHOICES,
        blank=True,
        null=True,
        verbose_name="Erosion control methods used",
        help_text="Specify which erosion control methods were implemented (comma-separated if multiple)"
    )
    
    
    OBSERVATION_CHOICES = [
        ('wildlife_sightings', 'Wildlife Sightings'),
        ('soil_condition', 'Soil Condition Changes'),
        ('better_grazing', 'Better Grazing Conditions'),
        ('vegetation_growth', 'Vegetation Growth'),
        ('water_retention', 'Improved Water Retention'),
        ('erosion_reduction', 'Reduced Erosion'),
        ('other', 'Other'),
    ]
    
    notable_observations = models.TextField(
        choices=OBSERVATION_CHOICES,
        blank=True,
        null=True,
        verbose_name="Notable observations in the area",
        help_text="Describe any wildlife sightings, soil conditions, grazing improvements, or other observations"
    )
    
    # Wildlife sightings specifically
    wildlife_sightings = models.TextField(
        blank=True,
        null=True,
        verbose_name="Wildlife sightings",
        help_text="Detail any wildlife observed in the restored area"
    )
    
    # Soil condition notes
    soil_condition_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Soil condition observations",
        help_text="Notes on soil quality, structure, or health"
    )
    
    # Grazing condition improvements
    GRAZING_CHOICES = [
        ('bare_soil', 'Bare Soil'),
        ('well_rested', 'Well Rested'),
        ('Over Rested', 'Over Rested'),
    ]

    grazing_condition = models.TextField(
        choices=GRAZING_CHOICES,
        blank=True,
        null=True,
        verbose_name="Grazing condition improvements",
        help_text="Notes on improvements to grazing conditions"
    )
    
    
    photo_before = models.ImageField(
        upload_to='restoration/before/', 
        blank=True, 
        null=True,
        verbose_name="Before restoration photo"
    )
    
    photo_after = models.ImageField(
        upload_to='restoration/after/', 
        blank=True, 
        null=True,
        verbose_name="After restoration photo"
    )
    
    
    observation_photos = models.ImageField(
        upload_to='restoration/observations/', 
        blank=True, 
        null=True,
        verbose_name="Photos of notable observations"
    )
    
    
    additional_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Additional notes",
        help_text="Any other relevant information about today's restoration activities"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Land Restoration Activity"
        verbose_name_plural = "Land Restoration Activities"
        ordering = ['-created_at']
    
    def __str__(self):
        business_name = getattr(self.production_data.business, 'name', 'Unknown Business')
        date = getattr(self.production_data, 'activity_date', 'Unknown Date')
        hectares = self.hectares_restored or 0
        return f"Land Restoration - {business_name} - {date} ({hectares} ha)"
    
    def get_erosion_methods_list(self):
        """Return erosion control methods as a list"""
        if self.erosion_control_methods:
            return [method.strip() for method in self.erosion_control_methods.split(',')]
        return []
    
    def has_observations(self):
        """Check if any observations were recorded"""
        return any([
            self.notable_observations,
            self.wildlife_sightings,
            self.soil_condition_notes,
            self.grazing_condition
        ])


class ErosionControlMethod(models.Model):
    land_restoration = models.ForeignKey(
        LandRestoration,
        on_delete=models.CASCADE,
        related_name='erosion_methods'
    )
    
    METHOD_CHOICES = [
        ('bunds', 'Bunds'),
        ('terracing', 'Terracing'),
        ('ponding', 'Ponding'),
        ('brush_packing', 'Brush Packing'),
        ('stone_packing', 'Stone Packing'),
        ('other', 'Other'),
    ]
    
    method = models.CharField(
        max_length=50,
        choices=METHOD_CHOICES,
        verbose_name="Erosion control method"
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Method description",
        help_text="Additional details about this erosion control method"
    )
    
    class Meta:
        unique_together = ['land_restoration', 'method']
        verbose_name = "Erosion Control Method"
        verbose_name_plural = "Erosion Control Methods"
    
    def __str__(self):
        return f"{self.get_method_display()} - {self.land_restoration}"




class HerbicideApplication(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        
        on_delete=models.CASCADE,
        related_name='herbicide_application',
    )
    
    # Herbicide types - multiple select
    HERBICIDE_TYPE_CHOICES = [
        ('kaput', 'Kaput'),
        ('astra', 'Astra'),
        ('lumberjack', 'Lumberjack'),
        ('kilomax', 'Kilomax'),
        ('blue_dye', 'Blue dye'),
    ]
    
    herbicide_types = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Types of herbicide applied today",
        help_text="Select all herbicide types used today"
    )
    
    # Herbicide amounts - JSON field to store amounts per type
    herbicide_amounts = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Herbicide amounts used (litres)",
        help_text="Amount of each herbicide type used in litres"
    )
    
    # Total area covered
    total_area_covered = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Total area covered for herbicide application (hectares)",
        help_text="Enter the total hectares where herbicide was applied"
    )
    
    
    
    # Herbicide register attachment
    herbicide_register = models.FileField(
        upload_to='herbicide/registers/',
        blank=True,
        null=True,
        verbose_name="Herbicide register",
        help_text="Attach the herbicide register document"
    )
    
    # Herbicide usage form attachment
    herbicide_usage_form = models.FileField(
        upload_to='herbicide/usage_forms/',
        blank=True,
        null=True,
        verbose_name="Herbicide usage form",
        help_text="Attach the herbicide usage form"
    )
    
    # Invasive species targeted
    INVASIVE_SPECIES_CHOICES = [
        ('black_wattle', 'Black wattle'),
        ('silver_wattle', 'Silver wattle'),
        ('other', 'Other'),
    ]
    
    invasive_species_targeted = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Invasive species or weeds targeted",
        help_text="Select all invasive species that were targeted"
    )
    
    # Other invasive species (if 'other' is selected)
    other_invasive_species = models.TextField(
        blank=True,
        null=True,
        verbose_name="Other invasive species details",
        help_text="Specify other invasive species if 'Other' was selected"
    )
    
    # Issues experienced
    issues_experienced = models.BooleanField(
        default=False,
        verbose_name="Did you experience any issues with herbicide effectiveness or equipment functionality?"
    )
    
    # Issue details
    issue_details = models.TextField(
        blank=True,
        null=True,
        verbose_name="Issue details",
        help_text="Describe any issues with herbicide effectiveness or equipment functionality"
    )
    
    # Additional notes
    additional_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Additional notes",
        help_text="Any other relevant information about today's herbicide application"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Herbicide Application"
        verbose_name_plural = "Herbicide Applications"
        ordering = ['-created_at']
    
    def __str__(self):
        business_name = getattr(self.production_data.business, 'name', 'Unknown Business')
        date = getattr(self.production_data, 'activity_date', 'Unknown Date')
        area = self.total_area_covered or 0
        return f"Herbicide Application - {business_name} - {date} ({area} ha)"
    
    def get_herbicide_types_display(self):
        """Return formatted string of herbicide types"""
        if not self.herbicide_types:
            return "None"
        
        type_dict = dict(self.HERBICIDE_TYPE_CHOICES)
        return ", ".join([type_dict.get(htype, htype) for htype in self.herbicide_types])
    
    def get_invasive_species_display(self):
        """Return formatted string of targeted invasive species"""
        if not self.invasive_species_targeted:
            return "None"
        
        species_dict = dict(self.INVASIVE_SPECIES_CHOICES)
        return ", ".join([species_dict.get(species, species) for species in self.invasive_species_targeted])
    
    def get_total_herbicide_amount(self):
        """Calculate total herbicide used in litres"""
        if not self.herbicide_amounts:
            return 0
        return sum(float(amount) for amount in self.herbicide_amounts.values() if amount)





LIVESTOCK_ASSOCIATION_CHOICES = [
    ('nlu', 'De Vrede Livestock Care Association'),
    ('nwga', 'Modimonthuse Livestock Association'),
    ('emerging_farmers', 'Emerging Farmers Association'),
    ('local_coop', 'Ikemeleng The Glade Farmers Association'),
    ('rpm', 'Radipatlana Livestock Association'),
    ('nguni_cattle', 'Sebalamakgolo Livestock Association'),
    ('other', 'Other'),
    ('none', 'None/Not a member'),
]

COW_TYPE_CHOICES = [
    ('nguni', 'Nguni'),
    ('afrikaner', 'Afrikaner'),
    ('bonsmara', 'Bonsmara'),
    ('brahman', 'Brahman'),
    ('tuli', 'Tuli'),
    ('mixed', 'Mixed Breed'),
    ('other', 'Other'),
]

SALES_CHANNEL_CHOICES = [
    ('local_market', 'Local Market'),
    ('private_buyer', 'Private Buyer'),
    ('auction', 'Auction'),
]

SALES_METHOD_CHOICES = [
    ('individual', 'Individual'),
    ('through_association', 'Through Association'),
]

MEETING_FREQUENCY_CHOICES = [
    ('monthly', 'Monthly'),
    ('quarterly', 'Quarterly'),
    ('rarely', 'Rarely'),
    ('never', 'Never'),
]


class LivestockProduction(models.Model):
    """
    Model for capturing Livestock Production Reporting data.
    Links to ProductionData as a OneToOne relationship.
    """
    # Link to the parent production data record
    production_data = models.OneToOneField(
        'ProductionData',
        on_delete=models.CASCADE,
        related_name='livestock_production'
    )
    
    # Association Information
    livestock_association = models.CharField(
        max_length=50,
        choices=LIVESTOCK_ASSOCIATION_CHOICES,
        verbose_name="Which livestock association are you part of?"
    )
    livestock_association_other = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="If other, please specify"
    )
    
    # Auction Information
    auctions_attended = models.PositiveIntegerField(
        default=0,
        verbose_name="How many livestock auctions have you attended this month?"
    )
    auction_locations = models.TextField(
        blank=True,
        null=True,
        verbose_name="Where were the auctions held? (Town/Market Name)"
    )
    animals_to_auction = models.PositiveIntegerField(
        default=0,
        verbose_name="How many animals did you take to the auction?"
    )
    animals_sold_at_auction = models.BooleanField(
        default=False,
        verbose_name="Were any animals sold at the auction?"
    )
    auction_receipt = models.FileField(
        upload_to='livestock/auction_receipts/',
        blank=True,
        null=True,
        verbose_name="Attach or upload your auction receipt/invoice (Photo or PDF)"
    )
    
    # Monthly Sales Information
    cows_sold_this_month = models.PositiveIntegerField(
        default=0,
        verbose_name="How many cows did you sell this month?"
    )
    average_selling_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="What was the average selling price per cow (Rands)?"
    )
    cow_type_sold = models.CharField(
        max_length=50,
        choices=COW_TYPE_CHOICES,
        blank=True,
        null=True,
        verbose_name="What type of cow did you sell?"
    )
    total_revenue_sales = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="What was the total revenue generated from these sales (Rands)?"
    )
    
    # Sales Location and Method
    sales_location = models.CharField(
        max_length=50,
        choices=SALES_CHANNEL_CHOICES,
        blank=True,
        null=True,
        verbose_name="Where did you sell the animals?"
    )
    sales_method = models.CharField(
        max_length=50,
        choices=SALES_METHOD_CHOICES,
        blank=True,
        null=True,
        verbose_name="Were the sales conducted individually or through an association?"
    )
    sale_invoices = models.FileField(
        upload_to='livestock/sale_invoices/',
        blank=True,
        null=True,
        verbose_name="Upload or attach copies of sale invoices or receipts"
    )
    
    # Monthly Income Summary
    total_income_this_month = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="What was your total income from livestock sales this month (Rands)?"
    )
    
    # Livestock Health and Mortality
    livestock_mortality = models.BooleanField(
        default=False,
        verbose_name="Was there any livestock mortality or loss this month?"
    )
    mortality_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="If yes, specify the reason for mortality/loss"
    )
    
    # Association Meetings
    meeting_frequency = models.CharField(
        max_length=20,
        choices=MEETING_FREQUENCY_CHOICES,
        blank=True,
        null=True,
        verbose_name="How often do you attend association meetings?"
    )
    association_meeting_held = models.BooleanField(
        default=False,
        verbose_name="Did your association hold a meeting this month?"
    )
    
    # Vaccinations
    vaccinations_done = models.BooleanField(
        default=False,
        verbose_name="Did you do any vaccinations this month?"
    )
    vaccination_details = models.TextField(
        blank=True,
        null=True,
        verbose_name="If yes, provide vaccination details"
    )
    
    # New Animals Purchased
    new_animals_bought = models.BooleanField(
        default=False,
        verbose_name="Were there any new animals bought?"
    )
    new_animals_details = models.TextField(
        blank=True,
        null=True,
        verbose_name="If yes, specify breed, age, gender and price"
    )
    
    # Newborn Animals
    newborn_animals = models.BooleanField(
        default=False,
        verbose_name="Were there any newborn animals?"
    )
    newborn_count = models.PositiveIntegerField(
        default=0,
        verbose_name="If yes, how many?"
    )
    
    # Meat Sales
    meat_sales_done = models.BooleanField(
        default=False,
        verbose_name="Were there any meat sales done this month?"
    )
    meat_sales_revenue = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="What was the total revenue generated from the meat sales (Rands)?"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Livestock Production Report"
        verbose_name_plural = "Livestock Production Reports"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Livestock Production - {self.production_data.business.name} ({self.production_data.activity_date})"
    
    def get_total_monthly_revenue(self):
        """Calculate total revenue from all livestock activities"""
        return self.total_revenue_sales + self.meat_sales_revenue


class ServiceProviderAgreement(models.Model):
    user = models.OneToOneField(Business, on_delete=models.CASCADE, related_name='service_agreement')
    user_agreement = models.BooleanField(default=False, verbose_name="User Agreement accepted")
    privacy_policy = models.BooleanField(default=False, verbose_name="Privacy Policy accepted")
    terms_of_service = models.BooleanField(default=False, verbose_name="Terms of Service accepted")
    
    # Tracking timestamps
    user_agreement_date = models.DateTimeField(null=True, blank=True)
    privacy_policy_date = models.DateTimeField(null=True, blank=True)
    terms_of_service_date = models.DateTimeField(null=True, blank=True)
    
    # IP tracking for compliance
    user_agreement_ip = models.GenericIPAddressField(null=True, blank=True)
    privacy_policy_ip = models.GenericIPAddressField(null=True, blank=True)
    terms_of_service_ip = models.GenericIPAddressField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    

    agreement_version = models.CharField(max_length=10, default='1.0')
    needs_reaccept = models.BooleanField(default=False)
    
    @property
    def all_agreements_signed(self):
        return all([self.user_agreement, self.privacy_policy, self.terms_of_service])
    
    @property
    def pending_agreements(self):
        pending = []
        if not self.user_agreement:
            pending.append('user_agreement')
        if not self.privacy_policy:
            pending.append('privacy_policy')
        if not self.terms_of_service:
            pending.append('terms_of_service')
        return pending
    
    def __str__(self):
        return f"Agreements for {self.user.name} - Complete: {self.all_agreements_signed}"


class HerbicideKMLFile(models.Model):
    """Separate model to handle multiple KML file attachments"""
    herbicide_application = models.ForeignKey(
        HerbicideApplication,
        on_delete=models.CASCADE,
        related_name='kml_files'
    )
    
    kml_file = models.FileField(
        upload_to='herbicide/kml/',
        verbose_name="KML file",
        help_text="KML file showing areas where herbicide was applied"
    )
    
    description = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="File description",
        help_text="Brief description of this KML file"
    )
    
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Herbicide KML File"
        verbose_name_plural = "Herbicide KML Files"
    
    def __str__(self):
        return f"KML - {self.herbicide_application} - {self.kml_file.name}"


class EquipmentTool(models.Model):
    land_restoration = models.ForeignKey(
        LandRestoration,
        on_delete=models.CASCADE,
        related_name='equipment_used'
    )
    
    name = models.CharField(
        max_length=100,
        verbose_name="Equipment/Tool name"
    )
    
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name="Quantity used"
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Usage notes"
    )
    
    class Meta:
        verbose_name = "Equipment/Tool"
        verbose_name_plural = "Equipment/Tools"
    
    def __str__(self):
        return f"{self.name} ({self.quantity}) - {self.land_restoration}"


class Crop(models.Model):
    crop_type = models.CharField(max_length=50, unique=True, help_text="Type of crop (e.g., Maize, Potatoes, Onions)")
    
    def __str__(self):
        return self.crop_type

class Activity(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, help_text="Description of the activity")
    
    class Meta:
        verbose_name_plural = "Activities"
    
    def __str__(self):
        return self.name

class Input(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, help_text="Description of the input")
    
    def __str__(self):
        return self.name

class Pest(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name

class Disease(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name

class Client(models.Model):
    name = models.CharField(max_length=100)  # Remove unique=True since names can be shared across businesses
    client_type = models.CharField(max_length=50, blank=True, help_text="Type of client (e.g., Market, Wholesaler)")
    contact_info = models.TextField(blank=True, help_text="Contact information")
    business = models.CharField(max_length=100, help_text="Business name associated with this client", null = True)
    
    class Meta:
        unique_together = ['name', 'business'] 
    
    def __str__(self):
        return f"{self.name}"

class CropFarming(models.Model):
    
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='crop_farming',
        null=True,
        blank=True
    )
    
    date = models.DateField(default=timezone.now, help_text="Date of the farming activity")
    
    # Question 1: Which crops did you work on today
    which_crop = models.ManyToManyField(
        Crop, 
        blank=True, 
        related_name='worked_on_crops',
        help_text="Crops worked on today"
    )
    
    # Question 2: What activities did you perform today
    activities_performed = models.ManyToManyField(
        Activity, 
        blank=True, 
        help_text="Activities performed today"
    )
    
    # Question 3: How much area did you work on today
    area_worked_hectares = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)], 
        help_text="Area worked in hectares"
    )
    
    # Question 4: Did you apply any inputs
    inputs_applied = models.ManyToManyField(
        Input, 
        blank=True, 
        help_text="Inputs applied today"
    )
    
    
    # Question 9: If yes, which pests did you identify
    pests_identified = models.ManyToManyField(
        Pest, 
        blank=True, 
        help_text="Pests identified"
    )
    
    # Question 10: Were there any diseases observed
    diseases_observed = models.BooleanField(default=False, help_text="Were any diseases observed?")
    
    # Question 11: If yes, which diseases did you identify
    diseases_identified = models.ManyToManyField(
        Disease, 
        blank=True, 
        help_text="Diseases identified"
    )
    
    # Question 12: Did you sell or distribute any produce today
    sold_produce_today = models.BooleanField(default=False, help_text="Did you sell any produce today?")
    
    class Meta:
        verbose_name = "Crop Farming Record"
        verbose_name_plural = "Crop Farming Records"
        ordering = ['-date']
    
    def __str__(self):
        crops = ", ".join([crop.crop_type for crop in self.which_crop.all()[:3]])
        return f"Crop Farming - {self.date} - {crops}"
    
    @property
    def total_harvested_kg(self):
        """Calculate total quantity harvested across all crops"""
        return sum(harvest.quantity_kg for harvest in self.harvests.all())
    
    @property
    def total_sold_kg(self):
        """Calculate total quantity sold across all crops"""
        return sum(sale.quantity_kg for sale in self.sales.all())
    
    @property
    def total_revenue(self):
        """Calculate total revenue from all sales"""
        return sum(sale.revenue_rands for sale in self.sales.all())


class CropHarvest(models.Model):
    """Intermediate model to track harvested quantities per crop"""
    
    crop_farming = models.ForeignKey(
        CropFarming,
        on_delete=models.CASCADE,
        related_name='harvests'
    )
    
    crop = models.ForeignKey(
        Crop,
        on_delete=models.CASCADE,
        help_text="Type of crop harvested"
    )
    
    quantity_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Quantity harvested in kg"
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about this harvest"
    )
    
    class Meta:
        verbose_name = "Crop Harvest"
        verbose_name_plural = "Crop Harvests"
        unique_together = ['crop_farming', 'crop'] 
    
    def __str__(self):
        return f"{self.crop.crop_type}: {self.quantity_kg}kg on {self.crop_farming.date}"


class CropSale(models.Model):
    """Intermediate model to track sold quantities per crop"""
    
    crop_farming = models.ForeignKey(
        CropFarming,
        on_delete=models.CASCADE,
        related_name='sales'
    )
    
    crop = models.ForeignKey(
        Crop,
        on_delete=models.CASCADE,
        help_text="Type of crop sold"
    )
    
    quantity_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Quantity sold in kg"
    )
    
    revenue_rands = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Revenue from this crop sale in Rands"
    )
    
    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Client/buyer for this specific crop"
    )
    
    price_per_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        help_text="Price per kg (auto-calculated)"
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about this sale"
    )
    
    class Meta:
        verbose_name = "Crop Sale"
        verbose_name_plural = "Crop Sales"
        unique_together = ['crop_farming', 'crop', 'client'] 
    
    def save(self, *args, **kwargs):
        # Auto-calculate price per kg
        if self.quantity_kg and self.revenue_rands:
            self.price_per_kg = self.revenue_rands / self.quantity_kg
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.crop.crop_type}: {self.quantity_kg}kg - R{self.revenue_rands} on {self.crop_farming.date}"



class BushClearing(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='bush_clearing',
    )
   
    photo_before = models.ImageField(upload_to='clearing/before/', blank=True, null=True)
    photo_after = models.ImageField(upload_to='clearing/after/', blank=True, null=True)
    screenshot = models.ImageField(upload_to='clearing/screenshots/', blank=True, null=True)
    kml_file = models.FileField(upload_to='clearing/kml/', blank=True, null=True)
    hectares = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Hectares cleared/thinned"
    )
    
    def __str__(self):
        return f"Bush Clearing - {self.production_data.business.name} - {self.production_data.activity_date}"




class CharcoalProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='charcoal_production',
    )
    performed = models.BooleanField(default=False)
    stock_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        verbose_name="Charcoal in stock (kg)"
    )
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Charcoal produced today (kg)"
    )
    kilns_burned = models.PositiveIntegerField(default=0)
    challenges = models.TextField(blank=True)
    
    def __str__(self):
        return f"Charcoal Production - {self.production_data.business.name} - {self.production_data.activity_date}"



class CharcoalSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='charcoal_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Charcoal sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/charcoal/', blank=True, null=True)
    
    def __str__(self):
        return f"Charcoal Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Charcoal Sales"



class EarthBurningMethod(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='earth_burning',
    )
    performed = models.BooleanField(default=False)
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Charcoal produced using Earth Burning (kg)"
    )
    challenges = models.TextField(blank=True)
    
    def __str__(self):
        return f"Earth Burning - {self.production_data.business.name} - {self.production_data.activity_date}"

# Firewood production data
class FirewoodProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='firewood_production',
    )
    performed = models.BooleanField(default=False)
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Firewood produced (kg)"
    )
    stock_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        verbose_name="Firewood in stock (kg)"
    )
    
    def __str__(self):
        return f"Firewood Production - {self.production_data.business.name} - {self.production_data.activity_date}"

# Firewood sales data
class FirewoodSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='firewood_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Firewood sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/firewood/', blank=True, null=True)
    
    def __str__(self):
        return f"Firewood Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Firewood Sales"

# Biochar production data
class BiocharProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='biochar_production',
    )
    performed = models.BooleanField(default=False)
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Biochar produced (kg)"
    )
    
    def __str__(self):
        return f"Biochar Production - {self.production_data.business.name} - {self.production_data.activity_date}"

# Biochar sales dataP
class BiocharSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='biochar_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Biochar sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/biochar/', blank=True, null=True)
    
    def __str__(self):
        return f"Biochar Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Biochar Sales"


class BriquetteProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='briquette_production',
    )
    performed = models.BooleanField(default=False)
    banana_poles_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        default=0,
        verbose_name="Banana poles collected (kg)"
    )
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Briquettes produced (kg)"
    )
    
    def __str__(self):
        return f"Briquette Production - {self.production_data.business.name} - {self.production_data.activity_date}"


class BriquetteSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='briquette_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Briquettes sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/briquettes/', blank=True, null=True)
    
    def __str__(self):
        return f"Briquette Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Briquette Sales"


class AnimalFeedProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='animal_feed_production',
    )
    performed = models.BooleanField(default=False)
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Animal feed produced (kg)"
    )
    stock_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Animal feed in stock (kg)"
    )
    
    def __str__(self):
        return f"Animal Feed Production - {self.production_data.business.name} - {self.production_data.activity_date}"


class AnimalFeedSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='animal_feed_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Animal feed sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/animal_feed/', blank=True, null=True)
    
    def __str__(self):
        return f"Animal Feed Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Animal Feed Sales"

# Potato production data
class PotatoProduction(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='potato_production',
    )
    performed = models.BooleanField(default=False)
    produced_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Potatoes produced (kg)"
    )
    
    def __str__(self):
        return f"Potato Production - {self.production_data.business.name} - {self.production_data.activity_date}"

# Potato sales data
class PotatoSales(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='potato_sales',
    )
    performed = models.BooleanField(default=False)
    quantity_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Potatoes sold (kg)"
    )
    revenue = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name="Revenue (Rands)"
    )
    invoice = models.FileField(upload_to='invoices/potatoes/', blank=True, null=True)
    
    def __str__(self):
        return f"Potato Sales - {self.production_data.business.name} - {self.production_data.activity_date}"
    
    class Meta:
        verbose_name_plural = "Potato Sales"

# Comments and impact data
class ImpactComment(models.Model):
    production_data = models.OneToOneField(
        ProductionData, 
        on_delete=models.CASCADE,
        related_name='impact_comment',
    )
    non_production_reason = models.TextField(blank=True, verbose_name="Reason for non-production")
    impact_story = models.TextField(blank=True, verbose_name="Impact story")
    other_comments = models.TextField(blank=True, verbose_name="Other comments")
    
    def __str__(self):
        return f"Impact & Comments - {self.production_data.business.name} - {self.production_data.activity_date}"

# Safety equipment and personnel model (added based on form needs)
class SafetyEquipment(models.Model):
    production_data = models.OneToOneField(
        ProductionData,
        on_delete=models.CASCADE,
        related_name='safety_equipment',
    )
    ppe_photo = models.ImageField(
        upload_to='safety/ppe/',
        blank=True, 
        null=True,
        verbose_name="Photo of employees with PPE, First Aid kit, Water and Fire kit"
    )
    
    def __str__(self):
        return f"Safety Equipment - {self.production_data.business.name} - {self.production_data.activity_date}"