"""
Django Import-Export resources for production data.
Create this as a separate file: yourapp/resources.py



Resource for importing Google Forms responses with file downloads
Add this to GBVC_database/resource.py

Handles:
- Downloading files from Google Drive links
- Mapping Google Form columns to Django models
- Unique records by (timestamp + business + activity)
"""


from import_export import resources, fields, widgets
from import_export.widgets import ForeignKeyWidget, DateWidget, DecimalWidget, BooleanWidget
from decimal import Decimal
import pandas as pd
import json

from .models import Business

from .models import (
    ProductionData, BushClearing, CharcoalProduction, CharcoalSales,
    EarthBurningMethod, FirewoodProduction, FirewoodSales, BiocharProduction,
    BiocharSales, BriquetteProduction, BriquetteSales, AnimalFeedProduction,
    AnimalFeedSales, PotatoProduction, PotatoSales, ImpactComment,
    SafetyEquipment, LandRestoration
)

import requests
import os
from io import BytesIO
from django.core.files import File
from django.core.files.base import ContentFile
from django.utils import timezone as django_timezone
import pandas as pd
from decimal import Decimal
from datetime import datetime
import re

from import_export import resources, fields
from import_export.widgets import DateWidget, DecimalWidget, DateTimeWidget

from .models import (
    Business, ProductionData, BushClearing, CharcoalProduction, CharcoalSales,
    FirewoodProduction, FirewoodSales, BiocharProduction, BiocharSales,
    BriquetteProduction, BriquetteSales, AnimalFeedProduction, AnimalFeedSales,
    PotatoProduction, PotatoSales, ImpactComment, SafetyEquipment
)


class TimezoneDateTimeWidget(DateTimeWidget):
    """Custom DateTimeWidget that handles timezone conversion"""
    
    def clean(self, value, row=None, *args, **kwargs):
        """Convert naive datetime to timezone-aware"""
        if not value:
            return None
        
        # Get the naive datetime using parent's clean method
        naive_dt = super().clean(value, row, *args, **kwargs)
        
        if naive_dt and not django_timezone.is_aware(naive_dt):
            # Make it timezone-aware
            return django_timezone.make_aware(naive_dt, django_timezone.get_default_timezone())
        
        return naive_dt


