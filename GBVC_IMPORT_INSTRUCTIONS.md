# GBVC Production Data Import - Setup Complete

## Problem Fixed
The "InvalidDimensions" error was occurring because the `ProductionDataResource` was configured for a different column format than the actual `data to transfer.xlsx` file. The file uses columns like:
- `Producer` (not `business_name`)
- `Datestart` (not `activity_date`)  
- `ActivityMonday`, `ActivityTuesday`, etc. (not `activities`)

## Solution
A new resource class `GBVCProductionDataResource` has been created that properly maps the actual Excel columns to the ProductionData model fields.

---

## How to Import GBVC Data

### Via Django Admin (Recommended for UI)

1. **Go to Django Admin**: http://localhost:8000/admin/
2. **Navigate to ProductionData**: Click on "ProductionData" in GBVC_database
3. **Click the Import button** (top-right of page)
4. **Select your Excel file** from the file browser:
   - `data to transfer.xlsx` (or any Excel file with the same structure)
5. **Choose sheet** (if prompted): Matatiele old cohort, limpopo, nw mp, or Nedbank
6. **Click "Load"** to preview the data
7. **Click "Confirm"** to import

The import will:
- Auto-create missing `Business` records (one per Producer name)
- Create `ProductionData` records with all activity information
- Parse activities from Activity columns (Monday-Friday)
- Convert province names to codes (Eastern Cape → EC, etc.)
- Create related records (CharcoalProduction, FirewoodSales, etc.) based on available data

### Via Command Line (For Batch Processing)

```bash
python manage.py import_data data\ to\ transfer.xlsx \
  --model=gbvc_production \
  --sheet="Matatiele old cohort" \
  --dry-run \
  --verbose
```

**Flags**:
- `--dry-run`: Test without saving (recommended first!)
- `--verbose`: Show detailed column parsing and errors
- `--sheet N`: Specify sheet name or index (0-based, default: 0)

---

## Supported Excel Columns

The resource expects these columns (case-sensitive):

**Required**:
- `Producer` - Business/Producer name
- `Datestart` - Activity date (YYYY-MM-DD format)
- `Province` - Province name (Eastern Cape, Limpopo, etc.)

**Activities** (parsed into activities list):
- `ActivityMonday` through `ActivityFriday`
- Multiple activities separated by commas are supported

**Production Data** (auto-creates related records):
- `Hectaresclearedha` → BushClearing
- `CharcoalproducedKgs`, `Kilnsburned` → CharcoalProduction
- `CharcoalSaleskg`, `CharcoalSalesR` → CharcoalSales
- `Woodharvestedkgs` → FirewoodProduction
- `WoodSaleskg`, `WoodSalesR` → FirewoodSales
- `AnimalFeedProducedKgs` → AnimalFeedProduction
- `AnimalFeedSalesKg`, `AnimalFeedSalesR` → AnimalFeedSales
- `PotatosProducedKgs` → PotatoProduction
- `PotatosSaleskg`, `PotatosSalesR` → PotatoSales
- `BiocharProduedKgs` → BiocharProduction
- `BiocharSaleskg`, `BiocharSalesR` → BiocharSales
- `Comments` → ImpactComment

---

## What Gets Created

### Step 1: ProductionData
- Business FK (auto-created if missing)
- Activity date
- Activities list (parsed from Mon-Fri columns)
- Province code
- Email (auto-generated)

### Step 2: Related Records
Based on the data in your Excel file, the import also creates:
- **BushClearing** - if `Hectaresclearedha` > 0
- **CharcoalProduction** - if `CharcoalproducedKgs` or `Kilnsburned` > 0
- **CharcoalSales** - if `CharcoalSaleskg` or `CharcoalSalesR` > 0
- **FirewoodProduction** - if `Woodharvestedkgs` > 0
- **FirewoodSales** - if `WoodSaleskg` or `WoodSalesR` > 0
- **AnimalFeedProduction** - if `AnimalFeedProducedKgs` > 0
- **AnimalFeedSales** - if `AnimalFeedSalesKg` or `AnimalFeedSalesR` > 0
- **PotatoProduction** - if `PotatosProducedKgs` > 0
- **PotatoSales** - if `PotatosSaleskg` or `PotatosSalesR` > 0
- **BiocharProduction** - if `BiocharProduedKgs` > 0
- **BiocharSales** - if `BiocharSaleskg` or `BiocharSalesR` > 0
- **ImpactComment** - if `Comments` field has content

---

## Key Features

✓ **Auto-creates missing Businesses** - Producer names are auto-created as Business records  
✓ **Province mapping** - Converts full names (Eastern Cape) to codes (EC)  
✓ **Activity parsing** - Extracts activities from Mon-Fri columns and combines them  
✓ **Decimal handling** - Safely converts various numeric formats  
✓ **Transaction safety** - All-or-nothing import (rollback on error)  
✓ **Dry-run support** - Test before committing  
✓ **Comprehensive logging** - See what's being created

---

## Troubleshooting

**Problem**: Empty preview in admin import dialog  
**Solution**: Use `--verbose` flag with CLI to see actual errors

**Problem**: Some columns not being imported  
**Solution**: Check column names match exactly (case-sensitive). Unknown columns are safely ignored.

**Problem**: Activities showing as empty list  
**Solution**: Check that ActivityMonday-Friday columns contain data. Empty/NaN cells are skipped.

**Problem**: Wrong province code  
**Solution**: Ensure Province column contains full names (Eastern Cape, Limpopo, etc.), not codes

---

## File Structure

- **Resource**: `/GBVC_database/resource.py` → `GBVCProductionDataResource`
- **Admin Config**: `/GBVC_database/admin.py` → Registered in ProductionDataAdmin
- **Test File**: `data to transfer.xlsx` (4 sheets with production data)

---

## Next Steps

1. ✓ Test import with `--dry-run` flag first
2. ✓ Review the preview in Django Admin
3. ✓ Run actual import when confident
4. ✓ Verify data in admin dashboard

All production data should now import successfully!


## the more we add the more we are in the dicth almost lost it all
