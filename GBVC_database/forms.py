from django import forms
from django.core.validators import MinValueValidator, FileExtensionValidator
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import UserCreationForm
import os


from crispy_forms.helper import FormHelper
from crispy_forms.bootstrap import Accordion, AccordionGroup
from crispy_forms.layout import (
    Layout, Fieldset, Row, Column, Div, HTML, 
    Submit, Button, Field
)
from crispy_forms.bootstrap import (
    InlineCheckboxes, InlineRadios, FormActions,
    StrictButton, Tab, TabHolder
)



from .models import (
    Province, Business, ProductionActivity, BriquetteProduction, BriquetteSales,
    CropFarming, Crop, Activity, Input, Pest, Disease, Client,
    BiocharProduction, BiocharSales, AnimalFeedProduction, AnimalFeedSales,LandRestoration,
    CropFarming, CropHarvest, CropSale, Crop, Activity, HerbicideApplication, HerbicideKMLFile,
    Input, Pest, Disease, Client, PotatoProduction, PotatoSales, FirewoodProduction, FirewoodSales,
    BushClearing, CharcoalProduction, CharcoalSales, EarthBurningMethod,
    ProductionData, ImpactComment, SafetyEquipment, PROVINCE_CHOICES, ACTIVITY_CHOICES,
    LivestockProduction, 
    LIVESTOCK_ASSOCIATION_CHOICES,
    COW_TYPE_CHOICES,
    SALES_CHANNEL_CHOICES,
    SALES_METHOD_CHOICES,
    MEETING_FREQUENCY_CHOICES



)


def validate_file_size(value, max_size_mb=10):
    """Validate file size (default max 10MB)"""
    filesize = value.size
    if filesize > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Maximum file size is {max_size_mb}MB. Your file is {filesize / (1024 * 1024):.2f}MB.")
    return value


def validate_kml_file(value):
    """Validate KML file extension and size"""
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.kml']
    
    if ext not in valid_extensions:
        raise ValidationError(
            f'Unsupported file extension: {ext}. Only KML files (.kml) are allowed.'
        )
    
    # Check file size (max 5MB for KML)
    validate_file_size(value, max_size_mb=5)
    return value


def validate_image_file(value):
    """Validate image file extension and size"""
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
    
    if ext not in valid_extensions:
        raise ValidationError(
            f'Unsupported file extension: {ext}. Only image files (JPG, PNG, GIF, BMP, WEBP) are allowed.'
        )
    
    # Check file size (max 10MB for images)
    validate_file_size(value, max_size_mb=10)
    return value


def validate_pdf_or_image_file(value):
    """Validate PDF or image file for invoices and documents"""
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.bmp']
    
    if ext not in valid_extensions:
        raise ValidationError(
            f'Unsupported file extension: {ext}. Only PDF or image files (PDF, JPG, PNG, GIF, BMP) are allowed.'
        )
    
    # Check file size (max 15MB for documents)
    validate_file_size(value, max_size_mb=15)
    return value


def validate_document_file(value):
    """Validate document files (PDF, DOC, DOCX, XLS, XLSX)"""
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.jpg', '.jpeg', '.png']
    
    if ext not in valid_extensions:
        raise ValidationError(
            f'Unsupported file extension: {ext}. Only document files (PDF, DOC, DOCX, XLS, XLSX) or images are allowed.'
        )
    
    # Check file size (max 20MB for documents)
    validate_file_size(value, max_size_mb=20)
    return value


class ProductionActivityForm(forms.ModelForm):
    """Base form for all production activity submissions"""
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label="Please select date of activities"
    )
    
    # Multiple choice field for activities
    activities = forms.MultipleChoiceField(
        choices=ACTIVITY_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        label="What work activities were done today?"
    )
    
    other_activity_description = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Please specify other activity'}),
        label="Other activity description"
    )
    
    # Province selection
    province = forms.ChoiceField(
        choices=PROVINCE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Which province are you in?"
    )
    
    # Display all businesses instead of filtering
    business = forms.ModelChoiceField(
        queryset=Business.objects.all(),  # Show all businesses
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Please choose the name of your business"
    )
    
    additional_comments = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Please give any comment or other information you could not add in other sections"
    )
    
    non_production_reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="If there was any non-production, please give a reason for non production"
    )
    
    class Meta:
        model = ProductionData
        fields = ['email', 'date', 'activities', 'province', 'business', 
                  'additional_comments', 'non_production_reason']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # If province is provided, filter businesses
        if 'province' in self.data:
            try:
                province = self.data.get('province')
                self.fields['business'].queryset = Business.objects.filter(province=province)
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and hasattr(self.instance, 'business') and self.instance.business and hasattr(self.instance.business, 'province'):
            self.fields['business'].queryset = Business.objects.filter(
                province=self.instance.business.province
            )
            
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Map form fields to model fields
        instance.email = self.cleaned_data['email']
        instance.activity_date = self.cleaned_data['date']
        instance.activities = self.cleaned_data['activities']
        instance.province = self.cleaned_data['province']
        instance.business = self.cleaned_data['business']
        
        # Handle other activity
        if 'other' in instance.activities and self.cleaned_data.get('other_activity_description'):
            instance.other_activity = self.cleaned_data['other_activity_description']
        
        if commit:
            instance.save()
            
            # Create impact comment
            impact_comment = ImpactComment(
                production_data=instance,
                impact_story=self.cleaned_data.get('impact_stories', ''),
                other_comments=self.cleaned_data.get('additional_comments', ''),
                non_production_reason=self.cleaned_data.get('non_production_reason', '')
            )
            impact_comment.save()
            
        return instance
    
    
