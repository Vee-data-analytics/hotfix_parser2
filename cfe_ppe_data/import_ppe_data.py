from django.core.management.base import BaseCommand
from django.db import transaction
from import_export import resources
from tablib import Dataset
from .resources import (
    PPEDataResource
)
import pandas as pd
import os
from datetime import datetime

class Command(BaseCommand):
    help = 'Import CSV/Excel files using django-import-export with explicit field control'
    
    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to CSV/Excel file')
        parser.add_argument('--model', type=str, required=True,
                          choices=['client', 'participant', 'session', 'session_participant', 'session_participant_by_name', 'combined_session_participant', 'ppedata'],
                          help='Which model to import')
        parser.add_argument('--dry-run', action='store_true', help='Test import without saving')
        parser.add_argument('--sheet', type=str, default=0, help='Excel sheet name or index (default: 0)')
        parser.add_argument('--skip-errors', action='store_true', help='Continue import even with errors')
        parser.add_argument('--verbose', action='store_true', help='Show detailed output')
    
    def handle(self, *args, **options):
        file_path = options['file_path']
        model_type = options['model']
        dry_run = options['dry_run']
        sheet = options['sheet']
        skip_errors = options['skip_errors']
        verbose = options['verbose']
        
        # Validate file exists
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f"File not found: {file_path}"))
            return
        
        self.stdout.write(f"Importing {model_type} from: {file_path}")
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN MODE - No data will be saved"))
        
        try:
            # Read file into dataframe
            if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                # Handle sheet parameter
                sheet_param = sheet
                try:
                    sheet_param = int(sheet)
                except ValueError:
                    pass 
                
                df = pd.read_excel(file_path, sheet_name=sheet_param)
                self.stdout.write(f"Reading Excel sheet: {sheet}")
            else:
                df = pd.read_csv(file_path)
            
            # Show basic file info
            self.stdout.write(f"File contains {len(df)} rows and {len(df.columns)} columns")
            if verbose:
                self.stdout.write(f"Columns: {', '.join(df.columns.tolist())}")
                self.stdout.write(f"First few rows of raw data:")
                self.stdout.write(str(df.head()))
            
            # Clean column names (remove whitespace)
            df.columns = df.columns.str.strip()
            
            # Remove completely empty rows
            df = df.dropna(how='all')
            
            self.stdout.write(f"After cleaning: {len(df)} rows and {len(df.columns)} columns")
            
            # Convert to tablib dataset - FIXED VERSION
            dataset = Dataset()
            dataset.headers = df.columns.tolist()
            
            # Convert dataframe to dataset with improved null handling
            for index, row in df.iterrows():
                row_data = []
                for col_name in df.columns:
                    val = row[col_name]
                    
                    # Handle different data types properly
                    if pd.isna(val) or val is None:
                        row_data.append('')
                    elif isinstance(val, str):
                        # String values - strip whitespace
                        row_data.append(val.strip())
                    elif isinstance(val, (int, float)):
                        # Numeric values - convert to string, handling NaN
                        if pd.isna(val):
                            row_data.append('')
                        else:
                            # For integers, don't include decimal point
                            if isinstance(val, float) and val.is_integer():
                                row_data.append(str(int(val)))
                            else:
                                row_data.append(str(val))
                    elif hasattr(val, 'strftime'):
                        # Date/datetime values
                        row_data.append(val.strftime('%Y-%m-%d'))
                    else:
                        # Everything else - convert to string
                        row_data.append(str(val) if val is not None else '')
                
                dataset.append(row_data)
            
            # Debug output to see what's in the dataset
            if verbose and len(dataset) > 0:
                self.stdout.write("\n=== DATASET DEBUG INFO ===")
                self.stdout.write(f"Dataset headers: {dataset.headers}")
                self.stdout.write(f"Dataset has {len(dataset)} rows")
                for i, row in enumerate(dataset[:3]):  # Show first 3 rows
                    self.stdout.write(f"Row {i+1}: {row}")
                    # Also show field by field
                    for j, (header, value) in enumerate(zip(dataset.headers, row)):
                        self.stdout.write(f"  {header}: '{value}' (type: {type(value).__name__})")
                    self.stdout.write("---")
                if len(dataset) > 3:
                    self.stdout.write("...")
            
            # Choose resource based on model type
            resources_map = {
                'ppedata': PPEDataResource(),
                # Add other resource mappings here as needed
            }
            
            if model_type not in resources_map:
                self.stdout.write(self.style.ERROR(f"Model type '{model_type}' not implemented yet"))
                return
            
            resource = resources_map[model_type]
            
            # Show preview if verbose (using django-import-export's preview)
            if verbose and len(dataset) > 0:
                self.stdout.write("\n=== RESOURCE PREVIEW ===")
                try:
                    preview_result = resource.import_data(dataset, dry_run=True)
                    self.stdout.write(f"Preview shows {len(preview_result.rows)} processable rows")
                    for i, row_result in enumerate(preview_result.rows[:3]):
                        if hasattr(row_result, 'object_repr'):
                            self.stdout.write(f"Preview row {i+1}: {row_result.object_repr}")
                        else:
                            self.stdout.write(f"Preview row {i+1}: {row_result}")
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"Preview failed: {e}"))
            
            # Perform import
            self._perform_import(resource, dataset, dry_run, skip_errors, verbose, file_path, model_type)
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Failed to process file: {str(e)}"))
            if verbose:
                import traceback
                self.stdout.write(self.style.ERROR(traceback.format_exc()))
    
    def _perform_import(self, resource, dataset, dry_run, skip_errors, verbose, file_path, model_type):
        """
        Perform the actual import with enhanced error handling
        """
        self.stdout.write(f"\n=== STARTING IMPORT ===")
        
        try:
            # Use transaction for combined imports to ensure atomicity
            if hasattr(resource, 'import_obj'):
                with transaction.atomic():
                    result = resource.import_data(dataset, dry_run=dry_run, raise_errors=not skip_errors)
            else:
                result = resource.import_data(dataset, dry_run=dry_run, raise_errors=not skip_errors)
            
            # Report detailed results
            self.stdout.write(self.style.SUCCESS(f"\n=== IMPORT RESULTS ==="))
            self.stdout.write(f"Total rows processed: {result.total_rows}")
            self.stdout.write(f"New records: {len([r for r in result.rows if not r.import_type == 'update'])}")
            self.stdout.write(f"Updated records: {len([r for r in result.rows if r.import_type == 'update'])}")
            self.stdout.write(f"Skipped records: {len([r for r in result.rows if r.import_type == 'skip'])}")
            self.stdout.write(f"Error records: {len(result.invalid_rows)}")
            
            # Show detailed row results if verbose
            if verbose and result.rows:
                self.stdout.write(f"\n=== DETAILED RESULTS ===")
                for i, row_result in enumerate(result.rows[:10]):  # Show first 10
                    status = row_result.import_type or 'new'
                    obj_repr = getattr(row_result, 'object_repr', 'No object representation')
                    self.stdout.write(f"Row {i+1}: {status} - {obj_repr}")
                if len(result.rows) > 10:
                    self.stdout.write("...")
            
            # Handle errors
            if result.has_errors():
                self.stdout.write(self.style.ERROR(f"\n=== ERRORS ({len(result.invalid_rows)}) ==="))
                
                for row_errors in result.invalid_rows:
                    row_number = row_errors.number
                    errors = row_errors.error_dict if hasattr(row_errors, 'error_dict') else row_errors.errors
                    
                    self.stdout.write(self.style.ERROR(f"Row {row_number}:"))
                    if isinstance(errors, dict):
                        for field, error_list in errors.items():
                            for error in error_list:
                                self.stdout.write(self.style.ERROR(f"  {field}: {error}"))
                    else:
                        for error in errors:
                            self.stdout.write(self.style.ERROR(f"  {error}"))
                    
                    # Show the problematic row data if verbose
                    if verbose and hasattr(row_errors, 'values'):
                        self.stdout.write(f"  Data: {dict(zip(dataset.headers, row_errors.values))}")
                
                if not skip_errors:
                    self.stdout.write(self.style.ERROR("Import stopped due to errors. Use --skip-errors to continue with valid rows."))
                    return
            
            # Show validation errors
            if hasattr(result, 'base_errors') and result.base_errors:
                self.stdout.write(self.style.ERROR(f"\n=== VALIDATION ERRORS ==="))
                for error in result.base_errors:
                    self.stdout.write(self.style.ERROR(f"  {error}"))
            
            # Final status
            if dry_run:
                self.stdout.write(self.style.WARNING("\nDRY RUN COMPLETED - No data was saved"))
                self.stdout.write("Run without --dry-run to actually import the data")
            else:
                if result.has_errors() and not skip_errors:
                    self.stdout.write(self.style.ERROR("Import failed due to errors"))
                else:
                    success_count = len([r for r in result.rows if r.import_type != 'error'])
                    self.stdout.write(self.style.SUCCESS(f"Import completed successfully! {success_count} records processed."))
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Import failed with exception: {str(e)}"))
            if verbose:
                import traceback
                self.stdout.write(self.style.ERROR(traceback.format_exc()))
            return
        
        # Usage examples
        if dry_run:
            self.stdout.write(f"\n=== USAGE EXAMPLES ===")
            self.stdout.write(f"# Actually import the data:")
            self.stdout.write(f"python manage.py import_ppe_data {file_path} --model {model_type}")
            self.stdout.write(f"# Import with error skipping:")
            self.stdout.write(f"python manage.py import_ppe_data {file_path} --model {model_type} --skip-errors")
            self.stdout.write(f"# Verbose output:")
            self.stdout.write(f"python manage.py import_ppe_data {file_path} --model {model_type} --verbose")
            self.stdout.write(f"# Use PPE data resource for comprehensive import:")
            self.stdout.write(f"python manage.py import_ppe_data {file_path} --model ppedata --verbose --dry-run")