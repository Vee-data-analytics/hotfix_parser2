import os
import django
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
import random
import json

from decimal import Decimal
from django.utils import timezone

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main.settings')
django.setup()

from GBVC_database.models import (
    Business, ProductionData, LandRestoration, HerbicideApplication,
    CropFarming, Crop, Activity, Input, Pest, Disease, Client,
    CropHarvest, CropSale, BushClearing, CharcoalProduction,
    CharcoalSales, EarthBurningMethod, FirewoodProduction,
    FirewoodSales, BiocharProduction, BiocharSales,
    BriquetteProduction, BriquetteSales, AnimalFeedProduction,
    AnimalFeedSales, PotatoProduction, PotatoSales,
    ImpactComment, SafetyEquipment, ErosionControlMethod,
    EquipmentTool, HerbicideKMLFile
)

def create_sample_data():
    print("Creating sample data for testing...")
    
    # Create Businesses
    businesses = []
    business_names = [
        "Green Valley Restoration", "Ubuntu Charcoal Co", "Savanna Land Care",
        "Mphaki Farming", "Thaba Eco Solutions", "Karoo Bush Clearing",
        "Limpopo Agro", "Eastern Cape Biomass", "Wild Coast Restoration",
        "Drakensberg Sustainable"
    ]
    
    provinces = ['EC', 'LP', 'MP', 'NW', 'WC']
    
    for i, name in enumerate(business_names):
        business = Business.objects.create(
            email=f"{name.lower().replace(' ', '.')}+{i}{random.randint(1000,9999)}@example.com",
            name=name,
            province=random.choice(provinces),
            phone=f"0{random.randint(10, 99)}{random.randint(100, 999)}{random.randint(1000, 9999)}",
            address=f"{random.randint(1, 999)} Main Street, {name.split()[0]} Town"
        )
        business.set_password('testpassword123')
        business.save()
        businesses.append(business)
    
    print(f"Created {len(businesses)} businesses")
    
    # Create Crops, Activities, Inputs, Pests, Diseases, Clients
    crops_data = ['Maize', 'Potatoes', 'Onions', 'Tomatoes', 'Beans', 'Cabbage', 'Carrots', 'Spinach']
    crops = []
    for crop_name in crops_data:
        crop, created = Crop.objects.get_or_create(crop_type=crop_name)
        crops.append(crop)
    
    activities_data = [
        'Land preparation', 'Planting', 'Weeding', 'Fertilizing',
        'Harvesting', 'Irrigation', 'Pest control', 'Pruning'
    ]
    activities = []
    for activity_name in activities_data:
        activity, created = Activity.objects.get_or_create(
            name=activity_name,
            defaults={'description': f'Standard {activity_name.lower()} activity'}
        )
        activities.append(activity)
    
    inputs_data = ['Fertilizer', 'Seeds', 'Pesticide', 'Herbicide', 'Compost', 'Mulch']
    inputs = []
    for input_name in inputs_data:
        input_obj, created = Input.objects.get_or_create(
            name=input_name,
            defaults={'description': f'Standard {input_name.lower()} input'}
        )
        inputs.append(input_obj)
    
    pests_data = ['Aphids', 'Cutworms', 'Bollworms', 'Thrips', 'Whiteflies']
    pests = []
    for pest_name in pests_data:
        pest, created = Pest.objects.get_or_create(name=pest_name)
        pests.append(pest)
    
    diseases_data = ['Blight', 'Rust', 'Mildew', 'Wilt', 'Rot']
    diseases = []
    for disease_name in diseases_data:
        disease, created = Disease.objects.get_or_create(name=disease_name)
        diseases.append(disease)
    
    # Create Clients for each business
    clients = []
    client_types = ['Local Market', 'Wholesaler', 'Restaurant', 'Individual', 'Cooperative']
    for business in businesses:
        for i in range(3):  # 3 clients per business
            client = Client.objects.create(
                name=f"Client {i+1} - {business.name.split()[0]}",
                client_type=random.choice(client_types),
                contact_info=f"contact{i+1}@{business.name.lower().replace(' ', '')}.com",
                business=business.name
            )
            clients.append(client)
    
    print("Created supporting data: crops, activities, inputs, pests, diseases, clients")
    
    # Create Production Data and related activities
    start_date = datetime.now() - timedelta(days=365)
    
    activity_choices = [
        'burning', 'clearing', 'transporting', 'packaging', 'sorting',
        'stacking', 'land Restoration', 'cross_cutting', 'transport_biomass',
        'firewood', 'livestock_feed', 'potato', 'other'
    ]
    
    for business in businesses:
        # Create 50-100 production records per business over the past year
        num_records = random.randint(50, 100)
        
        for i in range(num_records):
            # Generate random date within the past year
            days_ago = random.randint(0, 365)
            activity_date = start_date + timedelta(days=days_ago)
            
            # Select random activities
            selected_activities = random.sample(activity_choices, random.randint(1, 3))
            
            production_data = ProductionData.objects.create(
                email=business.email,
                activity_date=activity_date.date(),
                activities=selected_activities,
                other_activity="Custom activity" if 'other' in selected_activities else "",
                province=business.province,
                business=business
            )
            
            # Create related activity data based on selected activities
            if 'land Restoration' in selected_activities:
                create_land_restoration_data(production_data)
            
            if 'clearing' in selected_activities:
                create_bush_clearing_data(production_data)
            
            if 'burning' in selected_activities or 'packaging' in selected_activities:
                if random.choice([True, False]):
                    create_charcoal_production_data(production_data)
                if random.choice([True, False]):
                    create_charcoal_sales_data(production_data)
            
            if 'firewood' in selected_activities:
                create_firewood_data(production_data)
            
            if 'livestock_feed' in selected_activities:
                create_animal_feed_data(production_data)
            
            if 'potato' in selected_activities:
                create_potato_data(production_data)
            
            # Add crop farming data occasionally
            if random.random() < 0.3:  # 30% chance
                create_crop_farming_data(production_data, crops, activities, inputs, pests, diseases, clients)
            
            # Add herbicide application occasionally
            if random.random() < 0.2:  # 20% chance
                create_herbicide_application_data(production_data)
            
            # Add impact comments occasionally
            if random.random() < 0.4:  # 40% chance
                create_impact_comment_data(production_data)
            
            # Add safety equipment data occasionally
            if random.random() < 0.3:  # 30% chance
                create_safety_equipment_data(production_data)
    
    print(f"Created production data and related activities for all businesses")
    print("Sample data creation completed!")

