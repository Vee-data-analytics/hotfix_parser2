from decimal import Decimal
from datetime import date, timedelta
from  GBVC_database.models import (
    ProductionData, Business,
    EarthBurningMethod, FirewoodProduction, FirewoodSales,
    BiocharProduction, BiocharSales,
    BriquetteProduction, BriquetteSales,
    AnimalFeedProduction, AnimalFeedSales
)

# 1. Create or fetch a Business
business, _ = Business.objects.get_or_create(name="Test Business")

# 2. Create multiple ProductionData entries
production_entries = [
    ProductionData(
        business=business,
        #activity_date=date.today() - timedelta(days=i)
    )
    for i in range(5)
]
ProductionData.objects.bulk_create(production_entries)

# Refresh to get IDs
production_entries = list(ProductionData.objects.filter(business=business).order_by("-id")[:5])

# 3. Bulk create related models for each ProductionData
earth_burning = [
    EarthBurningMethod(
        production_data=entry,
        performed=True,
        produced_kg=Decimal("10.50") * (i+1),
        challenges="Weather issues"
    )
    for i, entry in enumerate(production_entries)
]

firewood_prod = [
    FirewoodProduction(
        production_data=entry,
        performed=True,
        produced_kg=Decimal("20.00") * (i+1),
        stock_kg=Decimal("15.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

firewood_sales = [
    FirewoodSales(
        production_data=entry,
        performed=True,
        quantity_kg=Decimal("5.00") * (i+1),
        revenue=Decimal("100.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

biochar_prod = [
    BiocharProduction(
        production_data=entry,
        performed=True,
        produced_kg=Decimal("12.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

biochar_sales = [
    BiocharSales(
        production_data=entry,
        performed=True,
        quantity_kg=Decimal("6.00") * (i+1),
        revenue=Decimal("120.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

briquette_prod = [
    BriquetteProduction(
        production_data=entry,
        performed=True,
        banana_poles_kg=Decimal("8.00") * (i+1),
        produced_kg=Decimal("14.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

briquette_sales = [
    BriquetteSales(
        production_data=entry,
        performed=True,
        quantity_kg=Decimal("7.00") * (i+1),
        revenue=Decimal("140.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

animal_feed_prod = [
    AnimalFeedProduction(
        production_data=entry,
        performed=True,
        produced_kg=Decimal("25.00") * (i+1),
        stock_kg=Decimal("20.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

animal_feed_sales = [
    AnimalFeedSales(
        production_data=entry,
        performed=True,
        quantity_kg=Decimal("10.00") * (i+1),
        revenue=Decimal("200.00") * (i+1)
    )
    for i, entry in enumerate(production_entries)
]

# 4. Bulk insert everything
EarthBurningMethod.objects.bulk_create(earth_burning)
FirewoodProduction.objects.bulk_create(firewood_prod)
FirewoodSales.objects.bulk_create(firewood_sales)
BiocharProduction.objects.bulk_create(biochar_prod)
BiocharSales.objects.bulk_create(biochar_sales)
BriquetteProduction.objects.bulk_create(briquette_prod)
BriquetteSales.objects.bulk_create(briquette_sales)
AnimalFeedProduction.objects.bulk_create(animal_feed_prod)
AnimalFeedSales.objects.bulk_create(animal_feed_sales)

print("✅ Bulk production data created successfully!")