class GoogleDriveFileDownloader:
    """Helper class to download files from Google Drive links"""
    
    @staticmethod
    def extract_file_id(drive_url):
        """Extract file ID from Google Drive URL"""
        if pd.isna(drive_url) or not drive_url:
            return None
        
        drive_url = str(drive_url).strip()
        
        # Pattern: https://drive.google.com/open?id=FILE_ID
        # or: https://drive.google.com/file/d/FILE_ID/view
        patterns = [
            r'id=([a-zA-Z0-9_-]+)',
            r'/d/([a-zA-Z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, drive_url)
            if match:
                return match.group(1)
        
        return None
    
    @staticmethod
    def download_file(file_id, timeout=30):
        """
        Download file from Google Drive
        Returns: (file_content, filename) or (None, None) if failed
        """
        if not file_id:
            return None, None
        
        try:
            # Google Drive direct download URL
            download_url = f'https://drive.google.com/uc?export=download&id={file_id}'
            
            response = requests.get(download_url, timeout=timeout, stream=True)
            
            if response.status_code == 200:
                # Try to get filename from headers
                content_disposition = response.headers.get('content-disposition', '')
                filename_match = re.search(r'filename="?([^"]+)"?', content_disposition)
                
                if filename_match:
                    filename = filename_match.group(1)
                else:
                    # Generate filename based on content type
                    content_type = response.headers.get('content-type', '')
                    ext = '.bin'
                    if 'image' in content_type:
                        ext = '.jpg'
                    elif 'pdf' in content_type:
                        ext = '.pdf'
                    elif 'kml' in content_type or 'xml' in content_type:
                        ext = '.kml'
                    filename = f'{file_id}{ext}'
                
                return response.content, filename
            
            return None, None
            
        except Exception as e:
            print(f"Error downloading file {file_id}: {e}")
            return None, None


class GoogleFormsProductionDataResource(resources.ModelResource):
    """
    Resource for importing Google Forms production data with file downloads
    """
    
    timestamp = fields.Field(
        column_name='Timestamp',
        attribute='timestamp',
        widget=TimezoneDateTimeWidget()  # Use custom timezone-aware widget
    )
    
    activity_date = fields.Field(
        column_name='Please select date of activities',
        attribute='activity_date',
        widget=DateWidget(format='%m/%d/%Y')
    )
    
    activities_raw = fields.Field(
        column_name='What work activities were done today?',
        attribute='activities_raw'
    )
    
    province = fields.Field(
        column_name='Which province are you in?',
        attribute='province'
    )
    
    # Multiple business name columns - we'll pick the first non-empty one
    business_name_1 = fields.Field(
        column_name='Please choose the name of your business: ',
        attribute='business_name_1'
    )
    
    business_name_2 = fields.Field(
        column_name='Please select the name of your business: ',
        attribute='business_name_2'
    )
    
    class Meta:
        model = ProductionData
        skip_unchanged = True
        report_skipped = True
        # Use timestamp as unique identifier (now timezone-aware via custom widget)
        import_id_fields = ['timestamp']
        fields = ('timestamp', 'activity_date', 'email', 'province', 'activities', 'other_activity')
    
    def before_import_row(self, row, **kwargs):
        """Prepare row data before import"""
        
        # Find business name from multiple columns
        business_name = None
        for col in ['Please choose the name of your business: ', 
                   'Please select the name of your business: ',
                   'Please select the name of your business:',
                   'Please select the name of your business: ']:
            if col in row and row[col] and str(row[col]).strip():
                business_name = str(row[col]).strip()
                break
        
        row['business_name'] = business_name
        
        # Map province
        province_map = {
            'Eastern Cape': 'EC',
            'Limpopo': 'LP',
            'Mpumalanga': 'MP',
            'North West': 'NW',
            'Western Cape': 'WC',
        }
        province_full = str(row.get('Which province are you in?', '')).strip()
        row['Province'] = province_map.get(province_full, 'EC')
        
        # Parse activities
        activities_str = str(row.get('What work activities were done today?', ''))
        activities_list = []
        
        # Map activities to standardized names
        activity_map = {
            'clearing': ['clearing', 'thinning', 'clear'],
            'burning': ['burning', 'burn', 'kiln'],
            'packaging': ['packaging', 'pack'],
            'transporting': ['transport'],
            'sorting': ['sorting', 'sort'],
            'stacking': ['stacking', 'stack'],
            'land restoration': ['restoration', 'restore'],
            'firewood': ['firewood', 'wood'],
            'charcoal': ['charcoal'],
        }
        
        activities_lower = activities_str.lower()
        for activity_key, keywords in activity_map.items():
            if any(keyword in activities_lower for keyword in keywords):
                if activity_key not in activities_list:
                    activities_list.append(activity_key)
        
        row['activities'] = activities_list if activities_list else ['other']
        
        # Get email from dedicated column if exists
        if 'Email address' in row and row['Email address']:
            row['email'] = str(row['Email address']).strip()
        else:
            # Generate placeholder
            row['email'] = f"{business_name.replace(' ', '').lower()}@gbvc.forms" if business_name else "unknown@gbvc.forms"
    
    def before_save_instance(self, instance, row, **kwargs):
        """Link to business and prepare instance"""
        
        business_name = row.get('business_name')
        
        if not business_name:
            raise ValueError("No business name found in row")
        
        # Get or create business
        try:
            business = Business.objects.get(name=business_name)
        except Business.DoesNotExist:
            # Business doesn't exist - create it
            province = row.get('Province', 'EC')
            email = row.get('email', f"{business_name.replace(' ', '').lower()}@gbvc.forms")
            
            # Map province to cohort
            province_to_cohort = {
                'EC': 'matatiele_incubation',  # Eastern Cape = Matatiele
                'LP': 'limpopo',                # Limpopo = Limpopo
                'NW': 'north_west',             # North West = North West
                'MP': 'mpumalanga',             # Mpumalanga = Mpumalanga
                'WC': 'north_west',             # Western Cape = North West (based on your nw mp data)
            }
            
            cohort_name = province_to_cohort.get(province, 'matatiele_incubation')  # Default to Matatiele
            
            business = Business.objects.create_user(
                name=business_name,
                email=email,
                province=province,
                password='GreenBusiness2024!',
                cohort_name=cohort_name
            )
            print(f"Created new business: {business_name} (Province: {province}, Cohort: {cohort_name})")
        
        instance.business = business
        
        # Note: timestamp is now handled by TimezoneDateTimeWidget in field definition
        # No need to manually set it here
        
        return instance
    
    def after_import_row(self, row, row_result, **kwargs):
        """Create related records and download files"""
        
        if row_result.import_type == 'skip' or kwargs.get('dry_run'):
            return
        
        instance = row_result.instance
        if not instance:
            return
        
        # Create related records
        self._create_bush_clearing(instance, row)
        self._create_charcoal_production(instance, row)
        self._create_charcoal_sales(instance, row)
        self._create_firewood_production(instance, row)
        self._create_firewood_sales(instance, row)
        self._create_animal_feed_production(instance, row)
        self._create_animal_feed_sales(instance, row)
        self._create_potato_production(instance, row)
        self._create_potato_sales(instance, row)
        self._create_biochar_production(instance, row)
        self._create_biochar_sales(instance, row)
        self._create_briquette_production(instance, row)
        self._create_briquette_sales(instance, row)
        self._create_safety_equipment(instance, row)
        self._create_impact_comment(instance, row)
    
    def _safe_decimal(self, value, default=0):
        """Safely convert to Decimal"""
        try:
            if pd.isna(value) or str(value).strip() == '':
                return Decimal(default)
            return Decimal(str(value).replace(',', ''))
        except:
            return Decimal(default)
    
    def _download_and_attach_file(self, drive_url, file_field):
        """Download file from Google Drive and attach to model field"""
        if not drive_url or pd.isna(drive_url):
            return False
        
        downloader = GoogleDriveFileDownloader()
        file_id = downloader.extract_file_id(drive_url)
        
        if not file_id:
            return False
        
        content, filename = downloader.download_file(file_id)
        
        if content and filename:
            file_field.save(filename, ContentFile(content), save=True)
            return True
        
        return False
    
    def _create_bush_clearing(self, production_data, row):
        """Create BushClearing with file attachments"""
        hectares = self._safe_decimal(row.get('From the screenshot you attached above, how many hectares did you clear/thin?  (ha)'))
        
        # Check if clearing happened
        clearing_happened = row.get('Did bush clearing/thinning happen today?', '').lower() == 'yes'
        
        if hectares > 0 or clearing_happened:
            clearing, created = BushClearing.objects.get_or_create(
                production_data=production_data,
                defaults={'hectares': hectares}
            )
            
            # Download and attach photos
            photo_before_url = row.get('Please attach a photo before clearing/thinning')
            photo_after_url = row.get('Please attach a photo after clearing/ thinning')
            screenshot_url = row.get('Please attach a screenshot of the field area measure (Perimeter walk)')
            kml_url = row.get('Please attach the KML FILE of the field area measure (Perimeter walk)')
            
            if created or not clearing.photo_before:
                self._download_and_attach_file(photo_before_url, clearing.photo_before)
            
            if created or not clearing.photo_after:
                self._download_and_attach_file(photo_after_url, clearing.photo_after)
            
            if created or not clearing.screenshot:
                self._download_and_attach_file(screenshot_url, clearing.screenshot)
            
            if created or not clearing.kml_file:
                self._download_and_attach_file(kml_url, clearing.kml_file)
    
    def _create_charcoal_production(self, production_data, row):
        """Create CharcoalProduction"""
        performed = row.get('Did charcoal production happen today?', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('If yes, how much charcoal was produced today (kgs)?'))
        stock = self._safe_decimal(row.get('How much charcoal do you have in stock/ storage ?(kgs)'))
        kilns = int(self._safe_decimal(row.get('How many kilns did you burn?', 0)))
        challenges = str(row.get('Are there any challenges you experience with charcoal production?', ''))
        
        if performed or produced > 0 or stock > 0:
            CharcoalProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced,
                    'stock_kg': stock,
                    'kilns_burned': kilns,
                    'challenges': challenges
                }
            )
    
    def _create_charcoal_sales(self, production_data, row):
        """Create CharcoalSales with invoice"""
        performed = row.get('Did you sell any charcoal today ?', '').lower() == 'yes'
        quantity = self._safe_decimal(row.get('If yes, how much charcoal was sold (kgs)'))
        revenue = self._safe_decimal(row.get('If yes, how much money did you make from the sale? (Rands)'))
        
        if performed or quantity > 0 or revenue > 0:
            sales, created = CharcoalSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
            
            # Download invoice
            invoice_url = row.get('If you made sales, please upload the invoice.')
            if created or not sales.invoice:
                self._download_and_attach_file(invoice_url, sales.invoice)
    
    def _create_firewood_production(self, production_data, row):
        """Create FirewoodProduction"""
        performed = row.get('Did firewood production happen today?', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('If yes, how much firewood was produced today ?(kgs)'))
        stock = self._safe_decimal(row.get('How much firewood do you have in stock/ storage?(kgs)'))
        
        if performed or produced > 0 or stock > 0:
            FirewoodProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced,
                    'stock_kg': stock
                }
            )
    
    def _create_firewood_sales(self, production_data, row):
        """Create FirewoodSales with invoice"""
        performed = row.get('Did you sell any firewood today?', '').lower() == 'yes'
        quantity = self._safe_decimal(row.get('If yes, how much firewood was sold (kgs)'))
        revenue = self._safe_decimal(row.get('How much money did you make from the firewood sales? (Rands)'))
        
        if performed or quantity > 0 or revenue > 0:
            sales, created = FirewoodSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
            
            # Download invoice
            invoice_url = row.get('If you made firewood sales, please upload the invoice.')
            if created or not sales.invoice:
                self._download_and_attach_file(invoice_url, sales.invoice)
    
    def _create_animal_feed_production(self, production_data, row):
        """Create AnimalFeedProduction"""
        performed = row.get('Did you produce animal feed?', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('If yes, how much animal feed did you produce? (kg)'))
        stock = self._safe_decimal(row.get('How much animal feed do you have in stock/ storage? (kg)'))
        
        if performed or produced > 0:
            AnimalFeedProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced,
                    'stock_kg': stock
                }
            )
    
    def _create_animal_feed_sales(self, production_data, row):
        """Create AnimalFeedSales"""
        performed = row.get('Did you make any animal feed sales? ', '').lower() == 'yes'
        quantity = self._safe_decimal(row.get('if yes, how many kg did you sell in animal feed sales ? (kg)'))
        revenue = self._safe_decimal(row.get('if yes, how much did you make in animal feed sales ? (Rands)'))
        
        if performed or quantity > 0 or revenue > 0:
            AnimalFeedSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_potato_production(self, production_data, row):
        """Create PotatoProduction"""
        performed = row.get('Did you produce potatoes?', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('If yes, how many potatoes did you produce (kg)'))
        
        if performed or produced > 0:
            PotatoProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced
                }
            )
    
    def _create_potato_sales(self, production_data, row):
        """Create PotatoSales with invoice"""
        sold_qty = self._safe_decimal(row.get('Did you sell any potatoes ? if so, how many kgs ?'))
        revenue = self._safe_decimal(row.get('How much did you make from the potatoes? (Rands)'))
        
        if sold_qty > 0 or revenue > 0:
            sales, created = PotatoSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': sold_qty > 0,
                    'quantity_kg': sold_qty if sold_qty > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
            
            # Download invoice
            invoice_url = row.get('Please attach an invoice for the Potato sale')
            if created or not sales.invoice:
                self._download_and_attach_file(invoice_url, sales.invoice)
    
    def _create_biochar_production(self, production_data, row):
        """Create BiocharProduction"""
        performed = row.get('Did Biochar production happen today? ', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('How much biochar did you produce today? (kg\'s)'))
        
        if performed or produced > 0:
            BiocharProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced
                }
            )
    
    def _create_biochar_sales(self, production_data, row):
        """Create BiocharSales with invoice"""
        performed = row.get('Did Biochar sales happen today? ', '').lower() == 'yes'
        quantity = self._safe_decimal(row.get('How much biochar did you sell ?(kg)'))
        revenue = self._safe_decimal(row.get('How much money did you make from the biochar sale? (Rands) '))
        
        if performed or quantity > 0 or revenue > 0:
            sales, created = BiocharSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
            
            # Download invoice
            invoice_url = row.get('Please attach an invoice for the Biochar sale.')
            if created or not sales.invoice:
                self._download_and_attach_file(invoice_url, sales.invoice)
    
    def _create_briquette_production(self, production_data, row):
        """Create BriquetteProduction"""
        performed = row.get('Did Briquettes production happen today? ', '').lower() == 'yes'
        produced = self._safe_decimal(row.get('How much briquettes did you produce today? (kg)'))
        banana_poles = self._safe_decimal(row.get('How many kg\'s of banana poles did you collect (If none, please write 0)'))
        
        if performed or produced > 0:
            BriquetteProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'produced_kg': produced,
                    'banana_poles_kg': banana_poles
                }
            )
    
    def _create_briquette_sales(self, production_data, row):
        """Create BriquetteSales"""
        performed = row.get('Did Briquette sales happen today?', '').lower() == 'yes'
        quantity = self._safe_decimal(row.get('If yes, How much did you sell (kg)'))
        revenue = self._safe_decimal(row.get('How much money did you make from the sale? (Rands)'))
        
        if performed or quantity > 0 or revenue > 0:
            BriquetteSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': performed,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_safety_equipment(self, production_data, row):
        """Create SafetyEquipment with PPE photo"""
        ppe_url = row.get('Please upload a clear photo with all employees in full PPE, First Aid kit, Water and Fire kit')
        
        if ppe_url and not pd.isna(ppe_url):
            safety, created = SafetyEquipment.objects.get_or_create(
                production_data=production_data
            )
            
            if created or not safety.ppe_photo:
                self._download_and_attach_file(ppe_url, safety.ppe_photo)
    
    def _create_impact_comment(self, production_data, row):
        """Create ImpactComment"""
        non_production = str(row.get('If there was any non-production, please give a reason for non production.', ''))
        impact_story = str(row.get('Please tell us any good news stories relating to your company and your work, any good results or impact on your life, family or community.', ''))
        other_comments = str(row.get('Please give any comment or other information you could not add in other sections', ''))
        
        if non_production or impact_story or other_comments:
            ImpactComment.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'non_production_reason': non_production,
                    'impact_story': impact_story,
                    'other_comments': other_comments
                }
            )


