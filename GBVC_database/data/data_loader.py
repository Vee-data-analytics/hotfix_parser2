"""
Data loader for GBVC Analytics Dashboard.
Comprehensive loader for all production-related models.
"""

import logging
import pandas as pd
from decimal import Decimal

logger = logging.getLogger(__name__)


class DjangoDataLoader:
    """Load production data from Django ORM."""
    
    def __init__(self):
        self.data_source = "django"
    
    def _safe_decimal(self, value):
        """Safely convert Decimal/any value to float."""
        if value is None:
            return 0.0
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0
    
    def _safe_get(self, obj, attr, default=None):
        """Safely get attribute from object that might not exist."""
        try:
            if obj and hasattr(obj, attr):
                return getattr(obj, attr)
            return default
        except Exception:
            return default
    
    def _get_related(self, prod, related_name):
        """Safely get a related OneToOne object."""
        try:
            return getattr(prod, related_name, None)
        except Exception:
            return None
    
    def load_data(self, business_filter=None):
        """Load data from all Django production models."""
        from GBVC_database.models import ProductionData
        
        logger.info("Loading data from Django ORM")
        
        # Build query with all select_related to avoid N+1 queries
        query = ProductionData.objects.select_related(
            'business',
            # All OneToOne related models
            'land_restoration',
            'herbicide_application',
            'bush_clearing',
            'charcoal_production',
            'charcoal_sales',
            'earth_burning',
            'firewood_production',
            'firewood_sales',
            'biochar_production',
            'biochar_sales',
            'briquette_production',
            'briquette_sales',
            'animal_feed_production',
            'animal_feed_sales',
            'potato_production',
            'potato_sales',
            'impact_comment',
            'safety_equipment',
            'crop_farming',
        ).prefetch_related(
            # ManyToMany and reverse FKs for CropFarming
            'crop_farming__which_crop',
            'crop_farming__activities_performed',
            'crop_farming__inputs_applied',
            'crop_farming__pests_identified',
            'crop_farming__diseases_identified',
            'crop_farming__harvests',
            'crop_farming__harvests__crop',
            'crop_farming__sales',
            'crop_farming__sales__crop',
            'crop_farming__sales__client',
            # Land restoration related
            'land_restoration__erosion_methods',
            'land_restoration__equipment_used',
            # Herbicide KML files
            'herbicide_application__kml_files',
        ).all()
        
        if business_filter:
            query = query.filter(business__name=business_filter)
        
        data = []
        for prod in query:
            # Get all related objects
            land_rest = self._get_related(prod, 'land_restoration')
            herbicide = self._get_related(prod, 'herbicide_application')
            bush_clear = self._get_related(prod, 'bush_clearing')
            charcoal_prod = self._get_related(prod, 'charcoal_production')
            charcoal_sale = self._get_related(prod, 'charcoal_sales')
            earth_burn = self._get_related(prod, 'earth_burning')
            firewood_prod = self._get_related(prod, 'firewood_production')
            firewood_sale = self._get_related(prod, 'firewood_sales')
            biochar_prod = self._get_related(prod, 'biochar_production')
            biochar_sale = self._get_related(prod, 'biochar_sales')
            briquette_prod = self._get_related(prod, 'briquette_production')
            briquette_sale = self._get_related(prod, 'briquette_sales')
            animal_feed_prod = self._get_related(prod, 'animal_feed_production')
            animal_feed_sale = self._get_related(prod, 'animal_feed_sales')
            potato_prod = self._get_related(prod, 'potato_production')
            potato_sale = self._get_related(prod, 'potato_sales')
            impact = self._get_related(prod, 'impact_comment')
            crop_farm = self._get_related(prod, 'crop_farming')
            
            row = {
                # === CORE FIELDS ===
                'RecordID': prod.id,
                'ActivityDate': prod.activity_date,
                'Timestamp': prod.timestamp,
                'CreatedAt': prod.created_at,
                'Email': prod.email,
                
                # === BUSINESS INFO ===
                'BusinessName': prod.business.name if prod.business else None,
                'BusinessOwner': self._safe_get(prod.business, 'business_owner'),
                'CohortName': self._safe_get(prod.business, 'cohort_name'),
                'Category': self._safe_get(prod.business, 'category'),
                'Province': prod.province or self._safe_get(prod.business, 'province'),
                
                # === ACTIVITIES ===
                'Activities': prod.activities or [],
                'OtherActivity': prod.other_activity,
                
                # === BUSH CLEARING ===
                'BushClearingHectares': self._safe_decimal(self._safe_get(bush_clear, 'hectares')),
                'HasBushClearingPhotoBefore': bool(self._safe_get(bush_clear, 'photo_before')),
                'HasBushClearingPhotoAfter': bool(self._safe_get(bush_clear, 'photo_after')),
                'HasBushClearingKML': bool(self._safe_get(bush_clear, 'kml_file')),
                
                # === LAND RESTORATION ===
                'HectaresRestored': self._safe_decimal(self._safe_get(land_rest, 'hectares_restored')),
                'RestorationMethodsUsed': self._safe_get(land_rest, 'methods_used'),
                'ErosionControlImplemented': self._safe_get(land_rest, 'erosion_control_implemented', False),
                'ErosionControlMethods': self._safe_get(land_rest, 'erosion_control_methods'),
                'NotableObservations': self._safe_get(land_rest, 'notable_observations'),
                'WildlifeSightings': self._safe_get(land_rest, 'wildlife_sightings'),
                'SoilConditionNotes': self._safe_get(land_rest, 'soil_condition_notes'),
                'GrazingCondition': self._safe_get(land_rest, 'grazing_condition'),
                'RestorationNotes': self._safe_get(land_rest, 'additional_notes'),
                
                # === HERBICIDE APPLICATION ===
                'HerbicideTypes': self._safe_get(herbicide, 'herbicide_types', []),
                'HerbicideAmounts': self._safe_get(herbicide, 'herbicide_amounts', {}),
                'HerbicideAreaCovered': self._safe_decimal(self._safe_get(herbicide, 'total_area_covered')),
                'InvasiveSpeciesTargeted': self._safe_get(herbicide, 'invasive_species_targeted', []),
                'HerbicideIssues': self._safe_get(herbicide, 'issues_experienced', False),
                'HerbicideIssueDetails': self._safe_get(herbicide, 'issue_details'),
                
                # === CHARCOAL PRODUCTION ===
                'CharcoalProduced': self._safe_get(charcoal_prod, 'performed', False),
                'CharcoalProducedKgs': self._safe_decimal(self._safe_get(charcoal_prod, 'produced_kg')),
                'CharcoalStockKgs': self._safe_decimal(self._safe_get(charcoal_prod, 'stock_kg')),
                'KilnsBurned': self._safe_decimal(self._safe_get(charcoal_prod, 'kilns_burned')),
                'CharcoalChallenges': self._safe_get(charcoal_prod, 'challenges'),
                
                # === CHARCOAL SALES ===
                'CharcoalSold': self._safe_get(charcoal_sale, 'performed', False),
                'CharcoalSoldKgs': self._safe_decimal(self._safe_get(charcoal_sale, 'quantity_kg')),
                'CharcoalRevenueR': self._safe_decimal(self._safe_get(charcoal_sale, 'revenue')),
                'HasCharcoalInvoice': bool(self._safe_get(charcoal_sale, 'invoice')),
                
                # === EARTH BURNING ===
                'EarthBurningPerformed': self._safe_get(earth_burn, 'performed', False),
                'EarthBurningProducedKgs': self._safe_decimal(self._safe_get(earth_burn, 'produced_kg')),
                'EarthBurningChallenges': self._safe_get(earth_burn, 'challenges'),
                
                # === FIREWOOD PRODUCTION ===
                'FirewoodProduced': self._safe_get(firewood_prod, 'performed', False),
                'FirewoodProducedKgs': self._safe_decimal(self._safe_get(firewood_prod, 'produced_kg')),
                'FirewoodStockKgs': self._safe_decimal(self._safe_get(firewood_prod, 'stock_kg')),
                
                # === FIREWOOD SALES ===
                'FirewoodSold': self._safe_get(firewood_sale, 'performed', False),
                'FirewoodSoldKgs': self._safe_decimal(self._safe_get(firewood_sale, 'quantity_kg')),
                'FirewoodRevenueR': self._safe_decimal(self._safe_get(firewood_sale, 'revenue')),
                'HasFirewoodInvoice': bool(self._safe_get(firewood_sale, 'invoice')),
                
                # === BIOCHAR PRODUCTION ===
                'BiocharProduced': self._safe_get(biochar_prod, 'performed', False),
                'BiocharProducedKgs': self._safe_decimal(self._safe_get(biochar_prod, 'produced_kg')),
                
                # === BIOCHAR SALES ===
                'BiocharSold': self._safe_get(biochar_sale, 'performed', False),
                'BiocharSoldKgs': self._safe_decimal(self._safe_get(biochar_sale, 'quantity_kg')),
                'BiocharRevenueR': self._safe_decimal(self._safe_get(biochar_sale, 'revenue')),
                'HasBiocharInvoice': bool(self._safe_get(biochar_sale, 'invoice')),
                
                # === BRIQUETTE PRODUCTION ===
                'BriquetteProduced': self._safe_get(briquette_prod, 'performed', False),
                'BriquetteProducedKgs': self._safe_decimal(self._safe_get(briquette_prod, 'produced_kg')),
                'BananaPoleCollectedKgs': self._safe_decimal(self._safe_get(briquette_prod, 'banana_poles_kg')),
                
                # === BRIQUETTE SALES ===
                'BriquetteSold': self._safe_get(briquette_sale, 'performed', False),
                'BriquetteSoldKgs': self._safe_decimal(self._safe_get(briquette_sale, 'quantity_kg')),
                'BriquetteRevenueR': self._safe_decimal(self._safe_get(briquette_sale, 'revenue')),
                'HasBriquetteInvoice': bool(self._safe_get(briquette_sale, 'invoice')),
                
                # === ANIMAL FEED PRODUCTION ===
                'AnimalFeedProduced': self._safe_get(animal_feed_prod, 'performed', False),
                'AnimalFeedProducedKgs': self._safe_decimal(self._safe_get(animal_feed_prod, 'produced_kg')),
                'AnimalFeedStockKgs': self._safe_decimal(self._safe_get(animal_feed_prod, 'stock_kg')),
                
                # === ANIMAL FEED SALES ===
                'AnimalFeedSold': self._safe_get(animal_feed_sale, 'performed', False),
                'AnimalFeedSoldKgs': self._safe_decimal(self._safe_get(animal_feed_sale, 'quantity_kg')),
                'AnimalFeedRevenueR': self._safe_decimal(self._safe_get(animal_feed_sale, 'revenue')),
                'HasAnimalFeedInvoice': bool(self._safe_get(animal_feed_sale, 'invoice')),
                
                # === POTATO PRODUCTION ===
                'PotatoProduced': self._safe_get(potato_prod, 'performed', False),
                'PotatoProducedKgs': self._safe_decimal(self._safe_get(potato_prod, 'produced_kg')),
                
                # === POTATO SALES ===
                'PotatoSold': self._safe_get(potato_sale, 'performed', False),
                'PotatoSoldKgs': self._safe_decimal(self._safe_get(potato_sale, 'quantity_kg')),
                'PotatoRevenueR': self._safe_decimal(self._safe_get(potato_sale, 'revenue')),
                'HasPotatoInvoice': bool(self._safe_get(potato_sale, 'invoice')),
                
                # === CROP FARMING ===
                'CropFarmingDate': self._safe_get(crop_farm, 'date'),
                'CropAreaWorkedHa': self._safe_decimal(self._safe_get(crop_farm, 'area_worked_hectares')),
                'CropsWorkedOn': self._get_crop_list(crop_farm),
                'CropActivitiesPerformed': self._get_activity_list(crop_farm),
                'CropInputsApplied': self._get_input_list(crop_farm),
                'PestsIdentified': self._get_pest_list(crop_farm),
                'DiseasesObserved': self._safe_get(crop_farm, 'diseases_observed', False),
                'DiseasesIdentified': self._get_disease_list(crop_farm),
                'SoldProduceToday': self._safe_get(crop_farm, 'sold_produce_today', False),
                'CropTotalHarvestedKg': self._get_crop_harvest_total(crop_farm),
                'CropTotalSoldKg': self._get_crop_sales_total_kg(crop_farm),
                'CropTotalRevenueR': self._get_crop_sales_total_revenue(crop_farm),
                
                # === IMPACT & COMMENTS ===
                'NonProductionReason': self._safe_get(impact, 'non_production_reason'),
                'ImpactStory': self._safe_get(impact, 'impact_story'),
                'OtherComments': self._safe_get(impact, 'other_comments'),
            }
            
            data.append(row)
        
        df = pd.DataFrame(data)
        logger.info(f"Loaded {len(df)} records from Django")
        return df
    
    def _get_crop_list(self, crop_farm):
        """Get list of crops worked on."""
        if not crop_farm:
            return []
        try:
            return [crop.crop_type for crop in crop_farm.which_crop.all()]
        except Exception:
            return []
    
    def _get_activity_list(self, crop_farm):
        """Get list of activities performed."""
        if not crop_farm:
            return []
        try:
            return [act.name for act in crop_farm.activities_performed.all()]
        except Exception:
            return []
    
    def _get_input_list(self, crop_farm):
        """Get list of inputs applied."""
        if not crop_farm:
            return []
        try:
            return [inp.name for inp in crop_farm.inputs_applied.all()]
        except Exception:
            return []
    
    def _get_pest_list(self, crop_farm):
        """Get list of pests identified."""
        if not crop_farm:
            return []
        try:
            return [pest.name for pest in crop_farm.pests_identified.all()]
        except Exception:
            return []
    
    def _get_disease_list(self, crop_farm):
        """Get list of diseases identified."""
        if not crop_farm:
            return []
        try:
            return [disease.name for disease in crop_farm.diseases_identified.all()]
        except Exception:
            return []
    
    def _get_crop_harvest_total(self, crop_farm):
        """Get total harvested kg from crop farming."""
        if not crop_farm:
            return 0.0
        try:
            return float(sum(h.quantity_kg for h in crop_farm.harvests.all()))
        except Exception:
            return 0.0
    
    def _get_crop_sales_total_kg(self, crop_farm):
        """Get total sold kg from crop farming."""
        if not crop_farm:
            return 0.0
        try:
            return float(sum(s.quantity_kg for s in crop_farm.sales.all()))
        except Exception:
            return 0.0
    
    def _get_crop_sales_total_revenue(self, crop_farm):
        """Get total revenue from crop sales."""
        if not crop_farm:
            return 0.0
        try:
            return float(sum(s.revenue_rands for s in crop_farm.sales.all()))
        except Exception:
            return 0.0