def create_land_restoration_data(production_data):
    """Create land restoration data"""
    methods = ['ponding', 'stone packing', 'brush packing']
    erosion_methods = ['bunds', 'terracing', 'ponding', 'brush_packing', 'stone_packing']
    observation_choices = [
        'wildlife_sightings', 'soil_condition', 'better_grazing',
        'vegetation_growth', 'water_retention', 'erosion_reduction'
    ]
    grazing_choices = ['bare_soil', 'well_rested', 'Over Rested']
    
    land_restoration = LandRestoration.objects.create(
        production_data=production_data,
        hectares_restored=Decimal(str(round(random.uniform(0.5, 10.0), 2))),
        methods_used=random.choice(methods),
        erosion_control_implemented=random.choice([True, False]),
        erosion_control_methods=random.choice(erosion_methods),
        notable_observations=random.choice(observation_choices),
        wildlife_sightings=random.choice([
            "Springbok herd observed", "Bird species nesting", 
            "Small mammals present", ""
        ]) if random.random() < 0.6 else "",
        soil_condition_notes=random.choice([
            "Improved soil structure", "Better water retention", 
            "Reduced compaction", ""
        ]) if random.random() < 0.5 else "",
        grazing_condition=random.choice(grazing_choices),
        additional_notes="Restoration work progressing well" if random.random() < 0.4 else ""
    )
    
    # Add some equipment tools
    equipment_names = ['Spade', 'Pickaxe', 'Wheelbarrow', 'Hand tools', 'Measuring tape']
    for _ in range(random.randint(1, 3)):
        EquipmentTool.objects.create(
            land_restoration=land_restoration,
            name=random.choice(equipment_names),
            quantity=random.randint(1, 5),
            notes=f"Used for {random.choice(['digging', 'moving material', 'measuring'])}"
        )