class BusinessForeignKeyWidget(ForeignKeyWidget):
    """Custom widget that auto-creates businesses if they don't exist"""
    
    def clean(self, value, row=None, *args, **kwargs):
        """Override clean to auto-create business if not found"""
        if not value:
            return None
        
        value_str = str(value).strip()
        if not value_str:
            return None
        
        # Get province from row for auto-creation
        province = 'EC'
        if row:
            province_val = row.get('Province', 'EC')
            if isinstance(province_val, str):
                province = province_val.strip()
        
        # Ensure it's a valid province code
        if province not in ['EC', 'LP', 'MP', 'NW', 'WC']:
            province = 'EC'
        
        # Try to find existing business
        try:
            return self.get_queryset(value_str, row, *args, **kwargs).get(**{self.field: value_str})
        except self.model.DoesNotExist:
            # Business doesn't exist, create it
            print(f"Creating new business: {value_str} ({province})")
            try:
                business = self.model.objects.create(
                    name=value_str,
                    email=f"{value_str.lower().replace(' ', '.')}@gbvc.legacy",
                    province=province,
                    is_active=True
                )
                return business
            except Exception as e:
                print(f"Error creating business {value_str}: {e}")
                raise


class ProductionDataResource(resources.ModelResource):
    """Resource for importing/exporting ProductionData"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='business',
        widget=BusinessForeignKeyWidget(Business, 'name')  # Use custom widget
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='activity_date',
        widget=DateWidget(format='%Y-%m-%d')
    )
    
    activities = fields.Field(
        column_name='activities',
        attribute='activities'
    )
    
    province_display = fields.Field(
        column_name='province_display',
        attribute='province',
        readonly=True
    )
    
    class Meta:
        model = ProductionData
        # Don't use id for import - allow creating new records
        skip_unchanged = True
        report_skipped = True
        fields = (
            'id', 'email', 'activity_date', 'activities', 
            'other_activity', 'province', 'province_display',
            'business_name', 'created_at', 'updated_at'
        )
        export_order = fields

    def dehydrate_province_display(self, production_data):
        """Show full province name on export"""
        return production_data.get_province_display()
    
    def dehydrate_activities(self, production_data):
        """Export activities as pipe-delimited string"""
        if isinstance(production_data.activities, list):
            return '|'.join(production_data.activities)
        return production_data.activities

    def before_import_row(self, row, **kwargs):
        """Transform data before importing"""
        # Map 'producer' column to 'business_name' if needed
        if 'producer' in row and 'business_name' not in row:
            row['business_name'] = row['producer']
        
        # Convert activities string to list if needed
        if 'activities' in row:
            activities_value = row['activities']
            
            # Handle different input types
            if isinstance(activities_value, str):
                # Split by pipe or comma
                if '|' in activities_value:
                    activities = activities_value.split('|')
                elif ',' in activities_value:
                    activities = activities_value.split(',')
                else:
                    activities = [activities_value] if activities_value.strip() else []
                
                # Clean and filter
                row['activities'] = [a.strip() for a in activities if a.strip()]
            elif isinstance(activities_value, list):
                # Already a list, just clean it
                row['activities'] = [str(a).strip() for a in activities_value if str(a).strip()]
            else:
                # Fallback
                row['activities'] = []
    
    def after_import_row(self, row, row_result, **kwargs):
        """Create related records after ProductionData row is imported"""
        # Only create related records if the row was successful and not a dry run
        if row_result.import_type == 'skip' or kwargs.get('dry_run'):
            return
        
        # Get the instance that was just created/updated
        instance = row_result.instance
        if not instance:
            return
        
        # Create all related records based on CSV data
        self._create_bush_clearing(instance, row)
        self._create_charcoal_production(instance, row)
        self._create_charcoal_sales(instance, row)
        self._create_earth_burning(instance, row)
        self._create_firewood_production(instance, row)
        self._create_firewood_sales(instance, row)
        self._create_biochar_production(instance, row)
        self._create_biochar_sales(instance, row)
        self._create_briquette_production(instance, row)
        self._create_briquette_sales(instance, row)
        self._create_animal_feed_production(instance, row)
        self._create_animal_feed_sales(instance, row)
        self._create_potato_production(instance, row)
        self._create_potato_sales(instance, row)
        self._create_impact_comment(instance, row)
    
    def _safe_decimal(self, value, default=0):
        """Safely convert value to Decimal"""
        try:
            if not value or str(value).strip() == '':
                return Decimal(default)
            return Decimal(str(value).replace(',', ''))
        except:
            return Decimal(default)
    
    def _create_bush_clearing(self, production_data, row):
        """Create BushClearing record if relevant data exists"""
        hectares = self._safe_decimal(row.get('hectares_cleared'))
        
        if hectares > 0 or 'clearing' in production_data.activities:
            BushClearing.objects.get_or_create(
                production_data=production_data,
                defaults={'hectares': hectares}
            )
    
    def _create_charcoal_production(self, production_data, row):
        """Create CharcoalProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('charcoal_produced_kg'))
        kilns_burned = int(self._safe_decimal(row.get('kilns_burned')))
        
        if produced > 0 or kilns_burned > 0:
            CharcoalProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'stock_kg': produced,
                    'produced_kg': produced,
                    'kilns_burned': kilns_burned,
                    'challenges': row.get('comments', '')
                }
            )
    
    def _create_charcoal_sales(self, production_data, row):
        """Create CharcoalSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('charcoal_sales_kg'))
        revenue = self._safe_decimal(row.get('charcoal_sales_r'))
        
        if quantity > 0 or revenue > 0:
            CharcoalSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_earth_burning(self, production_data, row):
        """Create EarthBurningMethod record if relevant data exists"""
        produced = self._safe_decimal(row.get('earth_burning_kg'))
        
        if produced > 0:
            EarthBurningMethod.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'challenges': row.get('comments', '')
                }
            )
    
    def _create_firewood_production(self, production_data, row):
        """Create FirewoodProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('wood_harvested_kg'))
        
        if produced > 0:
            FirewoodProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'stock_kg': produced
                }
            )
    
    def _create_firewood_sales(self, production_data, row):
        """Create FirewoodSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('wood_sales_kg'))
        revenue = self._safe_decimal(row.get('wood_sales_r'))
        
        if quantity > 0 or revenue > 0:
            FirewoodSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_biochar_production(self, production_data, row):
        """Create BiocharProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('biochar_produced_kg'))
        
        if produced > 0:
            BiocharProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced
                }
            )
    
    def _create_biochar_sales(self, production_data, row):
        """Create BiocharSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('biochar_sales_kg'))
        revenue = self._safe_decimal(row.get('biochar_sales_r'))
        
        if quantity > 0 or revenue > 0:
            BiocharSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_briquette_production(self, production_data, row):
        """Create BriquetteProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('briquette_produced_kg'))
        banana_poles = self._safe_decimal(row.get('banana_poles_kg'))
        
        if produced > 0 or banana_poles > 0:
            BriquetteProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'banana_poles_kg': banana_poles
                }
            )
    
    def _create_briquette_sales(self, production_data, row):
        """Create BriquetteSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('briquette_sales_kg'))
        revenue = self._safe_decimal(row.get('briquette_sales_r'))
        
        if quantity > 0 or revenue > 0:
            BriquetteSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_animal_feed_production(self, production_data, row):
        """Create AnimalFeedProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('animal_feed_produced_kg'))
        
        if produced > 0:
            AnimalFeedProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'stock_kg': produced
                }
            )
    
    def _create_animal_feed_sales(self, production_data, row):
        """Create AnimalFeedSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('animal_feed_sales_kg'))
        revenue = self._safe_decimal(row.get('animal_feed_sales_r'))
        
        if quantity > 0 or revenue > 0:
            AnimalFeedSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_potato_production(self, production_data, row):
        """Create PotatoProduction record if relevant data exists"""
        produced = self._safe_decimal(row.get('potatoes_produced_kg'))
        
        if produced > 0:
            PotatoProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced
                }
            )
    
    def _create_potato_sales(self, production_data, row):
        """Create PotatoSales record if relevant data exists"""
        quantity = self._safe_decimal(row.get('potatoes_sales_kg'))
        revenue = self._safe_decimal(row.get('potatoes_sales_r'))
        
        if quantity > 0 or revenue > 0:
            PotatoSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else None,
                    'revenue': revenue if revenue > 0 else None
                }
            )
    
    def _create_impact_comment(self, production_data, row):
        """Create ImpactComment record if comments exist"""
        comments = row.get('comments', '').strip()
        
        if comments:
            ImpactComment.objects.get_or_create(
                production_data=production_data,
                defaults={'other_comments': comments}
            )


class BushClearingResource(resources.ModelResource):
    """Resource for importing/exporting BushClearing"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    hectares = fields.Field(
        column_name='hectares',
        attribute='hectares',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = BushClearing
        fields = (
            'id', 'business_name', 'activity_date', 'province',
            'hectares', 'photo_before', 'photo_after', 'screenshot', 'kml_file'
        )
        export_order = fields


