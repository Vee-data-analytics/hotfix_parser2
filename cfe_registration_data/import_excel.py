# management/commands/safe_bulk_import.py
from django.core.management.base import BaseCommand
from django.db import transaction, connection
from django.conf import settings
from import_export import resources
from tablib import Dataset
import pandas as pd
import os
import time
from contextlib import contextmanager
from cfe_registration_data.resources import CombinedSessionParticipantResource

class Command(BaseCommand):
    help = 'Safe bulk import for large CSV/Excel files with SQLite optimization'
    
    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to CSV/Excel file')
        parser.add_argument('--batch-size', type=int, default=50, 
                          help='Batch size for processing (default: 50)')
        parser.add_argument('--dry-run', action='store_true', 
                          help='Test import without saving')
        parser.add_argument('--sheet', type=str, default=0, 
                          help='Excel sheet name or index (default: 0)')
        parser.add_argument('--skip-errors', action='store_true', 
                          help='Continue import even with errors')
        parser.add_argument('--optimize-db', action='store_true', 
                          help='Optimize database for bulk import')
        parser.add_argument('--verbose', action='store_true', 
                          help='Show detailed output')

    @contextmanager
    def optimized_sqlite(self):
        """Context manager to optimize SQLite for bulk operations"""
        if not self.options['optimize_db']:
            yield
            return
            
        self.stdout.write("🔧 Optimizing SQLite for bulk import...")
        
        original_settings = {}
        
        with connection.cursor() as cursor:
            # Store original settings
            cursor.execute('PRAGMA synchronous')
            original_settings['synchronous'] = cursor.fetchone()[0]
            
            cursor.execute('PRAGMA journal_mode')
            original_settings['journal_mode'] = cursor.fetchone()[0]
            
            # Apply optimizations
            cursor.execute('PRAGMA synchronous=OFF')
            cursor.execute('PRAGMA journal_mode=MEMORY')
            cursor.execute('PRAGMA cache_size=-128000')  # 128MB
            cursor.execute('PRAGMA temp_store=MEMORY')
            cursor.execute('PRAGMA locking_mode=EXCLUSIVE')
            
        try:
            yield
        finally:
            # Restore original settings
            self.stdout.write("🔧 Restoring normal SQLite settings...")
            with connection.cursor() as cursor:
                cursor.execute(f'PRAGMA synchronous={original_settings["synchronous"]}')
                cursor.execute(f'PRAGMA journal_mode={original_settings["journal_mode"]}')
                cursor.execute('PRAGMA cache_size=-64000')
                cursor.execute('PRAGMA locking_mode=NORMAL')
                cursor.execute('PRAGMA optimize')

    def handle(self, *args, **options):
        self.options = options
        file_path = options['file_path']
        batch_size = options['batch_size']
        dry_run = options['dry_run']
        verbose = options['verbose']
        
        # Validate file
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f"❌ File not found: {file_path}"))
            return
        
        self.stdout.write(f"📁 Processing file: {file_path}")
        if dry_run:
            self.stdout.write(self.style.WARNING("🧪 DRY RUN MODE - No data will be saved"))
        
        try:
            # Load data
            df = self._load_data(file_path, options['sheet'])
            if df is None:
                return
                
            # Process in batches with SQLite optimization
            with self.optimized_sqlite():
                self._process_batches(df, batch_size, dry_run, verbose)
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Import failed: {str(e)}"))
            if verbose:
                import traceback
                self.stdout.write(traceback.format_exc())

    def _load_data(self, file_path, sheet):
        """Load and clean data from file"""
        try:
            if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                sheet_param = sheet
                try:
                    sheet_param = int(sheet)
                except ValueError:
                    pass
                df = pd.read_excel(file_path, sheet_name=sheet_param)
            else:
                df = pd.read_csv(file_path)
            
            self.stdout.write(f"📊 Loaded {len(df)} rows, {len(df.columns)} columns")
            
            # Clean data
            df.columns = df.columns.str.strip()
            df = df.dropna(how='all')
            
            self.stdout.write(f"✅ After cleaning: {len(df)} rows")
            
            if len(df) == 0:
                self.stdout.write(self.style.ERROR("❌ No data to process"))
                return None
                
            return df
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error loading file: {e}"))
            return None

    def _process_batches(self, df, batch_size, dry_run, verbose):
        """Process data in batches to prevent database locks"""
        total_rows = len(df)
        total_batches = (total_rows + batch_size - 1) // batch_size
        
        self.stdout.write(f"🔄 Processing {total_rows} rows in {total_batches} batches of {batch_size}")
        
        resource = CombinedSessionParticipantResource()
        total_success = 0
        total_errors = 0
        
        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min((batch_num + 1) * batch_size, total_rows)
            
            self.stdout.write(f"📦 Processing batch {batch_num + 1}/{total_batches} (rows {start_idx + 1}-{end_idx})")
            
            batch_df = df.iloc[start_idx:end_idx].copy()
            
            # Convert to dataset
            dataset = self._df_to_dataset(batch_df)
            
            if verbose:
                self.stdout.write(f"   Dataset has {len(dataset)} rows")
            
            try:
                # Process batch with transaction
                success_count, error_count = self._process_batch(
                    resource, dataset, dry_run, verbose, batch_num + 1
                )
                
                total_success += success_count
                total_errors += error_count
                
                # Small delay to prevent overwhelming the database
                if not dry_run and batch_num < total_batches - 1:
                    time.sleep(0.1)
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"❌ Batch {batch_num + 1} failed: {e}"))
                total_errors += len(batch_df)
                if not self.options['skip_errors']:
                    raise
        
        # Final summary
        self.stdout.write(self.style.SUCCESS(f"\n🎉 IMPORT COMPLETE"))
        self.stdout.write(f"✅ Successfully processed: {total_success}")
        self.stdout.write(f"❌ Errors: {total_errors}")
        self.stdout.write(f"📊 Total rows: {total_rows}")

    def _process_batch(self, resource, dataset, dry_run, verbose, batch_num):
        """Process a single batch with proper transaction handling"""
        success_count = 0
        error_count = 0
        
        try:
            if dry_run:
                # For dry run, don't use transaction
                result = resource.import_data(dataset, dry_run=True, raise_errors=True)
            else:
                # Use atomic transaction for actual import
                with transaction.atomic():
                    result = resource.import_data(dataset, dry_run=False, raise_errors=False)
            
            # Count results
            if result.rows:
                success_count = len([r for r in result.rows if r.import_type != 'error'])
                error_count = len(result.invalid_rows) if result.has_errors() else 0
            
            # Report batch results
            if verbose or error_count > 0:
                self.stdout.write(f"   ✅ Batch {batch_num}: {success_count} success, {error_count} errors")
            
            # Show errors if any
            if result.has_errors() and verbose:
                for i, row_error in enumerate(result.invalid_rows[:3]):  # Show first 3 errors
                    self.stdout.write(f"      Error {i+1}: {row_error.error}")
                if len(result.invalid_rows) > 3:
                    self.stdout.write(f"      ... and {len(result.invalid_rows) - 3} more errors")
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"   ❌ Batch {batch_num} exception: {e}"))
            error_count = len(dataset)
            if not self.options['skip_errors']:
                raise
                
        return success_count, error_count

    def _df_to_dataset(self, df):
        """Convert DataFrame to tablib Dataset"""
        dataset = Dataset()
        dataset.headers = df.columns.tolist()
        
        for _, row in df.iterrows():
            row_data = []
            for col_name in df.columns:
                val = row[col_name]
                
                if pd.isna(val) or val is None:
                    row_data.append('')
                elif isinstance(val, str):
                    row_data.append(val.strip())
                elif isinstance(val, (int, float)):
                    if pd.isna(val):
                        row_data.append('')
                    elif isinstance(val, float) and val.is_integer():
                        row_data.append(str(int(val)))
                    else:
                        row_data.append(str(val))
                elif hasattr(val, 'strftime'):
                    row_data.append(val.strftime('%Y-%m-%d'))
                else:
                    row_data.append(str(val) if val is not None else '')
            
            dataset.append(row_data)
        
        return dataset