def load_and_process_data(business_filter=None):
    """Main entry point for loading data."""
    loader = DjangoDataLoader()
    raw_df = loader.load_data(business_filter=business_filter)
    
    if raw_df.empty:
        return raw_df
    
    # Ensure numeric columns are float
    numeric_cols = [
        'BushClearingHectares', 'HectaresRestored', 'HerbicideAreaCovered',
        'CharcoalProducedKgs', 'CharcoalStockKgs', 'KilnsBurned',
        'CharcoalSoldKgs', 'CharcoalRevenueR',
        'EarthBurningProducedKgs',
        'FirewoodProducedKgs', 'FirewoodStockKgs', 'FirewoodSoldKgs', 'FirewoodRevenueR',
        'BiocharProducedKgs', 'BiocharSoldKgs', 'BiocharRevenueR',
        'BriquetteProducedKgs', 'BananaPoleCollectedKgs', 'BriquetteSoldKgs', 'BriquetteRevenueR',
        'AnimalFeedProducedKgs', 'AnimalFeedStockKgs', 'AnimalFeedSoldKgs', 'AnimalFeedRevenueR',
        'PotatoProducedKgs', 'PotatoSoldKgs', 'PotatoRevenueR',
        'CropAreaWorkedHa', 'CropTotalHarvestedKg', 'CropTotalSoldKg', 'CropTotalRevenueR',
    ]
    
    for col in numeric_cols:
        if col in raw_df.columns:
            raw_df[col] = pd.to_numeric(raw_df[col], errors='coerce').fillna(0)
    
    # Add derived metrics
    raw_df = _add_derived_metrics(raw_df)
    
    return raw_df