class CharcoalProductionResource(resources.ModelResource):
    """Resource for importing/exporting CharcoalProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    stock_kg = fields.Field(
        column_name='stock_kg',
        attribute='stock_kg',
        widget=DecimalWidget()
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = CharcoalProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 'performed',
            'stock_kg', 'produced_kg', 'kilns_burned', 'challenges'
        )
        export_order = fields


class CharcoalSalesResource(resources.ModelResource):
    """Resource for importing/exporting CharcoalSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = CharcoalSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 'performed',
            'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, charcoal_sales):
        """Calculate price per kg on export"""
        if charcoal_sales.quantity_kg and charcoal_sales.revenue:
            if charcoal_sales.quantity_kg > 0:
                return charcoal_sales.revenue / charcoal_sales.quantity_kg
        return None


class EarthBurningMethodResource(resources.ModelResource):
    """Resource for importing/exporting EarthBurningMethod"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = EarthBurningMethod
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'produced_kg', 'challenges'
        )
        export_order = fields


class FirewoodProductionResource(resources.ModelResource):
    """Resource for importing/exporting FirewoodProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    stock_kg = fields.Field(
        column_name='stock_kg',
        attribute='stock_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = FirewoodProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'produced_kg', 'stock_kg'
        )
        export_order = fields