def create_herbicide_application_data(production_data):
    """Create herbicide application data"""
    herbicide_types = ['kaput', 'astra', 'lumberjack', 'kilomax', 'blue_dye']
    invasive_species = ['black_wattle', 'silver_wattle', 'other']
    
    selected_herbicides = random.sample(herbicide_types, random.randint(1, 3))
    amounts = {}
    for herbicide in selected_herbicides:
        amounts[herbicide] = round(random.uniform(1.0, 20.0), 2)
    
    HerbicideApplication.objects.create(
        production_data=production_data,
        herbicide_types=','.join(selected_herbicides),
        herbicide_amounts=amounts,
        total_area_covered=Decimal(str(round(random.uniform(1.0, 15.0), 2))),
        invasive_species_targeted=random.sample(invasive_species, random.randint(1, 2)),
        other_invasive_species="Port Jackson Willow" if 'other' in invasive_species else "",
        issues_experienced=random.choice([True, False]),
        issue_details="Equipment malfunction" if random.random() < 0.3 else "",
        additional_notes="Application completed successfully" if random.random() < 0.5 else ""
    )

def create_crop_farming_data(production_data, crops, activities, inputs, pests, diseases, clients):
    """Create crop farming data with harvests and sales"""
    business_clients = [c for c in clients if c.business == production_data.business.name]
    
    crop_farming = CropFarming.objects.create(
        production_data=production_data,
        date=production_data.activity_date,
        area_worked_hectares=Decimal(str(round(random.uniform(0.5, 5.0), 2))),
        diseases_observed=random.choice([True, False]),
        sold_produce_today=random.choice([True, False])
    )
    
    # Add crops worked on
    selected_crops = random.sample(crops, random.randint(1, 3))
    crop_farming.which_crop.set(selected_crops)
    
    # Add activities performed
    selected_activities = random.sample(activities, random.randint(1, 4))
    crop_farming.activities_performed.set(selected_activities)
    
    # Add inputs applied
    if random.random() < 0.7:  # 70% chance of applying inputs
        selected_inputs = random.sample(inputs, random.randint(1, 3))
        crop_farming.inputs_applied.set(selected_inputs)
    
    # Add pests if any
    if random.random() < 0.4:  # 40% chance of pest issues
        selected_pests = random.sample(pests, random.randint(1, 2))
        crop_farming.pests_identified.set(selected_pests)
    
    # Add diseases if observed
    if crop_farming.diseases_observed:
        selected_diseases = random.sample(diseases, random.randint(1, 2))
        crop_farming.diseases_identified.set(selected_diseases)
    
    # Create harvest data
    for crop in selected_crops:
        if random.random() < 0.6:  # 60% chance of harvesting
            CropHarvest.objects.create(
                crop_farming=crop_farming,
                crop=crop,
                quantity_kg=Decimal(str(round(random.uniform(10.0, 500.0), 2))),
                notes=f"Good quality {crop.crop_type.lower()} harvest"
            )
    
    # Create sales data if sold produce today
    if crop_farming.sold_produce_today and business_clients:
        harvested_crops = [h.crop for h in crop_farming.harvests.all()]
        for crop in harvested_crops:
            if random.random() < 0.8:  # 80% chance of selling harvested crops
                quantity = Decimal(str(round(random.uniform(5.0, 200.0), 2)))
                price_per_kg = Decimal(str(round(random.uniform(5.0, 25.0), 2)))
                revenue = quantity * price_per_kg
                
                CropSale.objects.create(
                    crop_farming=crop_farming,
                    crop=crop,
                    quantity_kg=quantity,
                    revenue_rands=revenue,
                    client=random.choice(business_clients),
                    notes=f"Sale of {crop.crop_type.lower()} to local market"
                )


def create_bush_clearing_data(production_data):
    """Create bush clearing data"""
    BushClearing.objects.create(
        production_data=production_data,
        hectares=Decimal(str(round(random.uniform(0.5, 8.0), 2)))
    )