class CropFarmingForm(forms.ModelForm):
    """Main crop farming form - simplified without virtual yes/no fields"""
    
    class Meta:
        model = CropFarming
        fields = [
            'date', 'which_crop', 'activities_performed', 
            'area_worked_hectares', 'inputs_applied'
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'which_crop': forms.CheckboxSelectMultiple,
            'activities_performed': forms.CheckboxSelectMultiple,
            'inputs_applied': forms.CheckboxSelectMultiple,
            'area_worked_hectares': forms.NumberInput(attrs={
                'step': '0.01', 
                'min': '0',
                'class': 'form-control'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'needs-validation'
        self.helper.attrs = {'novalidate': ''}
        self.helper.form_tag = False
        
        self.helper.layout = Layout(
            HTML('<div class="mb-4"><h5><i class="fas fa-seedling text-success me-2"></i> Basic Farming Information</h5><p class="text-muted">Please provide details about your crop farming activities.</p></div>'),
            
            # Date field
            Field('date', css_class='mb-4'),
            
            # Basic Information Section
            Row(
                Column(
                    Div(
                        HTML('<label class="form-label">Which crops did you work on today?</label>'),
                        InlineCheckboxes('which_crop'),
                        css_class='mb-3'
                    ),
                    css_class='col-md-6'
                ),
                Column(
                    Div(
                        HTML('<label class="form-label">What activities did you perform today?</label>'),
                        InlineCheckboxes('activities_performed'),
                        css_class='mb-3'
                    ),
                    css_class='col-md-6'
                ),
            ),
            Row(
                Column('area_worked_hectares', css_class='col-md-6'),
                Column(
                    Div(
                        HTML('<label class="form-label">Did you apply any inputs?</label>'),
                        InlineCheckboxes('inputs_applied'),
                        css_class='mb-3'
                    ),
                    css_class='col-md-6'
                ),
            ),
        )
    
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        if production_data is not None:
            instance.production_data = production_data
        if commit:
            instance.save()
            self.save_m2m()  
        return instance


class CropHarvestForm(forms.ModelForm):
    """Form for individual crop harvest entries"""
    
    class Meta:
        model = CropHarvest
        fields = ['crop', 'quantity_kg', 'notes']
        widgets = {
            'crop': forms.Select(attrs={'class': 'form-select'}),
            'quantity_kg': forms.NumberInput(attrs={
                'step': '0.01', 
                'min': '0',
                'class': 'form-control',
                'placeholder': 'Enter quantity in kg'
            }),
            'notes': forms.Textarea(attrs={
                'rows': 2,
                'class': 'form-control',
                'placeholder': 'Optional notes about this harvest'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        crop_farming_instance = kwargs.pop('crop_farming_instance', None)
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_tag = False  
        self.helper.disable_csrf = True
        
        # Set crop choices - use crops from the main form if available
        if crop_farming_instance and crop_farming_instance.which_crop.exists():
            self.fields['crop'].queryset = crop_farming_instance.which_crop.all()
        else:
            self.fields['crop'].queryset = Crop.objects.all()
        
        self.helper.layout = Layout(
            Row(
                Column('crop', css_class='col-md-4'),
                Column('quantity_kg', css_class='col-md-4'),
                Column('notes', css_class='col-md-4'),
            )
        )


class CropSaleForm(forms.ModelForm):
    """Form for individual crop sale entries"""
    
    class Meta:
        model = CropSale
        fields = ['crop', 'quantity_kg', 'revenue_rands', 'client', 'notes']
        widgets = {
            'crop': forms.Select(attrs={'class': 'form-select'}),
            'quantity_kg': forms.NumberInput(attrs={
                'step': '0.01', 
                'min': '0',
                'class': 'form-control',
                'placeholder': 'Enter quantity in kg'
            }),
            'revenue_rands': forms.NumberInput(attrs={
                'step': '0.01', 
                'min': '0',
                'class': 'form-control',
                'placeholder': 'Enter revenue in Rands'
            }),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={
                'rows': 2,
                'class': 'form-control',
                'placeholder': 'Optional notes about this sale'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        crop_farming_instance = kwargs.pop('crop_farming_instance', None)
        business = kwargs.pop('business', None)
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_tag = False  
        self.helper.disable_csrf = True
        
        # Set crop choices
        if crop_farming_instance and crop_farming_instance.which_crop.exists():
            self.fields['crop'].queryset = crop_farming_instance.which_crop.all()
        else:
            self.fields['crop'].queryset = Crop.objects.all()
        
        # Set client choices based on business
        if business:
            if hasattr(business, 'name'):
                self.fields['client'].queryset = Client.objects.filter(business=business.name)
            elif hasattr(business, 'business_name'):
                self.fields['client'].queryset = Client.objects.filter(business=business.business_name)
            else:
                self.fields['client'].queryset = Client.objects.all()
        else:
            self.fields['client'].queryset = Client.objects.all()
        
        self.helper.layout = Layout(
            Row(
                Column('crop', css_class='col-md-3'),
                Column('quantity_kg', css_class='col-md-2'),
                Column('revenue_rands', css_class='col-md-2'),
                Column('client', css_class='col-md-3'),
                Column('notes', css_class='col-md-2'),
            )
        )


class PestIdentificationForm(forms.Form):
    """Form for identifying pests when they are observed"""
    
    pests_identified = forms.ModelMultipleChoiceField(
        queryset=Pest.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,  # Made optional since it's conditional
        label="Which pests did you identify?",
        help_text="Please select all pests that you observed today."
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        
        self.helper.layout = Layout(
            InlineCheckboxes('pests_identified'),
        )


class DiseaseIdentificationForm(forms.Form):
    """Form for identifying diseases when they are observed"""
    
    diseases_identified = forms.ModelMultipleChoiceField(
        queryset=Disease.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,  # Made optional since it's conditional
        label="Which diseases did you identify?",
        help_text="Please select all diseases that you observed today."
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        
        self.helper.layout = Layout(
            InlineCheckboxes('diseases_identified'),
        )


class LandRestorationForm(forms.ModelForm):
    """Fixed form for land restoration activities with file validation"""
    
    # Override the boolean field to work with form submission
    erosion_control_implemented = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Was any erosion control implemented today?"
    )
    
    # KML file - REQUIRED
    kml_file = forms.FileField(
        required=True,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="Please attach a KML file of the hectares you restored *",
        help_text="Attach KML file showing the areas restored (Max 5MB) - REQUIRED"
    )
    
    # Photo fields - at least one required
    photo_before = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Before restoration photo",
        help_text="Upload image file (JPG, PNG, GIF, BMP, WEBP) - Max 10MB"
    )
    
    photo_after = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="After restoration photo",
        help_text="Upload image file (JPG, PNG, GIF, BMP, WEBP) - Max 10MB"
    )
    
    observation_photos = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Photos of notable observations",
        help_text="Upload image file (JPG, PNG, GIF, BMP, WEBP) - Max 10MB"
    )
    
    class Meta:
        model = LandRestoration
        fields = [
            'hectares_restored', 'kml_file', 'methods_used', 
            'erosion_control_implemented', 'erosion_control_methods',
            'notable_observations', 'wildlife_sightings', 'soil_condition_notes',
            'grazing_condition', 'photo_before', 'photo_after', 
            'observation_photos', 'additional_notes'
        ]
        widgets = {
            'hectares_restored': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.01',
                'min': '0'
            }),
            'methods_used': forms.Select(attrs={'class': 'form-control'}),
            'erosion_control_methods': forms.Select(attrs={'class': 'form-control'}),
            'notable_observations': forms.Select(attrs={'class': 'form-control'}),
            'grazing_condition': forms.Select(attrs={'class': 'form-control'}),
            'wildlife_sightings': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3,
                'placeholder': 'Detail any wildlife observed...'
            }),
            'soil_condition_notes': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3,
                'placeholder': 'Notes on soil quality...'
            }),
            'additional_notes': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3,
                'placeholder': 'Any additional information...'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make other fields optional (but not kml_file and photos)
        for field_name, field in self.fields.items():
            if field_name not in ['kml_file']:
                field.required = False
            
    def clean(self):
        cleaned_data = super().clean()
        
        # Require at least one photo
        photo_before = cleaned_data.get('photo_before')
        photo_after = cleaned_data.get('photo_after')
        observation_photos = cleaned_data.get('observation_photos')
        
        if not any([photo_before, photo_after, observation_photos]):
            raise forms.ValidationError(
                "At least one photo is required (before, after, or observation photos)."
            )
        
        # If erosion control was implemented, we should have methods specified
        erosion_control = cleaned_data.get('erosion_control_implemented', False)
        erosion_methods = cleaned_data.get('erosion_control_methods')
        
        if erosion_control and not erosion_methods:
            cleaned_data['erosion_control_methods'] = ''
        
        if not erosion_control:
            cleaned_data['erosion_control_methods'] = ''
        
        return cleaned_data
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
        
        # Ensure boolean field has a proper value
        if instance.erosion_control_implemented is None:
            instance.erosion_control_implemented = False
            
        if commit:
            instance.save()
                
        return instance


class HerbicideApplicationForm(forms.ModelForm):
    """Simplified form for herbicide application activities (for include template)"""
    
    # We'll handle herbicide types in the template directly
    # but include the choices for reference
    HERBICIDE_TYPE_CHOICES = [
        ('kaput', 'Kaput'),
        ('astra', 'Astra'),
        ('lumberjack', 'Lumberjack'),
        ('kilomax', 'Kilomax'),
        ('blue_dye', 'Blue dye'),
    ]
    
    INVASIVE_SPECIES_CHOICES = [
        ('black_wattle', 'Black wattle'),
        ('silver_wattle', 'Silver wattle'),
        ('other', 'Other'),
    ]
    
    # Add these as form fields for the template to access choices
    herbicide_types = forms.MultipleChoiceField(
        choices=HERBICIDE_TYPE_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple()
    )
    
    invasive_species_targeted = forms.MultipleChoiceField(
        choices=INVASIVE_SPECIES_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple()
    )
    
    # Herbicide amount fields
    kaput_amount = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    astra_amount = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    lumberjack_amount = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    kilomax_amount = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    blue_dye_amount = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    # Simple file fields for KML with validation
    kml_file_1 = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML File 1",
        help_text="Upload KML file (Max 5MB)"
    )
    
    kml_file_2 = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML File 2",
        help_text="Upload KML file (Max 5MB)"
    )
    
    kml_file_3 = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML File 3",
        help_text="Upload KML file (Max 5MB)"
    )
    
    kml_file_4 = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML File 4",
        help_text="Upload KML file (Max 5MB)"
    )
    
    kml_file_5 = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML File 5",
        help_text="Upload KML file (Max 5MB)"
    )
    
    herbicide_register = forms.FileField(
        required=False,
        validators=[validate_document_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx,.xls,.xlsx,image/*'}),
        label="Please attach the herbicide register",
        help_text="Upload document or image (PDF, DOC, DOCX, XLS, XLSX, JPG, PNG) - Max 20MB"
    )
    
    herbicide_usage_form = forms.FileField(
        required=False,
        validators=[validate_document_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx,.xls,.xlsx,image/*'}),
        label="Please attach the Herbicide usage form",
        help_text="Upload document or image (PDF, DOC, DOCX, XLS, XLSX, JPG, PNG) - Max 20MB"
    )
    
    other_invasive_species = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3, 
            'placeholder': 'Specify other invasive species...'
        }),
        label="Other invasive species details",
        help_text="Specify other invasive species if 'Other' was selected"
    )
    
    issues_experienced = forms.CharField(
        required=False,
        widget=forms.HiddenInput()  # We'll handle this with radio buttons in template
    )
    
    issue_details = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 4, 
            'placeholder': 'Describe any issues experienced...'
        }),
        label="Issue details",
        help_text="Describe any issues with herbicide effectiveness or equipment functionality"
    )
    
    additional_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3,
            'placeholder': 'Any additional information...'
        }),
        label="Additional notes",
        help_text="Any other relevant information about today's herbicide application"
    )
    
    class Meta:
        model = HerbicideApplication
        fields = [
            'total_area_covered', 'herbicide_register', 'herbicide_usage_form',
            'other_invasive_species', 'issue_details', 'additional_notes'
        ]
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Get herbicide types from POST data
        herbicide_types = self.data.getlist('herbicide_types')
        invasive_species = self.data.getlist('invasive_species_targeted')
        issues_experienced = self.data.get('issues_experienced')
        issue_details = cleaned_data.get('issue_details')
        
        # Store processed data
        cleaned_data['herbicide_types'] = herbicide_types
        cleaned_data['invasive_species_targeted'] = invasive_species
        
        # Validate herbicide amounts for selected types
        herbicide_amounts = {}
        for htype in herbicide_types:
            amount_field = f"{htype}_amount"
            amount = cleaned_data.get(amount_field)
            if not amount or amount <= 0:
                self.add_error(amount_field, f"Please enter the amount of {htype.replace('_', ' ').title()} used.")
            else:
                herbicide_amounts[htype] = float(amount)
        
        cleaned_data['herbicide_amounts_processed'] = herbicide_amounts
        
        # Validate other invasive species field
        if 'other' in invasive_species:
            other_species = cleaned_data.get('other_invasive_species')
            if not other_species:
                self.add_error('other_invasive_species', "Please specify the other invasive species.")
        
        # Validate issue details if issues were experienced
        if issues_experienced == 'true' and not issue_details:
            self.add_error('issue_details', "Please describe the issues experienced.")
        
        # Store the boolean value for issues_experienced
        cleaned_data['issues_experienced_bool'] = issues_experienced == 'true'
        
        return cleaned_data
    
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
        
        # Set herbicide types and amounts
        instance.herbicide_types = self.cleaned_data.get('herbicide_types', [])
        instance.herbicide_amounts = self.cleaned_data.get('herbicide_amounts_processed', {})
        
        # Set invasive species
        instance.invasive_species_targeted = self.cleaned_data.get('invasive_species_targeted', [])
        
        # Set issues experienced
        instance.issues_experienced = self.cleaned_data.get('issues_experienced_bool', False)
        
        if commit:
            instance.save()
            
            # Handle KML file uploads
            self._save_kml_files(instance)
        
        return instance
    
    def _save_kml_files(self, instance):
        """Save uploaded KML files"""
        for i in range(1, 6):  # kml_file_1 through kml_file_5
            file_field = f'kml_file_{i}'
            if file_field in self.files and self.files[file_field]:
                HerbicideKMLFile.objects.create(
                    herbicide_application=instance,
                    kml_file=self.files[file_field],
                    description=f"KML File {i}"
                )


# Formset for handling multiple KML files
HerbicideKMLFormSet = forms.inlineformset_factory(
    HerbicideApplication,
    HerbicideKMLFile,
    fields=['kml_file', 'description'],
    extra=5,
    max_num=5,
    can_delete=True,
    widgets={
        'kml_file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Brief description (optional)'})
    }
)


class BriquetteProductionForm(forms.ModelForm):
    """Form for briquette production"""
    banana_poles_collected_kg = forms.FloatField(
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How many kg's of banana poles did you collect"
    )
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much briquettes did you produce today? (kg)"
    )
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Briquette sales happen today?"
    )

    sales_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, How much did you sell (kg)"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much money did you make from the sale? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="Please attach an invoice for the sale",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    class Meta:
        model = BriquetteProduction
        fields = ['banana_poles_collected_kg', 'quantity_kg']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
            
        instance.banana_poles_kg = self.cleaned_data['banana_poles_collected_kg']
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            
        if commit:
            instance.save()
        
        # Save sales data if applicable
        sales_today_value = self.cleaned_data.get('sales_today')
        if sales_today_value == 'true':
            sales = BriquetteSales(
                production_data=production_data,
                performed=True,
                quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                revenue=self.cleaned_data.get('sales_amount_rands'),
                invoice=self.cleaned_data.get('invoice')
            )
            sales.save()                
        return instance


class BiocharProductionForm(forms.ModelForm):
    """Form for biochar production"""
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much biochar did you produce today? (kg's)"
    )
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),  
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Biochar sales happen today?"
    )
    
    sales_quantity_kg = forms.FloatField(
        required=False, 
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much biochar did you sell ?(kg)"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much money did you make from the biochar sale? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="Please attach an invoice for the Biochar sale",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    class Meta:
        model = BiocharProduction
        fields = ['quantity_kg']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            
        if commit:
            instance.save()
            
            # Save sales data if applicable
            sales_today_value = self.cleaned_data.get('sales_today')
            if sales_today_value == 'true':
                sales = BiocharSales(
                    production_data=production_data,
                    performed=True,
                    quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                    revenue=self.cleaned_data.get('sales_amount_rands'),
                    invoice=self.cleaned_data.get('invoice')
                )
                sales.save()                
                
        return instance


class AnimalFeedProductionForm(forms.ModelForm):
    """Form for animal feed production"""
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),  
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Animal Feed sales happen?"
    )
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much animal feed did you produce? (kg)"
    )
    
    stock_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much animal feed do you have in stock/ storage? (kg)"
    )
    
    sales_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how many kg did you sell in animal feed sales ? (kg)"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much did you make in animal feed sales ? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="Please attach an invoice for the Animal Feed sale",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    class Meta:
        model = AnimalFeedProduction
        fields = ['quantity_kg', 'stock_kg']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data

        instance.stock_kg = self.cleaned_data.get('stock_kg')
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            
        if commit:
            instance.save()
            
            sales_today_value = self.cleaned_data.get('sales_today')
            if sales_today_value == 'true':
                sales = AnimalFeedSales(
                    production_data=production_data,
                    performed=True,
                    quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                    revenue=self.cleaned_data.get('sales_amount_rands'),
                    invoice=self.cleaned_data.get('invoice')
                )
                sales.save()
                
        return instance


class CharcoalProductionForm(forms.ModelForm):
    """Form for charcoal production"""

    stock_kg = forms.FloatField(
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much charcoal do you have in stock/ storage ?(kgs)"
    )
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much charcoal was produced today (kgs)?"
    )
    
    kilns_burned = forms.IntegerField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How many kilns did you burn?"
    )
    
    challenges = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Are there any challenges you experience with charcoal production?"
    )
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Charcoal sales happen?"
    )
    
    sales_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much charcoal was sold (kgs)"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much money did you make from the sale? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="If you made sales, please upload the invoice",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    earth_burning_used = forms.ChoiceField(
        choices=[
            ('', '-----'),  
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did you use the Earth Burning method?"
    )
    
    earth_burning_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much charcoal did you produce using the Earth Burning method ? (kg)"
    )
    
    earth_burning_challenges = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="What challenges do you experience with using the Earth Burning Method?"
    )
    
    class Meta:
        model = CharcoalProduction
        fields = ['stock_kg', 'quantity_kg', 'kilns_burned', 'challenges']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
            
        instance.stock_kg = self.cleaned_data['stock_kg']
        instance.challenges = self.cleaned_data.get('challenges', '')
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            instance.kilns_burned = self.cleaned_data.get('kilns_burned', 0)
            
        if commit:
            instance.save()
            
            # Save sales data if applicable
            sales_today_value = self.cleaned_data.get('sales_today')
            if sales_today_value == 'true':
                sales = CharcoalSales(
                    production_data=production_data,
                    performed=True,
                    quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                    revenue=self.cleaned_data.get('sales_amount_rands'),
                    invoice=self.cleaned_data.get('invoice')
                )
                sales.save()
                
            # Save earth burning method data if applicable
            earth_burning_used_value = self.cleaned_data.get('earth_burning_used')
            if earth_burning_used_value == 'true':
                earth_burning = EarthBurningMethod(
                    production_data=production_data,
                    performed=True,
                    produced_kg=self.cleaned_data.get('earth_burning_quantity_kg'),
                    challenges=self.cleaned_data.get('earth_burning_challenges', '')
                )
                earth_burning.save()
                
        return instance


class FirewoodProductionForm(forms.ModelForm):
    """Form for firewood production"""
    stock_kg = forms.FloatField(
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much firewood do you have in stock/storage? (kg)"
    )
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much firewood was produced today? (kg)"
    )
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Firewood sales happen today?"
    )
    
    sales_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much firewood was sold? (kg)"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how much money did you make from the sale? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="If you made sales, please upload the invoice",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    class Meta:
        model = FirewoodProduction
        fields = ['stock_kg', 'produced_kg']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
            
        instance.stock_kg = self.cleaned_data['stock_kg']
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            
        if commit:
            instance.save()
            
            # Save sales data if applicable
            sales_today_value = self.cleaned_data.get('sales_today')
            if sales_today_value == 'true':
                sales = FirewoodSales(
                    production_data=production_data,
                    performed=True,
                    quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                    revenue=self.cleaned_data.get('sales_amount_rands'),
                    invoice=self.cleaned_data.get('invoice')
                )
                sales.save()                
        return instance


class PotatoProductionForm(forms.ModelForm):
    """Form for potato production"""
    
    quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much potatoes did you produce today? (kg)"
    )
    
    sales_today = forms.ChoiceField(
        choices=[
            ('', '-----'),
            ('true', 'Yes'),
            ('false', 'No')
        ],
        required=False,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Did Potato sales happen today?"
    )
    
    sales_quantity_kg = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="If yes, how many kg of potatoes did you sell?"
    )
    
    sales_amount_rands = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How much money did you make from potato sales? (Rands)"
    )
    
    invoice = forms.FileField(
        required=False,
        validators=[validate_pdf_or_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,image/*'}),
        label="Please attach an invoice for potato sales",
        help_text="Upload PDF or image file (Max 15MB)"
    )
    
    class Meta:
        model = PotatoProduction
        fields = ['performed', 'produced_kg']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
        
        if instance.performed:
            instance.produced_kg = self.cleaned_data.get('quantity_kg')
            
        if commit:
            instance.save()
            
        # Save sales data if applicable
        sales_today_value = self.cleaned_data.get('sales_today')
        if sales_today_value == 'true':
            sales = PotatoSales(
                production_data=production_data,
                performed=True,
                quantity_kg=self.cleaned_data.get('sales_quantity_kg'),
                revenue=self.cleaned_data.get('sales_amount_rands'),
                invoice=self.cleaned_data.get('invoice')
            )
            sales.save()
                
        return instance


class BushClearingForm(forms.ModelForm):
    """Form for bush clearing activities"""
    
    hectares = forms.DecimalField(
        required=False,
        validators=[MinValueValidator(0)],
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="How many hectares did you clear/thin?"
    )
    
    photo_before = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Photo before clearing (if available)",
        help_text="Upload image file (JPG, PNG, GIF) - Max 10MB"
    )
    
    photo_after = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Photo after clearing (if available)",
        help_text="Upload image file (JPG, PNG, GIF) - Max 10MB"
    )
    
    screenshot = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Screenshot of cleared area (if available)",
        help_text="Upload image file (JPG, PNG, GIF) - Max 10MB"
    )
    
    kml_file = forms.FileField(
        required=False,
        validators=[validate_kml_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.kml'}),
        label="KML file of cleared area (if available)",
        help_text="Upload KML file (Max 5MB)"
    )
    
    class Meta:
        model = BushClearing
        fields = ['hectares', 'photo_before', 'photo_after', 'screenshot', 'kml_file']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
            
        if commit:
            instance.save()
                
        return instance


class SafetyEquipmentForm(forms.ModelForm):
    """Form for safety equipment documentation"""
    ppe_photo = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Photo of employees with PPE, First Aid kit, Water and Fire kit",
        help_text="Upload image file (JPG, PNG, GIF) - Max 10MB"
    )
    
    class Meta:
        model = SafetyEquipment
        fields = ['ppe_photo']
        
    def save(self, commit=True, production_data=None):
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
            
        instance.ppe_photo = self.cleaned_data.get('ppe_photo')
            
        if commit:
            instance.save()
                
        return instance


class ProductionDataForm(forms.ModelForm):
    """Form for production data that automatically uses authenticated business information"""
    # Activities selection
    activities = forms.MultipleChoiceField(
        choices=ACTIVITY_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        label="What work activities were done today?"
    )
    
    other_activity = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Please specify other activity'}),
        label="Other activity description"
    )
    
    # Date
    date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label="Please select date of activities"
    )
    
    # Impact and comments
    impact_story = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Please tell us any good news stories relating to your company and your work"
    )
    
    other_comments = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Please give any comment or other information you could not add in other sections"
    )
    
    non_production_reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="If there was any non-production, please give a reason for non production"
    )
    
    # Safety equipment
    photo = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        label="Photo of employees with PPE, First Aid kit, Water and Fire kit",
        help_text="Upload image file (JPG, PNG, GIF) - Max 10MB"
    )
    
    class Meta:
        model = ProductionData
        fields = ['date', 'activities', 'other_activity', 'impact_story', 
                 'other_comments', 'non_production_reason', 'photo']
        
    def __init__(self, *args, **kwargs):
        # Extract the business user before calling parent's init
        self.business = kwargs.pop('business', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Set business and related fields automatically
        if self.business:
            instance.business = self.business
            instance.email = self.business.email
            instance.province = self.business.province
        
        # Set other fields
        instance.activity_date = self.cleaned_data['date']
        instance.activities = self.cleaned_data['activities']
        
        # Handle other activity
        if 'other' in instance.activities and self.cleaned_data.get('other_activity'):
            instance.other_activity = self.cleaned_data['other_activity']
        
        if commit:
            instance.save()
            
            # Create impact comment
            impact_comment = ImpactComment(
                production_data=instance,
                impact_story=self.cleaned_data.get('impact_story', ''),
                other_comments=self.cleaned_data.get('other_comments', ''),
                non_production_reason=self.cleaned_data.get('non_production_reason', '')
            )
            impact_comment.save()
            
            # Create safety equipment record
            if self.cleaned_data.get('ppe_photo'):
                safety_equipment = SafetyEquipment(
                    production_data=instance,
                    ppe_photo=self.cleaned_data.get('ppe_photo')
                )
                safety_equipment.save()
        
        return instance


class BusinessRegistrationForm(UserCreationForm):
    """Form for registering a new business"""
    name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label="Business Name"
    )
    
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
        label="Business Email"
    )
    
    province = forms.ChoiceField(
        choices=PROVINCE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Province"
    )
    
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label="Phone Number"
    )
    
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Business Address"
    )
    
    class Meta:
        model = Business
        fields = ['name', 'email', 'province', 'phone', 'address', 'password1', 'password2']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize password field labels
        self.fields['password1'].widget.attrs['class'] = 'form-control'
        self.fields['password2'].widget.attrs['class'] = 'form-control'
        self.fields['password1'].label = "Password"
        self.fields['password2'].label = "Confirm Password"
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Business.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email
        
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if Business.objects.filter(name=name).exists():
            raise forms.ValidationError("This business name is already registered.")
        return name



class BusinessUpdateForm(forms.ModelForm):
    """Form for updating business information"""
    name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label="Business Name"
    )
    
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
        label="Business Email"
    )
    
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label="Phone Number"
    )
    
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Business Address"
    )
    
    class Meta:
        model = Business
        fields = ['name', 'email', 'phone', 'address']
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Business.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is already registered.")
        return email
        
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if Business.objects.filter(name=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This business name is already registered.")
        return name





class LivestockProductionForm(forms.ModelForm):
    """Form for Livestock Production Reporting"""
    
    class Meta:
        model = LivestockProduction
        exclude = ['production_data', 'created_at', 'updated_at']
        widgets = {
            # Association
            'livestock_association': forms.Select(
                attrs={'class': 'form-select', 'id': 'id_livestock_association'}
            ),
            'livestock_association_other': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Specify other association...'}
            ),
            
            # Auction Information
            'auctions_attended': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'placeholder': 'Number of auctions'}
            ),
            'auction_locations': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g., Pietermaritzburg Auction Yard, Middelburg Market'}
            ),
            'animals_to_auction': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'placeholder': 'Number of animals'}
            ),
            'animals_sold_at_auction': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'auction_receipt': forms.FileInput(
                attrs={'class': 'form-control', 'accept': 'image/*,.pdf'}
            ),
            
            # Monthly Sales
            'cows_sold_this_month': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'placeholder': 'Number of cows sold'}
            ),
            'average_selling_price': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'step': '0.01', 'placeholder': 'Price in Rands'}
            ),
            'cow_type_sold': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'total_revenue_sales': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'step': '0.01', 'placeholder': 'Total revenue in Rands'}
            ),
            
            # Sales Details
            'sales_location': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'sales_method': forms.RadioSelect(
                choices=SALES_METHOD_CHOICES,
                attrs={'class': 'form-check-input'}
            ),
            'sale_invoices': forms.FileInput(
                attrs={'class': 'form-control', 'accept': 'image/*,.pdf'}
            ),
            
            # Income
            'total_income_this_month': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'step': '0.01', 'placeholder': 'Total income in Rands'}
            ),
            
            # Mortality
            'livestock_mortality': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'mortality_reason': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Specify reason for loss...'}
            ),
            
            # Meetings
            'meeting_frequency': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'association_meeting_held': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            
            # Vaccinations
            'vaccinations_done': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'vaccination_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Describe vaccinations given...'}
            ),
            
            # New Animals
            'new_animals_bought': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'new_animals_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g., 2 Nguni bulls, 3 years old, R15,000 each'}
            ),
            
            # Newborns
            'newborn_animals': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'newborn_count': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'placeholder': 'Number of newborns'}
            ),
            
            # Meat Sales
            'meat_sales_done': forms.RadioSelect(
                choices=[(True, 'Yes'), (False, 'No')],
                attrs={'class': 'form-check-input'}
            ),
            'meat_sales_revenue': forms.NumberInput(
                attrs={'class': 'form-control', 'min': '0', 'step': '0.01', 'placeholder': 'Revenue in Rands'}
            ),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set required fields
        self.fields['livestock_association'].required = True
        
        # Set optional fields
        optional_fields = [
            'livestock_association_other', 'auction_locations', 'auction_receipt',
            'cow_type_sold', 'sales_location', 'sales_method', 'sale_invoices',
            'mortality_reason', 'meeting_frequency', 'vaccination_details',
            'new_animals_details', 'newborn_count', 'meat_sales_revenue'
        ]
        for field in optional_fields:
            if field in self.fields:
                self.fields[field].required = False
        
        # Add helpful descriptions
        self.fields['auction_locations'].help_text = "List the towns or market names where auctions were held"
        self.fields['new_animals_details'].help_text = "Include breed, age, gender, and price for each animal"
        self.fields['total_income_this_month'].help_text = "Total income from all livestock sales including meat sales"
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Validate: If "other" association is selected, other text is required
        if cleaned_data.get('livestock_association') == 'other':
            if not cleaned_data.get('livestock_association_other'):
                self.add_error('livestock_association_other', 
                              'Please specify the association name.')
        
        # Validate: If mortality occurred, reason is required
        if cleaned_data.get('livestock_mortality') and not cleaned_data.get('mortality_reason'):
            self.add_error('mortality_reason', 
                          'Please specify the reason for livestock mortality/loss.')
        
        # Validate: If vaccinations done, details required
        if cleaned_data.get('vaccinations_done') and not cleaned_data.get('vaccination_details'):
            self.add_error('vaccination_details', 
                          'Please provide vaccination details.')
        
        # Validate: If new animals bought, details required
        if cleaned_data.get('new_animals_bought') and not cleaned_data.get('new_animals_details'):
            self.add_error('new_animals_details', 
                          'Please provide details about the new animals.')
        
        # Validate: If newborn animals exist, count is required
        if cleaned_data.get('newborn_animals'):
            if not cleaned_data.get('newborn_count') or cleaned_data.get('newborn_count', 0) < 1:
                self.add_error('newborn_count', 
                              'Please specify how many newborn animals there were.')
        
        # Validate: If meat sales done, revenue should be provided
        if cleaned_data.get('meat_sales_done'):
            if cleaned_data.get('meat_sales_revenue', 0) <= 0:
                self.add_error('meat_sales_revenue', 
                              'Please specify the revenue from meat sales.')
        
        return cleaned_data
    
    def save(self, production_data=None, commit=True):
        """Save the livestock production record with association to production_data"""
        instance = super().save(commit=False)
        
        if production_data:
            instance.production_data = production_data
        
        if commit:
            instance.save()
        
        return instance



class BusinessUpdateForm(forms.ModelForm):
    """Form for updating business information."""
    
    name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter business name'
        }),
        label="Business Name",
        help_text="This is also your login username"
    )
    
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'business@example.com'
        }),
        label="Business Email"
    )
    
    province = forms.ChoiceField(
        choices=PROVINCE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Province"
    )
    
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+27 XX XXX XXXX'
        }),
        label="Phone Number"
    )
    
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter business address'
        }),
        label="Business Address"
    )
    
    business_owner = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Owner full name'
        }),
        label="Business Owner Name"
    )
    
    class Meta:
        model = Business
        fields = ['name', 'email', 'province', 'phone', 'address', 'business_owner']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        # Check if name is taken by another business (exclude current instance)
        qs = Business.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This business name is already registered.")
        return name
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove spaces and dashes for validation
            cleaned_phone = phone.replace(' ', '').replace('-', '')
            # Basic SA phone validation
            if not cleaned_phone.startswith('+27') and not cleaned_phone.startswith('0'):
                raise forms.ValidationError("Please enter a valid South African phone number.")
            if len(cleaned_phone.replace('+27', '0')) != 10:
                raise forms.ValidationError("Phone number should be 10 digits.")
        return phone


class BusinessPasswordChangeForm(forms.Form):
    """Separate form for password changes."""
    
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter current password'
        }),
        label="Current Password"
    )
    
    new_password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter new password'
        }),
        label="New Password",
        help_text="Minimum 8 characters"
    )
    
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new password'
        }),
        label="Confirm New Password"
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
    
    def clean_current_password(self):
        current = self.cleaned_data.get('current_password')
        if not self.user.check_password(current):
            raise forms.ValidationError("Current password is incorrect.")
        return current
    
    def clean(self):
        cleaned_data = super().clean()
        new_pw = cleaned_data.get('new_password')
        confirm_pw = cleaned_data.get('confirm_password')
        
        if new_pw and confirm_pw and new_pw != confirm_pw:
            raise forms.ValidationError("New passwords do not match.")
        
        return cleaned_data
    
    def save(self):
        self.user.set_password(self.cleaned_data['new_password'])
        self.user.save()
        return self.user