class FirewoodSalesResource(resources.ModelResource):
    """Resource for importing/exporting FirewoodSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = FirewoodSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, firewood_sales):
        """Calculate price per kg on export"""
        if firewood_sales.quantity_kg and firewood_sales.revenue:
            if firewood_sales.quantity_kg > 0:
                return firewood_sales.revenue / firewood_sales.quantity_kg
        return None


class BiocharProductionResource(resources.ModelResource):
    """Resource for importing/exporting BiocharProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = BiocharProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'produced_kg'
        )
        export_order = fields


class BiocharSalesResource(resources.ModelResource):
    """Resource for importing/exporting BiocharSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = BiocharSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, biochar_sales):
        """Calculate price per kg on export"""
        if biochar_sales.quantity_kg and biochar_sales.revenue:
            if biochar_sales.quantity_kg > 0:
                return biochar_sales.revenue / biochar_sales.quantity_kg
        return None


class BriquetteProductionResource(resources.ModelResource):
    """Resource for importing/exporting BriquetteProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    banana_poles_kg = fields.Field(
        column_name='banana_poles_kg',
        attribute='banana_poles_kg',
        widget=DecimalWidget()
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = BriquetteProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'banana_poles_kg', 'produced_kg'
        )
        export_order = fields


class BriquetteSalesResource(resources.ModelResource):
    """Resource for importing/exporting BriquetteSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = BriquetteSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, briquette_sales):
        """Calculate price per kg on export"""
        if briquette_sales.quantity_kg and briquette_sales.revenue:
            if briquette_sales.quantity_kg > 0:
                return briquette_sales.revenue / briquette_sales.quantity_kg
        return None


class AnimalFeedProductionResource(resources.ModelResource):
    """Resource for importing/exporting AnimalFeedProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    stock_kg = fields.Field(
        column_name='stock_kg',
        attribute='stock_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = AnimalFeedProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'produced_kg', 'stock_kg'
        )
        export_order = fields