def create_charcoal_production_data(production_data):
    """Create charcoal production data"""
    CharcoalProduction.objects.create(
        production_data=production_data,
        performed=True,
        stock_kg=Decimal(str(round(random.uniform(50.0, 500.0), 2))),
        produced_kg=Decimal(str(round(random.uniform(20.0, 200.0), 2))),
        kilns_burned=random.randint(1, 8),
        challenges="Weather delays" if random.random() < 0.3 else ""
    )

def create_charcoal_sales_data(production_data):
    """Create charcoal sales data"""
    quantity = Decimal(str(round(random.uniform(10.0, 150.0), 2)))
    price_per_kg = Decimal(str(round(random.uniform(8.0, 15.0), 2)))
    
    CharcoalSales.objects.create(
        production_data=production_data,
        performed=True,
        quantity_kg=quantity,
        revenue=quantity * price_per_kg
    )

def create_firewood_data(production_data):
    """Create firewood production and sales data"""
    FirewoodProduction.objects.create(
        production_data=production_data,
        performed=True,
        produced_kg=Decimal(str(round(random.uniform(50.0, 300.0), 2))),
        stock_kg=Decimal(str(round(random.uniform(100.0, 800.0), 2)))
    )
    
    if random.random() < 0.6:  # 60% chance of sales
        quantity = Decimal(str(round(random.uniform(20.0, 200.0), 2)))
        price_per_kg = Decimal(str(round(random.uniform(3.0, 8.0), 2)))
        
        FirewoodSales.objects.create(
            production_data=production_data,
            performed=True,
            quantity_kg=quantity,
            revenue=quantity * price_per_kg
        )

def create_animal_feed_data(production_data):
    """Create animal feed production and sales data"""
    AnimalFeedProduction.objects.create(
        production_data=production_data,
        performed=True,
        produced_kg=Decimal(str(round(random.uniform(30.0, 200.0), 2))),
        stock_kg=Decimal(str(round(random.uniform(50.0, 400.0), 2)))
    )
    
    if random.random() < 0.5:  # 50% chance of sales
        quantity = Decimal(str(round(random.uniform(10.0, 100.0), 2)))
        price_per_kg = Decimal(str(round(random.uniform(12.0, 25.0), 2)))
        
        AnimalFeedSales.objects.create(
            production_data=production_data,
            performed=True,
            quantity_kg=quantity,
            revenue=quantity * price_per_kg
        )




def create_potato_data(production_data):
    """Create potato production and sales data"""
    PotatoProduction.objects.create(
        production_data=production_data,
        performed=True,
        produced_kg=Decimal(str(round(random.uniform(100.0, 1000.0), 2)))
    )
    
    if random.random() < 0.7:  # 70% chance of sales
        quantity = Decimal(str(round(random.uniform(50.0, 500.0), 2)))
        price_per_kg = Decimal(str(round(random.uniform(4.0, 12.0), 2)))
        
        PotatoSales.objects.create(
            production_data=production_data,
            performed=True,
            quantity_kg=quantity,
            revenue=quantity * price_per_kg
        )




def create_impact_comment_data(production_data):
    """Create impact comment data"""
    impact_stories = [
        "Local community benefiting from employment opportunities",
        "Improved soil health observed in restored areas",
        "Wildlife returning to rehabilitated land",
        "Sustainable income generation for local families",
        "Knowledge transfer to community members ongoing"
    ]
    
    other_comments = [
        "Weather conditions favorable for restoration work",
        "Equipment maintenance completed",
        "Training session conducted with new team members",
        "Collaboration with neighboring communities initiated"
    ]
    
    ImpactComment.objects.create(
        production_data=production_data,
        non_production_reason="Equipment repair day" if random.random() < 0.2 else "",
        impact_story=random.choice(impact_stories) if random.random() < 0.6 else "",
        other_comments=random.choice(other_comments) if random.random() < 0.4 else ""
    )


def create_safety_equipment_data(production_data):
    """Create safety equipment data"""
    SafetyEquipment.objects.create(
        production_data=production_data
    )

if __name__ == '__main__':
    # Clear existing data (optional - uncomment if you want to start fresh)
    # Business.objects.all().delete()
    # ProductionData.objects.all().delete()
    
    create_sample_data()