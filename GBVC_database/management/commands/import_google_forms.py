"""
Django management command to import Google Forms responses with file downloads
Place this in: GBVC_database/management/commands/import_google_forms.py

Usage: 
    python manage.py import_google_forms --dry-run  # Preview
    python manage.py import_google_forms            # Actually import with files
    python manage.py import_google_forms --skip-files  # Import without downloading files
"""

import pandas as pd
from django.core.management.base import BaseCommand
from tablib import Dataset
from GBVC_database.resource import GoogleFormsProductionDataResource
from GBVC_database.models import ProductionData


class Command(BaseCommand):
    help = 'Import Google Forms responses with file downloads from Google Drive'

    def add_arguments(self, parser):
        parser.add_argument(
            '--forms-file',
            type=str,
            default='NEW GOOGLE FORM  (Responses) - 2025-11-10T140909.124.xlsx',
            help='Path to the Google Forms response Excel file'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview what would be imported without actually importing'
        )
        parser.add_argument(
            '--skip-files',
            action='store_true',
            help='Import data but skip file downloads (faster)'
        )
        parser.add_argument(
            '--limit',
            type=int,
            help='Only import first N rows (for testing)'
        )

    def handle(self, *args, **options):
        forms_file = options['forms_file']
        dry_run = options['dry_run']
        skip_files = options['skip_files']
        limit = options.get('limit')
        
        self.stdout.write(self.style.SUCCESS('='*80))
        self.stdout.write(self.style.SUCCESS('GOOGLE FORMS DATA IMPORT WITH FILE DOWNLOADS'))
        self.stdout.write(self.style.SUCCESS('='*80))
        
        if dry_run:
            self.stdout.write(self.style.WARNING('\n🔍 DRY RUN MODE - No data will be imported\n'))
        
        if skip_files:
            self.stdout.write(self.style.WARNING('⚠️  SKIPPING FILE DOWNLOADS\n'))
        
        try:
            # Load Excel file
            self.stdout.write(f'\n📥 Loading: {forms_file}')
            df = pd.read_excel(forms_file)
            
            if limit:
                self.stdout.write(f'   ⚠️  Limiting to first {limit} rows')
                df = df.head(limit)
            
            self.stdout.write(f'   ✓ Loaded {len(df)} rows')
            self.stdout.write(f'   • Columns: {len(df.columns)}')
            
            # Show sample business names found
            self.stdout.write(f'\n📋 Sample business names found:')
            business_cols = [col for col in df.columns if 'business' in col.lower()]
            if business_cols:
                sample_businesses = df[business_cols[0]].dropna().unique()[:5]
                for biz in sample_businesses:
                    self.stdout.write(f'      • {biz}')
            
            # Check for Google Drive links
            link_columns = [col for col in df.columns if 'attach' in col.lower() or 'upload' in col.lower()]
            self.stdout.write(f'\n📎 Found {len(link_columns)} columns with file attachments')
            
            # Count non-empty links
            total_links = 0
            for col in link_columns:
                links = df[col].dropna()
                link_count = len([l for l in links if 'drive.google.com' in str(l)])
                if link_count > 0:
                    self.stdout.write(f'      • {col[:50]:50s}: {link_count} files')
                    total_links += link_count
            
            self.stdout.write(f'\n   📊 Total files to download: {total_links}')
            
            if skip_files:
                self.stdout.write(self.style.WARNING('   ⚠️  File downloads will be skipped'))
            else:
                estimated_time = (total_links * 3) / 60  # ~3 seconds per file
                self.stdout.write(f'   ⏱️  Estimated download time: {estimated_time:.1f} minutes')
            
            # Convert to tablib Dataset
            self.stdout.write(f'\n🔄 Converting to import format...')
            dataset = Dataset()
            dataset.headers = df.columns.tolist()
            
            for idx, row in df.iterrows():
                dataset.append(row.tolist())
            
            # Initialize resource
            resource = GoogleFormsProductionDataResource()
            
            # Temporarily disable file downloads if skip_files
            if skip_files:
                resource._download_and_attach_file = lambda url, field: False
            
            # Import with built-in progress logging
            self.stdout.write(f'\n🚀 Starting import...')
            self.stdout.write(f'   {"="*60}')
            self.stdout.write(f'   Progress logged every 50 rows')
            self.stdout.write(f'   File downloads logged every 10 files\n')
            
            result = resource.import_data(dataset, dry_run=dry_run, raise_errors=False)
            
            # Results
            imported = result.total_rows
            new_records = len([r for r in result.rows if r.import_type == 'new'])
            updated = len([r for r in result.rows if r.import_type == 'update'])
            skipped = len([r for r in result.rows if r.import_type == 'skip'])
            errors = len(result.invalid_rows)
            
            self.stdout.write(f'\n{"="*80}')
            self.stdout.write(self.style.SUCCESS('IMPORT COMPLETE'))
            self.stdout.write(f'{"="*80}')
            
            self.stdout.write(f'\n📊 Results:')
            self.stdout.write(f'   • Total rows processed: {imported}')
            self.stdout.write(f'   • New records created: {new_records}')
            self.stdout.write(f'   • Records updated: {updated}')
            self.stdout.write(f'   • Skipped (duplicates): {skipped}')
            self.stdout.write(f'   • Errors: {errors}')
            
            # Show errors if any
            if errors > 0:
                self.stdout.write(self.style.WARNING(f'\n⚠️  Errors encountered:'))
                for row in result.invalid_rows[:10]:
                    self.stdout.write(f'   Row {row.number}: {row.error}')
                    
                    # Try to show business name
                    if hasattr(row, 'values'):
                        for col in ['business_name', 'Please choose the name of your business: ']:
                            if col in row.values:
                                self.stdout.write(f'      Business: {row.values[col]}')
                                break
                
                if errors > 10:
                    self.stdout.write(f'   ... and {errors - 10} more errors')
            
            if not dry_run:
                # Verify what was created
                self.stdout.write(f'\n📈 Database Verification:')
                
                # Count records
                total_prod = ProductionData.objects.count()
                self.stdout.write(f'   • Total ProductionData records: {total_prod}')
                
                # Count by type
                from GBVC_database.models import (
                    BushClearing, CharcoalProduction, CharcoalSales,
                    FirewoodProduction, SafetyEquipment
                )
                
                self.stdout.write(f'\n   Related records created:')
                self.stdout.write(f'      • Bush Clearing: {BushClearing.objects.count()}')
                self.stdout.write(f'      • Charcoal Production: {CharcoalProduction.objects.count()}')
                self.stdout.write(f'      • Charcoal Sales: {CharcoalSales.objects.count()}')
                self.stdout.write(f'      • Firewood Production: {FirewoodProduction.objects.count()}')
                self.stdout.write(f'      • Safety Equipment (PPE photos): {SafetyEquipment.objects.count()}')
                
                # Count files downloaded
                if not skip_files:
                    bush_with_kml = BushClearing.objects.exclude(kml_file='').count()
                    bush_with_photos = BushClearing.objects.exclude(photo_before='').count()
                    
                    self.stdout.write(f'\n   📎 Files downloaded:')
                    if hasattr(resource, 'file_download_counter'):
                        self.stdout.write(f'      • Total files: {resource.file_download_counter}')
                    self.stdout.write(f'      • KML files: {bush_with_kml}')
                    self.stdout.write(f'      • Before/After photos: {bush_with_photos}')
            
            if dry_run:
                self.stdout.write(self.style.WARNING(f'\n🔍 This was a DRY RUN - no data was imported'))
                self.stdout.write(f'Run without --dry-run to actually import the data')
            elif skip_files:
                self.stdout.write(self.style.WARNING(f'\n⚠️  Files were NOT downloaded (--skip-files flag used)'))
                self.stdout.write(f'Run without --skip-files to download all attachments')
            else:
                self.stdout.write(self.style.SUCCESS(f'\n✅ All data and files successfully imported!'))
                self.stdout.write(f'\nView the data in Django admin:')
                self.stdout.write(f'   http://localhost:8000/admin/GBVC_database/productiondata/')
            
            # Recommendations
            self.stdout.write(f'\n💡 Recommendations:')
            if errors > 0:
                self.stdout.write(f'   • Review and fix {errors} error rows')
                self.stdout.write(f'   • Check business names match exactly')
            if not skip_files and not dry_run:
                self.stdout.write(f'   • Verify downloaded files in Django admin')
                self.stdout.write(f'   • Check KML files can be viewed/opened')
            if total_links > 100:
                self.stdout.write(f'   • Consider using --skip-files for initial test')
                self.stdout.write(f'   • Then re-run without flag to download files')
            
        except FileNotFoundError as e:
            self.stdout.write(self.style.ERROR(f'\n❌ FILE NOT FOUND: {e}'))
            self.stdout.write(f'\nMake sure the file exists: {forms_file}')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ ERROR: {str(e)}'))
            import traceback
            traceback.print_exc()