class AnimalFeedSalesResource(resources.ModelResource):
    """Resource for importing/exporting AnimalFeedSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = AnimalFeedSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, animal_feed_sales):
        """Calculate price per kg on export"""
        if animal_feed_sales.quantity_kg and animal_feed_sales.revenue:
            if animal_feed_sales.quantity_kg > 0:
                return animal_feed_sales.revenue / animal_feed_sales.quantity_kg
        return None


class PotatoProductionResource(resources.ModelResource):
    """Resource for importing/exporting PotatoProduction"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    produced_kg = fields.Field(
        column_name='produced_kg',
        attribute='produced_kg',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = PotatoProduction
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'produced_kg'
        )
        export_order = fields


class PotatoSalesResource(resources.ModelResource):
    """Resource for importing/exporting PotatoSales"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    quantity_kg = fields.Field(
        column_name='quantity_kg',
        attribute='quantity_kg',
        widget=DecimalWidget()
    )
    
    revenue = fields.Field(
        column_name='revenue',
        attribute='revenue',
        widget=DecimalWidget()
    )
    
    price_per_kg = fields.Field(
        column_name='price_per_kg',
        readonly=True
    )
    
    class Meta:
        model = PotatoSales
        fields = (
            'id', 'business_name', 'activity_date', 'province', 
            'performed', 'quantity_kg', 'revenue', 'price_per_kg', 'invoice'
        )
        export_order = fields
    
    def dehydrate_price_per_kg(self, potato_sales):
        """Calculate price per kg on export"""
        if potato_sales.quantity_kg and potato_sales.revenue:
            if potato_sales.quantity_kg > 0:
                return potato_sales.revenue / potato_sales.quantity_kg
        return None


class LandRestorationResource(resources.ModelResource):
    """Resource for importing/exporting LandRestoration"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    hectares_restored = fields.Field(
        column_name='hectares_restored',
        attribute='hectares_restored',
        widget=DecimalWidget()
    )
    
    class Meta:
        model = LandRestoration
        fields = (
            'id', 'business_name', 'activity_date', 'province',
            'hectares_restored', 'methods_used', 'erosion_control_implemented',
            'erosion_control_methods', 'notable_observations', 'wildlife_sightings',
            'soil_condition_notes', 'grazing_condition', 'additional_notes',
            'photo_before', 'photo_after', 'observation_photos', 'kml_file'
        )
        export_order = fields