def _add_derived_metrics(df):
    """Add calculated metrics to dataframe."""
    
    # === TOTALS ===
    
    # Total hectares (cleared + restored + herbicide + crop)
    hectare_cols = ['BushClearingHectares', 'HectaresRestored', 'HerbicideAreaCovered', 'CropAreaWorkedHa']
    existing_hectare_cols = [c for c in hectare_cols if c in df.columns]
    if existing_hectare_cols:
        df['TotalHectaresWorked'] = df[existing_hectare_cols].sum(axis=1)
    
    # Total production (all products in kg)
    production_cols = [
        'CharcoalProducedKgs', 'EarthBurningProducedKgs', 'FirewoodProducedKgs',
        'BiocharProducedKgs', 'BriquetteProducedKgs', 'AnimalFeedProducedKgs',
        'PotatoProducedKgs', 'CropTotalHarvestedKg'
    ]
    existing_prod_cols = [c for c in production_cols if c in df.columns]
    if existing_prod_cols:
        df['TotalProductionKgs'] = df[existing_prod_cols].sum(axis=1)
    
    # Total revenue (all sales)
    revenue_cols = [
        'CharcoalRevenueR', 'FirewoodRevenueR', 'BiocharRevenueR',
        'BriquetteRevenueR', 'AnimalFeedRevenueR', 'PotatoRevenueR', 'CropTotalRevenueR'
    ]
    existing_rev_cols = [c for c in revenue_cols if c in df.columns]
    if existing_rev_cols:
        df['TotalRevenueR'] = df[existing_rev_cols].sum(axis=1)
    
    # Total sold (all products in kg)
    sold_cols = [
        'CharcoalSoldKgs', 'FirewoodSoldKgs', 'BiocharSoldKgs',
        'BriquetteSoldKgs', 'AnimalFeedSoldKgs', 'PotatoSoldKgs', 'CropTotalSoldKg'
    ]
    existing_sold_cols = [c for c in sold_cols if c in df.columns]
    if existing_sold_cols:
        df['TotalSoldKgs'] = df[existing_sold_cols].sum(axis=1)
    
    # === EFFICIENCY METRICS ===
    
    # Charcoal per kiln
    if 'CharcoalProducedKgs' in df.columns and 'KilnsBurned' in df.columns:
        df['CharcoalPerKiln'] = df.apply(
            lambda row: row['CharcoalProducedKgs'] / row['KilnsBurned']
            if row['KilnsBurned'] > 0 else 0, 
            axis=1
        )
    
    # Average price per kg sold (overall)
    if 'TotalRevenueR' in df.columns and 'TotalSoldKgs' in df.columns:
        df['AvgPricePerKg'] = df.apply(
            lambda row: row['TotalRevenueR'] / row['TotalSoldKgs']
            if row['TotalSoldKgs'] > 0 else 0,
            axis=1
        )
    
    # Charcoal price per kg
    if 'CharcoalRevenueR' in df.columns and 'CharcoalSoldKgs' in df.columns:
        df['CharcoalPricePerKg'] = df.apply(
            lambda row: row['CharcoalRevenueR'] / row['CharcoalSoldKgs']
            if row['CharcoalSoldKgs'] > 0 else 0,
            axis=1
        )
    
    # === BOOLEAN AGGREGATES ===
    
    # Any production activity
    df['HasProduction'] = (df.get('TotalProductionKgs', 0) > 0)
    
    # Any sales activity
    df['HasSales'] = (df.get('TotalRevenueR', 0) > 0)
    
    # Any restoration activity
    df['HasRestoration'] = (df.get('HectaresRestored', 0) > 0) | (df.get('ErosionControlImplemented', False))
    
    return df