class ImpactCommentResource(resources.ModelResource):
    """Resource for importing/exporting ImpactComment"""
    
    business_name = fields.Field(
        column_name='business_name',
        attribute='production_data__business__name',
        readonly=True
    )
    
    activity_date = fields.Field(
        column_name='activity_date',
        attribute='production_data__activity_date',
        widget=DateWidget(format='%Y-%m-%d'),
        readonly=True
    )
    
    province = fields.Field(
        column_name='province',
        attribute='production_data__province',
        readonly=True
    )
    
    class Meta:
        model = ImpactComment
        fields = (
            'id', 'business_name', 'activity_date', 'province',
            'non_production_reason', 'impact_story', 'other_comments'
        )


class GBVCProductionDataResource(resources.ModelResource):
    """
    Resource for importing GBVC production data from 'data to transfer.xlsx' format
    Maps from actual Excel columns (Producer, Datestart, etc.) to ProductionData model
    """
    
    activity_date = fields.Field(
        column_name='Datestart',
        attribute='activity_date',
        widget=DateWidget(format='%Y-%m-%d')
    )
    
    email = fields.Field(
        column_name='email',
        attribute='email'
    )
    
    province = fields.Field(
        column_name='Province',
        attribute='province'
    )
    
    activities = fields.Field(
        column_name='activities',
        attribute='activities'
    )
    
    producer = fields.Field(
        column_name='Producer',
        attribute='producer'  # Temporary field for before_save_instance
    )
    
    class Meta:
        model = ProductionData
        skip_unchanged = True
        report_skipped = True
        import_id_fields = ['activity_date']  # Use date as unique identifier
        fields = ('activity_date', 'email', 'province', 'activities', 'other_activity', 'producer')
    
    def before_import_row(self, row, **kwargs):
        """Transform GBVC Excel format to ProductionData format"""
        
        # Ensure email field exists (use producer name as fallback)
        if not row.get('email') or str(row.get('email')).strip() == '':
            producer = row.get('Producer', 'unknown')
            row['email'] = f"{str(producer).lower().replace(' ', '.')}@gbvc.import"
        
        # Map province names to codes
        province_full = str(row.get('Province', '')).strip()
        province_map = {
            'Eastern Cape': 'EC',
            'Limpopo': 'LP',
            'Mpumalanga': 'MP',
            'North West': 'NW',
            'Western Cape': 'WC',
        }
        row['Province'] = province_map.get(province_full, 'EC')
        
        # Collect activities from Activity columns (ActivityMonday through ActivityFriday)
        activities_list = []
        for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']:
            activity_col = f'Activity{day}'
            if activity_col in row and row[activity_col]:
                activity_value = str(row[activity_col]).strip()
                if activity_value and activity_value.lower() != 'nan':
                    # Split multiple activities by comma
                    for act in activity_value.split(','):
                        act_clean = act.strip()
                        if act_clean:
                            activities_list.append(act_clean)
        
        # Store activities as JSON list
        row['activities'] = activities_list if activities_list else []
    
    def before_save_instance(self, instance, row, **kwargs):
        """Handle business FK creation before saving"""
        # Get or create the business
        producer_name = row.get('Producer', 'Unknown Business')
        province = instance.province if hasattr(instance, 'province') else 'EC'
        
        try:
            business, created = Business.objects.get_or_create(
                name=producer_name,
                defaults={
                    'email': f"{str(producer_name).lower().replace(' ', '.')}@gbvc.legacy",
                    'province': province,
                    'is_active': True
                }
            )
            instance.business = business
        except Exception as e:
            print(f"Error creating/getting business {producer_name}: {e}")
            raise
        
        return instance
    
    def after_import_row(self, row, row_result, **kwargs):
        """Create related records after ProductionData import"""
        
        if row_result.import_type == 'skip' or kwargs.get('dry_run'):
            return
        
        instance = row_result.instance
        if not instance:
            return
        
        # Create related records from the row data
        self._create_bush_clearing(instance, row)
        self._create_charcoal_production(instance, row)
        self._create_charcoal_sales(instance, row)
        self._create_firewood_production(instance, row)
        self._create_firewood_sales(instance, row)
        self._create_animal_feed_production(instance, row)
        self._create_animal_feed_sales(instance, row)
        self._create_potato_production(instance, row)
        self._create_potato_sales(instance, row)
        self._create_biochar_production(instance, row)
        self._create_biochar_sales(instance, row)
        self._create_impact_comment(instance, row)
    
    def _safe_decimal(self, value, default=0):
        """Safely convert value to Decimal"""
        try:
            if value is None or pd.isna(value):
                return Decimal(default)
            if str(value).strip() == '':
                return Decimal(default)
            return Decimal(str(value).replace(',', ''))
        except:
            return Decimal(default)
    
    def _create_bush_clearing(self, production_data, row):
        """Create BushClearing from Hectaresclearedha"""
        hectares = self._safe_decimal(row.get('Hectaresclearedha'))
        if hectares > 0:
            BushClearing.objects.get_or_create(
                production_data=production_data,
                defaults={'hectares': hectares}
            )
    
    def _create_charcoal_production(self, production_data, row):
        """Create CharcoalProduction from charcoal columns"""
        produced = self._safe_decimal(row.get('CharcoalproducedKgs'))
        kilns_burned = int(self._safe_decimal(row.get('Kilnsburned', 0)))
        
        if produced > 0 or kilns_burned > 0:
            CharcoalProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'stock_kg': produced,
                    'kilns_burned': kilns_burned,
                    'challenges': row.get('Comments', '')
                }
            )
    
    def _create_charcoal_sales(self, production_data, row):
        """Create CharcoalSales from sales columns"""
        quantity = self._safe_decimal(row.get('CharcoalSaleskg'))
        revenue = self._safe_decimal(row.get('CharcoalSalesR'))
        
        if quantity > 0 or revenue > 0:
            CharcoalSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else 0,
                    'revenue': revenue if revenue > 0 else 0
                }
            )
    
    def _create_firewood_production(self, production_data, row):
        """Create FirewoodProduction from wood harvested"""
        produced = self._safe_decimal(row.get('Woodharvestedkgs'))
        
        if produced > 0:
            FirewoodProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'stock_kg': produced
                }
            )
    
    def _create_firewood_sales(self, production_data, row):
        """Create FirewoodSales from wood sales"""
        quantity = self._safe_decimal(row.get('WoodSaleskg'))
        revenue = self._safe_decimal(row.get('WoodSalesR'))
        
        if quantity > 0 or revenue > 0:
            FirewoodSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else 0,
                    'revenue': revenue if revenue > 0 else 0
                }
            )
    
    def _create_animal_feed_production(self, production_data, row):
        """Create AnimalFeedProduction"""
        produced = self._safe_decimal(row.get('AnimalFeedProducedKgs'))
        
        if produced > 0:
            AnimalFeedProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced,
                    'stock_kg': produced
                }
            )
    
    def _create_animal_feed_sales(self, production_data, row):
        """Create AnimalFeedSales"""
        quantity = self._safe_decimal(row.get('AnimalFeedSalesKg'))
        revenue = self._safe_decimal(row.get('AnimalFeedSalesR'))
        
        if quantity > 0 or revenue > 0:
            AnimalFeedSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else 0,
                    'revenue': revenue if revenue > 0 else 0
                }
            )
    
    def _create_potato_production(self, production_data, row):
        """Create PotatoProduction"""
        produced = self._safe_decimal(row.get('PotatosProducedKgs'))
        
        if produced > 0:
            PotatoProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced
                }
            )
    
    def _create_potato_sales(self, production_data, row):
        """Create PotatoSales"""
        quantity = self._safe_decimal(row.get('PotatosSaleskg'))
        revenue = self._safe_decimal(row.get('PotatosSalesR'))
        
        if quantity > 0 or revenue > 0:
            PotatoSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else 0,
                    'revenue': revenue if revenue > 0 else 0
                }
            )
    
    def _create_biochar_production(self, production_data, row):
        """Create BiocharProduction"""
        produced = self._safe_decimal(row.get('BiocharProduedKgs'))
        
        if produced > 0:
            BiocharProduction.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'produced_kg': produced
                }
            )
    
    def _create_biochar_sales(self, production_data, row):
        """Create BiocharSales"""
        quantity = self._safe_decimal(row.get('BiocharSaleskg'))
        revenue = self._safe_decimal(row.get('BiocharSalesR'))
        
        if quantity > 0 or revenue > 0:
            BiocharSales.objects.get_or_create(
                production_data=production_data,
                defaults={
                    'performed': True,
                    'quantity_kg': quantity if quantity > 0 else 0,
                    'revenue': revenue if revenue > 0 else 0
                }
            )
    
    def _create_impact_comment(self, production_data, row):
        """Create ImpactComment"""
        comments = row.get('Comments', '')
        if comments and str(comments).strip():
            ImpactComment.objects.get_or_create(
                production_data=production_data,
                defaults={'other_comments': str(comments)}
            )
        export_order = fields